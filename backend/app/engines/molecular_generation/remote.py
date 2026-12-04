"""Client for an operator-configured MolGen worker with the same API version."""

import os
import time
from urllib.parse import urlsplit

import httpx
from app.settings import REFERENCE_HASH
from rdkit import Chem


def remote_generation(origin, pocket, cfg):
    from app.engines.molecular_generation.diffsbdd import WEIGHT_HASH

    address = urlsplit(origin)
    if address.scheme != "https" and address.hostname not in {
        "localhost",
        "127.0.0.1",
        "::1",
    }:
        raise ValueError("Remote research workers require HTTPS")
    if address.username or address.password:
        raise ValueError("Configure the remote token through the environment")
    token = os.getenv("MOLGEN_REMOTE_TOKEN")
    headers = {"Authorization": "Bearer " + token} if token else {}
    with httpx.Client(
        base_url=origin.rstrip("/") + "/api/v1/", headers=headers, timeout=60
    ) as client:

        def post(path, body):
            r = client.post(path, json=body)
            r.raise_for_status()
            return r.json()

        def read(path):
            r = client.get(path)
            r.raise_for_status()
            return r.json()

        project = post("demo", {})
        protein = next(
            p
            for p in read(f"projects/{project['id']}/report")["proteins"]
            if p["sha256"] == REFERENCE_HASH
        )
        pk = post(
            "pockets/manual", {"protein_id": protein["id"], "residues": pocket.residues}
        )
        job = post(
            "generation/run",
            {
                "pocket_id": pk["id"],
                "seed": cfg["seed"],
                "count": cfg["count"],
                "execution": "local",
            },
        )
        deadline = time.monotonic() + 3600
        while job["status"] in {"queued", "running"}:
            if time.monotonic() > deadline:
                post(f"jobs/{job['id']}/cancel", {})
                raise TimeoutError("Remote generation exceeded one hour")
            time.sleep(2)
            job = read(f"jobs/{job['id']}")
        if job["status"] != "completed":
            raise RuntimeError(f"Remote job {job['id']}: {job['log']}")
        samples = []
        revisions = set()
        for id in job["result"]["molecule_ids"]:
            mol = read(f"molecules/{id}")
            meta = mol["provenance"]
            if (
                meta["checkpoint_sha256"] != WEIGHT_HASH
                or meta["protein_sha256"] != REFERENCE_HASH
                or meta["seed"] != cfg["seed"]
            ):
                raise ValueError("Remote molecule provenance mismatch")
            result = client.get(f"molecules/{id}/sdf")
            result.raise_for_status()
            samples.append(Chem.MolFromMolBlock(result.text, removeHs=False))
            revisions.add(meta["upstream_revision"])
        if len(revisions) != 1 or len(samples) > cfg["count"]:
            raise ValueError("Inconsistent remote batch")
        return samples, {
            "source": "DiffSBDD",
            "checkpoint_sha256": WEIGHT_HASH,
            "upstream_revision": revisions.pop(),
            "remote_job": job["id"],
            "remote_host": address.hostname,
        }
