"""Branche les modules d'ablation dans ``train_wheel.py`` et ``wheel_cnn.py``.

À lancer une seule fois, depuis la racine du projet :

    python apply_train_wheel_edits.py

Le script ne modifie les fichiers que si toutes les modifications s'appliquent (sinon rien
n'est écrit). Il garde les fins de ligne d'origine et conserve l'ancienne fonction ``augment``.
Il peut être supprimé ensuite.
"""

from __future__ import annotations

import sys
from pathlib import Path

TRAIN = Path("src/training/train_wheel.py")
READER = Path("src/models/wheel_cnn.py")

TRAIN_EDITS: list[tuple[str, str]] = [
    (
        "from src.models.wheel_cnn import (\n",
        "from src.data.wheel_aug import build_augment\n"
        "from src.data.wheel_config import resolve_config\n"
        "from src.models.wheel_cnn import (\n",
    ),
    (
        "    read_cases,\n)\n",
        "    read_cases,\n)\nfrom src.preprocessing.wheel_preprocess import preprocess_cases\n",
    ),
    (
        "def build_cases(paths: list[str]) -> tuple[np.ndarray, np.ndarray]:\n",
        'def build_cases(paths: list[str], prep: str = "none") -> tuple[np.ndarray, np.ndarray]:\n',
    ),
    (
        "        rotated[index] = make_cases(rgb, rotated=True)\n    return upright, rotated\n",
        "        rotated[index] = make_cases(rgb, rotated=True)\n"
        "    return preprocess_cases(upright, prep), preprocess_cases(rotated, prep)\n",
    ),
    (
        "    up_train, rot_train = build_cases(train_paths)\n"
        "    up_val, rot_val = build_cases(val_paths)\n",
        "    config = resolve_config(args.preset, args.prep)\n"
        "    augment_fn = build_augment(config.aug)\n"
        '    print(f"Augmentation : {args.preset} | pretraitement : {args.prep}")\n'
        "    up_train, rot_train = build_cases(train_paths, config.prep)\n"
        "    up_val, rot_val = build_cases(val_paths, config.prep)\n",
    ),
    (
        "                x = augment(wheels[batch].float().div(255.0).unsqueeze(1))\n",
        "                x = augment_fn(wheels[batch].float().div(255.0).unsqueeze(1))\n",
    ),
    (
        '            torch.save({"model": state, "width": args.width, "val": metrics}, out)\n',
        '            payload = {"model": state, "width": args.width, "val": metrics, '
        '"prep": config.prep}\n'
        "            torch.save(payload, out)\n",
    ),
    (
        "    upright, rotated = build_cases(paths)\n",
        '    upright, rotated = build_cases(paths, state.get("prep", "none"))\n',
    ),
    (
        '    parser.add_argument("--seed", type=int, default=42)\n',
        '    parser.add_argument("--seed", type=int, default=42)\n'
        '    parser.add_argument("--preset", default="current", help="preset d\'augmentation")\n'
        '    parser.add_argument("--prep", default="none", '
        'help="none, sharpen, equalize ou clahe")\n',
    ),
]

# Le lecteur doit appliquer, à l'inférence, le prétraitement avec lequel le modèle a été entraîné.
READER_EDITS: list[tuple[str, str]] = [
    (
        "from src.preprocessing.classical import segment_digits\n",
        "from src.preprocessing.classical import segment_digits\n"
        "from src.preprocessing.wheel_preprocess import preprocess_cases\n",
    ),
    (
        "        self.device = device\n",
        '        self.device = device\n        self.prep = "none"\n',
    ),
    (
        '        self.net.load_state_dict(state["model"] if "model" in state else state)\n',
        '        self.net.load_state_dict(state["model"] if "model" in state else state)\n'
        '        self.prep = state.get("prep", "none") if "model" in state else "none"\n',
    ),
    (
        "        upright = make_cases(array, rotated=False)[None]\n"
        "        rotated = make_cases(array, rotated=True)[None]\n",
        "        upright = preprocess_cases(make_cases(array, rotated=False)[None], self.prep)\n"
        "        rotated = preprocess_cases(make_cases(array, rotated=True)[None], self.prep)\n",
    ),
]


def patch(path: Path, edits: list[tuple[str, str]], marker: str) -> tuple[bytes, bool] | None:
    """Retourne le nouveau contenu (et s'il est déjà appliqué), ou None si une édition échoue."""
    if not path.exists():
        print(f"Introuvable : {path}. Lance le script depuis la racine du projet.")
        return None
    raw = path.read_bytes()
    text = raw.decode("utf-8").replace("\r\n", "\n")
    if marker in text:
        return raw, True
    for index, (old, new) in enumerate(edits, start=1):
        count = text.count(old)
        if count != 1:
            print(f"{path} : modification {index} impossible ({count} occurrence(s)) :")
            print(old)
            return None
        text = text.replace(old, new)
    if b"\r\n" in raw:
        text = text.replace("\n", "\r\n")
    return text.encode("utf-8"), False


def main() -> int:
    """Applique les modifications aux deux fichiers, ou à aucun."""
    results = {
        TRAIN: patch(TRAIN, TRAIN_EDITS, "resolve_config"),
        READER: patch(READER, READER_EDITS, "preprocess_cases"),
    }
    if any(result is None for result in results.values()):
        print("Aucun fichier modifié.")
        return 1
    for path, result in results.items():
        assert result is not None
        content, already = result
        if already:
            print(f"{path} : déjà à jour.")
        else:
            path.write_bytes(content)
            print(f"{path} : modifié.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
