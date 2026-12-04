"""Finish any pending reference candidate docking and inspect the persisted results."""

import time

import httpx

client = httpx.Client(
    base_url="http://127.0.0.1:8000/api/v1", trust_env=False, timeout=60
)


def finish(path, body):
    response = client.post(path, json=body)
    response.raise_for_status()
    job = response.json()
    while job["status"] in {"queued", "running"}:
        time.sleep(0.7)
        job = client.get(f"/jobs/{job['id']}").json()
    if job["status"] != "completed":
        raise RuntimeError(job["log"])
    print(job["id"], job["kind"], job["status"], flush=True)
    return job["result"]


project = client.post("/demo", json={}).json()
report = client.get(f"/projects/{project['id']}/report").json()
done = {d["molecule_id"] for d in report["docks"]}
for mol in report["molecules"]:
    if mol["id"] not in done:
        finish("/docking/run", {"molecule_id": mol["id"]})
finish("/ranking/run", {"project_id": project["id"]})
