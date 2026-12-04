# MolGen Intelligence

MolGen Intelligence is a local research workspace for structure-based molecular design. It connects protein preparation, binding-pocket analysis, pretrained molecular generation, docking, molecular validation, candidate ranking, and reproducible project reports.

## Current capabilities

- Upload and validate PDB and mmCIF structures.
- Select binding-pocket residues manually or request P2Rank predictions.
- View protein structures and selected pockets in an interactive 3D viewer.
- Generate molecules with the pretrained DiffSBDD checkpoint on the bundled 1HEW reference benchmark.
- Prepare and dock molecules using Meeko and AutoDock Vina.
- Calculate RDKit descriptors, synthetic accessibility estimates, physical checks, PoseBusters results, and weighted candidate rankings.
- Run RAscore and configured AiZynthFinder stock searches as synthesis-accessibility assessments.
- Store job state, molecular provenance, results, and project reports in a local database.

Molecular PolicyForge training is not enabled. Its stochastic optimizer has been tested using a numerical control. The available pretrained molecular model does not provide the categorical transition probabilities required for the proposed molecular training method. Molecule generation has been verified with the bundled 1HEW benchmark. Broader protein and dataset evaluations remain outstanding. Planned modules appear in the interface with availability labels.

## Requirements

Windows, Python 3.12, Git, Node.js 24, and PowerShell. A CPU is sufficient for the included benchmark. NVIDIA hardware may be available on a machine, but the provided DiffSBDD environment uses CPU PyTorch by default.

## Installation

Run these commands from the repository root in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-evaluation.txt uv==0.8.22
Push-Location frontend
npm.cmd ci
npm.cmd run build
Pop-Location
.\scripts\setup-engines.ps1
.\scripts\setup-generation.ps1
.\scripts\setup-rascore.ps1
.\scripts\setup-routes.ps1
```

The route-planning setup downloads public model and stock data. Model weights and runtime environments stay in the ignored `.runtime` and `.venv*` directories.

## Start the application

```powershell
.\scripts\start.ps1
```

Open `http://127.0.0.1:3000` for the workspace and `http://127.0.0.1:8000/docs` for the API documentation. The app runs locally with a single researcher identity and a single worker per database.

## Run the reference workflow

1. Open Research Projects and choose **Load reference**.
2. In MolGen Forge, inspect the 1HEW structure and select its co-crystal pocket or predict a pocket with P2Rank.
3. Run DiffSBDD generation for the bundled benchmark.
4. In DockForge, dock generated molecules and inspect their poses and validation results.
5. In RankForge, rank the candidates and download SDF or SMILES files.
6. Review and export the project report.

Long-running calculations return job identifiers and run in the background. See the API guide for endpoint details.

## Scientific status

The recorded demonstration covers one protein and a small generated molecule set. Docking scores are computational estimates, not experimental binding measurements. RDKit synthetic accessibility and RAscore are estimates. AiZynthFinder reports stock availability from its configured database and model. Results do not establish drug efficacy, generalization, or improvement from molecular reinforcement learning.

The research manuscript PDF was not available when this implementation was built. Scientific assumptions and the measured reference workflow are documented separately.

## Development and validation

The backend uses Python, FastAPI, SQLAlchemy, SQLite, BioPython, and RDKit. The frontend uses Next.js, React, TypeScript, Tailwind CSS, and 3Dmol.js. Individual scientific engines run behind adapters so their dependencies can remain isolated.

To run the backend tests, from `backend` execute:

```powershell
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

For detailed installation, API, methodology, evaluation results, and outstanding milestones, see `docs/architecture.md`, `docs/api.md`, `docs/methodology.md`, `docs/validation.md`, and `PLANS.md`.
