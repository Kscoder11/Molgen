# Local API
Open http://127.0.0.1:8000/docs for the interactive request schemas. All routes below use /api/v1. The browser proxies through the Next.js origin. This release is a loopback single-user application. One API process owns the worker for a database.
| Method and path | Result |
|---|---|
| POST /projects | Create a local project by name |
| POST /demo | Load or reuse the measured 1HEW structure study |
| GET /workspace?project_id=1 | Snapshot for one project, engine configuration and counts |
| POST /proteins/upload | Multipart project_id and file, maximum source size 12 MB |
| GET /proteins/{id}/structure | Original stored bytes |
| POST /pockets/manual | Author residue keys and protein_id |
| POST /pockets/predict | Queue P2Rank with optional chain |
| POST /generation/run | Queue conditional inference for a 1HEW pocket, count and seed |
| POST /molecules/control | Queue a named SMILES control and seeded conformer |
| POST /docking/run | Queue Meeko, Vina and pose evaluation |
| POST /ranking/run | Queue weighted normalization and library diversity |
| POST /molecules/{id}/accessibility | Evaluate the published RAscore model and gated stock resolution |
| GET /molecules/{id} | Properties, origin, docking IDs and ranking IDs |
| GET /molecules/{id}/sdf or /smiles | Download SDF or SMILES |
| GET /docking/{id}/pose | Download the reconstructed docked SDF |
| POST /policy/experiments | Register research parameters and disjoint training/evaluation structures |
| GET /policy/experiments/{id} | Persisted configuration and availability |
| POST /policy/train | Returns 409 until a compatible pretrained discrete molecular policy is integrated |
| POST /policy/diagnostics | Run the numerical optimizer with project_id and seed |
| GET /policy/diagnostics/{id} | Actual old states, sampled actions, likelihoods, terminal rewards and optimization metrics for a diagnostic job |
| GET /policy/checkpoints/{id} | Numerical policy and optimizer state |
| GET /jobs/{id} | Persisted state, engine log, error or result |
| POST /jobs/{id}/cancel | Cancel queued/running work. A running native call may finish before its result is discarded. |
| GET /projects/{id}/report | JSON provenance, candidate properties, scores, pose checks, experiment configs and job results |
Long-running requests return 202 and a job ID. The worker atomically publishes outputs with completion. Unfinished running jobs are marked failed at restart. Queued requests survive restarts. Each submission creates a new experiment or job. The frontend refreshes the workspace every five seconds.
