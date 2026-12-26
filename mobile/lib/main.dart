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
import 'home_activity.dart';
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
  Uint8List? _sourceImageBytes;
  String? _sourceImagePath;
  bool _showBrandSplash = true;
  bool _isLoadingModels = true;
  bool _isProcessing = false;
  bool _isSendingRequest = false;
  bool _isComparing = false;
  bool _isEditingCorrection = false;
  int _selectedTab = 0;
  String _historySearch = '';
  String _historyFilter = 'all';
  String? _historyModelFilter;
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
        _sourceImageBytes = null;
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
      if (mounted) setState(() => _sourceImageBytes = originalBytes);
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
    if (_sentImage != null) {
      setState(() {
        _isProcessing = true;
        _isComparing = true;
        _recognitionError = null;
        _comparisonFailures = {};
      });
      await _runPrediction(_sentImage!, _models, compare: true);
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
      final sourceThumb = _makeThumbnail(_sourceImageBytes ?? imageBytes);
      final actualValue = _actualController.text.trim();
      final entries = predictions
          .map(
            (prediction) => HistoryEntry(
              id: '${DateTime.now().microsecondsSinceEpoch}_${prediction.model.id}',
              createdAt: DateTime.now(),
              thumbnail: base64Encode(thumb),
              sourceThumbnail: base64Encode(sourceThumb),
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
    final reduceMotion = MediaQuery.disableAnimationsOf(context);
    final compactHeader = MediaQuery.sizeOf(context).width < 390;
    final homeWaterOffset = (MediaQuery.sizeOf(context).height * .08)
        .clamp(48.0, 72.0)
        .toDouble();
    return Stack(
      children: [
        Positioned.fill(
          child: HydroCrystalBackdrop(
            ribbonVerticalOffset: _selectedTab == 0 ? homeWaterOffset : 0,
          ),
        ),
        Scaffold(
          backgroundColor: Colors.transparent,
          appBar: AppBar(
            backgroundColor: Colors.transparent,
            title: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                HydroWaterDropMark(size: compactHeader ? 28 : 32),
                SizedBox(width: compactHeader ? 5 : 7),
                Text(
                  AppStrings.appTitle,
                  style: TextStyle(
                    fontWeight: FontWeight.w800,
                    fontSize: compactHeader ? 17 : 20,
                  ),
                ),
              ],
            ),
            actions: [
              _buildLanguageSwitcher(compact: compactHeader),
              SizedBox(width: compactHeader ? 0 : 4),
              IconButton(
                onPressed: _showSettings,
                tooltip: AppStrings.settings,
                icon: const Icon(Icons.settings_outlined),
                visualDensity: compactHeader
                    ? VisualDensity.compact
                    : VisualDensity.standard,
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
                  2 => _buildHistoryPage(),
                  _ => _buildArenaPage(),
                },
              ),
            ),
          ),
          bottomNavigationBar: _buildFloatingNavigation(),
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

  Widget _buildFloatingNavigation() {
    return SafeArea(
      top: false,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(12, 4, 12, 8),
        child: Container(
          height: 68,
          padding: const EdgeInsets.all(5),
          decoration: BoxDecoration(
            color: HydroColors.white.withValues(alpha: .78),
            borderRadius: BorderRadius.circular(28),
            border: Border.all(color: HydroColors.white, width: 1.4),
            boxShadow: [
              BoxShadow(
                color: HydroColors.primaryBlue.withValues(alpha: .12),
                blurRadius: 18,
                offset: const Offset(0, 5),
              ),
            ],
          ),
          child: Row(
            children: [
              _navigationItem(0, Icons.home_outlined, AppStrings.home),
              _navigationItem(1, Icons.center_focus_weak, AppStrings.scan),
              _navigationItem(2, Icons.history_rounded, AppStrings.history),
              _navigationItem(3, Icons.emoji_events_outlined, AppStrings.arena),
            ],
          ),
        ),
      ),
    );
  }

  Widget _navigationItem(int index, IconData icon, String label) {
    final selected = _selectedTab == index;
    final reduceMotion = MediaQuery.disableAnimationsOf(context);
    return Expanded(
      child: Semantics(
        button: true,
        selected: selected,
        label: label,
        child: Material(
          color: Colors.transparent,
          borderRadius: BorderRadius.circular(23),
          child: InkWell(
            borderRadius: BorderRadius.circular(23),
            onTap: () => setState(() => _selectedTab = index),
            child: AnimatedContainer(
              duration: reduceMotion
                  ? Duration.zero
                  : const Duration(milliseconds: 220),
              padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 5),
              decoration: BoxDecoration(
                color: selected ? HydroColors.crystalAqua : Colors.transparent,
                borderRadius: BorderRadius.circular(23),
              ),
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(
                    icon,
                    size: 22,
                    color: selected
                        ? HydroColors.primaryBlue
                        : HydroColors.inkMuted,
                  ),
                  const SizedBox(height: 2),
                  Text(
                    label,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      color: selected
                          ? HydroColors.primaryBlue
                          : HydroColors.inkMuted,
                      fontSize: 11,
                      fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildLanguageSwitcher({bool compact = false}) {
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
                  constraints: BoxConstraints(
                    minWidth: compact ? 32 : 40,
                    minHeight: 32,
                  ),
                  alignment: Alignment.center,
                  padding: EdgeInsets.symmetric(horizontal: compact ? 5 : 9),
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
                      fontSize: compact ? 11 : 12,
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
    final latest = _history.isEmpty ? null : _history.first;
    return LayoutBuilder(
      builder: (context, constraints) {
        // Let the hero use some of the otherwise unused viewport height. This
        // moves the scan orb, consumption cards, and latest reading together,
        // while retaining a scrollable layout on shorter phones.
        final compositionShift = (constraints.maxHeight * .1)
            .clamp(48.0, 72.0)
            .toDouble();
        final heroHeight =
            (constraints.maxHeight * .4).clamp(280.0, 310.0).toDouble() +
            compositionShift;
        final weeklyResults = weeklyReadingActivity(
          _history,
          through: DateTime.now(),
        );
        final weeklyReviewed = weeklyReadingActivity(
          _history,
          through: DateTime.now(),
          verifiedOnly: true,
        );
        return ListView(
          key: const ValueKey('home-page'),
          padding: const EdgeInsets.fromLTRB(14, 8, 14, 18),
          children: [
            HydroWaveHero(
              height: heroHeight,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  _buildHomeHero(),
                  SizedBox(height: compositionShift),
                  _buildHomeScanAction(),
                ],
              ),
            ),
            if (_modelsError != null) ...[
              const SizedBox(height: 8),
              _glassCard(
                child: Padding(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 10,
                    vertical: 6,
                  ),
                  child: Row(
                    children: [
                      const Icon(
                        Icons.cloud_off_outlined,
                        color: HydroColors.oceanTeal,
                        size: 19,
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          _modelsError!,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      ),
                      IconButton(
                        tooltip: AppStrings.retry,
                        visualDensity: VisualDensity.compact,
                        onPressed: _loadModels,
                        icon: const Icon(
                          Icons.refresh_rounded,
                          color: HydroColors.primaryBlue,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: _activityCard(
                    icon: Icons.water_drop_outlined,
                    title: AppStrings.weeklyResults,
                    values: weeklyResults,
                    countLabel: AppStrings.savedResultsCount,
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: _activityCard(
                    icon: Icons.verified_outlined,
                    title: AppStrings.weeklyReviewed,
                    values: weeklyReviewed,
                    countLabel: AppStrings.reviewedResultsCount,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            _buildLatestReadingCard(latest),
          ],
        );
      },
    );
  }

  Widget _buildArenaPage() {
    final first = _results.isEmpty ? null : _results.first;
    return ListView(
      key: const ValueKey('arena-page'),
      padding: const EdgeInsets.fromLTRB(14, 4, 14, 20),
      children: [
        HydroWaveHero(
          height: 96,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                AppStrings.arenaTitle,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: Theme.of(
                  context,
                ).textTheme.headlineMedium?.copyWith(fontSize: 30),
              ),
              const SizedBox(height: 4),
              HydroFlowSineWave(width: 150, height: 16),
              const SizedBox(height: 3),
              Text(
                AppStrings.arenaSubtitle,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: Theme.of(context).textTheme.bodyMedium,
              ),
            ],
          ),
        ),
        const SizedBox(height: 8),
        _arenaSelectedImage(first),
        const SizedBox(height: 8),
        if (_models.isEmpty)
          _modelCatalogMessage(
            _modelsError ?? AppStrings.emptyModels,
            retry: true,
          )
        else
          ..._models.map((model) {
            final result = _results
                .where((item) => item.model.id == model.id)
                .firstOrNull;
            final failure = _comparisonFailures[model];
            return Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: _arenaModelRow(model, result, failure),
            );
          }),
        const SizedBox(height: 4),
        FilledButton.icon(
          onPressed: _isProcessing
              ? null
              : _sentImage == null
              ? (_models.isEmpty
                    ? null
                    : () => _selectImage(ImageSource.gallery, models: _models))
              : _compareAllModels,
          icon: _isProcessing
              ? const SizedBox(
                  width: 18,
                  height: 18,
                  child: CircularProgressIndicator(
                    strokeWidth: 2,
                    color: HydroColors.white,
                  ),
                )
              : const Icon(Icons.balance_rounded),
          label: Text(
            _sentImage == null
                ? AppStrings.chooseForArena
                : AppStrings.compareAll,
          ),
          style: FilledButton.styleFrom(
            minimumSize: const Size.fromHeight(54),
            backgroundColor: HydroColors.primaryBlue,
            foregroundColor: HydroColors.white,
          ),
        ),
        if (_recognitionError != null) ...[
          const SizedBox(height: 8),
          _buildRecognitionError(),
        ],
      ],
    );
  }

  Widget _arenaSelectedImage(PredictionResult? result) {
    final previewBytes = _sentImage ?? _sourceImageBytes;
    final imageWidth = previewBytes == null ? 76.0 : 112.0;
    final imageHeight = previewBytes == null ? 70.0 : 105.0;
    return Container(
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: HydroColors.white.withValues(alpha: .88),
        borderRadius: BorderRadius.circular(22),
        border: Border.all(color: HydroColors.white, width: 1.4),
        boxShadow: [
          BoxShadow(
            color: HydroColors.primaryBlue.withValues(alpha: .07),
            blurRadius: 12,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Row(
        children: [
          ClipRRect(
            borderRadius: BorderRadius.circular(14),
            child: SizedBox(
              width: imageWidth,
              height: imageHeight,
              child: previewBytes == null
                  ? const ColoredBox(
                      color: HydroColors.crystalAqua,
                      child: Icon(
                        Icons.image_search_outlined,
                        color: HydroColors.primaryBlue,
                        size: 30,
                      ),
                    )
                  : Image.memory(
                      previewBytes,
                      fit: BoxFit.contain,
                      errorBuilder: (_, _, _) => const ColoredBox(
                        color: HydroColors.crystalAqua,
                        child: Icon(Icons.broken_image_outlined),
                      ),
                    ),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  AppStrings.chooseImage,
                  style: Theme.of(context).textTheme.bodySmall,
                ),
                const SizedBox(height: 6),
                if (result == null)
                  Text(
                    AppStrings.noImageInArena,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(context).textTheme.bodyMedium,
                  )
                else ...[
                  HydroMeterDisplay(reading: result.text, compact: true),
                  const SizedBox(height: 4),
                  Text(
                    '${AppStrings.prediction}: ${result.model.name}',
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _arenaModelRow(
    ModelOption model,
    PredictionResult? result,
    String? failure,
  ) {
    return Material(
      color: HydroColors.white.withValues(alpha: .92),
      borderRadius: BorderRadius.circular(21),
      child: InkWell(
        borderRadius: BorderRadius.circular(21),
        onTap: result == null ? null : () => _showPredictionDetails(result),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 10),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(21),
            border: Border.all(color: HydroColors.white, width: 1.3),
            boxShadow: [
              BoxShadow(
                color: HydroColors.primaryBlue.withValues(alpha: .055),
                blurRadius: 10,
                offset: const Offset(0, 3),
              ),
            ],
          ),
          child: Row(
            children: [
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(
                  color: HydroColors.crystalAqua,
                  borderRadius: BorderRadius.circular(14),
                ),
                child: Icon(_modelIcon(model), color: HydroColors.primaryBlue),
              ),
              const SizedBox(width: 9),
              Expanded(
                child: Text(
                  model.name,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: Theme.of(
                    context,
                  ).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w800),
                ),
              ),
              const SizedBox(width: 5),
              if (result != null)
                SizedBox(
                  width: 130,
                  child: HydroMeterDisplay(reading: result.text, compact: true),
                )
              else
                Expanded(
                  child: Text(
                    failure ?? AppStrings.readyToCompare,
                    textAlign: TextAlign.end,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(
                      color: failure == null
                          ? HydroColors.inkMuted
                          : HydroColors.coral,
                    ),
                  ),
                ),
              if (result != null)
                const Icon(
                  Icons.chevron_right_rounded,
                  color: HydroColors.primaryBlue,
                ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _showPredictionDetails(PredictionResult result) async {
    final rawText = result.modelOutput?['raw_text'];
    await showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      backgroundColor: HydroColors.pearlWhite,
      builder: (sheetContext) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 2, 20, 24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                result.model.name,
                style: Theme.of(sheetContext).textTheme.titleLarge,
              ),
              const SizedBox(height: 10),
              HydroMeterDisplay(reading: result.text),
              const SizedBox(height: 12),
              _metadataLine(
                AppStrings.duration,
                result.durationMs == null
                    ? AppStrings.notAvailable
                    : AppStrings.millisecondsLabel(result.durationMs!),
              ),
              if (result.confidence != null)
                _metadataLine(
                  AppStrings.confidence,
                  AppStrings.percentageLabel(result.confidence! * 100),
                ),
              if (result.scoreSemantics != null)
                Padding(
                  padding: const EdgeInsets.only(top: 4),
                  child: Text(
                    AppStrings.scoreDisclaimer,
                    style: Theme.of(sheetContext).textTheme.bodySmall,
                  ),
                ),
              if (rawText is String) _metadataLine('Raw model output', rawText),
              _metadataLine(AppStrings.modelIdentifier, result.model.id),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildHomeHero() {
    const sloganStyle = TextStyle(
      color: HydroColors.deepNavy,
      fontSize: 46,
      height: 1.02,
      fontWeight: FontWeight.w900,
      letterSpacing: -2.1,
    );
    return Padding(
      padding: const EdgeInsets.fromLTRB(1, 6, 1, 0),
      child: LayoutBuilder(
        builder: (context, constraints) {
          final waveWidth = (constraints.maxWidth * 0.46).clamp(165.0, 184.0);
          final waveIndent = (constraints.maxWidth * 0.025).clamp(5.0, 10.0);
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
                          style: TextStyle(color: HydroColors.primaryBlue),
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
    return Align(
      alignment: Alignment.center,
      child: HydroRippleScanButton(
        label: AppStrings.tapToScan,
        onTap: () => setState(() => _selectedTab = 1),
      ),
    );
  }

  Widget _activityCard({
    required IconData icon,
    required String title,
    required List<int> values,
    required String countLabel,
  }) {
    final count = values.fold<int>(0, (sum, value) => sum + value);
    return Container(
      constraints: const BoxConstraints(minHeight: 102),
      padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 10),
      decoration: BoxDecoration(
        color: HydroColors.white.withValues(alpha: .88),
        borderRadius: BorderRadius.circular(21),
        border: Border.all(color: HydroColors.white, width: 1.3),
        boxShadow: [
          BoxShadow(
            color: HydroColors.primaryBlue.withValues(alpha: .07),
            blurRadius: 12,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  title.toUpperCase(),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: Theme.of(context).textTheme.labelMedium?.copyWith(
                    color: HydroColors.inkMuted,
                    fontWeight: FontWeight.w800,
                    letterSpacing: .2,
                    fontSize: 10,
                  ),
                ),
              ),
              Icon(icon, color: HydroColors.primaryBlue, size: 19),
            ],
          ),
          const SizedBox(height: 5),
          Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Flexible(
                flex: 4,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      '$count',
                      maxLines: 1,
                      style: Theme.of(context).textTheme.titleLarge?.copyWith(
                        color: HydroColors.deepNavy,
                        fontWeight: FontWeight.w800,
                        height: 1,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      countLabel,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.labelSmall?.copyWith(
                        color: HydroColors.inkMuted,
                        fontSize: 9,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 4),
              Expanded(
                flex: 6,
                child: SizedBox(
                  height: 39,
                  child: HydroActivitySparkline(values: values),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildLatestReadingCard(HistoryEntry? entry) {
    return Material(
      color: HydroColors.white.withValues(alpha: .82),
      borderRadius: BorderRadius.circular(22),
      child: InkWell(
        borderRadius: BorderRadius.circular(22),
        onTap: entry == null ? null : () => _showHistoryDetails(entry),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 11),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(22),
            border: Border.all(color: HydroColors.white, width: 1.4),
            boxShadow: [
              BoxShadow(
                color: HydroColors.primaryBlue.withValues(alpha: .075),
                blurRadius: 13,
                offset: const Offset(0, 4),
              ),
            ],
          ),
          child: entry == null
              ? Row(
                  children: [
                    const Icon(
                      Icons.water_drop_outlined,
                      color: HydroColors.primaryBlue,
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            AppStrings.latestReading.toUpperCase(),
                            style: Theme.of(context).textTheme.labelMedium
                                ?.copyWith(
                                  color: HydroColors.inkMuted,
                                  fontWeight: FontWeight.w800,
                                  letterSpacing: .45,
                                ),
                          ),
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
                    Text(
                      AppStrings.latestReading.toUpperCase(),
                      maxLines: 1,
                      style: Theme.of(context).textTheme.labelMedium?.copyWith(
                        color: HydroColors.inkMuted,
                        fontWeight: FontWeight.w800,
                        letterSpacing: .45,
                      ),
                    ),
                    const SizedBox(height: 7),
                    Row(
                      children: [
                        ClipRRect(
                          borderRadius: BorderRadius.circular(12),
                          child: _historyThumbnail(
                            entry,
                            width: 84,
                            height: 58,
                          ),
                        ),
                        const SizedBox(width: 9),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Row(
                                children: [
                                  Expanded(
                                    child: _readingText(
                                      entry.prediction.text,
                                      entry.actualValue,
                                      fontSize: 25,
                                    ),
                                  ),
                                  const SizedBox(width: 4),
                                  _statusPill(
                                    _historyStatus(entry),
                                    positive:
                                        entry.isVerified && entry.isCorrect,
                                    compact: true,
                                  ),
                                ],
                              ),
                              const SizedBox(height: 1),
                              Text(
                                entry.prediction.model.name,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: Theme.of(context).textTheme.bodySmall
                                    ?.copyWith(fontWeight: FontWeight.w700),
                              ),
                              Text(
                                _formatTimestamp(entry.createdAt),
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: Theme.of(context).textTheme.labelSmall
                                    ?.copyWith(color: HydroColors.inkMuted),
                              ),
                              if (entry.isVerified &&
                                  entry.actualValue != entry.prediction.text)
                                Text(
                                  '${AppStrings.prediction}: ${entry.prediction.text}',
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: Theme.of(context).textTheme.labelSmall
                                      ?.copyWith(color: HydroColors.coral),
                                ),
                            ],
                          ),
                        ),
                        const SizedBox(width: 2),
                        const Icon(
                          Icons.chevron_right_rounded,
                          color: HydroColors.primaryBlue,
                          size: 21,
                        ),
                      ],
                    ),
                  ],
                ),
        ),
      ),
    );
  }

  Widget _statusPill(
    String label, {
    required bool positive,
    bool compact = false,
  }) {
    return Container(
      padding: EdgeInsets.symmetric(
        horizontal: compact ? 7 : 10,
        vertical: compact ? 3 : 6,
      ),
      decoration: BoxDecoration(
        color: positive
            ? HydroColors.mintTeal.withValues(alpha: .28)
            : HydroColors.coral.withValues(alpha: .16),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(
        label,
        maxLines: 1,
        overflow: TextOverflow.ellipsis,
        style: TextStyle(
          color: HydroColors.deepNavy,
          fontSize: compact ? 10 : 11,
          fontWeight: FontWeight.w700,
        ),
      ),
    );
  }

  Widget _buildScanPage() {
    return LayoutBuilder(
      builder: (context, constraints) {
        final idleLayout = _sentImage == null && !_isProcessing;
        final extraGap = idleLayout
            ? ((constraints.maxHeight - 554) / 3).clamp(0.0, 52.0).toDouble()
            : 0.0;
        return ListView(
          key: const ValueKey('scan-page'),
          padding: const EdgeInsets.fromLTRB(14, 8, 14, 20),
          children: [
            HydroWaveHero(
              height: 90,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    AppStrings.scan,
                    style: Theme.of(
                      context,
                    ).textTheme.headlineMedium?.copyWith(fontSize: 31),
                  ),
                  const SizedBox(height: 5),
                  HydroFlowSineWave(width: 146, height: 17),
                ],
              ),
            ),
            SizedBox(height: 16 + extraGap),
            _scanPreview(height: 270),
            SizedBox(height: 14 + extraGap),
            _selectedModelPill(),
            SizedBox(height: 14 + extraGap),
            _scanControls(),
            if (_isProcessing) ...[
              const SizedBox(height: 8),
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
      },
    );
  }

  Widget _scanPreview({double height = 260}) {
    return Container(
      height: height,
      decoration: BoxDecoration(
        color: HydroColors.white,
        borderRadius: BorderRadius.circular(27),
        border: Border.all(color: HydroColors.white, width: 2),
        boxShadow: [
          BoxShadow(
            color: HydroColors.primaryBlue.withValues(alpha: .12),
            blurRadius: 18,
            offset: const Offset(0, 7),
          ),
        ],
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(25),
        child: Stack(
          fit: StackFit.expand,
          children: [
            if (_sentImage != null)
              HydroScanningOverlay(
                scanning: true,
                child: Image.memory(
                  _sentImage!,
                  fit: BoxFit.contain,
                  errorBuilder: (_, _, _) => _scanEmptyState(),
                ),
              )
            else
              _scanEmptyState(),
            Positioned(
              top: 10,
              right: 10,
              child: IconButton.filledTonal(
                tooltip: AppStrings.compareAll,
                onPressed: _isProcessing || _models.isEmpty
                    ? null
                    : _compareAllModels,
                style: IconButton.styleFrom(
                  backgroundColor: HydroColors.white.withValues(alpha: .94),
                  foregroundColor: HydroColors.primaryBlue,
                ),
                icon: const Icon(Icons.grid_view_rounded),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _scanEmptyState() => HydroScanningOverlay(
    scanning: true,
    child: Container(
      decoration: const BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [HydroColors.pearlWhite, HydroColors.crystalAqua],
        ),
      ),
      child: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(
              Icons.water_drop_outlined,
              size: 42,
              color: HydroColors.primaryBlue,
            ),
            const SizedBox(height: 8),
            Text(
              AppStrings.chooseImage,
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 3),
            Text(
              AppStrings.captureTitle,
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ],
        ),
      ),
    ),
  );

  Widget _selectedModelPill() {
    final model = _selectedModel;
    final modelLabel =
        model?.name ??
        (_isLoadingModels ? AppStrings.loading : AppStrings.modelsUnavailable);
    return Material(
      color: HydroColors.white.withValues(alpha: .8),
      borderRadius: BorderRadius.circular(24),
      child: InkWell(
        borderRadius: BorderRadius.circular(24),
        onTap: _showModelPicker,
        child: Container(
          constraints: const BoxConstraints(minHeight: 56),
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(24),
            border: Border.all(color: HydroColors.white, width: 1.4),
            boxShadow: [
              BoxShadow(
                color: HydroColors.primaryBlue.withValues(alpha: .065),
                blurRadius: 10,
                offset: const Offset(0, 3),
              ),
            ],
          ),
          child: Row(
            children: [
              Container(
                width: 38,
                height: 38,
                decoration: BoxDecoration(
                  color: HydroColors.crystalAqua,
                  borderRadius: BorderRadius.circular(13),
                ),
                child: Icon(_modelIcon(model), color: HydroColors.primaryBlue),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      AppStrings.model,
                      maxLines: 1,
                      style: Theme.of(context).textTheme.labelSmall,
                    ),
                    Text(
                      modelLabel,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.titleSmall?.copyWith(
                        fontWeight: FontWeight.w800,
                        fontSize: 14,
                      ),
                    ),
                  ],
                ),
              ),
              const Icon(
                Icons.keyboard_arrow_down_rounded,
                color: HydroColors.deepNavy,
              ),
            ],
          ),
        ),
      ),
    );
  }

  IconData _modelIcon(ModelOption? model) {
    final architecture = model?.architecture?.toLowerCase() ?? '';
    if (architecture.contains('transform') || architecture.contains('vit')) {
      return Icons.hub_outlined;
    }
    if (architecture.contains('crnn') || architecture.contains('recurrent')) {
      return Icons.account_tree_outlined;
    }
    if (architecture.contains('wheel')) return Icons.lens_blur_outlined;
    if (architecture.contains('cnn')) return Icons.memory_rounded;
    return Icons.layers_outlined;
  }

  Future<void> _showModelPicker() async {
    await showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      backgroundColor: HydroColors.pearlWhite,
      builder: (sheetContext) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(18, 6, 18, 20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                AppStrings.chooseModel,
                style: Theme.of(sheetContext).textTheme.titleLarge,
              ),
              const SizedBox(height: 12),
              if (_modelsError != null)
                _modelCatalogMessage(_modelsError!, retry: true),
              if (_models.isEmpty)
                _modelCatalogMessage(AppStrings.emptyModels)
              else
                ..._models.map(
                  (model) => Padding(
                    padding: const EdgeInsets.only(bottom: 7),
                    child: _modelChoiceCard(
                      model,
                      onSelected: () => Navigator.of(sheetContext).pop(),
                    ),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _scanControls() {
    return Row(
      children: [
        Expanded(
          child: _roundScanControl(
            Icons.photo_library_outlined,
            AppStrings.gallery,
            _isProcessing ? null : _selectGalleryForSelectedModel,
          ),
        ),
        Expanded(
          child: _roundScanControl(
            Icons.camera_alt_rounded,
            AppStrings.takePhoto,
            _isProcessing ? null : _takePhotoForSelectedModel,
            primary: true,
          ),
        ),
        Expanded(
          child: _roundScanControl(
            Icons.crop_free_rounded,
            AppStrings.adjustCrop,
            _isProcessing || _sentImage == null ? null : _adjustCrop,
          ),
        ),
      ],
    );
  }

  Widget _roundScanControl(
    IconData icon,
    String label,
    VoidCallback? onTap, {
    bool primary = false,
  }) {
    final dimension = primary ? 68.0 : 58.0;
    return Semantics(
      button: true,
      enabled: onTap != null,
      label: label,
      child: Tooltip(
        message: label,
        child: Material(
          color: primary
              ? HydroColors.primaryBlue
              : HydroColors.white.withValues(alpha: .94),
          shape: const CircleBorder(),
          elevation: 2,
          shadowColor: HydroColors.primaryBlue.withValues(alpha: .13),
          child: IconButton(
            onPressed: onTap,
            constraints: BoxConstraints.tightFor(
              width: dimension,
              height: dimension,
            ),
            padding: EdgeInsets.zero,
            icon: Icon(
              icon,
              color: primary ? HydroColors.white : HydroColors.deepNavy,
            ),
            iconSize: primary ? 27 : 23,
            tooltip: label,
          ),
        ),
      ),
    );
  }

  Widget _buildHistoryPage() {
    final total = _history.length;
    final verified = _history.where((entry) => entry.isVerified).length;
    final rate = total == 0 ? 0.0 : verified / total;
    final modelOptions = <String, ModelOption>{
      for (final entry in _history)
        entry.prediction.model.id: entry.prediction.model,
    }.values.toList(growable: false);
    final grouped = <DateTime, List<HistoryEntry>>{};
    for (final entry in _filteredHistory) {
      grouped
          .putIfAbsent(DateUtils.dateOnly(entry.createdAt.toLocal()), () => [])
          .add(entry);
    }
    return ListView(
      key: const ValueKey('history-page'),
      padding: const EdgeInsets.fromLTRB(14, 4, 14, 20),
      children: [
        HydroWaveHero(
          height: 88,
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      AppStrings.history,
                      style: Theme.of(
                        context,
                      ).textTheme.headlineMedium?.copyWith(fontSize: 30),
                    ),
                    const SizedBox(height: 4),
                    HydroFlowSineWave(width: 142, height: 16),
                    const SizedBox(height: 3),
                  ],
                ),
              ),
              IconButton.filledTonal(
                onPressed: _exportCsv,
                tooltip: AppStrings.exportCsv,
                icon: const Icon(
                  Icons.file_download_outlined,
                  color: HydroColors.primaryBlue,
                ),
              ),
              PopupMenuButton<String>(
                tooltip: AppStrings.clearHistory,
                onSelected: (value) {
                  if (value == 'clear') _clearHistory();
                },
                itemBuilder: (context) => [
                  PopupMenuItem(
                    value: 'clear',
                    enabled: _history.isNotEmpty,
                    child: Text(AppStrings.clearHistory),
                  ),
                ],
                icon: const Icon(
                  Icons.more_vert_rounded,
                  color: HydroColors.deepNavy,
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 8),
        TextField(
          controller: _historySearchController,
          onChanged: (value) => setState(() => _historySearch = value),
          decoration: InputDecoration(
            hintText: AppStrings.searchHistory,
            prefixIcon: const Icon(
              Icons.search_rounded,
              color: HydroColors.primaryBlue,
            ),
            suffixIcon: _historySearch.isEmpty
                ? null
                : IconButton(
                    onPressed: () {
                      _historySearchController.clear();
                      setState(() => _historySearch = '');
                    },
                    icon: const Icon(Icons.close_rounded),
                  ),
            filled: true,
            fillColor: HydroColors.white.withValues(alpha: .93),
            contentPadding: const EdgeInsets.symmetric(vertical: 10),
          ),
        ),
        const SizedBox(height: 10),
        _historyFilterBar(),
        if (_historyFilter == 'model' && modelOptions.isNotEmpty) ...[
          const SizedBox(height: 8),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: [
                for (final model in modelOptions)
                  Padding(
                    padding: const EdgeInsets.only(right: 6),
                    child: ChoiceChip(
                      label: Text(
                        model.name,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                      selected: _historyModelFilter == model.id,
                      onSelected: (_) => setState(
                        () => _historyModelFilter =
                            _historyModelFilter == model.id ? null : model.id,
                      ),
                    ),
                  ),
              ],
            ),
          ),
        ],
        const SizedBox(height: 10),
        if (total > 0) _historyVerificationCard(verified, total, rate),
        const SizedBox(height: 14),
        if (total == 0)
          _historyEmptyState()
        else if (_filteredHistory.isEmpty)
          _glassCard(
            child: Padding(
              padding: const EdgeInsets.all(18),
              child: Text(AppStrings.noSearchResults),
            ),
          )
        else
          for (final group in grouped.entries) ...[
            Padding(
              padding: const EdgeInsets.fromLTRB(4, 9, 4, 7),
              child: Text(
                _historyDateLabel(group.key),
                style: Theme.of(
                  context,
                ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800),
              ),
            ),
            ...group.value.map(_buildHistoryEntry),
          ],
      ],
    );
  }

  Widget _historyFilterBar() {
    final filters = <(String, String)>[
      ('all', AppStrings.historyAll),
      ('confirmed', AppStrings.historyConfirmed),
      ('corrected', AppStrings.historyCorrected),
      ('model', AppStrings.historyByModel),
    ];
    final selectedIndex = filters.indexWhere(
      (filter) => filter.$1 == _historyFilter,
    );
    final reduceMotion = MediaQuery.disableAnimationsOf(context);
    return Container(
      height: 48,
      padding: const EdgeInsets.all(4),
      decoration: BoxDecoration(
        color: HydroColors.white.withValues(alpha: .8),
        borderRadius: BorderRadius.circular(24),
        border: Border.all(color: HydroColors.white, width: 1.2),
        boxShadow: [
          BoxShadow(
            color: HydroColors.primaryBlue.withValues(alpha: .07),
            blurRadius: 9,
            offset: const Offset(0, 3),
          ),
        ],
      ),
      child: LayoutBuilder(
        builder: (context, constraints) {
          final segmentWidth = constraints.maxWidth / filters.length;
          return Stack(
            children: [
              AnimatedPositioned(
                duration: reduceMotion
                    ? Duration.zero
                    : const Duration(milliseconds: 220),
                curve: Curves.easeOutCubic,
                left: segmentWidth * (selectedIndex < 0 ? 0 : selectedIndex),
                top: 0,
                bottom: 0,
                width: segmentWidth,
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    gradient: const LinearGradient(
                      colors: [
                        HydroColors.cyanHighlight,
                        HydroColors.primaryBlue,
                      ],
                    ),
                    borderRadius: BorderRadius.circular(20),
                    boxShadow: [
                      BoxShadow(
                        color: HydroColors.primaryBlue.withValues(alpha: .18),
                        blurRadius: 8,
                        offset: const Offset(0, 2),
                      ),
                    ],
                  ),
                ),
              ),
              Row(
                children: [
                  for (final filter in filters)
                    Expanded(
                      child: Semantics(
                        button: true,
                        selected: _historyFilter == filter.$1,
                        label: filter.$2,
                        child: InkWell(
                          borderRadius: BorderRadius.circular(20),
                          onTap: () => setState(() {
                            _historyFilter = filter.$1;
                            if (filter.$1 != 'model') {
                              _historyModelFilter = null;
                            }
                          }),
                          child: Center(
                            child: FittedBox(
                              fit: BoxFit.scaleDown,
                              child: Text(
                                filter.$2,
                                style: TextStyle(
                                  color: _historyFilter == filter.$1
                                      ? HydroColors.white
                                      : HydroColors.deepNavy,
                                  fontWeight: FontWeight.w700,
                                  fontSize: 12,
                                ),
                              ),
                            ),
                          ),
                        ),
                      ),
                    ),
                ],
              ),
            ],
          );
        },
      ),
    );
  }

  Widget _historyVerificationCard(int verified, int total, double rate) {
    return _glassCard(
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 15),
        child: Row(
          children: [
            TweenAnimationBuilder<double>(
              tween: Tween(begin: 0, end: rate),
              duration: MediaQuery.disableAnimationsOf(context)
                  ? Duration.zero
                  : const Duration(milliseconds: 600),
              curve: Curves.easeOutCubic,
              builder: (context, value, _) => SizedBox(
                width: 128,
                height: 128,
                child: Stack(
                  alignment: Alignment.center,
                  children: [
                    CustomPaint(
                      size: const Size.square(128),
                      painter: HydroVerificationDonutPainter(value: value),
                    ),
                    Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(
                          '${(value * 100).toStringAsFixed(1)}%',
                          style: Theme.of(context).textTheme.titleLarge
                              ?.copyWith(fontWeight: FontWeight.w900),
                        ),
                        SizedBox(
                          width: 90,
                          child: Text(
                            AppStrings.verificationRate,
                            maxLines: 2,
                            textAlign: TextAlign.center,
                            style: Theme.of(context).textTheme.labelSmall,
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(width: 16),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(
                        Icons.verified_outlined,
                        color: HydroColors.oceanTeal,
                      ),
                      const SizedBox(width: 6),
                      Expanded(
                        child: Text(
                          AppStrings.verifiedOf
                              .replaceAll('{verified}', '$verified')
                              .replaceAll('{total}', '$total'),
                          style: Theme.of(context).textTheme.titleMedium
                              ?.copyWith(fontWeight: FontWeight.w800),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _historyEmptyState() => _glassCard(
    child: Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        children: [
          const Icon(
            Icons.water_drop_outlined,
            color: HydroColors.primaryBlue,
            size: 36,
          ),
          const SizedBox(height: 9),
          Text(AppStrings.noHistory, textAlign: TextAlign.center),
          const SizedBox(height: 11),
          FilledButton.icon(
            onPressed: () => setState(() => _selectedTab = 1),
            icon: const Icon(Icons.center_focus_weak),
            label: Text(AppStrings.startScan),
          ),
        ],
      ),
    ),
  );

  Widget _glassCard({required Widget child}) => Container(
    decoration: BoxDecoration(
      color: HydroColors.white.withValues(alpha: .76),
      borderRadius: BorderRadius.circular(23),
      border: Border.all(color: HydroColors.white, width: 1.3),
      boxShadow: [
        BoxShadow(
          color: HydroColors.primaryBlue.withValues(alpha: .07),
          blurRadius: 12,
          offset: const Offset(0, 4),
        ),
      ],
    ),
    child: child,
  );

  String _historyDateLabel(DateTime date) {
    final today = DateUtils.dateOnly(DateTime.now());
    final day = DateUtils.dateOnly(date.toLocal());
    final label = day == today
        ? AppStrings.today
        : day == today.subtract(const Duration(days: 1))
        ? AppStrings.yesterday
        : AppStrings.earlier;
    const englishMonths = [
      'Jan',
      'Feb',
      'Mar',
      'Apr',
      'May',
      'Jun',
      'Jul',
      'Aug',
      'Sep',
      'Oct',
      'Nov',
      'Dec',
    ];
    const frenchMonths = [
      'janv.',
      'f\u00e9vr.',
      'mars',
      'avr.',
      'mai',
      'juin',
      'juil.',
      'ao\u00fbt.',
      'sept.',
      'oct.',
      'nov.',
      'd\u00e9c.',
    ];
    final month = AppStrings.languageCode == 'fr'
        ? frenchMonths[day.month - 1]
        : englishMonths[day.month - 1];
    final formattedDate = AppStrings.languageCode == 'fr'
        ? '${day.day} $month ${day.year}'
        : '$month ${day.day}, ${day.year}';
    return '$label \u2014 $formattedDate';
  }

  String _formatTimestamp(DateTime date) {
    final local = date.toLocal();
    final day = local.day.toString().padLeft(2, '0');
    final month = local.month.toString().padLeft(2, '0');
    final hour = local.hour.toString().padLeft(2, '0');
    final minute = local.minute.toString().padLeft(2, '0');
    return AppStrings.languageCode == 'fr'
        ? '$day/$month/${local.year} \u00b7 $hour:$minute'
        : '$month/$day/${local.year} \u00b7 $hour:$minute';
  }

  String _historyStatus(HistoryEntry entry) {
    if (!entry.isVerified) return AppStrings.notVerified;
    return entry.isCorrect
        ? AppStrings.confirmedStatus
        : AppStrings.correctedStatus;
  }

  List<HistoryEntry> get _filteredHistory {
    final query = _historySearch.trim().toLowerCase();
    return _history
        .where((entry) {
          final matchesQuery =
              query.isEmpty ||
              entry.prediction.text.toLowerCase().contains(query) ||
              entry.actualValue.toLowerCase().contains(query) ||
              entry.prediction.model.name.toLowerCase().contains(query) ||
              entry.prediction.model.id.toLowerCase().contains(query);
          final matchesStatus = switch (_historyFilter) {
            'confirmed' => entry.isVerified && entry.isCorrect,
            'corrected' => entry.isVerified && !entry.isCorrect,
            _ => true,
          };
          final matchesModel =
              _historyFilter != 'model' ||
              _historyModelFilter == null ||
              entry.prediction.model.id == _historyModelFilter;
          return matchesQuery && matchesStatus && matchesModel;
        })
        .toList(growable: false);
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

  Widget _modelChoiceCard(ModelOption model, {VoidCallback? onSelected}) {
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
          onTap: () {
            setState(() => _selectedModel = model);
            onSelected?.call();
          },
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
            if (_sourceImageBytes != null || _sentImage != null) ...[
              ClipRRect(
                borderRadius: BorderRadius.circular(19),
                child: SizedBox(
                  width: double.infinity,
                  height: 150,
                  child: HydroScanningOverlay(
                    scanning: true,
                    child: ColoredBox(
                      color: HydroColors.crystalAqua.withValues(alpha: .38),
                      child: Image.memory(
                        _sentImage ?? _sourceImageBytes!,
                        fit: BoxFit.contain,
                        errorBuilder: (_, _, _) => const Center(
                          child: Icon(Icons.broken_image_outlined),
                        ),
                      ),
                    ),
                  ),
                ),
              ),
              const SizedBox(height: 11),
            ],
            _statusPill(
              isVerified
                  ? (isCorrect
                        ? AppStrings.confirmedStatus
                        : AppStrings.correctedStatus)
                  : AppStrings.notVerified,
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
              AppStrings.humanVerification,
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
    final actualValue = _actualController.text.trim();
    final hasScores = _results.any((result) => result.confidence != null);
    return _glassCard(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              AppStrings.comparison,
              style: Theme.of(context).textTheme.titleLarge,
            ),
            if (hasDisagreement) ...[
              const SizedBox(height: 7),
              Text(
                AppStrings.disagreement,
                style: TextStyle(
                  color: Theme.of(context).colorScheme.error,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
            const SizedBox(height: 10),
            ..._results.map((result) {
              final differs = hasDisagreement && result.text != baseline;
              final statusColor = differs
                  ? HydroColors.coral
                  : HydroColors.oceanTeal;
              return Container(
                margin: const EdgeInsets.only(bottom: 9),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: HydroColors.white.withValues(alpha: .92),
                  borderRadius: BorderRadius.circular(19),
                  border: Border.all(
                    color: statusColor.withValues(alpha: differs ? .55 : .25),
                  ),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Container(
                          width: 36,
                          height: 36,
                          decoration: BoxDecoration(
                            color: HydroColors.crystalAqua,
                            borderRadius: BorderRadius.circular(12),
                          ),
                          child: Icon(
                            _modelIcon(result.model),
                            color: HydroColors.primaryBlue,
                            size: 20,
                          ),
                        ),
                        const SizedBox(width: 9),
                        Expanded(
                          child: Text(
                            result.model.name,
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                            style: Theme.of(context).textTheme.titleSmall
                                ?.copyWith(fontWeight: FontWeight.w800),
                          ),
                        ),
                        if (actualValue.isNotEmpty)
                          Icon(
                            result.text == actualValue
                                ? Icons.check_circle_outline_rounded
                                : Icons.info_outline_rounded,
                            color: result.text == actualValue
                                ? HydroColors.oceanTeal
                                : HydroColors.coral,
                          ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    HydroMeterDisplay(reading: result.text, compact: true),
                    const SizedBox(height: 8),
                    Wrap(
                      spacing: 6,
                      runSpacing: 6,
                      children: [
                        if (result.durationMs != null)
                          _comparisonMetric(
                            Icons.timer_outlined,
                            AppStrings.duration,
                            result.durationMs! >= 1000
                                ? AppStrings.secondsLabel(
                                    result.durationMs! / 1000,
                                  )
                                : AppStrings.millisecondsLabel(
                                    result.durationMs!,
                                  ),
                          ),
                        if (result.confidence != null)
                          Tooltip(
                            message: AppStrings.scoreDisclaimer,
                            child: _comparisonMetric(
                              Icons.equalizer_rounded,
                              AppStrings.confidence,
                              AppStrings.percentageLabel(
                                result.confidence! * 100,
                              ),
                            ),
                          ),
                        if (actualValue.isNotEmpty)
                          _comparisonMetric(
                            result.text == actualValue
                                ? Icons.verified_outlined
                                : Icons.edit_note_rounded,
                            AppStrings.verdict,
                            result.text == actualValue
                                ? AppStrings.correct
                                : AppStrings.incorrect,
                          ),
                      ],
                    ),
                  ],
                ),
              );
            }),
            ..._comparisonFailures.entries.map(
              (entry) => Container(
                margin: const EdgeInsets.only(bottom: 8),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: HydroColors.coral.withValues(alpha: .09),
                  borderRadius: BorderRadius.circular(17),
                  border: Border.all(
                    color: HydroColors.coral.withValues(alpha: .45),
                  ),
                ),
                child: Row(
                  children: [
                    const Icon(
                      Icons.error_outline_rounded,
                      color: HydroColors.coral,
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            entry.key.name,
                            style: Theme.of(context).textTheme.titleSmall
                                ?.copyWith(fontWeight: FontWeight.w700),
                          ),
                          Text(entry.value),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
            if (_comparisonFailures.isNotEmpty)
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton.icon(
                  onPressed: _isProcessing ? null : _retryPrediction,
                  icon: const Icon(Icons.refresh),
                  label: Text(AppStrings.retry),
                ),
              ),
            if (hasScores) ...[
              const SizedBox(height: 2),
              Text(
                AppStrings.scoreDisclaimer,
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
          ],
        ),
      ),
    );
  }

  Widget _comparisonMetric(IconData icon, String label, String value) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 6),
      decoration: BoxDecoration(
        color: HydroColors.softAqua,
        borderRadius: BorderRadius.circular(14),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 15, color: HydroColors.oceanTeal),
          const SizedBox(width: 5),
          Text(
            '$label: $value',
            style: Theme.of(context).textTheme.labelMedium?.copyWith(
              color: HydroColors.deepNavy,
              fontWeight: FontWeight.w600,
            ),
          ),
        ],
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

  Widget _buildHistoryEntry(HistoryEntry entry) {
    final status = _historyStatus(entry);
    final time = entry.createdAt.toLocal();
    final timeLabel =
        '${time.hour.toString().padLeft(2, '0')}:${time.minute.toString().padLeft(2, '0')}';
    final durationLabel = entry.prediction.durationMs == null
        ? null
        : entry.prediction.durationMs! >= 1000
        ? AppStrings.secondsLabel(entry.prediction.durationMs! / 1000)
        : AppStrings.millisecondsLabel(entry.prediction.durationMs!);
    return Material(
      color: HydroColors.white.withValues(alpha: .82),
      borderRadius: BorderRadius.circular(19),
      child: InkWell(
        onTap: () => _showHistoryDetails(entry),
        borderRadius: BorderRadius.circular(19),
        child: Container(
          margin: const EdgeInsets.only(bottom: 8),
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 9),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(19),
            border: Border.all(color: HydroColors.white, width: 1.2),
            boxShadow: [
              BoxShadow(
                color: HydroColors.primaryBlue.withValues(alpha: .055),
                blurRadius: 9,
                offset: const Offset(0, 3),
              ),
            ],
          ),
          child: Row(
            children: [
              ClipRRect(
                borderRadius: BorderRadius.circular(12),
                child: _historyThumbnail(entry),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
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
                        const Icon(
                          Icons.chevron_right_rounded,
                          color: HydroColors.oceanTeal,
                        ),
                      ],
                    ),
                    const SizedBox(height: 1),
                    Text(
                      entry.prediction.model.name,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: HydroColors.deepNavy,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Wrap(
                      alignment: WrapAlignment.spaceBetween,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      runSpacing: 4,
                      children: [
                        Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Text(
                              timeLabel,
                              style: Theme.of(context).textTheme.labelSmall,
                            ),
                            if (durationLabel != null) ...[
                              const SizedBox(width: 7),
                              const Icon(
                                Icons.timer_outlined,
                                size: 13,
                                color: HydroColors.oceanTeal,
                              ),
                              const SizedBox(width: 2),
                              Text(
                                durationLabel,
                                style: Theme.of(context).textTheme.labelSmall,
                              ),
                            ],
                          ],
                        ),
                        _statusPill(
                          status,
                          positive: entry.isVerified && entry.isCorrect,
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _historyThumbnail(
    HistoryEntry entry, {
    double width = 96,
    double height = 66,
  }) {
    try {
      final bytes = base64Decode(entry.thumbnail);
      return Image.memory(
        bytes,
        width: width,
        height: height,
        fit: BoxFit.contain,
        errorBuilder: (_, _, _) =>
            _thumbnailUnavailable(width: width, height: height),
      );
    } on FormatException {
      return _thumbnailUnavailable(width: width, height: height);
    }
  }

  Widget _thumbnailUnavailable({double width = 96, double height = 66}) =>
      SizedBox(
        width: width,
        height: height,
        child: const ColoredBox(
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
