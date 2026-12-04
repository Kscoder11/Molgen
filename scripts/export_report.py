"""Export a project and its scientific artifacts from a running API."""

import argparse
import csv
import io
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile
import hashlib
import httpx


def export(api, project_id, target):
    def fetch(path):
        response = api.get(path)
        response.raise_for_status()
        return response

    project = fetch(f"/projects/{project_id}/report").json()
    stage = NamedTemporaryFile(dir=target.parent, suffix=".partial", delete=False)
    index = {}
    try:
        with stage, ZipFile(stage, "w", compression=ZIP_DEFLATED) as archive:

            def write(path, content):
                data = content.encode("utf-8") if isinstance(content, str) else content
                archive.writestr(path, data)
                index[path] = hashlib.sha256(data).hexdigest()

            write("project.json", json.dumps(project, indent=2, ensure_ascii=False))
            for p in project["proteins"]:
                raw = fetch(f"/proteins/{p['id']}/structure").content
                if hashlib.sha256(raw).hexdigest() != p["sha256"]:
                    raise ValueError("Source checksum mismatch during export")
                write(f"proteins/{p['id']}.{p['format']}", raw)
            for m in project["molecules"]:
                write(
                    f"molecules/{m['id']}.sdf",
                    fetch(f"/molecules/{m['id']}/sdf").content,
                )
            for d in project["docks"]:
                write(f"poses/{d['id']}.sdf", fetch(f"/docking/{d['id']}/pose").content)
            timeline = sorted(project["jobs"], key=lambda j: j["id"], reverse=True)
            last = next(
                (
                    j
                    for j in timeline
                    if j["kind"] == "ranking" and j["status"] == "completed"
                ),
                None,
            )
            library = io.StringIO()
            rows = csv.writer(library)
            rows.writerow(
                [
                    "molecule_id",
                    "name",
                    "source",
                    "smiles",
                    "score",
                    "missing",
                    "docking_result_id",
                ]
            )
            mols = {m["id"]: m for m in project["molecules"]}
            for rank in project["rankings"]:
                if last and rank["job_id"] == last["id"]:
                    m = mols[rank["molecule_id"]]
                    rows.writerow(
                        [
                            m["id"],
                            m["name"],
                            m["provenance"]["source"],
                            m["smiles"],
                            rank["score"],
                            " ".join(rank["components"]["missing"]),
                            rank["dock_id"],
                        ]
                    )
            write("ranked-library.csv", library.getvalue())
            for j in timeline:
                if j["kind"] == "optimizer diagnostic" and j["status"] == "completed":
                    write(
                        f"numerical-control/{j['id']}.json",
                        fetch(f"/policy/diagnostics/{j['id']}").content,
                    )
                    ckpt = fetch(
                        f"/policy/checkpoints/{j['result']['checkpoint_id']}"
                    ).content
                    if hashlib.sha256(ckpt).hexdigest() != j["result"]["sha256"]:
                        raise ValueError("Checkpoint checksum mismatch")
                    write(f"numerical-control/{j['id']}.pt", ckpt)
            archive.writestr("sha256.json", json.dumps(index, indent=2))
        os.replace(stage.name, target)
    finally:
        Path(stage.name).unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--api", default="http://127.0.0.1:8000/api/v1")
    args = parser.parse_args()
    with httpx.Client(base_url=args.api, timeout=90, trust_env=False) as client:
        export(client, args.project, args.output)
    print(args.output.resolve())
