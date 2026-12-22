# Benchmark des modèles de lecture de compteurs d'eau

Date : 2026-12-22 11:10
Matériel : CPU seul | PyTorch 2.14.1+cpu | Python 3.13.18

## Protocole

- Test officiel : 2400 images (5 chiffres : 2000, 6 chiffres : 400).
- Source du test à 5 chiffres : splits officiels du dépôt.
- Test commun (longueurs gérées par tous les modèles : [5]) : 2000 images.
- Intervalles de confiance à 95 % par bootstrap (10000 tirages), graine 42.
- Robustesse : 1000 images, 10 perturbations x 3 niveaux.
- Latence : 200 images une par une, après échauffement ; débit sur lots de 64.

## Modèles évalués

- CRNN 5 chiffres : `meilleur.pt`, longueurs (5,), 8.19 M paramètres
- CNN multi-têtes : `cnn_multihead_strong_aspect_40ep.pt`, longueurs (5,), 11.20 M paramètres
- Wheel CNN : `wheel_cnn.pt`, longueurs (5,), 0.36 M paramètres
- ViT multi-têtes : `meilleur.pt`, longueurs (5,), 21.68 M paramètres

## Synthèse

| Modèle (classé par précision) | Précision séquence | IC 95 % bas | IC 95 % haut | 1 erreur max | CER | Paramètres (M) | Fichier (Mo) | Latence CPU (ms) | Robustesse (précision moyenne perturbée) | Chute relative | AURC | ECE |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Wheel CNN | 98.70 % | 98.15 % | 99.20 % | 99.55 % | 0.42 % | 0.36 | 1.45 | 18.9 | 83.18 % | 15.73 % | 0.001 | 0.041 |
| ViT multi-têtes | 98.35 % | 97.75 % | 98.90 % | 99.85 % | 0.37 % | 21.68 | 86.81 | 75.0 | 89.30 % | 9.07 % | 0.001 | 0.015 |
| CRNN 5 chiffres | 97.55 % | 96.85 % | 98.20 % | 99.90 % | 0.51 % | 8.19 | 32.79 | 49.0 | 85.85 % | 11.68 % | 0.015 | 0.011 |
| CNN multi-têtes | 93.50 % | 92.40 % | 94.60 % | 99.65 % | 1.38 % | 11.20 | 44.90 | 26.9 | 74.55 % | 19.92 % | 0.011 | 0.046 |

## Robustesse (précision de séquence)

| Perturbation · niveau | CRNN 5 chiffres | CNN multi-têtes | Wheel CNN | ViT multi-têtes |
|---|---|---|---|---|
| Aucune | 97.20 % | 93.10 % | 98.70 % | 98.20 % |
| Flou gaussien · 1 | 97.20 % | 93.70 % | 98.50 % | 98.30 % |
| Flou gaussien · 2 | 96.80 % | 92.40 % | 96.90 % | 97.10 % |
| Flou gaussien · 3 | 94.70 % | 78.50 % | 85.10 % | 91.70 % |
| Assombrissement · 1 | 97.00 % | 92.80 % | 98.60 % | 98.10 % |
| Assombrissement · 2 | 95.00 % | 90.80 % | 98.60 % | 97.90 % |
| Assombrissement · 3 | 82.60 % | 71.60 % | 98.70 % | 97.50 % |
| Surexposition · 1 | 90.60 % | 85.00 % | 94.30 % | 91.60 % |
| Surexposition · 2 | 67.90 % | 57.10 % | 76.00 % | 67.60 % |
| Surexposition · 3 | 46.50 % | 37.30 % | 54.30 % | 46.90 % |
| Contraste réduit · 1 | 97.00 % | 93.10 % | 98.70 % | 98.20 % |
| Contraste réduit · 2 | 96.40 % | 93.20 % | 98.60 % | 97.80 % |
| Contraste réduit · 3 | 94.30 % | 83.40 % | 98.70 % | 95.10 % |
| Rotation · 1 | 97.40 % | 90.80 % | 98.10 % | 98.30 % |
| Rotation · 2 | 96.00 % | 83.40 % | 95.60 % | 96.90 % |
| Rotation · 3 | 84.50 % | 52.40 % | 79.60 % | 89.90 % |
| Bruit gaussien · 1 | 97.20 % | 92.60 % | 97.60 % | 97.80 % |
| Bruit gaussien · 2 | 97.00 % | 81.10 % | 74.80 % | 97.20 % |
| Bruit gaussien · 3 | 96.50 % | 59.20 % | 38.70 % | 94.00 % |
| Compression JPEG · 1 | 97.20 % | 92.30 % | 98.40 % | 98.50 % |
| Compression JPEG · 2 | 97.10 % | 91.00 % | 98.60 % | 97.70 % |
| Compression JPEG · 3 | 96.10 % | 75.20 % | 96.20 % | 95.40 % |
| Marges ajoutées · 1 | 96.80 % | 82.70 % | 95.60 % | 98.80 % |
| Marges ajoutées · 2 | 80.80 % | 23.30 % | 59.30 % | 96.50 % |
| Marges ajoutées · 3 | 16.30 % | 1.90 % | 0.20 % | 59.10 % |
| Rognage serré · 1 | 96.50 % | 90.80 % | 97.00 % | 98.40 % |
| Rognage serré · 2 | 79.30 % | 72.20 % | 71.50 % | 82.40 % |
| Rognage serré · 3 | 0.90 % | 9.50 % | 5.50 % | 8.40 % |
| Basse résolution · 1 | 97.10 % | 93.20 % | 98.30 % | 98.30 % |
| Basse résolution · 2 | 96.90 % | 93.50 % | 98.10 % | 97.40 % |
| Basse résolution · 3 | 95.80 % | 82.60 % | 95.20 % | 96.10 % |

## Comparaisons statistiques (test de McNemar)

| modèle A | modèle B | écart (A - B) | A seul correct | B seul correct | p-value | significatif |
|---|---|---|---|---|---|---|
| CRNN 5 chiffres | CNN multi-têtes | +4.05 points | 112 | 31 | 0.0000 | oui |
| CRNN 5 chiffres | Wheel CNN | -1.15 points | 14 | 37 | 0.0018 | oui |
| CRNN 5 chiffres | ViT multi-têtes | -0.80 points | 17 | 33 | 0.0328 | oui |
| CNN multi-têtes | Wheel CNN | -5.20 points | 9 | 113 | 0.0000 | oui |
| CNN multi-têtes | ViT multi-têtes | -4.85 points | 11 | 108 | 0.0000 | oui |
| Wheel CNN | ViT multi-têtes | +0.35 points | 23 | 16 | 0.3368 | non |

## Limites

- La confiance est calculée différemment par chaque modèle : l'AURC et l'ECE mesurent l'utilité de chacune, pas leur valeur absolue.
- La latence CPU dépend de la machine utilisée pour le benchmark.
- Le Wheel CNN et le CNN multi-têtes traitent une image à la fois et incluent leur prétraitement dans le temps « modèle ».
- Le Wheel CNN lit deux orientations (image et image retournée de 180°) et garde la plus confiante.
- Ces deux modèles ne lisent que 5 chiffres : le test commun ne contient donc que les images à 5 chiffres.

- Un oracle qui choisirait le bon modèle image par image atteindrait 99.60% sur le test commun.
