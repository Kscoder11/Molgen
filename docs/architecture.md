# Architecture and evidence
The workspace contained only .git. No manuscript, weights or split were supplied. The user specification is the source for the proposed nine EQGAT layers, 256 scalar channels, eight heads, 32 radial functions, 6 Å cutoff and the nine-element vocabulary. Training schedule, atom count prior, categorical corruption kernel, protonation policy, exact synthesis mix, strain threshold semantics and held-out split need independent specification.
## Execution
The Windows host has Python 3.12.10, Node 24.9.0, Windows build 26300, 15.65 GiB RAM, 690 GiB free disk and an RTX 4060 with 8188 MiB VRAM. Driver CUDA compatibility is 13.3. Installed torch 2.9.0 is CPU-only. WSL2 lists only the stopped Docker Desktop distribution. Use CPU for ingestion and chemistry. A compatible model environment must be provisioned independently.
## Dependency compatibility
| Component | Interface and installation boundary |
|---|---|
| [Biopython](https://github.com/biopython/biopython) | PDBParser and MMCIFParser in API environment |
| [P2Rank](https://github.com/rdk/p2rank) | Java release launcher, predict with file and output directory, read predictions CSV |
| [DiffSBDD](https://github.com/arneschneuing/DiffSBDD) | Use conditional full-atom checkpoint from Zenodo 8183747. Current environment.yaml pins Python 3.10.4, torch 2.0.1 CUDA 11.8, Lightning 1.8.4, OpenBabel 3.1.1 and scatter 2.1.2. README historical tested stack differs. generate_ligands.py takes positional checkpoint, --pdbfile, --resi_list or --ref_ligand, --n_samples and --outfile. The upstream generator reconstructs graphs. |
| [TargetDiff](https://github.com/guanjq/targetdiff) | Separate PyG/scatter stack and weights for an alternative baseline |
| [RDKit](https://github.com/rdkit/rdkit) | Binary wheel, sanitization, descriptors, fingerprints, SDF |
| [Meeko](https://github.com/forlilab/meeko) | Ligand/receptor PDBQT preparation and SDF pose export |
| [Vina](https://github.com/ccsb-scripps/AutoDock-Vina) | Native executable independent of Python ABI, seeded search |
| [PoseBusters](https://github.com/maabuu/posebusters) | Python package, docking compatibility checks |
| [RAscore](https://github.com/reymond-group/RAscore) | Trained classifier and its matching fingerprint environment |
| [AiZynthFinder](https://github.com/MolecularAI/aizynthfinder) | Separate environment, stock and expansion/filter policies required |
| [OpenMM](https://github.com/openmm/openmm) | Optional future dynamics environment |
| [DDPO](https://github.com/kvablack/ddpo-pytorch) | PPO objective reference. Its image scheduler is specific to latent image diffusion. |
## Model compatibility
DiffSBDD's conditional reverse kernel draws Gaussian noise over coordinates and continuous atom features and recenters the state. A categorical likelihood for each diffusion step would describe a different sampling law. A terminal SDF also discards the sampled actions. A trained discrete EQGAT checkpoint and its schedule are prerequisites for endorsing the manuscript policy. Trajectory replay must include changes of coordinate frame. See [upstream sampler](https://github.com/arneschneuing/DiffSBDD/blob/main/equivariant_diffusion/conditional_model.py) and [inference entry point](https://github.com/arneschneuing/DiffSBDD/blob/main/generate_ligands.py).

## Runtime boundaries

The web UI polls the API and proxies downloads through a same-origin rewrite. The API stores source coordinates by content hash; SQL rows link pockets to proteins, molecules to generation jobs, poses to docking jobs and ranking entries to the precise docking result. Native executables run outside request handlers. The single local worker commits job outputs atomically, logs failures and preserves queued work across restarts. Numerical experiment artifacts have distinct job types and foreign keys for transitions, rewards, metrics and checkpoints.

A separate Windows Python 3.10.18 worker successfully ran the conditional checkpoint using torch 2.0.1 CPU, RDKit 2022.9.5, OpenBabel-wheel 3.1.1.22 and torch-scatter 2.1.2+pt20cpu. The source checkout remains at the recorded upstream commit. The local graph adapter changes only the molecular file transfer on Windows. The synthesis classifier uses xgboost 1.0.2 and a separate environment with a published reference-prediction check. AiZynthFinder 4.4.1 has a third dependency set. Its stock, ONNX expansion model and templates are pinned by digest in scripts/setup-routes.ps1. The policy numerical process can be launched by a separately configured POLICY_PYTHON interpreter. All services default to the user's own machine.

The layout takes modular product inspiration from [Pharmacophore](https://pharmacophore.in/). The modules, persistence layer and interface in this repository are independently implemented.
