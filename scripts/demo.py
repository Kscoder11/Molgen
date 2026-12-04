"""Exercise the running API; all numbers come from persisted calculations."""

import argparse
import time

import httpx

parser = argparse.ArgumentParser()
parser.add_argument("--api", default="http://127.0.0.1:8000/api/v1")
parser.add_argument("--generate", action="store_true")
parser.add_argument("--predict", action="store_true")
args = parser.parse_args()
client = httpx.Client(base_url=args.api, timeout=60, trust_env=False)


def post(path, body):
    r = client.post(path, json=body)
    r.raise_for_status()
    return r.json()


def finish(path, body):
    j = post(path, body)
    while j["status"] in ("queued", "running"):
        time.sleep(1)
        j = client.get("/jobs/" + str(j["id"])).json()
    print(j["kind"], j["status"], j["id"], flush=True)
    if j["status"] != "completed":
        raise RuntimeError(j["log"])
    return j["result"]


p = post("/demo", {})
report = client.get(f"/projects/{p['id']}/report").json()
pocket = next(x for x in report["pockets"] if x["method"] == "co-crystal")
if args.predict:
    print(finish("/pockets/predict", {"protein_id": pocket["protein_id"]}))
if args.generate:
    mol = finish("/generation/run", {"pocket_id": pocket["id"], "seed": 42, "count": 4})
else:
    mol = finish(
        "/molecules/control",
        {
            "pocket_id": pocket["id"],
            "name": "N-acetyl-D-glucosamine control",
            "smiles": "CC(=O)N[C@@H]1[C@@H](O)[C@H](O)[C@@H](CO)O[C@H]1O",
            "seed": 42,
        },
    )
for molecule_id in mol["molecule_ids"]:
    result = finish(
        "/docking/run",
        {
            "molecule_id": molecule_id,
            "seed": 42,
            "box_size": 20,
            "exhaustiveness": 4,
        },
    )
    print("Vina kcal/mol", result["vina_kcal_mol"])
print(finish("/ranking/run", {"project_id": p["id"]}))
print(f"Report: {args.api}/projects/{p['id']}/report")
