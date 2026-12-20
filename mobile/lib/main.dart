import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:image/image.dart' as img;
import 'package:image_cropper/image_cropper.dart';
import 'package:image_picker/image_picker.dart';
import 'package:share_plus/share_plus.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'api_client.dart';
import 'app_strings.dart';
import 'models.dart';

void main() {
  runApp(const MeterReviewApp());
}

class MeterReviewApp extends StatelessWidget {
  const MeterReviewApp({super.key});

  @override
  Widget build(BuildContext context) {
    const accent = Color(0xFF087F8C);
    return MaterialApp(
      title: AppStrings.appTitle,
      debugShowCheckedModeBanner: false,
      locale: const Locale('fr'),
      theme: ThemeData(
        useMaterial3: true,
        colorScheme: ColorScheme.fromSeed(seedColor: accent),
        scaffoldBackgroundColor: const Color(0xFFF6F8F8),
        appBarTheme: const AppBarTheme(centerTitle: false),
        elevatedButtonTheme: ElevatedButtonThemeData(
          style: ElevatedButton.styleFrom(
            minimumSize: const Size.fromHeight(56),
            textStyle: const TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
        outlinedButtonTheme: OutlinedButtonThemeData(
          style: OutlinedButton.styleFrom(
            minimumSize: const Size.fromHeight(52),
            textStyle: const TextStyle(
              fontSize: 17,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
      ),
      home: const MeterReviewPage(),
    );
  }
}

class MeterReviewPage extends StatefulWidget {
  const MeterReviewPage({super.key});

  @override
  State<MeterReviewPage> createState() => _MeterReviewPageState();
}

class _MeterReviewPageState extends State<MeterReviewPage> {
  static const _apiAddressKey = 'api_address';
  static const _historyKey = 'reading_history';
  static const _defaultApiAddress = 'http://10.0.2.2:8000';

  final _picker = ImagePicker();
  final _cropper = ImageCropper();
  final _actualController = TextEditingController();
  final _history = <HistoryEntry>[];
  final _activeHistoryIds = <String>[];

  String _apiAddress = _defaultApiAddress;
  late ApiClient _apiClient = ApiClient(_apiAddress);
  List<ModelOption> _models = [];
  ModelOption? _selectedModel;
  List<PredictionResult> _results = [];
  Map<ModelOption, String> _comparisonFailures = {};
  Uint8List? _sentImage;
  bool _isLoadingModels = true;
  bool _isProcessing = false;
  bool _isComparing = false;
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
    _apiClient.close();
    super.dispose();
  }

  Future<void> _initialize() async {
    try {
      final preferences = await SharedPreferences.getInstance();
      _apiAddress = preferences.getString(_apiAddressKey) ?? _defaultApiAddress;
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
    if (_startupError != null && mounted) {
      _showMessage(_startupError!);
    }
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
    try {
      final picked = await _picker.pickImage(source: source);
      if (!mounted) return;
      if (picked == null) {
        setState(() => _isProcessing = false);
        return;
      }
      setState(() {
        _results = [];
        _comparisonFailures = {};
        _recognitionError = null;
        _sentImage = null;
        _isComparing = models != null;
        _activeHistoryIds.clear();
        _actualController.clear();
      });
      final cropped = await _cropper.cropImage(
        sourcePath: picked.path,
        compressFormat: ImageCompressFormat.jpg,
        uiSettings: [
          AndroidUiSettings(
            toolbarTitle: AppStrings.cropTitle,
            lockAspectRatio: false,
            hideBottomControls: false,
            activeControlsWidgetColor: Theme.of(context).colorScheme.primary,
          ),
          IOSUiSettings(
            title: AppStrings.cropTitle,
            aspectRatioLockEnabled: false,
            resetAspectRatioEnabled: true,
          ),
        ],
      );
      if (!mounted) return;
      if (cropped == null) {
        setState(() => _isProcessing = false);
        return;
      }
      final imageBytes = await _compressImage(
        await File(cropped.path).readAsBytes(),
      );
      if (!mounted) return;
      setState(() => _processingMessage = AppStrings.sending);
      await _runPrediction(imageBytes, modelsToUse, compare: models != null);
    } catch (error) {
      if (mounted) {
        final message = error is FormatException
            ? AppStrings.invalidImage
            : error is PlatformException
            ? AppStrings.imageInputError
            : apiErrorMessage(error);
        setState(() {
          _isProcessing = false;
          _recognitionError = message;
        });
        _showMessage(message);
      }
    }
  }

  Future<Uint8List> _compressImage(Uint8List source) async {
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
        title: const Text(AppStrings.clearHistoryTitle),
        content: const Text(AppStrings.clearHistoryConfirmation),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text(AppStrings.cancel),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text(AppStrings.clear),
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
    return Scaffold(
      appBar: AppBar(
        title: const Text(AppStrings.appTitle),
        actions: [
          IconButton(
            onPressed: _showSettings,
            tooltip: AppStrings.settings,
            icon: const Icon(Icons.settings_outlined),
          ),
        ],
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 28),
          children: [
            _buildModelSelector(),
            const SizedBox(height: 18),
            FilledButton.icon(
              onPressed: _isProcessing ? null : _takePhotoForSelectedModel,
              icon: const Icon(Icons.camera_alt_outlined, size: 25),
              label: const Text(AppStrings.takePhoto),
            ),
            const SizedBox(height: 10),
            OutlinedButton.icon(
              onPressed: _isProcessing ? null : _selectGalleryForSelectedModel,
              icon: const Icon(Icons.photo_library_outlined),
              label: const Text(AppStrings.gallery),
            ),
            const SizedBox(height: 10),
            OutlinedButton.icon(
              onPressed: _isProcessing ? null : _compareAllModels,
              icon: const Icon(Icons.compare_arrows),
              label: const Text(AppStrings.compareAll),
            ),
            if (_isProcessing) ...[
              const SizedBox(height: 20),
              const Center(child: CircularProgressIndicator()),
              const SizedBox(height: 8),
              Center(
                child: Text(
                  _processingMessage,
                  style: Theme.of(context).textTheme.bodyLarge,
                ),
              ),
            ],
            if (_sentImage != null) ...[
              const SizedBox(height: 24),
              _buildSentImage(),
              const SizedBox(height: 20),
              if (_recognitionError != null) _buildRecognitionError(),
              if (_isComparing)
                _buildComparison()
              else if (_results.isNotEmpty)
                _buildPredictionCard(_results.first),
              const SizedBox(height: 16),
              _buildActualValueField(),
            ],
            const SizedBox(height: 30),
            _buildHistory(correct, verified.length),
          ],
        ),
      ),
    );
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
                    child: const Text(AppStrings.retry),
                  ),
                ],
              )
            else
              DropdownButtonFormField<ModelOption>(
                initialValue: _selectedModel,
                decoration: const InputDecoration(
                  border: OutlineInputBorder(),
                  contentPadding: EdgeInsets.symmetric(
                    horizontal: 12,
                    vertical: 12,
                  ),
                ),
                hint: const Text(AppStrings.chooseModel),
                items: _models
                    .map(
                      (model) => DropdownMenuItem(
                        value: model,
                        child: Text(model.name),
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
              child: const Text(AppStrings.retry),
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
        Text(
          AppStrings.cropImage,
          style: Theme.of(context).textTheme.titleLarge,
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
            _readingText(result.text, actualValue, fontSize: 38),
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
            if (isVerified) ...[const Divider(height: 24), _verdict(isCorrect)],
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
                  label: const Text(AppStrings.retry),
                ),
              ),
            const SizedBox(height: 8),
            SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: DataTable(
                columns: const [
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
                              ? const Text(AppStrings.notVerified)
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
                        const DataCell(Text(AppStrings.modelUnavailable)),
                        const DataCell(Text(AppStrings.notAvailable)),
                        const DataCell(Text(AppStrings.notAvailable)),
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
      onChanged: _updateActualValue,
      decoration: const InputDecoration(
        labelText: AppStrings.actualValue,
        hintText: AppStrings.actualValueHint,
        border: OutlineInputBorder(),
        prefixIcon: Icon(Icons.edit_outlined),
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
        if (_history.isEmpty)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(18),
              child: Text(AppStrings.noHistory),
            ),
          )
        else
          ..._history.map(_buildHistoryEntry),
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
            decoration: const InputDecoration(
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
                : const Text(AppStrings.testConnection),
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
            child: const Text(AppStrings.save),
          ),
        ],
      ),
    );
  }
}
