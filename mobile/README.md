# Application mobile ParkVision

Application Flutter en français pour photographier ou sélectionner un compteur,
recadrer les chiffres, comparer les modèles et vérifier les lectures.

## Lancer l’application

Depuis la racine du dépôt, démarrez l’API avant l’application mobile :

```powershell
uv sync
uv run uvicorn app.api:app --host 0.0.0.0 --port 8000
```

Les mêmes commandes peuvent être lancées avec `make sync` puis `make api`.
L’API expose les checkpoints disponibles dans `models/`; le dépôt fournit
actuellement les deux modèles CRNN listés dans l’application.

Depuis ce dossier :

```powershell
flutter pub get
flutter run
```

L’adresse par défaut `http://10.0.2.2:8000` convient à l’émulateur Android
lorsque l’API tourne sur le même ordinateur. Sur un téléphone physique ou un
simulateur iOS, ouvrez **Réglages** et saisissez l’adresse IP locale de
l’ordinateur, par exemple `http://192.168.1.10:8000`. L’API doit écouter sur
une interface réseau accessible par le téléphone (par exemple `0.0.0.0`) et
les deux appareils doivent être sur le même réseau.

## Contrat HTTP attendu

- `GET /health` : code HTTP 2xx si le serveur est prêt.
- `GET /models` :

  ```json
  {"models":[{"id":"crnn_ctc","name":"CRNN CTC"}]}
  ```

- `POST /predict` : multipart avec `file` (JPEG) et `model` (identifiant du
  modèle). La réponse JSON doit contenir `text` (chaîne), `confidence` (nombre
  entre 0 et 1, ou pourcentage entre 0 et 100) et `duration_ms` (nombre).

## HTTP en développement

Pour faciliter les essais sur un réseau local, Android autorise le trafic HTTP
non chiffré et iOS désactive la restriction ATS générale dans ses fichiers de
configuration natifs. Ces réglages ne conviennent qu’au développement : avant
une distribution, utilisez HTTPS et retirez `android:usesCleartextTraffic`
ainsi que l’exception `NSAppTransportSecurity` correspondante.

L’historique et l’adresse de l’API sont stockés sur l’appareil avec
`shared_preferences`. Les miniatures sont stockées avec les entrées d’historique ;
l’image envoyée est redimensionnée à 1280 pixels maximum et encodée en JPEG
qualité 85.
