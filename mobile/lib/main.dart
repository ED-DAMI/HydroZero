import 'dart:convert';
import 'dart:io';

import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';
import 'package:image/image.dart' as img;
import 'package:image_picker/image_picker.dart';
import 'package:share_plus/share_plus.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'api_client.dart';
import 'app_strings.dart';
import 'meter_crop_screen.dart';
import 'hydro_motion.dart';
import 'hydro_logo.dart';
import 'hydro_theme.dart';
import 'models.dart';

void main() {
  runApp(const MeterReviewApp());
}

class MeterReviewApp extends StatefulWidget {
  const MeterReviewApp({super.key});

  @override
  State<MeterReviewApp> createState() => _MeterReviewAppState();
}

class _MeterReviewAppState extends State<MeterReviewApp> {
  String _languageCode = 'fr';

  void _setLanguage(String code) {
    AppStrings.setLanguage(code);
    if (_languageCode != AppStrings.languageCode) {
      setState(() => _languageCode = AppStrings.languageCode);
    }
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: AppStrings.appTitle,
      debugShowCheckedModeBanner: false,
      locale: Locale(_languageCode),
      localizationsDelegates: GlobalMaterialLocalizations.delegates,
      supportedLocales: const [Locale('fr'), Locale('en')],
      theme: HydroTheme.light(),
      home: MeterReviewPage(onLanguageChanged: _setLanguage),
    );
  }
}

class MeterReviewPage extends StatefulWidget {
  const MeterReviewPage({required this.onLanguageChanged, super.key});

  final ValueChanged<String> onLanguageChanged;

  @override
  State<MeterReviewPage> createState() => _MeterReviewPageState();
}

class _MeterReviewPageState extends State<MeterReviewPage> {
  static const _apiAddressKey = 'api_address';
  static const _historyKey = 'reading_history';
  static const _languageKey = 'language_code';
  static const _pendingCaptureKey = 'pending_capture';
  static const _pendingModelIdsKey = 'pending_capture_model_ids';
  static const _pendingCompareKey = 'pending_capture_compare';
  static const _defaultApiAddress = 'http://10.0.2.2:8000';

  final _picker = ImagePicker();
  final _actualController = TextEditingController();
  final _historySearchController = TextEditingController();
  final _history = <HistoryEntry>[];
  final _activeHistoryIds = <String>[];

  String _apiAddress = _defaultApiAddress;
  late ApiClient _apiClient = ApiClient(_apiAddress);
  List<ModelOption> _models = [];
  ModelOption? _selectedModel;
  List<PredictionResult> _results = [];
  Map<ModelOption, String> _comparisonFailures = {};
  Uint8List? _sentImage;
  String? _sourceImagePath;
  bool _showBrandSplash = true;
  bool _isLoadingModels = true;
  bool _isProcessing = false;
  bool _isSendingRequest = false;
  bool _isComparing = false;
  bool _isEditingCorrection = false;
  int _selectedTab = 0;
  String _historySearch = '';
  String _processingMessage = AppStrings.preparingImage;
  String? _modelsError;
  String? _recognitionError;
  String? _startupError;

  @override
  void initState() {
    super.initState();
    _initialize();
  }

  @override
  void dispose() {
    _actualController.dispose();
    _historySearchController.dispose();
    _apiClient.close();
    super.dispose();
  }

  Future<void> _initialize() async {
    SharedPreferences? preferences;
    try {
      preferences = await SharedPreferences.getInstance();
      _apiAddress = preferences.getString(_apiAddressKey) ?? _defaultApiAddress;
      final savedLanguage = preferences.getString(_languageKey);
      if (savedLanguage == 'en' || savedLanguage == 'fr') {
        widget.onLanguageChanged(savedLanguage!);
      }
      _apiClient.close();
      _apiClient = ApiClient(_apiAddress);
      final encodedHistory = preferences.getString(_historyKey);
      if (encodedHistory != null) {
        _history.addAll(decodeHistory(encodedHistory));
      }
    } catch (error) {
      _startupError = AppStrings.historyLoadError;
    }
    if (mounted) {
      setState(() {});
    }
    await _loadModels();
    if (preferences != null) {
      await _recoverLostImage(preferences);
    }
    if (_startupError != null && mounted) {
      _showMessage(_startupError!);
    }
  }

  Future<void> _clearPendingCapture(SharedPreferences preferences) async {
    await preferences.remove(_pendingCaptureKey);
    await preferences.remove(_pendingModelIdsKey);
    await preferences.remove(_pendingCompareKey);
  }

  Future<void> _recoverLostImage(SharedPreferences preferences) async {
    final wasPicking = preferences.getBool(_pendingCaptureKey) ?? false;
    LostDataResponse lostData;
    try {
      lostData = await _picker.retrieveLostData();
    } on PlatformException {
      if (wasPicking) await _clearPendingCapture(preferences);
      return;
    }
    if (!wasPicking) return;

    if (!lostData.isEmpty) {
      final files = lostData.files;
      final modelIds =
          preferences.getStringList(_pendingModelIdsKey) ?? const [];
      final compare = preferences.getBool(_pendingCompareKey) ?? false;
      await _clearPendingCapture(preferences);
      if (lostData.exception != null || files == null || files.isEmpty) {
        if (mounted) {
          setState(() {
            _selectedTab = 1;
            _isProcessing = false;
            _recognitionError = AppStrings.imageInputError;
          });
        }
        return;
      }

      final selectedModels = modelIds
          .map((id) => findModelById(_models, id))
          .whereType<ModelOption>()
          .toList(growable: false);
      if (selectedModels.isEmpty) {
        if (mounted) {
          setState(() {
            _selectedTab = 1;
            _isProcessing = false;
            _recognitionError = AppStrings.modelUnavailable;
          });
          _showMessage(AppStrings.modelUnavailable);
        }
        return;
      }
      if (mounted) {
        setState(() {
          _selectedTab = 1;
          _isProcessing = true;
          _processingMessage = AppStrings.preparingImage;
        });
      }
      await _processPickedImage(files.first, selectedModels, compare: compare);
      return;
    }

    // A previous picker was canceled or Android returned without a file.
    if (wasPicking) await _clearPendingCapture(preferences);
  }

