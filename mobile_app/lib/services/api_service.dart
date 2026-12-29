import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

import '../models/ticket.dart';

/// REST API client that talks to the FastAPI service.
class ApiService {
  static const String defaultBaseUrl = String.fromEnvironment(
    'API_URL',
    defaultValue: 'http://192.168.1.109:8000',
  );
  static const String _baseUrlKey = 'api_base_url';
  static String _baseUrl = defaultBaseUrl;

  static String get baseUrl => _baseUrl;

  static Future<void> loadSavedBaseUrl() async {
    final preferences = await SharedPreferences.getInstance();
    _baseUrl = preferences.getString(_baseUrlKey) ?? defaultBaseUrl;
  }

  static Future<bool> saveBaseUrl(String value) async {
    final normalized = value.trim().replaceFirst(RegExp(r'/+$'), '');
    final preferences = await SharedPreferences.getInstance();
    final saved = await preferences.setString(_baseUrlKey, normalized);
    if (saved) _baseUrl = normalized;
    return saved;
  }

  Future<Ticket> createTicket({
    required String message,
    required String modelName,
    String customerName = '',
  }) async {
    final http.Response response;
    try {
      response = await http
          .post(
            Uri.parse('$baseUrl/api/tickets'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({
              'message': message,
              'model_name': modelName,
              'customer_name': customerName,
            }),
          )
          .timeout(const Duration(seconds: 30));
    } catch (error) {
      throw _networkError(error);
    }

    if (response.statusCode != 201) {
      throw Exception(_errorMessage(response));
    }
    return Ticket.fromJson(jsonDecode(response.body) as Map<String, dynamic>);
  }

  /// Lists all tickets (most recent first).
  Future<List<Ticket>> getTickets() async {
    final http.Response response;
    try {
      response = await http
          .get(Uri.parse('$baseUrl/api/tickets'))
          .timeout(const Duration(seconds: 15));
    } catch (error) {
      throw _networkError(error);
    }

    if (response.statusCode != 200) {
      throw Exception(_errorMessage(response));
    }
    final list = jsonDecode(response.body) as List;
    return list
        .map((item) => Ticket.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  /// Turns network-layer failures (unreachable host, timeout, etc.) into
  /// clear, user-facing Turkish messages.
  Exception _networkError(Object error) {
    if (error is TimeoutException) {
      return Exception(
        'Sunucu yanıt vermedi (zaman aşımı). Lütfen tekrar deneyin.',
      );
    }
    return Exception(
      'Sunucuya ulaşılamadı: $baseUrl — FastAPI servisinin '
      'çalıştığından emin olun.',
    );
  }

  /// Tries to extract the error message from a server error response.
  String _errorMessage(http.Response response) {
    try {
      final body = jsonDecode(response.body);
      if (body is Map) {
        final message = body['detail'] ?? body['error'];
        if (message is String) return message;
      }
    } catch (_) {
      // Fall back to the default message when the body is not JSON.
    }
    return 'Sunucuya ulaşılamadı (HTTP ${response.statusCode}).';
  }
}
