# CNN multi-têtes ResNet18

Cette note documente la tâche #10 d'Israe : reconnaître les cinq chiffres d'un compteur à roues avec un CNN multi-têtes.

## Architecture

- Entrée RGB redimensionnée en `32 × 160` pixels.
- ResNet18 pré-entraîné sur ImageNet, avec la normalisation ImageNet appliquée dans le lecteur.
- La carte spatiale du backbone est conservée. Une moyenne adaptative la transforme en cinq régions horizontales, une par chiffre.
- Chaque région passe dans sa propre couche linéaire à 10 classes. Le modèle renvoie les logits de forme `(batch, 5, 10)`.
- L'entraînement utilise une entropie croisée par position. Les chiffres restent séparés jusqu'au formatage final, ce qui préserve les zéros initiaux.

Cette séparation spatiale évite que les cinq têtes reçoivent toutes le même vecteur global et leur donne une représentation associée à leur position sur la roue.

## Données et entraînement

Les CSV versionnés dans `data/splits/` définissent les groupes officiels train/validation/test. Le manifeste décrit la version et la méthode de construction des splits. Les images du même index ne traversent pas les splits.

La configuration reproductible se trouve dans `configs/cnn_multihead.yaml` : ResNet18 pré-entraîné, graine 42, batch de 64, taux d'apprentissage `1e-3` pour les têtes et `1e-4` pour le backbone, AdamW, décroissance cosinus, backbone gelé pendant la première époque, puis trois époques au maximum. Le meilleur checkpoint est choisi sur la perte de validation. L'entraînement a utilisé les 10 187 exemples train et les 1 680 exemples validation.

Le taux d'apprentissage des têtes a été comparé sur le même échantillon déterministe de 2 048 images train, avec backbone gelé pendant une époque et validation sur les 1 680 images :

| Taux des têtes | Perte de validation | Accuracy des chiffres | Exact match | CER |
| ---: | ---: | ---: | ---: | ---: |
| `3e-4` | 10.8735 | 25.45 % | 0.00 % | 73.14 % |
| `1e-3` | 9.6597 | 40.61 % | 0.12 % | 58.80 % |

`1e-3` a été retenu pour l'entraînement complet. Le taux du backbone a été fixé à un dixième du taux des têtes.

Commande :

```powershell
python -m src.training.train --config configs/cnn_multihead.yaml
```

## Évaluation

Le checkpoint de l'époque 3 a la plus faible perte de validation (`6.8152`). Le protocole rapporte l'exact match, l'accuracy globale des chiffres, l'accuracy par position, le taux d'erreur de caractères (CER) et la proximité du dernier chiffre (écart absolu ≤ 1).

| Métrique | Validation (1 680 images) | Test (2 000 images) |
| --- | ---: | ---: |
| Exact match | 6.07 % | 11.90 % |
| Accuracy des chiffres | 54.79 % | 63.34 % |
| CER | 45.02 % | 36.35 % |
| Position 1 | 97.98 % | 99.30 % |
| Position 2 | 60.60 % | 76.95 % |
| Position 3 | 58.10 % | 61.80 % |
| Position 4 | 31.01 % | 38.85 % |
| Position 5 | 26.25 % | 39.80 % |
| Dernier chiffre à ±1 | 40.54 % | 50.55 % |

Le test officiel n'a pas servi au choix du checkpoint ou des hyperparamètres. Ces résultats constituent une première base après trois époques : l'exact match reste modeste, surtout parce que les chiffres des deux dernières positions sont encore difficiles. La prochaine amélioration devra se concentrer sur davantage d'époques et l'analyse des erreurs par conditions d'image.

## Explication pour la présentation

1. Le ResNet extrait des formes et des traits visuels de la photo.
2. La position horizontale est conservée et résumée en cinq zones correspondant aux cinq chiffres.
3. Une tête indépendante prédit les dix classes possibles pour chaque zone.
4. Les cinq prédictions et leurs confiances sont combinées par le pipeline de lecture, qui conserve les zéros initiaux et permet la vérification humaine.

Une prédiction de chiffre n'est pas une lecture garantie : les résultats sont mesurés sur les splits officiels et doivent rester accompagnés de leurs métriques et du niveau de confiance.
