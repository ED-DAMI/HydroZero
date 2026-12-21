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
  final _digitCorrectionControllers = <TextEditingController>[];
  final _digitCorrectionFocusNodes = <FocusNode>[];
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
    for (final controller in _digitCorrectionControllers) {
      controller.dispose();
    }
    for (final focusNode in _digitCorrectionFocusNodes) {
      focusNode.dispose();
    }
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

  Future<void> _setLanguage(String language) async {
    if (language == AppStrings.languageCode) return;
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
    _clearDigitCorrectionFields();
    setState(() => _isEditingCorrection = false);
    _updateActualValue(reading);
  }

  void _beginCorrection() {
    final initial = _results.isEmpty ? '' : _results.first.text;
    _actualController.text = initial;
    _clearDigitCorrectionFields();
    for (final digit in initial.split('')) {
      _digitCorrectionControllers.add(TextEditingController(text: digit));
      _digitCorrectionFocusNodes.add(FocusNode());
    }
    setState(() => _isEditingCorrection = true);
  }

  void _clearDigitCorrectionFields() {
    for (final controller in _digitCorrectionControllers) {
      controller.dispose();
    }
    for (final focusNode in _digitCorrectionFocusNodes) {
      focusNode.dispose();
    }
    _digitCorrectionControllers.clear();
    _digitCorrectionFocusNodes.clear();
  }

  void _onCorrectionDigitChanged(int index, String value) {
    if (index < 0 || index >= _digitCorrectionControllers.length) return;
    final digits = _digitCorrectionControllers
        .map((controller) => controller.text)
        .toList(growable: true);
    digits[index] = value;
    _actualController.text = digits.join();
    setState(() {});
    if (value.isNotEmpty && index + 1 < _digitCorrectionFocusNodes.length) {
      _digitCorrectionFocusNodes[index + 1].requestFocus();
    }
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
                const HydroScanningMark(size: 40),
                const SizedBox(width: 7),
                Text(
                  AppStrings.appTitle,
                  style: const TextStyle(fontWeight: FontWeight.w800),
                ),
              ],
            ),
            actions: [
              _buildLanguageSwitcher(),
              const SizedBox(width: 4),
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
                  0 => _buildHomePage(),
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

  Widget _buildLanguageSwitcher() {
    final active = AppStrings.languageCode;
    return Container(
      margin: const EdgeInsets.symmetric(vertical: 9),
      padding: const EdgeInsets.all(3),
      decoration: BoxDecoration(
        color: HydroColors.white,
        borderRadius: BorderRadius.circular(24),
        border: Border.all(color: HydroColors.aquaBlue.withValues(alpha: .55)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          for (final code in const ['en', 'fr'])
            Semantics(
              button: true,
              selected: code == active,
              label: code.toUpperCase(),
              child: InkWell(
                borderRadius: BorderRadius.circular(20),
                onTap: code == active ? null : () => _setLanguage(code),
                child: AnimatedContainer(
                  duration: MediaQuery.disableAnimationsOf(context)
                      ? Duration.zero
                      : const Duration(milliseconds: 180),
                  constraints: const BoxConstraints(
                    minWidth: 40,
                    minHeight: 32,
                  ),
                  alignment: Alignment.center,
                  padding: const EdgeInsets.symmetric(horizontal: 9),
                  decoration: BoxDecoration(
                    color: code == active
                        ? HydroColors.oceanTeal
                        : Colors.transparent,
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Text(
                    code.toUpperCase(),
                    style: TextStyle(
                      color: code == active
                          ? HydroColors.white
                          : HydroColors.oceanTeal,
                      fontSize: 12,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildHomePage() {
    final modelCount = _isLoadingModels ? '—' : '${_models.length}';
    final latest = _history.isEmpty ? null : _history.first;
    return ListView(
      key: const ValueKey('home-page'),
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 18),
      children: [
        _buildHomeHero(),
        const SizedBox(height: 12),
        _buildHomeScanAction(),
        const SizedBox(height: 12),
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
        _buildLatestReadingCard(latest),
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

  Widget _buildHomeHero() {
    const sloganStyle = TextStyle(
      color: HydroColors.deepNavy,
      fontSize: 48,
      height: 1.02,
      fontWeight: FontWeight.w900,
      letterSpacing: -2.1,
    );
    return Padding(
      padding: const EdgeInsets.fromLTRB(1, 6, 1, 0),
      child: LayoutBuilder(
        builder: (context, constraints) {
          final waveWidth = (constraints.maxWidth * 0.52).clamp(145.0, 178.0);
          final waveIndent = (constraints.maxWidth * 0.39).clamp(108.0, 150.0);
          return Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              SizedBox(
                width: double.infinity,
                child: FittedBox(
                  alignment: Alignment.centerLeft,
                  fit: BoxFit.scaleDown,
                  child: Text('Every drop.', style: sloganStyle),
                ),
              ),
              SizedBox(
                width: double.infinity,
                child: FittedBox(
                  alignment: Alignment.centerLeft,
                  fit: BoxFit.scaleDown,
                  child: Text.rich(
                    const TextSpan(
                      children: [
                        TextSpan(text: 'Every ', style: sloganStyle),
                        TextSpan(
                          text: 'digit.',
                          style: TextStyle(color: HydroColors.oceanTeal),
                        ),
                      ],
                    ),
                    style: sloganStyle,
                  ),
                ),
              ),
              Padding(
                padding: EdgeInsets.only(left: waveIndent),
                child: HydroFlowSineWave(width: waveWidth, height: 21),
              ),
            ],
          );
        },
      ),
    );
  }

  Widget _buildHomeScanAction() {
    final reduceMotion = MediaQuery.disableAnimationsOf(context);
    return Material(
      color: Colors.transparent,
      borderRadius: BorderRadius.circular(24),
      child: InkWell(
        borderRadius: BorderRadius.circular(24),
        onTap: () => setState(() => _selectedTab = 1),
        child: AnimatedContainer(
          duration: reduceMotion
              ? Duration.zero
              : const Duration(milliseconds: 180),
          constraints: const BoxConstraints(minHeight: 72),
          padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 12),
          decoration: BoxDecoration(
            gradient: const LinearGradient(
              colors: [HydroColors.oceanTeal, HydroColors.deepNavy],
              begin: Alignment.centerLeft,
              end: Alignment.centerRight,
            ),
            borderRadius: BorderRadius.circular(24),
            border: Border.all(color: HydroColors.mintTeal, width: 1.5),
            boxShadow: [
              BoxShadow(
                color: HydroColors.oceanTeal.withValues(alpha: .18),
                blurRadius: 14,
                offset: const Offset(0, 6),
              ),
            ],
          ),
          child: Row(
            children: [
              const Icon(
                Icons.document_scanner_outlined,
                color: HydroColors.white,
                size: 35,
              ),
              const SizedBox(width: 12),
              Container(
                width: 1,
                height: 36,
                color: HydroColors.white.withValues(alpha: .54),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  AppStrings.startScan,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    color: HydroColors.white,
                    fontWeight: FontWeight.w800,
                  ),
                ),
              ),
              const SizedBox(width: 8),
              const Icon(
                Icons.arrow_forward_rounded,
                color: HydroColors.coral,
                size: 30,
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildLatestReadingCard(HistoryEntry? entry) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: entry == null
            ? Row(
                children: [
                  Container(
                    width: 48,
                    height: 48,
                    decoration: BoxDecoration(
                      color: HydroColors.softAqua,
                      borderRadius: BorderRadius.circular(16),
                    ),
                    child: const Icon(
                      Icons.water_drop_outlined,
                      color: HydroColors.oceanTeal,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          AppStrings.latestReading,
                          style: Theme.of(context).textTheme.titleMedium,
                        ),
                        const SizedBox(height: 3),
                        Text(
                          AppStrings.noLatestReading,
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      ],
                    ),
                  ),
                ],
              )
            : Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          AppStrings.latestReading,
                          style: Theme.of(context).textTheme.titleMedium,
                        ),
                      ),
                      _statusPill(
                        entry.isVerified
                            ? (entry.isCorrect
                                  ? AppStrings.correct
                                  : AppStrings.incorrect)
                            : AppStrings.awaitingVerification,
                        positive: entry.isVerified && entry.isCorrect,
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  HydroMeterDisplay(
                    reading: entry.prediction.text,
                    compact: true,
                  ),
                  const SizedBox(height: 10),
                  Text(
                    '${entry.prediction.model.name} · ${_formatTimestamp(entry.createdAt)}',
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                  if (entry.isVerified &&
                      entry.actualValue != entry.prediction.text) ...[
                    const SizedBox(height: 4),
                    Text(
                      '${AppStrings.actualValueColumn}: ${entry.actualValue}',
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: HydroColors.coral,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ],
                ],
              ),
      ),
    );
  }

  Widget _statusPill(String label, {required bool positive}) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: positive
            ? HydroColors.mintTeal.withValues(alpha: .28)
            : HydroColors.coral.withValues(alpha: .16),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(
        label,
        style: TextStyle(
          color: positive ? HydroColors.deepNavy : HydroColors.deepNavy,
          fontSize: 11,
          fontWeight: FontWeight.w700,
        ),
      ),
    );
  }

  Widget _homeStatCard({
    required IconData icon,
    required String value,
    required String label,
  }) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(13),
        child: Row(
          children: [
            Container(
              width: 40,
              height: 40,
              decoration: BoxDecoration(
                color: HydroColors.softAqua,
                borderRadius: BorderRadius.circular(14),
              ),
              child: Icon(icon, color: HydroColors.oceanTeal, size: 22),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    value,
                    style: Theme.of(
                      context,
                    ).textTheme.headlineSmall?.copyWith(fontSize: 23),
                  ),
                  Text(
                    label,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
              ),
            ),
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
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            gradient: const LinearGradient(
              colors: [HydroColors.deepNavy, HydroColors.oceanTeal],
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
            ),
            borderRadius: BorderRadius.circular(24),
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      AppStrings.captureEyebrow,
                      style: Theme.of(context).textTheme.labelMedium?.copyWith(
                        color: HydroColors.mintTeal,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 1,
                      ),
                    ),
                    const SizedBox(height: 7),
                    Text(
                      AppStrings.captureTitle,
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(color: HydroColors.white, fontSize: 22),
                    ),
                    const SizedBox(height: 7),
                    Text(
                      AppStrings.captureInstructions,
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: HydroColors.white.withValues(alpha: .9),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 10),
              const Icon(
                Icons.document_scanner_outlined,
                color: HydroColors.mintTeal,
                size: 48,
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        _buildModelSelector(),
        const SizedBox(height: 10),
        _buildScanAction(
          label: AppStrings.takePhoto,
          icon: Icons.camera_alt_outlined,
          primary: true,
          onPressed: _isProcessing ? null : _takePhotoForSelectedModel,
        ),
        const SizedBox(height: 8),
        _buildScanAction(
          label: _sentImage == null
              ? AppStrings.gallery
              : AppStrings.replaceImage,
          icon: Icons.photo_library_outlined,
          onPressed: _isProcessing ? null : _selectGalleryForSelectedModel,
        ),
        const SizedBox(height: 8),
        _buildScanAction(
          label: AppStrings.compareAll,
          icon: Icons.compare_arrows_rounded,
          onPressed: _isProcessing ? null : _compareAllModels,
          accent: HydroColors.coral,
        ),
        if (_isProcessing) ...[
          const SizedBox(height: 12),
          if (_isSendingRequest)
            HydroDropLoader(label: AppStrings.sending)
          else
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Row(
                  children: [
                    const SizedBox(
                      width: 20,
                      height: 20,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    ),
                    const SizedBox(width: 12),
                    Expanded(child: Text(_processingMessage)),
                  ],
                ),
              ),
            ),
        ],
        if (_sentImage != null) ...[
          const SizedBox(height: 16),
          _buildSentImage(),
          const SizedBox(height: 10),
          if (_recognitionError != null) _buildRecognitionError(),
          if (_isComparing)
            _buildComparison()
          else if (_results.isNotEmpty)
            _buildPredictionCard(_results.first),
          if (_isEditingCorrection) ...[
            const SizedBox(height: 10),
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

  Widget _buildScanAction({
    required String label,
    required IconData icon,
    required VoidCallback? onPressed,
    bool primary = false,
    Color? accent,
  }) {
    final reduceMotion = MediaQuery.disableAnimationsOf(context);
    final activeColor = accent ?? HydroColors.oceanTeal;
    final foreground = primary ? HydroColors.white : HydroColors.deepNavy;
    return Opacity(
      opacity: onPressed == null ? .55 : 1,
      child: Material(
        color: Colors.transparent,
        borderRadius: BorderRadius.circular(20),
        child: InkWell(
          onTap: onPressed,
          borderRadius: BorderRadius.circular(20),
          child: AnimatedContainer(
            duration: reduceMotion
                ? Duration.zero
                : const Duration(milliseconds: 160),
            constraints: const BoxConstraints(minHeight: 58),
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
            decoration: BoxDecoration(
              gradient: primary
                  ? const LinearGradient(
                      colors: [HydroColors.oceanTeal, HydroColors.deepNavy],
                    )
                  : null,
              color: primary ? null : HydroColors.white.withValues(alpha: .58),
              borderRadius: BorderRadius.circular(20),
              border: Border.all(
                color: primary ? HydroColors.mintTeal : activeColor,
                width: primary ? 1.4 : 1.2,
              ),
            ),
            child: Row(
              children: [
                Icon(icon, color: primary ? HydroColors.white : activeColor),
                const SizedBox(width: 11),
                Container(
                  width: 1,
                  height: 29,
                  color: primary
                      ? HydroColors.white.withValues(alpha: .45)
                      : HydroColors.aquaBlue.withValues(alpha: .8),
                ),
                const SizedBox(width: 11),
                Expanded(
                  child: Text(
                    label,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      color: foreground,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
                if (primary) ...[
                  const SizedBox(width: 6),
                  const Icon(
                    Icons.arrow_forward_rounded,
                    color: HydroColors.coral,
                    size: 27,
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildHistoryPage(int correct, int verified) {
    return ListView(
      key: const ValueKey('history-page'),
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
      children: [
        HydroWaveHero(
          height: 142,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                AppStrings.history.toUpperCase(),
                style: Theme.of(context).textTheme.labelMedium?.copyWith(
                  color: HydroColors.mintTeal,
                  fontWeight: FontWeight.w800,
                  letterSpacing: 1.1,
                ),
              ),
              const SizedBox(height: 9),
              Text(
                AppStrings.history,
                style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                  color: HydroColors.white,
                  fontSize: 26,
                ),
              ),
              const SizedBox(height: 3),
              Text(
                AppStrings.historyLocalNotice,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                  color: HydroColors.white.withValues(alpha: .88),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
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
    return Container(
      decoration: BoxDecoration(
        color: HydroColors.white,
        borderRadius: BorderRadius.circular(24),
        border: Border.all(color: HydroColors.aquaBlue.withValues(alpha: .6)),
        boxShadow: [
          BoxShadow(
            color: HydroColors.deepNavy.withValues(alpha: .06),
            blurRadius: 14,
            offset: const Offset(0, 5),
          ),
        ],
      ),
      child: Padding(
        padding: const EdgeInsets.fromLTRB(14, 14, 14, 13),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  width: 44,
                  height: 44,
                  decoration: BoxDecoration(
                    color: HydroColors.softAqua,
                    borderRadius: BorderRadius.circular(14),
                  ),
                  child: const Icon(
                    Icons.center_focus_strong_rounded,
                    color: HydroColors.oceanTeal,
                  ),
                ),
                const SizedBox(width: 11),
                Expanded(
                  child: Text(
                    AppStrings.model,
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                ),
                IconButton(
                  tooltip: AppStrings.modelIdentifier,
                  onPressed: _loadModels,
                  icon: const Icon(Icons.refresh_rounded),
                  visualDensity: VisualDensity.compact,
                ),
              ],
            ),
            const SizedBox(height: 10),
            if (_isLoadingModels)
              const LinearProgressIndicator(minHeight: 3)
            else if (_modelsError != null)
              _modelCatalogMessage(_modelsError!, retry: true)
            else if (_models.isEmpty)
              _modelCatalogMessage(AppStrings.emptyModels)
            else
              Column(
                children: [
                  for (final model in _models) ...[
                    if (model != _models.first) const SizedBox(height: 7),
                    _modelChoiceCard(model),
                  ],
                ],
              ),
          ],
        ),
      ),
    );
  }

  Widget _modelCatalogMessage(String message, {bool retry = false}) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: HydroColors.softAqua,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Row(
        children: [
          const Icon(Icons.info_outline_rounded, color: HydroColors.oceanTeal),
          const SizedBox(width: 9),
          Expanded(child: Text(message)),
          if (retry)
            IconButton(
              tooltip: AppStrings.retry,
              onPressed: _loadModels,
              icon: const Icon(Icons.refresh_rounded),
            ),
        ],
      ),
    );
  }

  Widget _modelChoiceCard(ModelOption model) {
    final selected = model.id == _selectedModel?.id;
    final reduceMotion = MediaQuery.disableAnimationsOf(context);
    return Semantics(
      button: true,
      selected: selected,
      label: '${model.name}, ${model.id}',
      child: Material(
        color: Colors.transparent,
        borderRadius: BorderRadius.circular(17),
        child: InkWell(
          onTap: () => setState(() => _selectedModel = model),
          borderRadius: BorderRadius.circular(17),
          child: AnimatedContainer(
            duration: reduceMotion
                ? Duration.zero
                : const Duration(milliseconds: 180),
            padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 10),
            decoration: BoxDecoration(
              color: selected ? HydroColors.softAqua : const Color(0xFFF9FCFD),
              borderRadius: BorderRadius.circular(17),
              border: Border.all(
                color: selected ? HydroColors.oceanTeal : HydroColors.softAqua,
                width: selected ? 1.5 : 1,
              ),
            ),
            child: Row(
              children: [
                Container(
                  width: 38,
                  height: 38,
                  decoration: BoxDecoration(
                    color: selected
                        ? HydroColors.mintTeal.withValues(alpha: .32)
                        : HydroColors.softAqua,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Icon(
                    model.architecture?.toLowerCase().contains('cnn') == true
                        ? Icons.memory_rounded
                        : Icons.hub_outlined,
                    color: HydroColors.oceanTeal,
                    size: 21,
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        model.name,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: Theme.of(context).textTheme.titleSmall?.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        '${AppStrings.modelIdentifier}: ${model.id}',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: Theme.of(
                          context,
                        ).textTheme.bodySmall?.copyWith(fontSize: 10.5),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 6),
                AnimatedSwitcher(
                  duration: reduceMotion
                      ? Duration.zero
                      : const Duration(milliseconds: 160),
                  child: selected
                      ? const Icon(
                          Icons.check_circle_rounded,
                          key: ValueKey('selected'),
                          color: HydroColors.oceanTeal,
                        )
                      : const Icon(
                          Icons.radio_button_unchecked,
                          key: ValueKey('unselected'),
                          color: HydroColors.aquaBlue,
                        ),
                ),
              ],
            ),
          ),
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
                style: Theme.of(context).textTheme.titleMedium,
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
        Container(
          padding: const EdgeInsets.all(6),
          decoration: BoxDecoration(
            color: HydroColors.white,
            borderRadius: BorderRadius.circular(22),
            border: Border.all(
              color: HydroColors.aquaBlue.withValues(alpha: .6),
            ),
            boxShadow: [
              BoxShadow(
                color: HydroColors.deepNavy.withValues(alpha: .07),
                blurRadius: 12,
                offset: const Offset(0, 5),
              ),
            ],
          ),
          child: SizedBox(
            height: 188,
            width: double.infinity,
            child: HydroScanningOverlay(
              scanning: _isSendingRequest,
              child: ColoredBox(
                color: HydroColors.deepNavy,
                child: Image.memory(
                  _sentImage!,
                  width: double.infinity,
                  height: double.infinity,
                  fit: BoxFit.contain,
                  errorBuilder: (_, _, _) => const Center(
                    child: Icon(
                      Icons.broken_image_outlined,
                      color: HydroColors.white,
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildPredictionCard(PredictionResult result) {
    final actualValue = _actualController.text.trim();
    final isVerified = actualValue.isNotEmpty;
    final isCorrect = isVerified && result.text == actualValue;
    return Container(
      decoration: BoxDecoration(
        color: HydroColors.white,
        borderRadius: BorderRadius.circular(26),
        border: Border.all(color: HydroColors.aquaBlue.withValues(alpha: .55)),
        boxShadow: [
          BoxShadow(
            color: HydroColors.deepNavy.withValues(alpha: .08),
            blurRadius: 15,
            offset: const Offset(0, 6),
          ),
        ],
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  width: 38,
                  height: 38,
                  decoration: BoxDecoration(
                    color: HydroColors.softAqua,
                    borderRadius: BorderRadius.circular(13),
                  ),
                  child: const Icon(
                    Icons.water_drop_outlined,
                    color: HydroColors.oceanTeal,
                  ),
                ),
                const SizedBox(width: 9),
                Expanded(
                  child: Text(
                    AppStrings.result,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(
                      context,
                    ).textTheme.titleLarge?.copyWith(fontSize: 21),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            _statusPill(
              isVerified
                  ? (isCorrect ? AppStrings.correct : AppStrings.incorrect)
                  : AppStrings.awaitingVerification,
              positive: isVerified && isCorrect,
            ),
            const SizedBox(height: 16),
            HydroMeterDisplay(reading: result.text),
            const SizedBox(height: 15),
            if (result.text.length != 5 && result.text.length != 6)
              _lengthWarning(),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                _passportMetadata(
                  icon: Icons.hub_outlined,
                  label: AppStrings.modelName,
                  value: result.model.name,
                ),
                if (result.durationMs != null)
                  _passportMetadata(
                    icon: Icons.timer_outlined,
                    label: AppStrings.duration,
                    value: result.durationMs! >= 1000
                        ? AppStrings.secondsLabel(result.durationMs! / 1000)
                        : AppStrings.millisecondsLabel(result.durationMs!),
                  ),
                if (result.confidence != null)
                  _passportMetadata(
                    icon: Icons.equalizer_rounded,
                    label: AppStrings.confidence,
                    value: AppStrings.percentageLabel(result.confidence! * 100),
                  ),
              ],
            ),
            if (result.confidence != null) ...[
              const SizedBox(height: 7),
              Text(
                AppStrings.scoreDisclaimer,
                style: Theme.of(
                  context,
                ).textTheme.bodySmall?.copyWith(fontSize: 11),
              ),
            ],
            const Divider(height: 24),
            Text(
              AppStrings.verifiedReading,
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 5),
            Text(
              isVerified
                  ? '${AppStrings.actualValueColumn}: $actualValue'
                  : AppStrings.awaitingVerification,
              style: Theme.of(context).textTheme.bodySmall,
            ),
            if (isVerified) ...[const SizedBox(height: 5), _verdict(isCorrect)],
            const SizedBox(height: 13),
            Row(
              children: [
                Expanded(
                  child: FilledButton.icon(
                    onPressed: () => _confirmReading(result.text),
                    icon: const Icon(Icons.verified_outlined),
                    label: Text(
                      AppStrings.confirmReading,
                      maxLines: 2,
                      textAlign: TextAlign.center,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: _beginCorrection,
                    style: OutlinedButton.styleFrom(
                      foregroundColor: HydroColors.coral,
                      side: const BorderSide(color: HydroColors.coral),
                    ),
                    icon: const Icon(Icons.edit_outlined),
                    label: Text(
                      AppStrings.correctReading,
                      maxLines: 2,
                      textAlign: TextAlign.center,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _passportMetadata({
    required IconData icon,
    required String label,
    required String value,
  }) {
    return ConstrainedBox(
      constraints: const BoxConstraints(minWidth: 105, maxWidth: 220),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
        decoration: BoxDecoration(
          color: HydroColors.softAqua,
          borderRadius: BorderRadius.circular(15),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 20, color: HydroColors.oceanTeal),
            const SizedBox(width: 7),
            Flexible(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    label,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(context).textTheme.labelSmall,
                  ),
                  Text(
                    value,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(context).textTheme.labelLarge?.copyWith(
                      color: HydroColors.deepNavy,
                      fontWeight: FontWeight.w800,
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
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: HydroColors.white,
        borderRadius: BorderRadius.circular(22),
        border: Border.all(color: HydroColors.coral.withValues(alpha: .62)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            AppStrings.actualValue,
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: 4),
          Text(
            AppStrings.actualValueHint,
            style: Theme.of(context).textTheme.bodySmall,
          ),
          const SizedBox(height: 11),
          Row(
            children: [
              for (
                var index = 0;
                index < _digitCorrectionControllers.length;
                index++
              ) ...[
                if (index > 0) const SizedBox(width: 6),
                Expanded(
                  child: TextField(
                    controller: _digitCorrectionControllers[index],
                    focusNode: _digitCorrectionFocusNodes[index],
                    textAlign: TextAlign.center,
                    keyboardType: TextInputType.number,
                    textInputAction:
                        index == _digitCorrectionControllers.length - 1
                        ? TextInputAction.done
                        : TextInputAction.next,
                    inputFormatters: [
                      FilteringTextInputFormatter.digitsOnly,
                      LengthLimitingTextInputFormatter(1),
                    ],
                    onChanged: (value) =>
                        _onCorrectionDigitChanged(index, value),
                    decoration: InputDecoration(
                      counterText: '',
                      filled: true,
                      fillColor: HydroColors.softAqua,
                      contentPadding: const EdgeInsets.symmetric(vertical: 11),
                      enabledBorder: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(13),
                        borderSide: const BorderSide(
                          color: HydroColors.aquaBlue,
                        ),
                      ),
                      focusedBorder: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(13),
                        borderSide: const BorderSide(
                          color: HydroColors.coral,
                          width: 2,
                        ),
                      ),
                    ),
                  ),
                ),
              ],
            ],
          ),
        ],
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
              child: Column(
                children: [
                  Container(
                    width: 56,
                    height: 56,
                    decoration: BoxDecoration(
                      color: HydroColors.softAqua,
                      borderRadius: BorderRadius.circular(18),
                    ),
                    child: const Icon(
                      Icons.water_drop_outlined,
                      color: HydroColors.oceanTeal,
                      size: 28,
                    ),
                  ),
                  const SizedBox(height: 11),
                  Text(AppStrings.noHistory),
                  const SizedBox(height: 12),
                  FilledButton.icon(
                    onPressed: () => setState(() => _selectedTab = 1),
                    icon: const Icon(Icons.center_focus_strong_rounded),
                    label: Text(AppStrings.startScan),
                  ),
                ],
              ),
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
    return Material(
      color: HydroColors.white,
      borderRadius: BorderRadius.circular(21),
      child: InkWell(
        onTap: () => _showHistoryDetails(entry),
        borderRadius: BorderRadius.circular(21),
        child: Container(
          margin: const EdgeInsets.only(bottom: 10),
          padding: const EdgeInsets.all(11),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(21),
            border: Border.all(
              color: HydroColors.aquaBlue.withValues(alpha: .5),
            ),
            boxShadow: [
              BoxShadow(
                color: HydroColors.deepNavy.withValues(alpha: .045),
                blurRadius: 10,
                offset: const Offset(0, 3),
              ),
            ],
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              ClipRRect(
                borderRadius: BorderRadius.circular(15),
                child: _historyThumbnail(entry),
              ),
              const SizedBox(width: 11),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: _readingText(
                            entry.prediction.text,
                            entry.actualValue,
                            fontSize: 23,
                          ),
                        ),
                        _statusPill(
                          entry.isVerified
                              ? (entry.isCorrect
                                    ? AppStrings.correct
                                    : AppStrings.incorrect)
                              : AppStrings.notVerified,
                          positive: entry.isVerified && entry.isCorrect,
                        ),
                      ],
                    ),
                    const SizedBox(height: 3),
                    Text(
                      _formatTimestamp(entry.createdAt),
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                    const SizedBox(height: 3),
                    Text(
                      entry.prediction.model.name,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    if (entry.isVerified &&
                        entry.actualValue != entry.prediction.text) ...[
                      const SizedBox(height: 3),
                      Text(
                        '${AppStrings.actualValueColumn}: ${entry.actualValue}',
                        style: Theme.of(context).textTheme.bodySmall?.copyWith(
                          color: HydroColors.coral,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ],
                    if (entry.prediction.durationMs != null) ...[
                      const SizedBox(height: 4),
                      Row(
                        children: [
                          const Icon(
                            Icons.timer_outlined,
                            size: 14,
                            color: HydroColors.oceanTeal,
                          ),
                          const SizedBox(width: 4),
                          Text(
                            AppStrings.millisecondsLabel(
                              entry.prediction.durationMs!,
                            ),
                            style: Theme.of(context).textTheme.bodySmall,
                          ),
                        ],
                      ),
                    ],
                  ],
                ),
              ),
              const SizedBox(width: 2),
              const Icon(
                Icons.chevron_right_rounded,
                color: HydroColors.oceanTeal,
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _historyThumbnail(HistoryEntry entry) {
    try {
      final bytes = base64Decode(entry.thumbnail);
      return Image.memory(
        bytes,
        width: 76,
        height: 78,
        fit: BoxFit.cover,
        errorBuilder: (_, _, _) => _thumbnailUnavailable(),
      );
    } on FormatException {
      return _thumbnailUnavailable();
    }
  }

  Widget _thumbnailUnavailable() => const SizedBox(
    width: 76,
    height: 78,
    child: ColoredBox(
      color: HydroColors.softAqua,
      child: Icon(
        Icons.image_not_supported_outlined,
        color: HydroColors.inkMuted,
      ),
    ),
  );

  Future<void> _showHistoryDetails(HistoryEntry entry) async {
    await showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
        title: Text(AppStrings.result),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              ClipRRect(
                borderRadius: BorderRadius.circular(16),
                child: _historyThumbnail(entry),
              ),
              const SizedBox(height: 13),
              HydroMeterDisplay(reading: entry.prediction.text),
              const SizedBox(height: 12),
              _metadataLine(AppStrings.modelName, entry.prediction.model.name),
              _metadataLine(
                AppStrings.duration,
                entry.prediction.durationMs == null
                    ? AppStrings.notAvailable
                    : AppStrings.millisecondsLabel(
                        entry.prediction.durationMs!,
                      ),
              ),
              _metadataLine(
                AppStrings.history,
                _formatTimestamp(entry.createdAt),
              ),
              if (entry.isVerified)
                _metadataLine(AppStrings.actualValueColumn, entry.actualValue),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: Text(AppStrings.close),
          ),
        ],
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
