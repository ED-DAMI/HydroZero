from pathlib import Path
import numpy as np, pandas as pd, torch
import matplotlib.pyplot as plt
from src.models.wheel_cnn import WheelNet, read_cases
from src.training.train_wheel import read_split, build_cases, digits_of

state = torch.load("experiments/wheel_cnn.pt", map_location="cpu", weights_only=True)
net = WheelNet(width=state["width"])
net.load_state_dict(state["model"])
net.eval()

def confusion(true, pred):
    m = np.zeros((10, 10), dtype=int)
    for t, p in zip(true.ravel(), pred.ravel()):
        m[t, p] += 1
    return m

def plot(m, title, path):
    fig, ax = plt.subplots(figsize=(6, 5))
    ax.imshow(m, cmap="Blues")
    ax.set_xticks(range(10)); ax.set_yticks(range(10))
    ax.set_xlabel("Chiffre prédit"); ax.set_ylabel("Chiffre réel"); ax.set_title(title)
    for i in range(10):
        for j in range(10):
            if m[i, j]:
                ax.text(j, i, m[i, j], ha="center", va="center",
                        color="white" if m[i, j] > m.max() / 2 else "black", fontsize=8)
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)

Path("experiments/figures").mkdir(parents=True, exist_ok=True)
for split in ["val", "test"]:
    paths, labels = read_split(Path("data/splits") / f"{split}.csv")
    up, rot = build_cases(paths)
    true = digits_of(labels)
    pred, conf, rotated = read_cases(net, up, rot)
    pred, conf = pred.numpy(), conf.numpy()
    print(split, "exactitude image entière :", round((pred == true).all(axis=1).mean(), 4))

    pd.DataFrame({
        "image_path": paths, "label": labels,
        "pred": ["".join(map(str, p)) for p in pred],
        "correct": (pred == true).all(axis=1),
        "rotated": rotated.numpy(), "conf_min": conf.min(axis=1),
    }).to_csv(f"experiments/wheel_cnn_predictions_{split}.csv", index=False)

    plot(confusion(true, pred), f"{split} : toutes les roues", f"experiments/figures/confusion_{split}_toutes.png")
    plot(confusion(true[:, 4], pred[:, 4]), f"{split} : dernière roue", f"experiments/figures/confusion_{split}_roue5.png")

    m = confusion(true, pred); np.fill_diagonal(m, 0)
    top = sorted(((m[i, j], i, j) for i in range(10) for j in range(10) if m[i, j]), reverse=True)[:8]
    print("Confusions les plus fréquentes (réel -> prédit : nombre) :")
    for n, i, j in top: print(f"  {i} -> {j} : {n}")