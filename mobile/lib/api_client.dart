import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart';

import 'app_strings.dart';
import 'models.dart';

class ApiException implements Exception {
  const ApiException(this.message, {this.statusCode, this.serverDetail});

  final String message;
  final int? statusCode;
  final String? serverDetail;

  @override
  String toString() => message;
}

class ApiClient {
  ApiClient(this.baseAddress, {http.Client? client})
    : _client = client ?? http.Client();

  final String baseAddress;
  final http.Client _client;
  static const _timeout = Duration(seconds: 60);

  void close() => _client.close();

  Uri _uri(String path) {
    final base = Uri.tryParse(baseAddress.trim());
    if (base == null ||
        !base.hasAuthority ||
        (base.scheme != 'http' && base.scheme != 'https')) {
      throw ApiException(AppStrings.invalidApiAddress);
    }
    final normalizedPath = base.path.endsWith('/')
        ? '${base.path}${path.substring(1)}'
        : '${base.path}$path';
    return base.replace(path: normalizedPath, query: null, fragment: null);
  }

  Future<List<ModelOption>> getModels() async {
    final response = await _get('/models');
    final decoded = _decodeJson(response.body);
    if (decoded is! Map<String, dynamic> || decoded['models'] is! List) {
      throw const FormatException('Invalid models response');
    }
    try {
      final models = (decoded['models'] as List)
          .map((item) {
            if (item is! Map<String, dynamic>) {
              throw const FormatException('Invalid model entry');
            }
            return ModelOption.fromJson(item);
          })
          .toList(growable: false);
      final identifiers = <String>{};
      if (models.any((model) => !identifiers.add(model.id))) {
        throw const FormatException('Duplicate model identifier');
      }
      return models;
    } on FormatException {
      throw const FormatException('Invalid model entry');
    }
  }

  Future<void> checkHealth() async {
    final response = await _get('/health');
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw ApiException(_errorForStatus(response.statusCode));
    }
  }

  Future<PredictionResult> predict({
    required Uint8List imageBytes,
    required ModelOption model,
  }) async {
    final request = http.MultipartRequest('POST', _uri('/predict'))
      ..fields['model'] = model.id
      ..files.add(
        http.MultipartFile.fromBytes(
          'file',
          imageBytes,
          filename: 'meter.jpg',
          contentType: MediaType('image', 'jpeg'),
        ),
      );
    final streamed = await _client.send(request).timeout(_timeout);
    final response = await http.Response.fromStream(streamed).timeout(_timeout);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw ApiException(
        _errorForStatus(response.statusCode, modelRequest: true),
        statusCode: response.statusCode,
        serverDetail: _responseDetail(response.body),
      );
    }
    final decoded = _decodeJson(response.body);
    final rawConfidence = decoded is Map<String, dynamic>
        ? decoded['confidence']
        : null;
    final rawDuration = decoded is Map<String, dynamic>
        ? decoded['duration_ms']
        : null;
    final rawPositionScores = decoded is Map<String, dynamic>
        ? decoded['digit_confidences']
        : null;
    final rawScoreSemantics = decoded is Map<String, dynamic>
        ? decoded['score_semantics']
        : null;
    final rawModelOutput = decoded is Map<String, dynamic>
        ? decoded['model_output']
        : null;
    final rawText = decoded is Map<String, dynamic> ? decoded['text'] : null;
    if (decoded is! Map<String, dynamic> ||
        rawText is! String ||
        !RegExp(r'^\d{5,6}$').hasMatch(rawText) ||
        !model.outputLengths.contains(rawText.length) ||
        (rawConfidence != null && rawConfidence is! num) ||
        (rawDuration != null && rawDuration is! num) ||
        (rawPositionScores != null && rawPositionScores is! List) ||
        (rawScoreSemantics != null && rawScoreSemantics is! String) ||
        (rawModelOutput != null && rawModelOutput is! Map<String, dynamic>) ||
        (rawConfidence is num && (rawConfidence < 0 || rawConfidence > 100)) ||
        (rawDuration is num && rawDuration < 0)) {
      throw const FormatException('Invalid prediction response');
    }
    final positionScores = (rawPositionScores as List<dynamic>?) ?? const [];
    if (positionScores.any((score) => score is! num)) {
      throw const FormatException('Invalid prediction response');
    }
    final confidence = (rawConfidence as num?)?.toDouble();
    return PredictionResult(
      text: rawText,
      confidence: confidence == null
          ? null
          : confidence > 1
          ? confidence / 100
          : confidence,
      durationMs: (rawDuration as num?)?.round(),
      model: model,
      positionScores: positionScores
          .cast<num>()
          .map((score) => score.toDouble())
          .toList(growable: false),
      scoreSemantics: rawScoreSemantics as String?,
      modelOutput: rawModelOutput as Map<String, dynamic>?,
    );
  }

  Future<http.Response> _get(String path) async {
    final response = await _client.get(_uri(path)).timeout(_timeout);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw ApiException(_errorForStatus(response.statusCode));
    }
    return response;
  }

  Object _decodeJson(String body) {
    try {
      if (body.isEmpty) {
        throw const FormatException('Empty response');
      }
      return jsonDecode(body);
    } on FormatException {
      throw const FormatException('Invalid server response');
    }
  }

  String _errorForStatus(int statusCode, {bool modelRequest = false}) {
    if (statusCode == 404 && modelRequest) {
      return AppStrings.modelUnavailable;
    }
    if (statusCode == 400) return AppStrings.emptyImage;
    if (statusCode == 413) return AppStrings.imageTooLarge;
    if (statusCode == 415) return AppStrings.unsupportedImage;
    if (statusCode == 422) return AppStrings.invalidUpload;
    if (statusCode >= 500) {
      return AppStrings.serverError;
    }
    return AppStrings.invalidResponse;
  }

  String? _responseDetail(String body) {
    if (body.isEmpty) return null;
    try {
      final decoded = jsonDecode(body);
      if (decoded is Map<String, dynamic> && decoded['detail'] is String) {
        return decoded['detail'] as String;
      }
    } on FormatException {
      // Keep malformed response details for diagnostics, never for the UI.
    }
    return body.length > 500 ? body.substring(0, 500) : body;
  }
}

String apiErrorMessage(Object error) {
  if (error is ApiException) {
    return error.message;
  }
  if (error is TimeoutException) {
    return AppStrings.timeout;
  }
  if (error is SocketException || error is http.ClientException) {
    return AppStrings.serverUnreachable;
  }
  if (error is FormatException) {
    return AppStrings.invalidResponse;
  }
  return AppStrings.serverUnreachable;
}
