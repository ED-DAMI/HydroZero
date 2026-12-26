import 'dart:convert';

class ModelOption {
  const ModelOption({
    required this.id,
    required this.name,
    this.architecture,
    this.capabilities = const [],
    this.outputLengths = const [5],
  });

  final String id;
  final String name;
  final String? architecture;
  final List<String> capabilities;
  final List<int> outputLengths;

  @override
  bool operator ==(Object other) =>
      other is ModelOption &&
      other.id == id &&
      other.name == name &&
      other.architecture == architecture &&
      _listEquals(other.capabilities, capabilities) &&
      _intListEquals(other.outputLengths, outputLengths);

  @override
  int get hashCode => Object.hash(
    id,
    name,
    architecture,
    Object.hashAll(capabilities),
    Object.hashAll(outputLengths),
  );

  factory ModelOption.fromJson(Map<String, dynamic> json) {
    final id = json['id'];
    final name = json['name'];
    if (id is! String || name is! String || id.isEmpty || name.isEmpty) {
      throw const FormatException('Invalid model entry');
    }
    final architecture = json['architecture'];
    final rawCapabilities = json['capabilities'];
    final rawOutputLengths = json['output_lengths'];
    return ModelOption(
      id: id,
      name: name,
      architecture: architecture is String ? architecture : null,
      capabilities: rawCapabilities is List
          ? rawCapabilities.whereType<String>().toList(growable: false)
          : const [],
      outputLengths: rawOutputLengths is List
          ? rawOutputLengths
                .whereType<num>()
                .map((value) => value.toInt())
                .toList(growable: false)
          : const [5],
    );
  }
}

ModelOption? findModelById(Iterable<ModelOption> models, String? id) {
  if (id == null) return null;
  for (final model in models) {
    if (model.id == id) return model;
  }
  return null;
}

bool _listEquals(List<String> left, List<String> right) {
  if (identical(left, right)) return true;
  if (left.length != right.length) return false;
  for (var index = 0; index < left.length; index++) {
    if (left[index] != right[index]) return false;
  }
  return true;
}

bool _intListEquals(List<int> left, List<int> right) {
  if (identical(left, right)) return true;
  if (left.length != right.length) return false;
  for (var index = 0; index < left.length; index++) {
    if (left[index] != right[index]) return false;
  }
  return true;
}

class PredictionResult {
  const PredictionResult({
    required this.text,
    required this.confidence,
    required this.durationMs,
    required this.model,
    this.positionScores = const [],
    this.scoreSemantics,
    this.modelOutput,
  });

  final String text;
  final double? confidence;
  final int? durationMs;
  final ModelOption model;
  final List<double> positionScores;
  final String? scoreSemantics;
  final Map<String, dynamic>? modelOutput;
}

class HistoryEntry {
  const HistoryEntry({
    required this.id,
    required this.createdAt,
    required this.thumbnail,
    required this.prediction,
    required this.actualValue,
    this.sourceThumbnail,
  });

  final String id;
  final DateTime createdAt;
  final String thumbnail;
  final String? sourceThumbnail;
  final PredictionResult prediction;
  final String actualValue;

  bool get isVerified => actualValue.isNotEmpty;
  bool get isCorrect => isVerified && prediction.text == actualValue;

  HistoryEntry copyWith({String? actualValue}) => HistoryEntry(
    id: id,
    createdAt: createdAt,
    thumbnail: thumbnail,
    sourceThumbnail: sourceThumbnail,
    prediction: prediction,
    actualValue: actualValue ?? this.actualValue,
  );

  Map<String, Object?> toJson() => {
    'id': id,
    'createdAt': createdAt.toIso8601String(),
    'thumbnail': thumbnail,
    'sourceThumbnail': sourceThumbnail,
    'text': prediction.text,
    'confidence': prediction.confidence,
    'durationMs': prediction.durationMs,
    'modelId': prediction.model.id,
    'modelName': prediction.model.name,
    'modelArchitecture': prediction.model.architecture,
    'modelCapabilities': prediction.model.capabilities,
    'modelOutputLengths': prediction.model.outputLengths,
    'positionScores': prediction.positionScores,
    'scoreSemantics': prediction.scoreSemantics,
    'modelOutput': prediction.modelOutput,
    'actualValue': actualValue,
  };

  factory HistoryEntry.fromJson(Map<String, dynamic> json) {
    final text = json['text'];
    final confidence = json['confidence'];
    final durationMs = json['durationMs'];
    final modelId = json['modelId'];
    final modelName = json['modelName'];
    final modelArchitecture = json['modelArchitecture'];
    final rawModelCapabilities = json['modelCapabilities'];
    final rawModelOutputLengths = json['modelOutputLengths'];
    final rawPositionScores = json['positionScores'];
    final rawScoreSemantics = json['scoreSemantics'];
    final rawModelOutput = json['modelOutput'];
    final id = json['id'];
    final createdAt = json['createdAt'];
    final thumbnail = json['thumbnail'];
    final sourceThumbnail = json['sourceThumbnail'];
    final actualValue = json['actualValue'];

    if (text is! String ||
        (confidence != null && confidence is! num) ||
        (durationMs != null && durationMs is! num) ||
        modelId is! String ||
        modelName is! String ||
        (modelArchitecture != null && modelArchitecture is! String) ||
        (rawScoreSemantics != null && rawScoreSemantics is! String) ||
        (rawModelOutput != null && rawModelOutput is! Map<String, dynamic>) ||
        id is! String ||
        createdAt is! String ||
        thumbnail is! String ||
        (sourceThumbnail != null && sourceThumbnail is! String) ||
        actualValue is! String) {
      throw const FormatException('Invalid history entry');
    }
    return HistoryEntry(
      id: id,
      createdAt: DateTime.parse(createdAt),
      thumbnail: thumbnail,
      sourceThumbnail: sourceThumbnail as String?,
      prediction: PredictionResult(
        text: text,
        confidence: (confidence as num?)?.toDouble(),
        durationMs: (durationMs as num?)?.toInt(),
        model: ModelOption(
          id: modelId,
          name: modelName,
          architecture: modelArchitecture as String?,
          capabilities: rawModelCapabilities is List
              ? rawModelCapabilities.whereType<String>().toList(growable: false)
              : const [],
          outputLengths: rawModelOutputLengths is List
              ? rawModelOutputLengths
                    .whereType<num>()
                    .map((value) => value.toInt())
                    .toList(growable: false)
              : const [5],
        ),
        positionScores: rawPositionScores is List
            ? rawPositionScores
                  .whereType<num>()
                  .map((value) => value.toDouble())
                  .toList(growable: false)
            : const [],
        scoreSemantics: rawScoreSemantics as String?,
        modelOutput: rawModelOutput as Map<String, dynamic>?,
      ),
      actualValue: actualValue,
    );
  }
}

bool predictionsDisagree(Iterable<PredictionResult> predictions) =>
    predictions.map((prediction) => prediction.text).toSet().length > 1;

String encodeHistory(List<HistoryEntry> entries) =>
    jsonEncode(entries.map((entry) => entry.toJson()).toList());

List<HistoryEntry> decodeHistory(String value) {
  final decoded = jsonDecode(value);
  if (decoded is! List) {
    throw const FormatException('Invalid history');
  }
  return decoded.map((item) {
    if (item is! Map<String, dynamic>) {
      throw const FormatException('Invalid history entry');
    }
    return HistoryEntry.fromJson(item);
  }).toList();
}