  ApiClient get _api => _apiClient;

  Future<void> _loadModels() async {
    setState(() {
      _isLoadingModels = true;
      _modelsError = null;
    });
    try {
      final models = await _api.getModels();
      if (!mounted) return;
      setState(() {
        _models = models;
        _selectedModel = findModelById(models, _selectedModel?.id);
        _selectedModel ??= models.firstOrNull;
        _isLoadingModels = false;
        if (models.isEmpty) {
          _modelsError = AppStrings.emptyModels;
        }
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _models = [];
        _selectedModel = null;
        _isLoadingModels = false;
        _modelsError = apiErrorMessage(error);
      });
    }
  }

  Future<void> _toggleLanguage() async {
    final language = AppStrings.languageCode == 'fr' ? 'en' : 'fr';
    widget.onLanguageChanged(language);
    try {
      final preferences = await SharedPreferences.getInstance();
      await preferences.setString(_languageKey, language);
    } catch (_) {
      _showMessage(AppStrings.settingsSaveError);
    }
  }

  Future<void> _selectImage(
    ImageSource source, {
    List<ModelOption>? models,
  }) async {
    if (_isProcessing) return;
    final modelsToUse =
        models ?? (_selectedModel == null ? [] : [_selectedModel!]);
    if (modelsToUse.isEmpty) {
      _showMessage(_modelsError ?? AppStrings.emptyModels);
      return;
    }
    setState(() {
      _isProcessing = true;
      _processingMessage = AppStrings.preparingImage;
    });
    SharedPreferences? preferences;
    try {
      preferences = await SharedPreferences.getInstance();
      await preferences.setBool(_pendingCaptureKey, true);
      await preferences.setStringList(
        _pendingModelIdsKey,
        modelsToUse.map((model) => model.id).toList(growable: false),
      );
      await preferences.setBool(_pendingCompareKey, models != null);
      final picked = await _picker.pickImage(
        source: source,
        maxWidth: 2048,
        maxHeight: 2048,
        imageQuality: 92,
      );
      await _clearPendingCapture(preferences);
      if (!mounted) return;
      if (picked == null) {
        setState(() => _isProcessing = false);
        return;
      }
      await _processPickedImage(picked, modelsToUse, compare: models != null);
    } catch (error) {
      if (preferences != null) {
        try {
          await _clearPendingCapture(preferences);
        } catch (_) {
          // The pending marker is harmless and is cleared on the next launch.
        }
      }
      final message = error is FormatException || error is FileSystemException
          ? AppStrings.invalidImage
          : error is PlatformException
          ? _imagePickerError(error)
          : apiErrorMessage(error);
      if (mounted) {
        setState(() {
          _isProcessing = false;
          _recognitionError = message;
        });
        _showMessage(message);
      }
    }
  }

  String _imagePickerError(PlatformException error) {
    final code = error.code.toLowerCase();
    if (code.contains('denied') || code.contains('permission')) {
      return AppStrings.imagePermissionDenied;
    }
    return AppStrings.imageInputError;
  }

  Future<void> _processPickedImage(
    XFile picked,
    List<ModelOption> models, {
    required bool compare,
  }) async {
    if (!mounted) return;
    try {
      setState(() {
        _sourceImagePath = picked.path;
        _results = [];
        _comparisonFailures = {};
        _recognitionError = null;
        _sentImage = null;
        _isSendingRequest = false;
        _isEditingCorrection = false;
        _isComparing = compare;
        if (!compare && models.isNotEmpty) _selectedModel = models.first;
        _activeHistoryIds.clear();
        _actualController.clear();
      });
      final originalBytes = await File(picked.path).readAsBytes();
      if (originalBytes.isEmpty || originalBytes.length > 32 * 1024 * 1024) {
        throw const FormatException('Image is empty or too large.');
      }
      if (img.decodeImage(originalBytes) == null) {
        throw const FormatException('Unsupported image data.');
      }
      if (!mounted) return;
      final cropped = await Navigator.of(context).push<Uint8List>(
        MaterialPageRoute(
          fullscreenDialog: true,
          builder: (context) => MeterCropScreen(
            imageBytes: originalBytes,
            title: AppStrings.cropTitle,
            instructions: AppStrings.cropInstructions,
            resetLabel: AppStrings.resetCrop,
            cancelLabel: AppStrings.cancel,
            applyLabel: AppStrings.applyCrop,
            failedLabel: AppStrings.invalidImage,
          ),
        ),
      );
      if (!mounted) return;
      if (cropped == null) {
        setState(() => _isProcessing = false);
        return;
      }
      final imageBytes = _compressImage(cropped);
      if (!mounted) return;
      setState(() => _processingMessage = AppStrings.sending);
      await _runPrediction(imageBytes, models, compare: compare);
    } catch (error) {
      if (mounted) {
        final message = error is FormatException || error is FileSystemException
            ? AppStrings.invalidImage
            : apiErrorMessage(error);
        setState(() {
          _isProcessing = false;
          _recognitionError = message;
        });
        _showMessage(message);
      }
    }
  }

  Uint8List _compressImage(Uint8List source) {
    final decoded = img.decodeImage(source);
    if (decoded == null) {
      throw const FormatException('Image decode failed');
    }
    final resized = decoded.width > 1280
        ? img.copyResize(decoded, width: 1280)
        : decoded;
    return Uint8List.fromList(img.encodeJpg(resized, quality: 85));
  }

  Future<void> _compareAllModels() async {
    if (_isProcessing) return;
    if (_models.isEmpty) {
      _showMessage(_modelsError ?? AppStrings.emptyModels);
      return;
    }
    await _selectImage(ImageSource.camera, models: _models);
  }

  Future<void> _takePhotoForSelectedModel() async {
    await _selectImage(ImageSource.camera);
  }

