import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import 'app_strings.dart';
import 'models.dart';

class ApiException implements Exception {
  const ApiException(this.message);

  final String message;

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
      throw const ApiException(AppStrings.invalidApiAddress);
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
        http.MultipartFile.fromBytes('file', imageBytes, filename: 'meter.jpg'),
      );
    final streamed = await _client.send(request).timeout(_timeout);
    final response = await http.Response.fromStream(streamed).timeout(_timeout);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw ApiException(
        _errorForStatus(response.statusCode, modelRequest: true),
      );
    }
    final decoded = _decodeJson(response.body);
    final rawConfidence = decoded is Map<String, dynamic>
        ? decoded['confidence']
        : null;
    final rawDuration = decoded is Map<String, dynamic>
        ? decoded['duration_ms']
        : null;
    if (decoded is! Map<String, dynamic> ||
        decoded['text'] is! String ||
        (rawConfidence != null && rawConfidence is! num) ||
        (rawDuration != null && rawDuration is! num) ||
        (rawConfidence is num && (rawConfidence < 0 || rawConfidence > 100)) ||
        (rawDuration is num && rawDuration < 0)) {
      throw const FormatException('Invalid prediction response');
    }
    final confidence = (rawConfidence as num?)?.toDouble();
    return PredictionResult(
      text: decoded['text'] as String,
      confidence: confidence == null
          ? null
          : confidence > 1
          ? confidence / 100
          : confidence,
      durationMs: (rawDuration as num?)?.round(),
      model: model,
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
    if (statusCode == 400 ||
        statusCode == 413 ||
        statusCode == 415 ||
        statusCode == 422) {
      return AppStrings.imageRejected;
    }
    if (statusCode >= 500) {
      return AppStrings.serverError;
    }
    return AppStrings.invalidResponse;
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
