"""Isolated inference process for the fixed 1HEW benchmark."""

import os
import random
import sys
from pathlib import Path

repo, checkpoint, protein, output, seed, count, *residues = sys.argv[1:]
sys.path.insert(0, str(Path(repo).resolve()))
import numpy as np
import torch
from lightning_modules import LigandPocketDDPM
from utils import write_sdf_file

if os.name == "nt":
    from analysis import molecule_builder
    from windows_graph import make_mol_openbabel

    molecule_builder.make_mol_openbabel = make_mol_openbabel
seed = int(seed)
random.seed(seed)
np.random.seed(seed)
torch.manual_seed(seed)
torch.set_num_threads(2)
device = "cuda" if torch.cuda.is_available() else "cpu"
model = (
    LigandPocketDDPM.load_from_checkpoint(checkpoint, map_location=device)
    .to(device)
    .eval()
)
molecules = []
with torch.no_grad():
    for _ in range(int(count)):
        molecules.extend(
            model.generate_ligands(
                protein, 1, residues, None, None, True, largest_frag=True, relax_iter=0
            )
        )
write_sdf_file(Path(output), molecules)
print(f"device={device} torch={torch.__version__} returned={len(molecules)}")
