# Acceptance record

## Reference study
On 4 December 2026 the native Windows CPU worker processed RCSB 1HEW, 129 standard amino-acid residues in chain A. P2Rank 2.5.1 predicted one pocket. The diffusion study used the independently derived 6 Å NAG-neighbour pocket, seed 42, upstream commit 5d0d38d16c8932a0339fd2ce3f67ade98bbdff27 and checkpoint SHA-256 07f86764bf569aafbc40a9c15fc02de8e2550437dd0f17f657eab3abe66c372c. Two of four sampled structures passed upstream sanitization and downstream 3D checks. The other two failed RDKit valence checks. An earlier job captured the native Windows temporary-file failure. Its log remains in project history.

| Candidate | Origin | Vina kcal/mol | PoseBusters dock config | Default rank score |
|---|---|---:|---|---:|
| MG-0006-01 | Pretrained DiffSBDD | -7.195 | Pass | 0.490157 |
| N-acetyl-D-glucosamine control | Seeded ETKDGv3 / UFF | -6.128 | Pass | 0.482308 |
| MG-0006-02 | Pretrained DiffSBDD | -4.142 | Pass | 0.430817 |

The box edge was 20 Å, Vina exhaustiveness 4, seed 42 and CPU threads 2. The three-candidate mean pairwise Morgan distance was 0.880092. The control is excluded from the generated count. Rank scores use fixed normalization and the requested 0.40/0.25/0.20/0.15 weights. The dashboard is populated from the SQLite database. SDF downloads, molecule identifiers, full precision scores and individual checks are available through the report and API.

## Execution checks
The strict TypeScript Next.js production build completed. A real Chromium session traversed every navigation destination, rendered the 3Dmol canvas and checked the mobile menu and viewport width. Numerical tests independently calculated joint action densities and checked identity ratios, nonzero post-update KL, finite gradients, clipping, group normalization and checkpoint replay. Tests also exercised invalid input, PDB and mmCIF uploads, real residue extraction, sanitization, descriptor values, SDF round-trip, cancelled and failed jobs, interrupted job recovery and missing-data ranking.

The ChEMBL RAscore XGBoost evaluator reproduced the authors' omeprazole probability of 0.9556329 to within 1e-7 on this machine. This is a compatibility control for the serialized classifier. The model's predictive performance on generated chemistry remains unmeasured. [Upstream RAscore controls](https://github.com/reymond-group/RAscore)

## Outstanding research acceptance
Molecular DDPO training, molecular trajectory likelihood verification for the manuscript policy, a held-out protein comparison, and CrossDocked2020 novelty and generalization metrics remain open. The numerical control uses three labelled points and two classes. Its metrics describe the optimizer implementation only.

## Terminal evaluation and numerical run

| Candidate | RA probability | Gated MCTS measurement | UFF relaxation difference (kcal/mol) | Experimental composite reward |
|---|---:|---|---:|---:|
| N-acetyl-D-glucosamine control | 0.968529 | 2 of 2 precursors in stock | 13.57 | 0.687933 |
| MG-0006-01 | 0.100612 | Below the 0.50 gate | 856.90 | 0.121865 |
| MG-0006-02 | 0.957469 | 1 of 1 precursors in stock | 30.41 | 0.538871 |

All three had zero heavy-atom clashes under the configured tolerance. The first generated structure's high UFF strain sharply reduces its experimental physical reward despite passing the PoseBusters configuration. Its Vina score and product ranking alone omit that distinction. The control graph's InChIKey matched the RCSB NAG ideal chemical component (OVRNDRQMDRJTHS-FMDGEEDCSA-N). Route counts record the planner's stock checks. Chemical synthesis was not performed.

Numerical diagnostic job 11 stored 64 sampled transitions, terminal rewards, four update epochs and a restorable checkpoint. The initial mean likelihood ratio was 1.0 and final recorded forward KL was 0.00043994. The paired held-out point rewards were 0.490083 and 0.497120. These numbers characterize a labelled-point numerical experiment.

The eight automated tests passed against a temporary database. During integration an import-order problem allowed test fixtures into the demo database. Their records were removed and the suite now checks the database location before execution. The final demonstration retains its one research project and real engine history. The final live study verifier checked SDF graph identity, ranked and docked candidates, all terminal rewards, persisted diagnostic transitions and checkpoint checksum.

The [portable reference study](research/reference-study.zip) includes the PDB source, three molecular SDFs, three docked SDFs, ranked CSV, project JSON, numerical trajectory report, diagnostic checkpoint and artifact hash manifest.
