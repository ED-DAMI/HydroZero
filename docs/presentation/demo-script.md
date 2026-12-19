# Script de présentation et de démonstration HydroZero

Durée visée : 8 à 10 minutes, dont environ 2 minutes de démonstration.

## Avant la présentation

- Depuis la racine du dépôt, vérifier que le checkpoint local existe :
  `models/cnn_multihead_strong_aspect_40ep.pt`.
- Vérifier que l’exemple est présent :
  `data/raw/Word-Wheel_Water_Meter_Dataset/recognition/recognition_5-digit/train/5-digit_train_img/train889.jpg`.
- Démarrer le service dans un premier terminal :

  ```powershell
  $env:UV_PROJECT_ENVIRONMENT = ".venv-clean"
  .\.venv-clean\Scripts\python.exe -m src.inference.api --host 127.0.0.1 --port 8000
  ```

- Dans un second terminal, connecter l’interface au service réel et démarrer Streamlit :

  ```powershell
  $env:HYDROZERO_API_URL = "http://127.0.0.1:8000"
  .\.venv-clean\Scripts\python.exe -m streamlit run app/streamlit_app.py
  ```

- Ouvrir `http://localhost:8501`. Choisir le modèle « CNN multi-head (ResNet18, 40 epochs) » (ID API : `cnn_multihead_strong_aspect_40ep`) et téléverser `train889.jpg`.
- Ouvrir `docs/presentation/hydrozero-slides.html` dans un navigateur. Naviguer avec les flèches ou `Espace`; `Home` revient au début, `b` ouvre le plan B et `End` ouvre la conclusion.
- Garder le deck déjà ouvert et la diapositive de secours accessible avec `b`.
- Pour éviter une sortie fictive, vérifier que `HYDROZERO_API_URL` est défini et que `/health` répond avant d’ouvrir l’interface.

## Déroulé oral

### Diapositive 1 — HydroZero

« HydroZero lit cinq roues d’un compteur mécanique. Le modèle propose un index, puis l’agent peut vérifier ou corriger cette proposition. »

### Diapositive 2 — Le problème

« Les reflets, le flou, le contraste faible ou une roue en transition rendent certaines photos ambiguës. Le système garde les cinq caractères et les zéros initiaux. »

### Diapositive 3 — Données et protocole

« Nous utilisons les étiquettes officielles révisées. La validation est séparée du train par valeur d’index ; le test officiel reste intact. L’audit n’a trouvé ni chemin d’image partagé ni image décodée identique entre les splits. »

### Diapositive 4 — Lecteur retenu

« Notre lecteur de démonstration utilise ResNet18 et cinq têtes de classification. Il reçoit un recadrage déjà centré sur les cinq roues, redimensionné au ratio conservé de 48 par 160. »

### Diapositive 5 — Résultats ResNet18

« Sur les 1 680 images de validation, l’exact match local reproduit est 79,88 %. Le test officiel affiche 93,50 % dans le résultat enregistré sur Colab ; nous ne l’avons pas recalculé localement, donc je distingue clairement les deux provenances. »

### Diapositive 6 — CNN partagé par roue

« L’équipe a aussi intégré une variante CNN qui lit chaque roue avec un réseau partagé et compare deux orientations. Ses fichiers enregistrent 93,10 % en validation et 98,70 % sur le test. Nous n’avons pas reproduit ces chiffres dans cette vérification et le protocole diffère ; je ne les présente donc pas comme une comparaison contrôlée. »

### Diapositive 7 — Parcours applicatif

« L’interface envoie le recadrage à l’API locale. Le service renvoie une chaîne de cinq chiffres, cinq scores et une confiance globale. Ces scores ne sont pas calibrés et ne remplacent pas la décision humaine. »

### Diapositive 8 — Démo en direct

1. Montrer que `/health` signale le lecteur prêt.
2. Ouvrir Streamlit et sélectionner le modèle CNN vérifié.
3. Téléverser `train889.jpg` et lancer la lecture.
4. Montrer `00029`, les cinq scores et la possibilité de confirmer ou corriger.

Dire à voix haute si la sortie affichée est en direct. Ne pas confondre la valeur des scores bruts avec une probabilité calibrée.

### Diapositive 9 — Plan de secours

Si le service, le checkpoint ou le réseau local échoue, ne pas simuler une réponse. Passer à cette diapositive, préciser qu’il s’agit d’un résultat enregistré, puis ouvrir `docs/website-validation-log.md` : le test HTTP local documenté a donné la cible `00029` et la sortie `00029` sur `train889.jpg`. Expliquer le parcours et poursuivre avec les limites.

### Diapositive 10 — Limites et suite

« La version actuelle lit un recadrage et fonctionne en local. La détection sur photo complète, la calibration des scores, une politique de rejet et le déploiement public demandent des travaux séparés. »

## Vérification de la démo

Le parcours de référence a été consigné dans [`../website-validation-log.md`](../website-validation-log.md). Les métriques du test officiel ResNet18 et du CNN partagé par roue sont rapportées avec leur provenance dans le [README](../../README.md#resultats).

La diapositive de secours s’appuie sur une validation HTTP antérieure ; elle ne remplace pas une nouvelle exécution live le jour de la présentation.
