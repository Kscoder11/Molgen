"""Verify scientific artifacts through the same public API used by the browser."""

import hashlib
import json
import time
import httpx
from rdkit import Chem

api = httpx.Client(base_url="http://127.0.0.1:8000/api/v1", trust_env=False, timeout=60)


def get(path):
    response = api.get(path)
    response.raise_for_status()
    return response


def run(path, body):
    response = api.post(path, json=body)
    response.raise_for_status()
    job = response.json()
    while job["status"] in ("queued", "running"):
        time.sleep(1)
        job = get(f"/jobs/{job['id']}").json()
    print(job["kind"], job["id"], job["status"], flush=True)
    if job["status"] != "completed":
        raise RuntimeError(job["log"])
    return job


project = api.post("/demo", json={}).json()["id"]
state = get(f"/projects/{project}/report").json()
assert any(p["method"] == "P2Rank" for p in state["pockets"])
generated = [m for m in state["molecules"] if m["provenance"]["source"] == "DiffSBDD"]
assert generated, "Run scripts/demo.py --generate before verifying"
for m in state["molecules"]:
    block = get(f"/molecules/{m['id']}/sdf").text
    assert Chem.MolToSmiles(Chem.RemoveHs(Chem.MolFromMolBlock(block))) == m["smiles"]
    assert any(d["molecule_id"] == m["id"] for d in state["docks"])
    assert any(
        r["molecule_id"] == m["id"] and r["score"] is not None
        for r in state["rankings"]
    )
diagnostic = next(
    (
        j
        for j in state["jobs"]
        if j["kind"] == "optimizer diagnostic" and j["status"] == "completed"
    ),
    None,
)
if not diagnostic:
    diagnostic = run("/policy/diagnostics", {"project_id": project, "seed": 42})
details = get(f"/policy/diagnostics/{diagnostic['id']}").json()
assert len(details["trajectories"]) == 4 and len(details["metrics"]) == 4
ckpt = diagnostic["result"]
assert (
    hashlib.sha256(
        get(f"/policy/checkpoints/{ckpt['checkpoint_id']}").content
    ).hexdigest()
    == ckpt["sha256"]
)
print("Optimizer replay and checkpoint", ckpt["held_out"], flush=True)
for m in state["molecules"]:
    job = next(
        (
            j
            for j in state["jobs"]
            if j["kind"] == "reward evaluation"
            and j["config"]["molecule_id"] == m["id"]
            and j["status"] == "completed"
            and j["result"].get("reward") is not None
        ),
        None,
    )
    if not job:
        job = run(f"/molecules/{m['id']}/accessibility", {})
    result = job["result"]
    print(m["name"], json.dumps(result), flush=True)
    assert result["reward"] is not None and 0 <= result["reward"]["reward"] <= 1
print("Study acceptance passed.", flush=True)
