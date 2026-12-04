import unittest
from pathlib import Path
from test_runtime import activate, root

activate()
from app.main import app
from app.models import Job, Protein, Session, engine
from app.services.proteins import parse
from app.settings import REFERENCE
from app.workers.local import tick
from Bio.PDB import MMCIFIO
from fastapi.testclient import TestClient
from rdkit import Chem


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)
        engine.dispose()
        root.cleanup()

    def setUp(self):
        self.project = self.client.post(
            "/api/v1/projects", json={"name": "Test project"}
        ).json()["id"]

    def post(self, path, body):
        result = self.client.post("/api/v1" + path, json=body)
        self.assertLess(result.status_code, 300, result.text)
        return result.json()

    def upload(self, filename, content):
        return self.client.post(
            "/api/v1/proteins/upload",
            data={"project_id": self.project},
            files={"file": (filename, content)},
        )

    def test_structure_and_missing_metrics(self):
        for filename, content in [
            ("fake.pdb", b"garbage"),
            ("wrong.txt", REFERENCE.read_bytes()),
        ]:
            self.assertEqual(self.upload(filename, content).status_code, 422)
        protein = self.upload("ref.pdb", REFERENCE.read_bytes()).json()
        self.assertEqual(protein["summary"]["residues"], 129)
        io = MMCIFIO()
        io.set_structure(parse(REFERENCE.read_bytes(), "pdb"))
        cif = Path(root.name) / "input.cif"
        io.save(str(cif))
        self.assertEqual(
            self.upload("ref.mmcif", cif.read_bytes()).json()["summary"]["residues"],
            129,
        )
        cfg = {"protein_id": protein["id"], "residues": ["A:35", "A:52"]}
        pocket = self.post("/pockets/manual", cfg)
        self.assertEqual(len(pocket["center"]), 3)
        self.assertEqual(
            self.client.post(
                "/api/v1/pockets/manual", json={**cfg, "residues": ["Z:999"]}
            ).status_code,
            422,
        )
        ctl = self.post(
            "/molecules/control",
            {"pocket_id": pocket["id"], "name": "ethanol", "smiles": "CCO"},
        )
        self.assertEqual(ctl["status"], "queued")
        self.assertTrue(tick())
        j = self.client.get("/api/v1/jobs/" + str(ctl["id"])).json()
        self.assertEqual(j["status"], "completed", j["log"])
        mid = j["result"]["molecule_ids"][0]
        mol = self.client.get("/api/v1/molecules/" + str(mid)).json()
        self.assertAlmostEqual(mol["properties"]["mw"], 46.069, 2)
        exported = self.client.get(f"/api/v1/molecules/{mid}/sdf").text
        self.assertEqual(
            Chem.MolToSmiles(Chem.RemoveHs(Chem.MolFromMolBlock(exported))), "CCO"
        )
        for weights in [
            {},
            {"weights": {"qed": 1, "affinity": 0, "synthesis": 0, "validity": 0}},
        ]:
            self.post("/ranking/run", {"project_id": self.project, **weights})
            tick()
        report = self.client.get(f"/api/v1/projects/{self.project}/report").json()
        self.assertEqual(len(report["rankings"]), 2)
        self.assertIsNone(report["rankings"][-1]["score"])
        self.assertAlmostEqual(report["rankings"][0]["score"], mol["properties"]["qed"])
        self.assertEqual(mol["provenance"]["protein_sha256"], protein["sha256"])
        with Session() as db:
            self.assertIsNotNone(db.get(Protein, protein["id"]))

    def test_failure_and_cancellation(self):
        project = self.post("/demo", {})
        state = self.client.get(f"/api/v1/projects/{project['id']}/report").json()
        pk = state["pockets"][0]["id"]
        body = {"name": "invalid", "smiles": "(", "pocket_id": pk}
        cancelled = self.post("/molecules/control", body)
        self.post(f"/jobs/{cancelled['id']}/cancel", {})
        job = self.post("/molecules/control", body)
        tick()
        self.assertEqual(
            self.client.get(f"/api/v1/jobs/{cancelled['id']}").json()["status"],
            "cancelled",
        )
        failed = self.client.get(f"/api/v1/jobs/{job['id']}").json()
        self.assertEqual(failed["status"], "failed")
        self.assertIn("connected molecule", failed["log"])
        exp = {
            "project_id": project["id"],
            "name": "leakage control",
            "pocket_ids": [pk],
            "held_out_ids": [pk],
        }
        self.assertEqual(
            self.client.post("/api/v1/policy/experiments", json=exp).status_code, 422
        )
        self.assertEqual(
            self.client.get("/api/v1/projects/999999/report").status_code, 404
        )

    def test_invalid_weight_config_and_restart(self):
        r = self.client.post(
            "/api/v1/ranking/run",
            json={"project_id": self.project, "weights": {"bad": 1}},
        )
        self.assertEqual(r.status_code, 422)
        with Session.begin() as db:
            job = Job(
                project_id=self.project, kind="ranking", status="running", config={}
            )
            db.add(job)
            db.flush()
            id = job.id
        with TestClient(app) as other:
            self.assertEqual(other.get(f"/api/v1/jobs/{id}").json()["status"], "failed")
