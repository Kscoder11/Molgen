# Milestone acceptance ledger

| Milestone | State | Executed acceptance and remaining work |
|---|---|---|
| 1. Environment and architecture | Complete for supplied inputs | Inspected Windows, RAM, disk, CUDA driver, PyTorch, WSL2 and all named repositories. Recorded the absent PDF and inspected actual checkpoint hyperparameters. |
| 2. Frontend | Implemented locally | Twelve navigation destinations, local 3D viewer, production build, browser and mobile checks. Five future modules are labelled Planned. |
| 3. Backend | Implemented locally | FastAPI, SQLAlchemy, single-worker durable queue, cancellation, atomic completion, error logs, report export and temporary-database tests. PostgreSQL and multi-worker deployment remain untested. |
| 4. Protein processing | Verified | PDB/mmCIF ingestion, chain and residue validation, manual selection, P2Rank prediction and coordinate inspection. |
| 5. Generation | Verified on 1HEW | Conditional full-atom checkpoint ran on CPU. Two accepted samples out of four. Native Windows graph-reconstruction problem fixed. Remote transport available, external GPU execution unverified. |
| 6. Evaluation | Verified on 1HEW | Three candidates docked and ranked. PoseBusters, UFF, contacts, descriptor, SA, diversity and gated accessibility measurements persisted. |
| 7. PolicyForge | Partial, molecular training blocked | Gaussian/categorical stochastic optimizer, frozen reference, EMA advantages, PPO, analytic KL, checkpoint and optimizer recovery verified on a numerical control. Registry rejects structure overlap. A compatible pretrained molecular policy and a verified manuscript kernel remain prerequisites. |
| 8. Scientific testing | Local controls passed | Real checkpoint sampling, native docking, pose checks, RAscore compatibility, MCTS and numerical PPO control. CrossDocked split, TargetDiff baseline and held-out molecular evaluation pending. |
| 9. Integration | Reference workflow passed | Live API and browser checked. Portable archive includes structures, conformers, docking poses, ranks, numerical trajectories, measurements and checkpoint. |
| 10. Release | Local research release | Windows installation, CPU model lock, dependency matrix, reproducible demo, API guide and validation record supplied. |

## Re-run acceptance
1. Build the frontend with npm ci and npm run build.
2. Run python -m unittest discover -s tests -v from backend with CPU chemistry and torch available. Tests use a disposable SQLite database.
3. Start the API and frontend. Run scripts/demo.py --predict --generate, then scripts/verify_study.py and scripts/test_ui.py as described in README.md.
4. Export the measured study with scripts/export_report.py. Inspect sha256.json, the generated/attempted denominator and any failed jobs.

## Molecular training exit criteria
Obtain the manuscript and compatible pretrained discrete-atom weights, record training/reference split hashes and verify the proposed synthesis/strain equations against the source. The molecular policy must replay its own observed transitions at unit initial ratio, preserve pocket conditioning, use independent held-out proteins and reload optimizer state reproducibly. Until these gates pass the molecular training endpoint returns a specific incompatibility response.
