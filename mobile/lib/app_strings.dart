class AppStrings {
  AppStrings._();

  static String _languageCode = 'fr';

  static String get languageCode => _languageCode;

  static void setLanguage(String code) {
    _languageCode = code == 'en' ? 'en' : 'fr';
  }

  static const _fr = <String, String>{
    'appTitle': 'HydroZero',
    'slogan': 'Every drop. Every digit.',
    'home': 'Accueil',
    'scan': 'Scanner',
    'history': 'Historique',
    'arena': 'Arène',
    'arenaTitle': 'Arène des modèles',
    'readyToCompare': 'Prêt à comparer',
    'verificationRate': 'Taux de vérification',
    'humanVerification': 'Vérification humaine',
    'confirmedStatus': 'Confirmée',
    'correctedStatus': 'Corrigée',
    'settings': 'Réglages',
    'homeEyebrow': 'INTELLIGENCE DES COMPTEURS D’EAU',
    'homeTitle': 'Every drop. Every digit.',
    'dailyAverage': 'Moyenne quotidienne',
    'monthlyTotal': 'Total mensuel',
    'weeklyResults': 'Résultats · 7 jours',
    'weeklyReviewed': 'Vérifiés · 7 jours',
    'savedResultsCount': 'enregistrés',
    'reviewedResultsCount': 'vérifiés',
    'notEnoughData': 'Données insuffisantes',
    'meterDataRequirement': 'Même compteur identifié requis.',
    'tapToScan': 'Toucher pour scanner',
    'latestReading': 'Dernière lecture',
    'noLatestReading': 'Vos lectures apparaîtront ici après un scan.',
    'homeDescription':
        'HydroZero transforme les images de compteurs d’eau en lectures numériques avec plusieurs modèles de reconnaissance. Capturez, comparez, comprenez et vérifiez chaque résultat.',
    'startScan': 'Commencer un scan',
    'localReadings': 'Lectures sur cet appareil',
    'availableModels': 'Modèles API',
    'verifiedAccuracy': 'Lectures confirmées et reconnues correctement',
    'noVerifiedHistory': 'Confirmez une lecture pour afficher cette mesure.',
    'captureEyebrow': '01 / CAPTURE',
    'captureTitle': 'Photographiez le compteur',
    'captureInstructions':
        'Cadrez la rangée des chiffres. Le recadrage manuel s’ouvrira avant l’envoi.',
    'chooseImage': 'Choisir une image',
    'replaceImage': 'Remplacer l’image',
    'cropTitle': 'Recadrez uniquement les chiffres du compteur',
    'cropInstructions':
        'Faites glisser sur l’image pour sélectionner la rangée des chiffres.',
    'resetCrop': 'Réinitialiser le cadre',
    'applyCrop': 'Utiliser ce recadrage',
    'cropImage': 'Recadrage envoyé au modèle',
    'adjustCrop': 'Ajuster le recadrage',
    'model': 'Modèle de reconnaissance',
    'chooseModel': 'Choisissez un modèle disponible',
    'compareAll': 'Comparer tous les modèles disponibles',
    'takePhoto': 'Prendre une photo',
    'gallery': 'Choisir dans la galerie',
    'result': 'Passeport de lecture',
    'actualValue': 'Lecture confirmée ou corrigée',
    'actualValueHint': 'Saisissez les chiffres du compteur',
    'confirmReading': 'Confirmer la lecture',
    'correctReading': 'Corriger la lecture',
    'saveCorrection': 'Enregistrer la correction',
    'awaitingVerification': 'En attente de vérification humaine',
    'verifiedReading': 'Lecture vérifiée',
    'correct': 'Correct',
    'incorrect': 'Incorrect',
    'invalidLength': 'Longueur inattendue : 5 ou 6 chiffres attendus.',
    'confidence': 'Score fourni par le modèle',
    'scoreDisclaimer':
        'Score du modèle, non calibré comme une probabilité de correction.',
    'duration': 'Durée d’inférence',
    'modelName': 'Modèle',
    'modelIdentifier': 'Identifiant API',
    'architecture': 'Architecture',
    'capabilities': 'Capacités',
    'modelUnavailable': 'Modèle indisponible ou non enregistré par le serveur.',
    'modelFailed': 'Échec de la prédiction pour ce modèle.',
    'notAvailable': 'Indisponible',
    'comparison': 'Comparaison des modèles',
    'arenaSubtitle': 'Une image. Plusieurs perspectives.',
    'noImageInArena': 'Choisissez une image pour comparer les modèles.',
    'chooseForArena': 'Choisir une image',
    'historyAll': 'Tout',
    'historyConfirmed': 'Confirmées',
    'historyCorrected': 'Corrigées',
    'historyByModel': 'Par modèle',
    'today': 'Aujourd’hui',
    'yesterday': 'Hier',
    'earlier': 'Plus tôt',
    'verifiedOf': '{verified} sur {total} vérifiées',
    'noHistory': 'Aucune lecture pour le moment.',
    'clearHistory': 'Vider l’historique',
    'exportCsv': 'Exporter en CSV',
    'searchHistory': 'Rechercher par lecture ou modèle',
    'noSearchResults': 'Aucun résultat pour cette recherche.',
    'clearHistoryTitle': 'Vider l’historique ?',
    'clearHistoryConfirmation':
        'Toutes les lectures locales seront supprimées.',
    'cancel': 'Annuler',
    'close': 'Fermer',
    'clear': 'Vider',
    'apiAddress': 'Adresse de l’API',
    'apiAddressHint': 'http://192.168.1.10:8000',
    'testConnection': 'Tester la connexion',
    'save': 'Enregistrer',
    'connectionSuccess': 'Connexion à l’API réussie.',
    'connectionFailure': 'Impossible de joindre l’API.',
    'modelsUnavailable': 'Impossible de charger les modèles.',
    'retry': 'Réessayer',
    'emptyModels': 'Aucun modèle disponible sur l’API.',
    'loading': 'Chargement…',
    'sending': 'Reconnaissance en cours…',
    'serverUnreachable':
        'Serveur injoignable. Vérifiez l’adresse et le réseau.',
    'timeout': 'Le délai de réponse du serveur est dépassé.',
    'emptyImage': 'Le fichier image envoyé est vide.',
    'imageTooLarge':
        'L’image dépasse la taille maximale acceptée par le serveur.',
    'unsupportedImage':
        'Le serveur ne reconnaît pas le format de l’image. Choisissez une autre image.',
    'invalidUpload':
        'La requête d’image est incomplète. Réessayez avec une autre image.',
    'invalidResponse': 'La réponse du serveur est invalide.',
    'serverError': 'Le serveur a rencontré une erreur.',
    'invalidApiAddress': 'Adresse de l’API invalide.',
    'invalidImage': 'Impossible de lire ou de compresser cette image.',
    'imageInputError': 'Impossible d’ouvrir la caméra ou la galerie.',
    'imagePermissionDenied':
        'Autorisez l’accès à la caméra ou choisissez une image dans la galerie.',
    'preparingImage': 'Préparation de l’image…',
    'historySaveError': 'Impossible d’enregistrer l’historique localement.',
    'historyLoadError': 'Impossible de charger l’historique local.',
    'historyClearError': 'Impossible de vider l’historique local.',
    'settingsSaveError': 'Impossible d’enregistrer les réglages.',
    'csvExportError': 'Impossible de préparer le fichier CSV.',
    'disagreement': 'Les modèles ne sont pas d’accord',
    'prediction': 'Prédiction',
    'actualValueColumn': 'Lecture confirmée',
    'verdict': 'Vérification',
    'notVerified': 'À vérifier',
    'precision': 'Concordance confirmée',
    'percentage': '{value} %',
    'milliseconds': '{value} ms',
    'seconds': '{value} s',
    'cropToolbarTitle': 'Recadrer les chiffres',
    'savedSettings': 'Réglages enregistrés.',
    'csvShared': 'Historique CSV',
    'csvHeader':
        'Date,Modèle,Prédiction,Lecture confirmée,Vérification,Score modèle non calibré (%),Durée (ms)',
    'lengthWarning': 'Longueur',
    'historyLocalNotice': 'Historique conservé uniquement sur cet appareil.',
    'settingsHelp':
        'Sur un téléphone, utilisez l’adresse IP locale du portable, pas localhost.',
  };

  static const _en = <String, String>{
    'appTitle': 'HydroZero',
    'slogan': 'Every drop. Every digit.',
    'home': 'Home',
    'scan': 'Scan',
    'history': 'History',
    'arena': 'Arena',
    'arenaTitle': 'Model Arena',
    'readyToCompare': 'Ready to compare',
    'verificationRate': 'Verification rate',
    'humanVerification': 'Human verification',
    'confirmedStatus': 'Confirmed',
    'correctedStatus': 'Corrected',
    'settings': 'Settings',
    'homeEyebrow': 'WATER METER INTELLIGENCE',
    'homeTitle': 'Every drop. Every digit.',
    'dailyAverage': 'Daily Average',
    'monthlyTotal': 'Monthly Total',
    'weeklyResults': 'Results · 7 days',
    'weeklyReviewed': 'Reviewed · 7 days',
    'savedResultsCount': 'saved',
    'reviewedResultsCount': 'reviewed',
    'notEnoughData': 'Not enough data',
    'meterDataRequirement': 'One identified meter is required.',
    'tapToScan': 'Tap to scan',
    'latestReading': 'Latest reading',
    'noLatestReading': 'Your readings will appear here after a scan.',
    'homeDescription':
        'HydroZero turns water meter images into digital readings using multiple recognition models. Capture, compare, understand and verify each result.',
    'startScan': 'Start a scan',
    'localReadings': 'Readings on this device',
    'availableModels': 'API models',
    'verifiedAccuracy': 'Confirmed readings recognized correctly',
    'noVerifiedHistory': 'Confirm a reading to show this measure.',
    'captureEyebrow': '01 / CAPTURE',
    'captureTitle': 'Capture the meter',
    'captureInstructions':
        'Frame the row of digits. A manual crop opens before the image is sent.',
    'chooseImage': 'Choose an image',
    'replaceImage': 'Replace image',
    'cropTitle': 'Crop to the meter digits',
    'cropInstructions':
        'Drag across the image to select the row of meter digits.',
    'resetCrop': 'Reset frame',
    'applyCrop': 'Use this crop',
    'cropImage': 'Crop sent to the model',
    'adjustCrop': 'Adjust crop',
    'model': 'Recognition model',
    'chooseModel': 'Choose an available model',
    'compareAll': 'Compare all available models',
    'takePhoto': 'Take a photo',
    'gallery': 'Choose from gallery',
    'result': 'Reading passport',
    'actualValue': 'Confirmed or corrected reading',
    'actualValueHint': 'Enter the meter digits',
    'confirmReading': 'Confirm reading',
    'correctReading': 'Correct reading',
    'saveCorrection': 'Save correction',
    'awaitingVerification': 'Awaiting human verification',
    'verifiedReading': 'Reading verified',
    'correct': 'Correct',
    'incorrect': 'Incorrect',
    'invalidLength': 'Unexpected length: expected 5 or 6 digits.',
    'confidence': 'Model score',
    'scoreDisclaimer':
        'Model score; not calibrated as a probability of correctness.',
    'duration': 'Inference duration',
    'modelName': 'Model',
    'modelIdentifier': 'API identifier',
    'architecture': 'Architecture',
    'capabilities': 'Capabilities',
    'modelUnavailable': 'Model unavailable or not registered by the server.',
    'modelFailed': 'Prediction failed for this model.',
    'notAvailable': 'Unavailable',
    'comparison': 'Model comparison',
    'arenaSubtitle': 'One image. Multiple perspectives.',
    'noImageInArena': 'Choose an image to compare the models.',
    'chooseForArena': 'Choose an image',
    'historyAll': 'All',
    'historyConfirmed': 'Confirmed',
    'historyCorrected': 'Corrected',
    'historyByModel': 'By Model',
    'today': 'Today',
    'yesterday': 'Yesterday',
    'earlier': 'Earlier',
    'verifiedOf': '{verified} of {total} verified',
    'noHistory': 'No readings yet.',
    'clearHistory': 'Clear history',
    'exportCsv': 'Export CSV',
    'searchHistory': 'Search by reading or model',
    'noSearchResults': 'No results for this search.',
    'clearHistoryTitle': 'Clear history?',
    'clearHistoryConfirmation': 'All local readings will be removed.',
    'cancel': 'Cancel',
    'close': 'Close',
    'clear': 'Clear',
    'apiAddress': 'API address',
    'apiAddressHint': 'http://192.168.1.10:8000',
    'testConnection': 'Test connection',
    'save': 'Save',
    'connectionSuccess': 'API connection succeeded.',
    'connectionFailure': 'Could not reach the API.',
    'modelsUnavailable': 'Could not load models.',
    'retry': 'Retry',
    'emptyModels': 'No models are available from the API.',
    'loading': 'Loading…',
    'sending': 'Recognition in progress…',
    'serverUnreachable': 'Server unreachable. Check the address and network.',
    'timeout': 'The server response timed out.',
    'emptyImage': 'The uploaded image file is empty.',
    'imageTooLarge': 'The image exceeds the size accepted by the server.',
    'unsupportedImage':
        'The server cannot read this image format. Choose another image.',
    'invalidUpload':
        'The image request is incomplete. Please try another image.',
    'invalidResponse': 'The server response is invalid.',
    'serverError': 'The server encountered an error.',
    'invalidApiAddress': 'Invalid API address.',
    'invalidImage': 'Could not read or compress this image.',
    'imageInputError': 'Could not open the camera or gallery.',
    'imagePermissionDenied':
        'Camera access was denied. Allow it in Settings or choose an image from the gallery.',
    'preparingImage': 'Preparing image…',
    'historySaveError': 'Could not save local history.',
    'historyLoadError': 'Could not load local history.',
    'historyClearError': 'Could not clear local history.',
    'settingsSaveError': 'Could not save settings.',
    'csvExportError': 'Could not prepare the CSV file.',
    'disagreement': 'Models disagree',
    'prediction': 'Prediction',
    'actualValueColumn': 'Confirmed reading',
    'verdict': 'Verification',
    'notVerified': 'Needs review',
    'precision': 'Confirmed agreement',
    'percentage': '{value} %',
    'milliseconds': '{value} ms',
    'seconds': '{value} s',
    'cropToolbarTitle': 'Crop the digits',
    'savedSettings': 'Settings saved.',
    'csvShared': 'Reading history CSV',
    'csvHeader':
        'Date,Model,Prediction,Confirmed reading,Verification,Uncalibrated model score (%),Duration (ms)',
    'lengthWarning': 'Length',
    'historyLocalNotice': 'History is stored on this device only.',
    'settingsHelp':
        'On a phone, use the computer’s local IP address, not localhost.',
  };

  static String _text(String key) =>
      (_languageCode == 'en' ? _en : _fr)[key] ?? key;

  static String get appTitle => _text('appTitle');
  static String get slogan => _text('slogan');
  static String get home => _text('home');
  static String get scan => _text('scan');
  static String get history => _text('history');
  static String get arena => _text('arena');
  static String get arenaTitle => _text('arenaTitle');
  static String get readyToCompare => _text('readyToCompare');
  static String get verificationRate => _text('verificationRate');
  static String get humanVerification => _text('humanVerification');
  static String get confirmedStatus => _text('confirmedStatus');
  static String get correctedStatus => _text('correctedStatus');
  static String get settings => _text('settings');
  static String get homeEyebrow => _text('homeEyebrow');
  static String get homeTitle => _text('homeTitle');
  static String get dailyAverage => _text('dailyAverage');
  static String get monthlyTotal => _text('monthlyTotal');
  static String get weeklyResults => _text('weeklyResults');
  static String get weeklyReviewed => _text('weeklyReviewed');
  static String get savedResultsCount => _text('savedResultsCount');
  static String get reviewedResultsCount => _text('reviewedResultsCount');
  static String get notEnoughData => _text('notEnoughData');
  static String get meterDataRequirement => _text('meterDataRequirement');
  static String get tapToScan => _text('tapToScan');
  static String get latestReading => _text('latestReading');
  static String get noLatestReading => _text('noLatestReading');
  static String get homeDescription => _text('homeDescription');
  static String get startScan => _text('startScan');
  static String get localReadings => _text('localReadings');
  static String get availableModels => _text('availableModels');
  static String get verifiedAccuracy => _text('verifiedAccuracy');
  static String get noVerifiedHistory => _text('noVerifiedHistory');
  static String get captureEyebrow => _text('captureEyebrow');
  static String get captureTitle => _text('captureTitle');
  static String get captureInstructions => _text('captureInstructions');
  static String get chooseImage => _text('chooseImage');
  static String get replaceImage => _text('replaceImage');
  static String get cropTitle => _text('cropTitle');
  static String get cropInstructions => _text('cropInstructions');
  static String get resetCrop => _text('resetCrop');
  static String get applyCrop => _text('applyCrop');
  static String get cropImage => _text('cropImage');
  static String get adjustCrop => _text('adjustCrop');
  static String get model => _text('model');
  static String get chooseModel => _text('chooseModel');
  static String get compareAll => _text('compareAll');
  static String get takePhoto => _text('takePhoto');
  static String get gallery => _text('gallery');
  static String get result => _text('result');
  static String get actualValue => _text('actualValue');
  static String get actualValueHint => _text('actualValueHint');
  static String get confirmReading => _text('confirmReading');
  static String get correctReading => _text('correctReading');
  static String get saveCorrection => _text('saveCorrection');
  static String get awaitingVerification => _text('awaitingVerification');
  static String get verifiedReading => _text('verifiedReading');
  static String get correct => _text('correct');
  static String get incorrect => _text('incorrect');
  static String get invalidLength => _text('invalidLength');
  static String get confidence => _text('confidence');
  static String get scoreDisclaimer => _text('scoreDisclaimer');
  static String get duration => _text('duration');
  static String get modelName => _text('modelName');
  static String get modelIdentifier => _text('modelIdentifier');
  static String get architecture => _text('architecture');
  static String get capabilities => _text('capabilities');
  static String get modelUnavailable => _text('modelUnavailable');
  static String get modelFailed => _text('modelFailed');
  static String get notAvailable => _text('notAvailable');
  static String get comparison => _text('comparison');
  static String get arenaSubtitle => _text('arenaSubtitle');
  static String get noImageInArena => _text('noImageInArena');
  static String get chooseForArena => _text('chooseForArena');
  static String get historyAll => _text('historyAll');
  static String get historyConfirmed => _text('historyConfirmed');
  static String get historyCorrected => _text('historyCorrected');
  static String get historyByModel => _text('historyByModel');
  static String get today => _text('today');
  static String get yesterday => _text('yesterday');
  static String get earlier => _text('earlier');
  static String get verifiedOf => _text('verifiedOf');
  static String get noHistory => _text('noHistory');
  static String get clearHistory => _text('clearHistory');
  static String get exportCsv => _text('exportCsv');
  static String get searchHistory => _text('searchHistory');
  static String get noSearchResults => _text('noSearchResults');
  static String get clearHistoryTitle => _text('clearHistoryTitle');
  static String get clearHistoryConfirmation =>
      _text('clearHistoryConfirmation');
  static String get cancel => _text('cancel');
  static String get close => _text('close');
  static String get clear => _text('clear');
  static String get apiAddress => _text('apiAddress');
  static String get apiAddressHint => _text('apiAddressHint');
  static String get testConnection => _text('testConnection');
  static String get save => _text('save');
  static String get connectionSuccess => _text('connectionSuccess');
  static String get connectionFailure => _text('connectionFailure');
  static String get modelsUnavailable => _text('modelsUnavailable');
  static String get retry => _text('retry');
  static String get emptyModels => _text('emptyModels');
  static String get loading => _text('loading');
  static String get sending => _text('sending');
  static String get serverUnreachable => _text('serverUnreachable');
  static String get timeout => _text('timeout');
  static String get emptyImage => _text('emptyImage');
  static String get imageTooLarge => _text('imageTooLarge');
  static String get unsupportedImage => _text('unsupportedImage');
  static String get invalidUpload => _text('invalidUpload');
  static String get invalidResponse => _text('invalidResponse');
  static String get serverError => _text('serverError');
  static String get invalidApiAddress => _text('invalidApiAddress');
  static String get invalidImage => _text('invalidImage');
  static String get imageInputError => _text('imageInputError');
  static String get imagePermissionDenied => _text('imagePermissionDenied');
  static String get preparingImage => _text('preparingImage');
  static String get historySaveError => _text('historySaveError');
  static String get historyLoadError => _text('historyLoadError');
  static String get historyClearError => _text('historyClearError');
  static String get settingsSaveError => _text('settingsSaveError');
  static String get csvExportError => _text('csvExportError');
  static String get disagreement => _text('disagreement');
  static String get prediction => _text('prediction');
  static String get actualValueColumn => _text('actualValueColumn');
  static String get verdict => _text('verdict');
  static String get notVerified => _text('notVerified');
  static String get precision => _text('precision');
  static String get cropToolbarTitle => _text('cropToolbarTitle');
  static String get savedSettings => _text('savedSettings');
  static String get csvShared => _text('csvShared');
  static String get csvHeader => _text('csvHeader');
  static String get lengthWarning => _text('lengthWarning');
  static String get historyLocalNotice => _text('historyLocalNotice');
  static String get settingsHelp => _text('settingsHelp');

  static String percentageLabel(double value) =>
      _text('percentage').replaceFirst('{value}', value.toStringAsFixed(1));

  static String millisecondsLabel(int value) =>
      '{value} ms'.replaceFirst('{value}', '$value');

  static String secondsLabel(double value) =>
      '{value} s'.replaceFirst('{value}', value.toStringAsFixed(1));

  static String correctCountLabel(int correct, int total) {
    final template = _languageCode == 'en'
        ? '{correct} of {total} correct'
        : '{correct} / {total} corrects';
    return template
        .replaceFirst('{correct}', '$correct')
        .replaceFirst('{total}', '$total');
  }
}