  Future<void> _retryPrediction() async {
    if (_isProcessing || _sentImage == null) return;
    final models = _isComparing
        ? (_comparisonFailures.isEmpty
              ? _models
              : _comparisonFailures.keys.toList(growable: false))
        : (_selectedModel == null ? <ModelOption>[] : [_selectedModel!]);
    if (models.isEmpty) {
      _showMessage(_modelsError ?? AppStrings.emptyModels);
      return;
    }
    setState(() {
      _isProcessing = true;
      _recognitionError = null;
    });
    await _runPrediction(_sentImage!, models, compare: _isComparing);
  }

  Future<void> _selectGalleryForSelectedModel() async {
    await _selectImage(ImageSource.gallery);
  }

  Future<void> _runPrediction(
    Uint8List imageBytes,
    List<ModelOption> models, {
    required bool compare,
  }) async {
    try {
      if (mounted) setState(() => _isSendingRequest = true);
      // Keep model comparisons sequential. A dynamic catalog may contain large
      // checkpoints, and parallel requests could load several models at once.
      final attempts = <_ModelAttempt>[];
      for (final model in models) {
        try {
          attempts.add(
            _ModelAttempt.success(
              await _api.predict(imageBytes: imageBytes, model: model),
            ),
          );
        } catch (error) {
          attempts.add(_ModelAttempt.failure(model, apiErrorMessage(error)));
        }
      }
      final predictions = attempts
          .where((attempt) => attempt.prediction != null)
          .map((attempt) => attempt.prediction!)
          .toList(growable: false);
      final failures = <ModelOption, String>{
        for (final attempt in attempts)
          if (attempt.error != null) attempt.model: attempt.error!,
      };
      if (predictions.isEmpty) {
        if (!mounted) return;
        final errorMessage =
            failures.values.firstOrNull ?? AppStrings.modelFailed;
        setState(() {
          _comparisonFailures = failures;
          _recognitionError = errorMessage;
          _sentImage = imageBytes;
          _isComparing = compare;
          _isProcessing = false;
          _isSendingRequest = false;
        });
        _showMessage(errorMessage);
        return;
      }
      final attemptedModelIds = models.map((model) => model.id).toSet();
      final combinedPredictions = compare
          ? [
              ..._results.where(
                (prediction) =>
                    !attemptedModelIds.contains(prediction.model.id),
              ),
              ...predictions,
            ]
          : predictions;
      final thumb = _makeThumbnail(imageBytes);
      final actualValue = _actualController.text.trim();
      final entries = predictions
          .map(
            (prediction) => HistoryEntry(
              id: '${DateTime.now().microsecondsSinceEpoch}_${prediction.model.id}',
              createdAt: DateTime.now(),
              thumbnail: base64Encode(thumb),
              prediction: prediction,
              actualValue: actualValue,
            ),
          )
          .toList();
      setState(() {
        _results = combinedPredictions;
        _comparisonFailures = failures;
        _recognitionError = null;
        _sentImage = imageBytes;
        _isComparing = compare;
        _isProcessing = false;
        _isSendingRequest = false;
        _isEditingCorrection = false;
        if (!compare || _activeHistoryIds.isEmpty) {
          _activeHistoryIds.clear();
        }
        _activeHistoryIds.addAll(entries.map((entry) => entry.id));
        _history.insertAll(0, entries);
      });
      await _persistHistory();
    } catch (error) {
      if (!mounted) return;
      final message = apiErrorMessage(error);
      setState(() {
        _isProcessing = false;
        _isSendingRequest = false;
        _recognitionError = message;
      });
      _showMessage(message);
    }
  }

  Uint8List _makeThumbnail(Uint8List bytes) {
    final decoded = img.decodeImage(bytes);
    if (decoded == null) {
      throw const FormatException('Image decode failed');
    }
    final thumbnail = decoded.width > 320
        ? img.copyResize(decoded, width: 320)
        : decoded;
    return Uint8List.fromList(img.encodeJpg(thumbnail, quality: 60));
  }

  Future<void> _persistHistory() async {
    try {
      final preferences = await SharedPreferences.getInstance();
      await preferences.setString(_historyKey, encodeHistory(_history));
    } catch (_) {
      if (mounted) _showMessage(AppStrings.historySaveError);
    }
  }

  void _updateActualValue(String value) {
    final actualValue = value.trim();
    if (_activeHistoryIds.isEmpty) return;
    setState(() {
      for (var index = 0; index < _history.length; index++) {
        if (_activeHistoryIds.contains(_history[index].id)) {
          _history[index] = _history[index].copyWith(actualValue: actualValue);
        }
      }
    });
    _persistHistory();
  }

  void _confirmReading(String reading) {
    if (!RegExp(r'^\d{5,6}$').hasMatch(reading)) {
      _showMessage(AppStrings.invalidLength);
      return;
    }
    _actualController.text = reading;
    setState(() => _isEditingCorrection = false);
    _updateActualValue(reading);
  }

  void _beginCorrection() {
    _actualController.clear();
    setState(() => _isEditingCorrection = true);
  }

  void _saveCorrection() {
    final value = _actualController.text.trim();
    if (!RegExp(r'^\d{5,6}$').hasMatch(value)) {
      _showMessage(AppStrings.invalidLength);
      return;
    }
    _updateActualValue(value);
    setState(() => _isEditingCorrection = false);
  }

