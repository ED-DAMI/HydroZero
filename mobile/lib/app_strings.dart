class AppStrings {
  static const appTitle = 'Lecture compteur';
  static const settings = 'Réglages';
  static const model = 'Modèle';
  static const chooseModel = 'Choisissez un modèle';
  static const compareAll = 'Comparer tous les modèles';
  static const takePhoto = 'Prendre une photo';
  static const gallery = 'Galerie';
  static const cropTitle = 'Cadrez uniquement les chiffres du compteur';
  static const cropImage = 'Recadrer l’image';
  static const result = 'Résultat';
  static const actualValue = 'Valeur réelle (facultatif)';
  static const actualValueHint = 'Saisissez les chiffres du compteur';
  static const correct = 'Correct';
  static const incorrect = 'Incorrect';
  static const invalidLength =
      'Longueur inattendue : 5 ou 6 chiffres attendus.';
  static const confidence = 'Score modèle';
  static const scoreDisclaimer =
      'Score fourni par le modèle; ce n’est pas une probabilité calibrée.';
  static const duration = 'Durée';
  static const modelName = 'Modèle';
  static const modelIdentifier = 'Identifiant API';
  static const architecture = 'Architecture';
  static const capabilities = 'Capacités';
  static const modelUnavailable =
      'Modèle indisponible ou non enregistré par le serveur.';
  static const modelFailed = 'Échec de la prédiction pour ce modèle.';
  static const notAvailable = '—';
  static const comparison = 'Comparaison des modèles';
  static const history = 'Historique de la session';
  static const noHistory = 'Aucune lecture pour le moment.';
  static const noVerifiedHistory = 'Aucune valeur réelle renseignée.';
  static const clearHistory = 'Vider l’historique';
  static const exportCsv = 'Exporter en CSV';
  static const clearHistoryTitle = 'Vider l’historique ?';
  static const clearHistoryConfirmation =
      'Toutes les lectures de cette session seront supprimées.';
  static const cancel = 'Annuler';
  static const clear = 'Vider';
  static const apiAddress = 'Adresse de l’API';
  static const apiAddressHint = 'http://192.168.1.10:8000';
  static const testConnection = 'Tester la connexion';
  static const save = 'Enregistrer';
  static const connectionSuccess = 'Connexion à l’API réussie.';
  static const connectionFailure = 'Impossible de joindre l’API.';
  static const modelsUnavailable = 'Impossible de charger les modèles.';
  static const retry = 'Réessayer';
  static const emptyModels = 'Aucun modèle disponible sur l’API.';
  static const loading = 'Chargement…';
  static const sending = 'Envoi de l’image…';
  static const serverUnreachable =
      'Serveur injoignable. Vérifiez l’adresse et le réseau.';
  static const timeout = 'Le délai de réponse du serveur est dépassé.';
  static const imageRejected = 'L’image a été refusée par le serveur.';
  static const invalidResponse = 'La réponse du serveur est invalide.';
  static const serverError = 'Le serveur a rencontré une erreur.';
  static const invalidApiAddress = 'Adresse de l’API invalide.';
  static const invalidImage =
      'Impossible de lire ou de compresser cette image.';
  static const imageInputError = 'Impossible d’ouvrir la caméra ou la galerie.';
  static const preparingImage = 'Préparation de l’image…';
  static const historySaveError =
      'Impossible d’enregistrer l’historique localement.';
  static const historyLoadError =
      'Impossible de charger l’historique localement.';
  static const historyClearError = 'Impossible de vider l’historique local.';
  static const settingsSaveError =
      'Impossible d’enregistrer les réglages localement.';
  static const csvExportError = 'Impossible de préparer le fichier CSV.';
  static const disagreement = 'Désaccord';
  static const prediction = 'Texte lu';
  static const actualValueColumn = 'Valeur réelle';
  static const verdict = 'Résultat';
  static const notVerified = 'À vérifier';
  static const precision = 'Précision';
  static const correctCount = '{correct} / {total} corrects';
  static const percentage = '{value} %';
  static const milliseconds = '{value} ms';
  static const seconds = '{value} s';
  static const cropToolbarTitle = 'Recadrer les chiffres';
  static const savedSettings = 'Réglages enregistrés.';
  static const csvShared = 'Historique CSV';
  static const csvHeader =
      'Date,Modèle,Texte lu,Valeur réelle,Résultat,Score modèle (non calibré %),Durée (ms)';
  static const lengthWarning = 'Longueur';

  static String correctCountLabel(int correct, int total) => correctCount
      .replaceFirst('{correct}', '$correct')
      .replaceFirst('{total}', '$total');

  static String percentageLabel(double value) =>
      percentage.replaceFirst('{value}', value.toStringAsFixed(1));

  static String millisecondsLabel(int value) =>
      milliseconds.replaceFirst('{value}', '$value');

  static String secondsLabel(double value) =>
      seconds.replaceFirst('{value}', value.toStringAsFixed(1));
}
