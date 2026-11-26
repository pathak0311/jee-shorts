"""RDKit -> molecule layout JSON (atoms, bonds, highlights, lone pairs) that
src/components/MoleculeView.tsx draws and animates natively.

Coordinates are normalised to a mean bond length of 1 with y pointing down
(SVG convention), so the renderer can pick one px-per-bond scale for every
molecule in a video.
"""

import math
from collections import deque

from rdkit import Chem
from rdkit.Chem import rdDepictor

from .schema import Mol

LONE_PAIR_ELEMENTS = {"N", "O", "S", "F", "Cl", "Br", "I", "P"}


def _highlights(mol: Chem.Mol, smarts_list: list[str]) -> tuple[dict[int, int], dict[int, int]]:
    """Return atom_idx -> colour index and bond_idx -> colour index."""
    atom_cols: dict[int, int] = {}
    bond_cols: dict[int, int] = {}
    for colour, smarts in enumerate(smarts_list):
        patt = Chem.MolFromSmarts(smarts)
        # If the pattern has atom maps ([cH:1]), highlight only those atoms, no bonds.
        mapped = [a.GetIdx() for a in patt.GetAtoms() if a.GetAtomMapNum()]
        for match in mol.GetSubstructMatches(patt):
            if mapped:
                for p in mapped:
                    atom_cols.setdefault(match[p], colour)
                continue
            for a in match:
                atom_cols.setdefault(a, colour)
            for b in patt.GetBonds():
                bond = mol.GetBondBetweenAtoms(match[b.GetBeginAtomIdx()], match[b.GetEndAtomIdx()])
                if bond is not None:
                    bond_cols.setdefault(bond.GetIdx(), colour)
    return atom_cols, bond_cols


def _draw_order(mol: Chem.Mol) -> list[int]:
    """Bond indices in BFS order from atom 0, so the molecule 'grows' when drawn."""
    seen_atoms, seen_bonds, order = set(), set(), []
    for start in range(mol.GetNumAtoms()):
        if start in seen_atoms:
            continue
        seen_atoms.add(start)
        queue = deque([start])
        while queue:
            atom = mol.GetAtomWithIdx(queue.popleft())
            for bond in atom.GetBonds():
                if bond.GetIdx() in seen_bonds:
                    continue
                seen_bonds.add(bond.GetIdx())
                order.append(bond.GetIdx())
                other = bond.GetOtherAtomIdx(atom.GetIdx())
                if other not in seen_atoms:
                    seen_atoms.add(other)
                    queue.append(other)
    return order


def mol_layout(spec: Mol) -> dict:
    mol = Chem.MolFromSmiles(spec.smiles)
    atom_cols, bond_cols = _highlights(mol, spec.highlight_smarts)

    rdDepictor.SetPreferCoordGen(True)
    rdDepictor.Compute2DCoords(mol)
    Chem.Kekulize(mol, clearAromaticFlags=True)
    conf = mol.GetConformer()
    pts = [(conf.GetAtomPosition(i).x, -conf.GetAtomPosition(i).y) for i in range(mol.GetNumAtoms())]

    if mol.GetNumBonds():
        mean_len = sum(
            math.dist(pts[b.GetBeginAtomIdx()], pts[b.GetEndAtomIdx()]) for b in mol.GetBonds()
        ) / mol.GetNumBonds()
    else:
        mean_len = 1.0
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    pts = [((x - cx) / mean_len, (y - cy) / mean_len) for x, y in pts]

    ring_info = mol.GetRingInfo()
    ring_centres: dict[int, tuple[float, float]] = {}
    for ring_atoms, ring_bonds in zip(ring_info.AtomRings(), ring_info.BondRings()):
        centre = (
            sum(pts[a][0] for a in ring_atoms) / len(ring_atoms),
            sum(pts[a][1] for a in ring_atoms) / len(ring_atoms),
        )
        for bond_idx in ring_bonds:
            ring_centres.setdefault(bond_idx, centre)

    atoms = []
    for atom in mol.GetAtoms():
        i = atom.GetIdx()
        sym = atom.GetSymbol()
        degree = atom.GetDegree()
        show_label = sym != "C" or atom.GetFormalCharge() != 0 or degree == 0
        entry = {
            "x": round(pts[i][0], 4),
            "y": round(pts[i][1], 4),
            "symbol": sym,
            "label": show_label,
            "hs": atom.GetTotalNumHs() if show_label else 0,
            "charge": atom.GetFormalCharge(),
            "highlight": atom_cols.get(i),
            "lonePairs": [],
        }
        if spec.lone_pairs and sym in LONE_PAIR_ELEMENTS:
            outer = Chem.GetPeriodicTable().GetNOuterElecs(atom.GetAtomicNum())
            n_pairs = max(0, (outer - atom.GetTotalValence() - atom.GetFormalCharge()) // 2)
            # Place pairs in the widest gap between bonds (spread evenly inside it).
            bond_angles = sorted(
                math.atan2(pts[n.GetIdx()][1] - pts[i][1], pts[n.GetIdx()][0] - pts[i][0])
                for n in atom.GetNeighbors()
            )
            if bond_angles:
                gaps = [
                    ((bond_angles[(k + 1) % len(bond_angles)] - a) % (2 * math.pi) or 2 * math.pi, a)
                    for k, a in enumerate(bond_angles)
                ]
                width, start = max(gaps)
            else:
                width, start = 2 * math.pi, -math.pi / 2
            for k in range(n_pairs):
                angle = start + width * (k + 1) / (n_pairs + 1)
                entry["lonePairs"].append(round(angle, 4))
        atoms.append(entry)

    bonds = []
    for bond in mol.GetBonds():
        a, b = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
        centre = ring_centres.get(bond.GetIdx())
        bonds.append(
            {
                "a": a,
                "b": b,
                "order": int(bond.GetBondTypeAsDouble()),
                # Ring double bonds draw their second line towards the ring centre.
                "ringCentre": [round(centre[0], 4), round(centre[1], 4)] if centre else None,
                "highlight": bond_cols.get(bond.GetIdx()),
            }
        )

    order = _draw_order(mol)
    for rank, bond_idx in enumerate(order):
        bonds[bond_idx]["drawRank"] = rank

    return {"label": spec.label, "atoms": atoms, "bonds": bonds}
