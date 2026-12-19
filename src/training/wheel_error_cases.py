from pathlib import Path
import numpy as np, torch
import matplotlib.pyplot as plt
from src.models.wheel_cnn import WheelNet, read_cases
from src.training.train_wheel import read_split, build_cases, digits_of

state = torch.load("experiments/wheel_cnn.pt", map_location="cpu", weights_only=True)
net = WheelNet(width=state["width"])
net.load_state_dict(state["model"])
net.eval()

paths, labels = read_split(Path("data/splits/val.csv"))
up, rot = build_cases(paths)
true = digits_of(labels)
pred, conf, rotated = read_cases(net, up, rot)
pred, conf, rotated = pred.numpy(), conf.numpy(), rotated.numpy()
cases = np.where(rotated[:, None, None, None], rot, up)  # cases telles que le modèle les a lues

err = pred != true
print("Erreurs par roue (1 à 5) :", err.sum(axis=0), "sur", len(true), "images chacune")
print("Total erreurs de chiffres :", int(err.sum()))
print("Fréquence des chiffres 0 à 9 (val) :", np.bincount(true.ravel(), minlength=10))
print("Confiance moyenne : erreurs", round(float(conf[err].mean()), 3),
      "| lectures justes", round(float(conf[~err].mean()), 3))
print("Erreurs avec confiance > 0,9 (étiquette douteuse ?) :", int((conf[err] > 0.9).sum()))
bad = err.any(axis=1)
print("Images fausses : retournées", int((bad & rotated).sum()), "| à l'endroit", int((bad & ~rotated).sum()))

pairs = [(1, 0), (4, 0), (7, 6), (1, 7)]
fig, axes = plt.subplots(len(pairs), 8, figsize=(12, 2.4 * len(pairs)))
for r, (a, b) in enumerate(pairs):
    idx = np.argwhere((true == a) & (pred == b))[:8]
    for c in range(8):
        ax = axes[r, c]
        ax.axis("off")
        if c < len(idx):
            i, k = idx[c]
            ax.imshow(cases[i, k], cmap="gray", vmin=0, vmax=255)
            ax.set_title(f"{a}→{b}, roue {k + 1}\nconf {conf[i, k]:.2f}", fontsize=7)
fig.tight_layout()
Path("experiments/figures").mkdir(parents=True, exist_ok=True)
fig.savefig("experiments/figures/erreurs_val.png", dpi=150)
print("Image enregistrée : experiments/figures/erreurs_val.png")