  Future<void> _adjustCrop() async {
    final sourcePath = _sourceImagePath;
    if (sourcePath == null || _isProcessing) return;
    final models = _isComparing
        ? <ModelOption>{
            ..._results.map((result) => result.model),
            ..._comparisonFailures.keys,
          }.toList()
        : (_selectedModel == null ? <ModelOption>[] : [_selectedModel!]);
    if (models.isEmpty) {
      _showMessage(_modelsError ?? AppStrings.emptyModels);
      return;
    }
    setState(() {
      _isProcessing = true;
      _isSendingRequest = false;
      _recognitionError = null;
    });
    try {
      final sourceBytes = await File(sourcePath).readAsBytes();
      if (sourceBytes.isEmpty || sourceBytes.length > 32 * 1024 * 1024) {
        throw const FormatException('Image is empty or too large.');
      }
      if (!mounted) return;
      final cropped = await Navigator.of(context).push<Uint8List>(
        MaterialPageRoute(
          fullscreenDialog: true,
          builder: (context) => MeterCropScreen(
            imageBytes: sourceBytes,
            title: AppStrings.cropTitle,
            instructions: AppStrings.cropInstructions,
            resetLabel: AppStrings.resetCrop,
            cancelLabel: AppStrings.cancel,
            applyLabel: AppStrings.applyCrop,
            failedLabel: AppStrings.invalidImage,
          ),
        ),
      );
      if (!mounted) return;
      if (cropped == null) {
        setState(() => _isProcessing = false);
        return;
      }
      final bytes = _compressImage(cropped);
      if (!mounted) return;
      setState(() => _processingMessage = AppStrings.sending);
      await _runPrediction(bytes, models, compare: _isComparing);
    } catch (error) {
      if (!mounted) return;
      final message = error is FormatException
          ? AppStrings.invalidImage
          : error is PlatformException
          ? AppStrings.imageInputError
          : apiErrorMessage(error);
      setState(() {
        _isProcessing = false;
        _isSendingRequest = false;
        _recognitionError = message;
      });
      _showMessage(message);
    }
  }

  Future<void> _showSettings() async {
    final newAddress = await showModalBottomSheet<String>(
      context: context,
      isScrollControlled: true,
      builder: (context) => SettingsSheet(
        initialAddress: _apiAddress,
        onTest: (address) async {
          final client = ApiClient(address);
          try {
            await client.checkHealth();
            return AppStrings.connectionSuccess;
          } catch (error) {
            return apiErrorMessage(error);
          } finally {
            client.close();
          }
        },
      ),
    );
    if (newAddress == null || !mounted) return;
    try {
      final preferences = await SharedPreferences.getInstance();
      await preferences.setString(_apiAddressKey, newAddress);
      _apiClient.close();
      setState(() => _apiAddress = newAddress);
      _apiClient = ApiClient(_apiAddress);
      _showMessage(AppStrings.savedSettings);
      await _loadModels();
    } catch (_) {
      _showMessage(AppStrings.settingsSaveError);
    }
  }

