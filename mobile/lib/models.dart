import 'dart:convert';

class ModelOption {
  const ModelOption({required this.id, required this.name});

  final String id;
  final String name;

  @override
  bool operator ==(Object other) =>
      other is ModelOption && other.id == id && other.name == name;

  @override
  int get hashCode => Object.hash(id, name);

  factory ModelOption.fromJson(Map<String, dynamic> json) {
    final id = json['id'];
    final name = json['name'];
    if (id is! String || name is! String || id.isEmpty || name.isEmpty) {
      throw const FormatException('Invalid model entry');
    }
    return ModelOption(id: id, name: name);
  }
}

class PredictionResult {
  const PredictionResult({
    required this.text,
    required this.confidence,
    required this.durationMs,
    required this.model,
  });

  final String text;
  final double confidence;
  final int durationMs;
  final ModelOption model;
}

class HistoryEntry {
  const HistoryEntry({
    required this.id,
    required this.createdAt,
    required this.thumbnail,
    required this.prediction,
    required this.actualValue,
  });

  final String id;
  final DateTime createdAt;
  final String thumbnail;
  final PredictionResult prediction;
  final String actualValue;

  bool get isVerified => actualValue.isNotEmpty;
  bool get isCorrect => isVerified && prediction.text == actualValue;

  HistoryEntry copyWith({String? actualValue}) => HistoryEntry(
    id: id,
    createdAt: createdAt,
    thumbnail: thumbnail,
    prediction: prediction,
    actualValue: actualValue ?? this.actualValue,
  );

  Map<String, Object?> toJson() => {
    'id': id,
    'createdAt': createdAt.toIso8601String(),
    'thumbnail': thumbnail,
    'text': prediction.text,
    'confidence': prediction.confidence,
    'durationMs': prediction.durationMs,
    'modelId': prediction.model.id,
    'modelName': prediction.model.name,
    'actualValue': actualValue,
  };

  factory HistoryEntry.fromJson(Map<String, dynamic> json) {
    final text = json['text'];
    final confidence = json['confidence'];
    final durationMs = json['durationMs'];
    final modelId = json['modelId'];
    final modelName = json['modelName'];
    final id = json['id'];
    final createdAt = json['createdAt'];
    final thumbnail = json['thumbnail'];
    final actualValue = json['actualValue'];

    if (text is! String ||
        confidence is! num ||
        durationMs is! num ||
        modelId is! String ||
        modelName is! String ||
        id is! String ||
        createdAt is! String ||
        thumbnail is! String ||
        actualValue is! String) {
      throw const FormatException('Invalid history entry');
    }
    return HistoryEntry(
      id: id,
      createdAt: DateTime.parse(createdAt),
      thumbnail: thumbnail,
      prediction: PredictionResult(
        text: text,
        confidence: confidence.toDouble(),
        durationMs: durationMs.toInt(),
        model: ModelOption(id: modelId, name: modelName),
      ),
      actualValue: actualValue,
    );
  }
}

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