  Future<void> _clearHistory() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(AppStrings.clearHistoryTitle),
        content: Text(AppStrings.clearHistoryConfirmation),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: Text(AppStrings.cancel),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: Text(AppStrings.clear),
          ),
        ],
      ),
    );
    if (confirmed != true) return;
    try {
      final preferences = await SharedPreferences.getInstance();
      await preferences.remove(_historyKey);
      setState(() {
        _history.clear();
        _activeHistoryIds.clear();
      });
    } catch (_) {
      _showMessage(AppStrings.historyClearError);
    }
  }

  Future<void> _exportCsv() async {
    if (_history.isEmpty) {
      _showMessage(AppStrings.noHistory);
      return;
    }
    try {
      final rows = <String>[AppStrings.csvHeader];
      for (final entry in _history.reversed) {
        rows.add(
          [
            entry.createdAt.toIso8601String(),
            entry.prediction.model.name,
            entry.prediction.text,
            entry.actualValue,
            entry.isVerified
                ? (entry.isCorrect ? AppStrings.correct : AppStrings.incorrect)
                : '',
            entry.prediction.confidence == null
                ? ''
                : (entry.prediction.confidence! * 100).toStringAsFixed(1),
            entry.prediction.durationMs?.toString() ?? '',
          ].map(_csvCell).join(','),
        );
      }
      final csv = '\uFEFF${rows.join('\r\n')}';
      await SharePlus.instance.share(
        ShareParams(
          title: AppStrings.csvShared,
          files: [
            XFile.fromData(
              Uint8List.fromList(utf8.encode(csv)),
              mimeType: 'text/csv',
              name: 'historique_compteur.csv',
            ),
          ],
        ),
      );
    } catch (_) {
      _showMessage(AppStrings.csvExportError);
    }
  }

  String _csvCell(String value) => '"${value.replaceAll('"', '""')}"';

  void _showMessage(String message) {
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(message)));
  }

  @override
  Widget build(BuildContext context) {
    final verified = _history.where((entry) => entry.isVerified).toList();
    final correct = verified.where((entry) => entry.isCorrect).length;
    final reduceMotion = MediaQuery.disableAnimationsOf(context);
    return Stack(
      children: [
        Scaffold(
          appBar: AppBar(
            title: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                const HydroScanMark(size: 36),
                const SizedBox(width: 7),
                Text(
                  AppStrings.appTitle,
                  style: const TextStyle(fontWeight: FontWeight.w800),
                ),
              ],
            ),
            actions: [
              TextButton(
                onPressed: _toggleLanguage,
                child: Text(AppStrings.languageCode == 'fr' ? 'EN' : 'FR'),
              ),
              IconButton(
                onPressed: _showSettings,
                tooltip: AppStrings.settings,
                icon: const Icon(Icons.settings_outlined),
              ),
            ],
          ),
          body: SafeArea(
            child: AnimatedSwitcher(
              duration: reduceMotion
                  ? Duration.zero
                  : const Duration(milliseconds: 260),
              switchInCurve: Curves.easeOutCubic,
              child: KeyedSubtree(
                key: ValueKey(_selectedTab),
                child: switch (_selectedTab) {
                  0 => _buildHomePage(correct, verified.length),
                  1 => _buildScanPage(),
                  _ => _buildHistoryPage(correct, verified.length),
                },
              ),
            ),
          ),
          bottomNavigationBar: NavigationBar(
            selectedIndex: _selectedTab,
            onDestinationSelected: (index) =>
                setState(() => _selectedTab = index),
            destinations: [
              NavigationDestination(
                icon: const Icon(Icons.home_outlined),
                selectedIcon: const Icon(Icons.home_rounded),
                label: AppStrings.home,
              ),
              NavigationDestination(
                icon: const Icon(Icons.center_focus_weak_outlined),
                selectedIcon: const Icon(Icons.center_focus_strong_rounded),
                label: AppStrings.scan,
              ),
              NavigationDestination(
                icon: const Icon(Icons.history_rounded),
                selectedIcon: const Icon(Icons.history_toggle_off_rounded),
                label: AppStrings.history,
              ),
            ],
          ),
        ),
        if (_showBrandSplash)
          HydroBrandSplash(
            onFinished: () {
              if (mounted) setState(() => _showBrandSplash = false);
            },
          ),
      ],
    );
  }

  Widget _buildHomePage(int correct, int verified) {
    final modelCount = _isLoadingModels ? '—' : '${_models.length}';
    return ListView(
      key: const ValueKey('home-page'),
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
      children: [
        HydroWaveHero(
          height: 250,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 11,
                  vertical: 7,
                ),
                decoration: BoxDecoration(
                  color: HydroColors.white.withValues(alpha: 0.86),
                  borderRadius: BorderRadius.circular(30),
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const HydroScanMark(size: 22, semanticsLabel: null),
                    const SizedBox(width: 6),
                    Text(
                      AppStrings.homeEyebrow,
                      style: Theme.of(context).textTheme.labelSmall?.copyWith(
                        color: HydroColors.deepNavy,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 0.6,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 17),
              Text(
                AppStrings.homeTitle,
                style: Theme.of(
                  context,
                ).textTheme.headlineSmall?.copyWith(fontSize: 28, height: 1.05),
              ),
              const SizedBox(height: 9),
              Text(
                AppStrings.homeDescription,
                maxLines: 4,
                overflow: TextOverflow.ellipsis,
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                  color: HydroColors.deepNavy,
                  fontSize: 13,
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),
        FilledButton.icon(
          onPressed: () => setState(() => _selectedTab = 1),
          icon: const Icon(Icons.center_focus_strong_rounded),
          label: Text(AppStrings.startScan),
        ),
        const SizedBox(height: 14),
        Row(
          children: [
            Expanded(
              child: _homeStatCard(
                icon: Icons.water_drop_outlined,
                value: '${_history.length}',
                label: AppStrings.localReadings,
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: _homeStatCard(
                icon: Icons.hub_outlined,
                value: modelCount,
                label: AppStrings.availableModels,
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: verified == 0
                ? Row(
                    children: [
                      const Icon(
                        Icons.verified_outlined,
                        color: HydroColors.oceanTeal,
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          AppStrings.noVerifiedHistory,
                          style: Theme.of(context).textTheme.bodyMedium,
                        ),
                      ),
                    ],
                  )
                : Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        AppStrings.verifiedAccuracy,
                        style: Theme.of(context).textTheme.titleSmall,
                      ),
                      const SizedBox(height: 10),
                      LiquidFillProgress(
                        value: correct / verified,
                        label: AppStrings.precision,
                        valueLabel:
                            '${AppStrings.percentageLabel(correct / verified * 100)} · ${AppStrings.correctCountLabel(correct, verified)}',
                      ),
                    ],
                  ),
          ),
        ),
        if (_modelsError != null) ...[
          const SizedBox(height: 10),
          TextButton.icon(
            onPressed: _loadModels,
            icon: const Icon(Icons.refresh),
            label: Text(_modelsError!),
          ),
        ],
      ],
    );
  }

  Widget _homeStatCard({
    required IconData icon,
    required String value,
    required String label,
  }) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, color: HydroColors.oceanTeal),
            const SizedBox(height: 9),
            Text(
              value,
              style: Theme.of(
                context,
              ).textTheme.headlineSmall?.copyWith(fontSize: 25),
            ),
            const SizedBox(height: 3),
            Text(label, style: Theme.of(context).textTheme.bodySmall),
          ],
        ),
      ),
    );
  }

  Widget _buildScanPage() {
    return ListView(
      key: const ValueKey('scan-page'),
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
      children: [
        Text(
          AppStrings.captureEyebrow,
          style: Theme.of(context).textTheme.labelMedium?.copyWith(
            color: HydroColors.oceanTeal,
            fontWeight: FontWeight.w800,
            letterSpacing: 1,
          ),
        ),
        const SizedBox(height: 5),
        Text(
          AppStrings.captureTitle,
          style: Theme.of(context).textTheme.headlineSmall,
        ),
        const SizedBox(height: 5),
        Text(
          AppStrings.captureInstructions,
          style: Theme.of(context).textTheme.bodyMedium,
        ),
        const SizedBox(height: 15),
        _buildModelSelector(),
        const SizedBox(height: 12),
        FilledButton.icon(
          onPressed: _isProcessing ? null : _takePhotoForSelectedModel,
          icon: const Icon(Icons.camera_alt_outlined, size: 23),
          label: Text(AppStrings.takePhoto),
        ),
        const SizedBox(height: 9),
        OutlinedButton.icon(
          onPressed: _isProcessing ? null : _selectGalleryForSelectedModel,
          icon: const Icon(Icons.photo_library_outlined),
          label: Text(
            _sentImage == null ? AppStrings.gallery : AppStrings.replaceImage,
          ),
        ),
        const SizedBox(height: 9),
        OutlinedButton.icon(
          onPressed: _isProcessing ? null : _compareAllModels,
          icon: const Icon(Icons.compare_arrows_rounded),
          label: Text(AppStrings.compareAll),
        ),
        if (_isProcessing) ...[
          const SizedBox(height: 14),
          if (_isSendingRequest)
            HydroDropLoader(label: AppStrings.sending)
          else
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  children: [
                    const LinearProgressIndicator(),
                    const SizedBox(height: 10),
                    Text(_processingMessage),
                  ],
                ),
              ),
            ),
        ],
        if (_sentImage != null) ...[
          const SizedBox(height: 18),
          _buildSentImage(),
          const SizedBox(height: 12),
          if (_recognitionError != null) _buildRecognitionError(),
          if (_isComparing)
            _buildComparison()
          else if (_results.isNotEmpty)
            _buildPredictionCard(_results.first),
          if (_isEditingCorrection) ...[
            const SizedBox(height: 12),
            _buildActualValueField(),
            const SizedBox(height: 8),
            FilledButton.icon(
              onPressed: _saveCorrection,
              icon: const Icon(Icons.save_outlined),
              label: Text(AppStrings.saveCorrection),
            ),
          ],
        ],
      ],
    );
  }

  Widget _buildHistoryPage(int correct, int verified) {
    return ListView(
      key: const ValueKey('history-page'),
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
      children: [
        Text(
          AppStrings.history,
          style: Theme.of(context).textTheme.headlineSmall,
        ),
        const SizedBox(height: 4),
        Text(
          AppStrings.historyLocalNotice,
          style: Theme.of(context).textTheme.bodySmall,
        ),
        const SizedBox(height: 14),
        _buildHistory(correct, verified),
      ],
    );
  }

  String _formatTimestamp(DateTime date) {
    final local = date.toLocal();
    final day = local.day.toString().padLeft(2, '0');
    final month = local.month.toString().padLeft(2, '0');
    final hour = local.hour.toString().padLeft(2, '0');
    final minute = local.minute.toString().padLeft(2, '0');
    return AppStrings.languageCode == 'fr'
        ? '$day/$month/${local.year} · $hour:$minute'
        : '$month/$day/${local.year} · $hour:$minute';
  }

  List<HistoryEntry> get _filteredHistory {
    final query = _historySearch.trim().toLowerCase();
    if (query.isEmpty) return _history;
    return _history
        .where((entry) {
          return entry.prediction.text.toLowerCase().contains(query) ||
              entry.actualValue.toLowerCase().contains(query) ||
              entry.prediction.model.name.toLowerCase().contains(query) ||
              entry.prediction.model.id.toLowerCase().contains(query);
        })
        .toList(growable: false);
  }

  Widget _buildModelSelector() {
    return Card(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 14, 16, 10),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              AppStrings.model,
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            if (_isLoadingModels)
              const LinearProgressIndicator()
            else if (_modelsError != null)
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    _modelsError!,
                    style: TextStyle(
                      color: Theme.of(context).colorScheme.error,
                    ),
                  ),
                  TextButton(
                    onPressed: _loadModels,
                    child: Text(AppStrings.retry),
                  ),
                ],
              )
            else
              DropdownButtonFormField<ModelOption>(
                isExpanded: true,
                initialValue: _selectedModel,
                decoration: const InputDecoration(
                  border: OutlineInputBorder(),
                  contentPadding: EdgeInsets.symmetric(
                    horizontal: 12,
                    vertical: 12,
                  ),
                ),
                hint: Text(AppStrings.chooseModel),
                items: _models
                    .map(
                      (model) => DropdownMenuItem(
                        value: model,
                        child: Text(
                          model.name,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                    )
                    .toList(),
                onChanged: (model) => setState(() => _selectedModel = model),
              ),
            if (_selectedModel != null) ...[
              const SizedBox(height: 10),
              _buildModelMetadata(_selectedModel!, compact: true),
            ],
          ],
        ),
      ),
    );
  }

  Widget _buildModelMetadata(ModelOption model, {bool compact = false}) {
    final style = compact
        ? Theme.of(context).textTheme.bodySmall
        : Theme.of(context).textTheme.bodyMedium;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('${AppStrings.modelIdentifier}: ${model.id}', style: style),
        if (model.architecture != null)
          Text(
            '${AppStrings.architecture}: ${model.architecture}',
            style: style,
          ),
        if (model.capabilities.isNotEmpty)
          Text(
            '${AppStrings.capabilities}: ${model.capabilities.join(', ')}',
            style: style,
          ),
      ],
    );
  }

  Widget _buildRecognitionError() {
    return Card(
      color: Theme.of(context).colorScheme.errorContainer,
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Row(
          children: [
            const Icon(Icons.error_outline),
            const SizedBox(width: 10),
            Expanded(child: Text(_recognitionError!)),
            TextButton(
              onPressed: _retryPrediction,
              child: Text(AppStrings.retry),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSentImage() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                AppStrings.cropImage,
                style: Theme.of(context).textTheme.titleLarge,
              ),
            ),
            TextButton.icon(
              onPressed: _isProcessing ? null : _adjustCrop,
              icon: const Icon(Icons.crop),
              label: Text(AppStrings.adjustCrop),
            ),
          ],
        ),
        const SizedBox(height: 10),
        ClipRRect(
          borderRadius: BorderRadius.circular(14),
          child: Image.memory(
            _sentImage!,
            width: double.infinity,
            height: 220,
            fit: BoxFit.contain,
            errorBuilder: (_, _, _) => const SizedBox.shrink(),
          ),
        ),
      ],
    );
  }

  Widget _buildPredictionCard(PredictionResult result) {
    final actualValue = _actualController.text.trim();
    final isVerified = actualValue.isNotEmpty;
    final isCorrect = isVerified && result.text == actualValue;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              AppStrings.result,
              style: Theme.of(context).textTheme.titleLarge,
            ),
            const SizedBox(height: 14),
            HydroMeterDisplay(reading: result.text),
            const SizedBox(height: 12),
            if (result.text.length != 5 && result.text.length != 6)
              _lengthWarning(),
            if (result.confidence != null) ...[
              _metadataLine(
                AppStrings.confidence,
                AppStrings.percentageLabel(result.confidence! * 100),
              ),
              Text(
                AppStrings.scoreDisclaimer,
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
            _metadataLine(AppStrings.modelName, result.model.name),
            _buildModelMetadata(result.model, compact: true),
            if (result.durationMs != null)
              _metadataLine(
                AppStrings.duration,
                result.durationMs! >= 1000
                    ? AppStrings.secondsLabel(result.durationMs! / 1000)
                    : AppStrings.millisecondsLabel(result.durationMs!),
              ),
            const Divider(height: 24),
            if (isVerified)
              _verdict(isCorrect)
            else
              Text(AppStrings.awaitingVerification),
            const SizedBox(height: 12),
            Wrap(
              spacing: 8,
              runSpacing: 6,
              children: [
                OutlinedButton.icon(
                  onPressed: () => _confirmReading(result.text),
                  icon: const Icon(Icons.verified_outlined),
                  label: Text(AppStrings.confirmReading),
                ),
                TextButton.icon(
                  onPressed: _beginCorrection,
                  icon: const Icon(Icons.edit_outlined),
                  label: Text(AppStrings.correctReading),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildComparison() {
    final baseline = _results.isEmpty ? null : _results.first.text;
    final hasDisagreement = predictionsDisagree(_results);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              AppStrings.comparison,
              style: Theme.of(context).textTheme.titleLarge,
            ),
            if (hasDisagreement) ...[
              const SizedBox(height: 8),
              Text(
                AppStrings.disagreement,
                style: TextStyle(
                  color: Theme.of(context).colorScheme.error,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
            if (_comparisonFailures.isNotEmpty)
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton.icon(
                  onPressed: _isProcessing ? null : _retryPrediction,
                  icon: const Icon(Icons.refresh),
                  label: Text(AppStrings.retry),
                ),
              ),
            const SizedBox(height: 8),
            SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: DataTable(
                columns: [
                  DataColumn(label: Text(AppStrings.modelName)),
                  DataColumn(label: Text(AppStrings.prediction)),
                  DataColumn(
                    label: Tooltip(
                      message: AppStrings.scoreDisclaimer,
                      child: Text(AppStrings.confidence),
                    ),
                  ),
                  DataColumn(label: Text(AppStrings.duration)),
                  DataColumn(label: Text(AppStrings.verdict)),
                ],
                rows: [
                  ..._results.map((result) {
                    final differs = hasDisagreement && result.text != baseline;
                    final color = differs
                        ? Theme.of(context).colorScheme.error
                        : null;
                    return DataRow(
                      cells: [
                        DataCell(
                          _buildModelMetadata(result.model, compact: true),
                        ),
                        DataCell(
                          Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              _readingText(
                                result.text,
                                _actualController.text.trim(),
                                fontSize: 21,
                                defaultColor: color,
                              ),
                              if (result.text.length != 5 &&
                                  result.text.length != 6)
                                Tooltip(
                                  message: AppStrings.invalidLength,
                                  child: Icon(
                                    Icons.warning_amber_rounded,
                                    color: Theme.of(context).colorScheme.error,
                                  ),
                                ),
                            ],
                          ),
                        ),
                        DataCell(
                          Text(
                            result.confidence == null
                                ? AppStrings.notAvailable
                                : AppStrings.percentageLabel(
                                    result.confidence! * 100,
                                  ),
                          ),
                        ),
                        DataCell(
                          Text(
                            result.durationMs == null
                                ? AppStrings.notAvailable
                                : AppStrings.millisecondsLabel(
                                    result.durationMs!,
                                  ),
                          ),
                        ),
                        DataCell(
                          _actualController.text.trim().isEmpty
                              ? Text(AppStrings.notVerified)
                              : Text(
                                  result.text == _actualController.text.trim()
                                      ? AppStrings.correct
                                      : AppStrings.incorrect,
                                  style: TextStyle(
                                    fontWeight: FontWeight.w600,
                                    color:
                                        result.text ==
                                            _actualController.text.trim()
                                        ? Theme.of(context).colorScheme.primary
                                        : Theme.of(context).colorScheme.error,
                                  ),
                                ),
                        ),
                      ],
                    );
                  }),
                  ..._comparisonFailures.entries.map(
                    (entry) => DataRow(
                      cells: [
                        DataCell(_buildModelMetadata(entry.key, compact: true)),
                        DataCell(Text(AppStrings.notAvailable)),
                        DataCell(Text(AppStrings.notAvailable)),
                        DataCell(Text(AppStrings.notAvailable)),
                        DataCell(
                          Text(
                            entry.value,
                            style: TextStyle(
                              color: Theme.of(context).colorScheme.error,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildActualValueField() {
    return TextField(
      controller: _actualController,
      keyboardType: TextInputType.number,
      textInputAction: TextInputAction.done,
      inputFormatters: [
        FilteringTextInputFormatter.digitsOnly,
        LengthLimitingTextInputFormatter(
          _results.isNotEmpty ? _results.first.text.length : 5,
        ),
      ],
      decoration: InputDecoration(
        labelText: AppStrings.actualValue,
        hintText: AppStrings.actualValueHint,
        border: const OutlineInputBorder(),
        prefixIcon: const Icon(Icons.edit_outlined),
      ),
    );
  }

  Widget _buildHistory(int correct, int total) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                AppStrings.history,
                style: Theme.of(context).textTheme.titleLarge,
              ),
            ),
            IconButton(
              onPressed: _exportCsv,
              tooltip: AppStrings.exportCsv,
              icon: const Icon(Icons.ios_share),
            ),
            IconButton(
              onPressed: _history.isEmpty ? null : _clearHistory,
              tooltip: AppStrings.clearHistory,
              icon: const Icon(Icons.delete_outline),
            ),
          ],
        ),
        if (total > 0)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Text(
              '${AppStrings.precision} : ${AppStrings.correctCountLabel(correct, total)}',
              style: Theme.of(context).textTheme.titleMedium,
            ),
          )
        else
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Text(AppStrings.noVerifiedHistory),
          ),
        TextField(
          controller: _historySearchController,
          onChanged: (value) => setState(() => _historySearch = value),
          decoration: InputDecoration(
            hintText: AppStrings.searchHistory,
            prefixIcon: const Icon(Icons.search),
            suffixIcon: _historySearch.isEmpty
                ? null
                : IconButton(
                    tooltip: AppStrings.clear,
                    onPressed: () {
                      _historySearchController.clear();
                      setState(() => _historySearch = '');
                    },
                    icon: const Icon(Icons.close),
                  ),
            border: const OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 10),
        if (_history.isEmpty)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(18),
              child: Text(AppStrings.noHistory),
            ),
          )
        else if (_filteredHistory.isEmpty)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(18),
              child: Text(AppStrings.noSearchResults),
            ),
          )
        else
          ..._filteredHistory.map(_buildHistoryEntry),
      ],
    );
  }

  Widget _buildHistoryEntry(HistoryEntry entry) {
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            ClipRRect(
              borderRadius: BorderRadius.circular(8),
              child: Image.memory(
                base64Decode(entry.thumbnail),
                width: 72,
                height: 58,
                fit: BoxFit.cover,
                errorBuilder: (_, _, _) => const SizedBox(
                  width: 72,
                  height: 58,
                  child: Icon(Icons.broken_image_outlined),
                ),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _readingText(
                    entry.prediction.text,
                    entry.actualValue,
                    fontSize: 24,
                  ),
                  const SizedBox(height: 3),
                  Text(
                    _formatTimestamp(entry.createdAt),
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                  Text(entry.prediction.model.name),
                  if (entry.isVerified) ...[
                    Text(
                      '${AppStrings.actualValueColumn} : ${entry.actualValue}',
                    ),
                    Text(
                      entry.isCorrect
                          ? AppStrings.correct
                          : AppStrings.incorrect,
                      style: TextStyle(
                        color: entry.isCorrect
                            ? Theme.of(context).colorScheme.primary
                            : Theme.of(context).colorScheme.error,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _readingText(
    String prediction,
    String actual, {
    required double fontSize,
    Color? defaultColor,
  }) {
    final style = TextStyle(
      fontFamily: 'monospace',
      fontSize: fontSize,
      fontWeight: FontWeight.w700,
      letterSpacing: 1.4,
      color: defaultColor ?? Theme.of(context).colorScheme.onSurface,
    );
    if (actual.isEmpty) return Text(prediction, style: style);
    return Text.rich(
      TextSpan(
        children: List.generate(prediction.length, (index) {
          final wrong =
              index >= actual.length || prediction[index] != actual[index];
          return TextSpan(
            text: prediction[index],
            style: wrong
                ? TextStyle(
                    color: Theme.of(context).colorScheme.error,
                    decoration: TextDecoration.underline,
                  )
                : null,
          );
        }),
      ),
      style: style,
    );
  }

  Widget _lengthWarning() {
    return Padding(
      padding: const EdgeInsets.only(bottom: 6),
      child: Row(
        children: [
          Icon(
            Icons.warning_amber_rounded,
            color: Theme.of(context).colorScheme.error,
          ),
          const SizedBox(width: 6),
          Expanded(
            child: Text(
              AppStrings.invalidLength,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
          ),
        ],
      ),
    );
  }

  Widget _metadataLine(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(
        children: [
          Expanded(child: Text(label)),
          Text(value, style: const TextStyle(fontWeight: FontWeight.w600)),
        ],
      ),
    );
  }

  Widget _verdict(bool isCorrect) {
    return Row(
      children: [
        Icon(
          isCorrect ? Icons.check_circle_outline : Icons.cancel_outlined,
          color: isCorrect
              ? Theme.of(context).colorScheme.primary
              : Theme.of(context).colorScheme.error,
        ),
        const SizedBox(width: 8),
        Text(
          isCorrect ? AppStrings.correct : AppStrings.incorrect,
          style: TextStyle(
            fontSize: 18,
            fontWeight: FontWeight.w700,
            color: isCorrect
                ? Theme.of(context).colorScheme.primary
                : Theme.of(context).colorScheme.error,
          ),
        ),
      ],
    );
  }
}

class _ModelAttempt {
  _ModelAttempt.success(PredictionResult result)
    : model = result.model,
      prediction = result,
      error = null;

  _ModelAttempt.failure(this.model, this.error) : prediction = null;

  final ModelOption model;
  final PredictionResult? prediction;
  final String? error;
}

class SettingsSheet extends StatefulWidget {
  const SettingsSheet({
    required this.initialAddress,
    required this.onTest,
    super.key,
  });

  final String initialAddress;
  final Future<String> Function(String address) onTest;

  @override
  State<SettingsSheet> createState() => _SettingsSheetState();
}

class _SettingsSheetState extends State<SettingsSheet> {
  late final TextEditingController _controller;
  bool _isTesting = false;
  String? _testMessage;
  bool _testSucceeded = false;

  @override
  void initState() {
    super.initState();
    _controller = TextEditingController(text: widget.initialAddress);
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Future<void> _testConnection() async {
    setState(() => _isTesting = true);
    final message = await widget.onTest(_controller.text.trim());
    if (!mounted) return;
    setState(() {
      _testMessage = message;
      _testSucceeded = message == AppStrings.connectionSuccess;
      _isTesting = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.fromLTRB(
        20,
        22,
        20,
        MediaQuery.viewInsetsOf(context).bottom + 24,
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            AppStrings.settings,
            style: Theme.of(context).textTheme.headlineSmall,
          ),
          const SizedBox(height: 18),
          TextField(
            controller: _controller,
            keyboardType: TextInputType.url,
            decoration: InputDecoration(
              labelText: AppStrings.apiAddress,
              hintText: AppStrings.apiAddressHint,
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 12),
          OutlinedButton(
            onPressed: _isTesting ? null : _testConnection,
            child: _isTesting
                ? const SizedBox(
                    width: 22,
                    height: 22,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : Text(AppStrings.testConnection),
          ),
          if (_testMessage != null) ...[
            const SizedBox(height: 8),
            Text(
              _testMessage!,
              style: TextStyle(
                color: _testSucceeded
                    ? Theme.of(context).colorScheme.primary
                    : Theme.of(context).colorScheme.error,
              ),
            ),
          ],
          const SizedBox(height: 14),
          FilledButton(
            onPressed: () {
              final address = _controller.text.trim();
              if (address.isEmpty) {
                setState(() {
                  _testMessage = AppStrings.invalidApiAddress;
                  _testSucceeded = false;
                });
                return;
              }
              Navigator.pop(context, address);
            },
            child: Text(AppStrings.save),
          ),
        ],
      ),
    );
  }
}
