import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:flutter/foundation.dart';
import 'package:http_parser/http_parser.dart';
import 'package:mime/mime.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../config/api_config.dart';
import '../models/models.dart';

class ApiService {
  static String? _token;
  static User? _currentUser;
  static Ward? _currentWard;

  static String? get token => _token;
  static User? get currentUser => _currentUser;
  static Ward? get currentWard => _currentWard;

  static Future<void> init() async {
    final prefs = await SharedPreferences.getInstance();
    _token = prefs.getString('token');
    final userJson = prefs.getString('user');
    if (userJson != null) {
      _currentUser = User.fromJson(jsonDecode(userJson));
    }
  }

  static Map<String, String> get _headers => {
    'Content-Type': 'application/json',
    if (_token != null) 'Authorization': 'Bearer $_token',
  };

  // Auth Methods
  static Future<bool> login(String email, String password) async {
    try {
      final response = await http.post(
        Uri.parse('${ApiConfig.apiUrl}${ApiConfig.login}'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'email': email, 'password': password}),
      ).timeout(const Duration(seconds: 10));

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        _token = data['access_token'];
        _currentUser = User.fromJson(data['user']);
        
        // Save to storage
        final prefs = await SharedPreferences.getInstance();
        await prefs.setString('token', _token!);
        await prefs.setString('user', jsonEncode(_currentUser!.toJson()));
        
        return true;
      }
      return false;
    } catch (e) {
      debugPrint('Login error: $e');
      return false;
    }
  }

  static Future<bool> loginSurveyor(String email, String password) async {
    try {
      final response = await http.post(
        Uri.parse('${ApiConfig.apiUrl}${ApiConfig.loginSurveyor}'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'email': email, 'password': password}),
      ).timeout(const Duration(seconds: 10));

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        _token = data['access_token'];
        _currentUser = User.fromJson(data['user']);

        final prefs = await SharedPreferences.getInstance();
        await prefs.setString('token', _token!);
        await prefs.setString('user', jsonEncode(_currentUser!.toJson()));

        return true;
      }
      return false;
    } catch (e) {
      debugPrint('Login surveyor error: $e');
      return false;
    }
  }

  static Future<bool> loginEngineer(String email, String password) async {
    try {
      final response = await http.post(
        Uri.parse('${ApiConfig.apiUrl}${ApiConfig.loginEngineer}'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'email': email, 'password': password}),
      ).timeout(const Duration(seconds: 10));

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        _token = data['access_token'];
        _currentUser = User.fromJson(data['user']);
        
        // Parse ward info for engineers
        if (data['user']['ward'] != null) {
          _currentWard = Ward.fromJson(data['user']['ward']);
          debugPrint('Engineer logged in with ward: ${_currentWard?.name} (${_currentWard?.code})');
        } else {
          _currentWard = null;
          debugPrint('Engineer logged in but no ward assigned');
        }

        final prefs = await SharedPreferences.getInstance();
        await prefs.setString('token', _token!);
        await prefs.setString('user', jsonEncode(_currentUser!.toJson()));
        if (_currentWard != null) {
          await prefs.setString('ward', jsonEncode({
            'id': _currentWard!.id,
            'name': _currentWard!.name,
            'code': _currentWard!.code,
            'zone': '',
          }));
        }

        return true;
      }
      return false;
    } catch (e) {
      debugPrint('Login engineer error: $e');
      return false;
    }
  }

  static Future<bool> register(String name, String email, String password, String role) async {
    try {
      final response = await http.post(
        Uri.parse('${ApiConfig.apiUrl}${ApiConfig.register}'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'name': name,
          'email': email,
          'password': password,
          'role': role,
        }),
      ).timeout(const Duration(seconds: 10));

      return response.statusCode == 200 || response.statusCode == 201;
    } catch (e) {
      debugPrint('Register error: $e');
      return false;
    }
  }

  static Future<bool> registerSurveyor(String name, String email, String password) async {
    try {
      final response = await http.post(
        Uri.parse('${ApiConfig.apiUrl}${ApiConfig.registerSurveyor}'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'name': name,
          'email': email,
          'password': password,
        }),
      ).timeout(const Duration(seconds: 10));

      return response.statusCode == 200 || response.statusCode == 201;
    } catch (e) {
      debugPrint('Register surveyor error: $e');
      return false;
    }
  }

  static Future<bool> registerEngineer(String name, String email, String password) async {
    try {
      final response = await http.post(
        Uri.parse('${ApiConfig.apiUrl}${ApiConfig.registerEngineer}'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'name': name,
          'email': email,
          'password': password,
        }),
      ).timeout(const Duration(seconds: 10));

      return response.statusCode == 200 || response.statusCode == 201;
    } catch (e) {
      debugPrint('Register engineer error: $e');
      return false;
    }
  }

  static Future<void> logout() async {
    _token = null;
    _currentUser = null;
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove('token');
    await prefs.remove('user');
  }

  // Ward Methods
  static Future<List<Ward>> listWards() async {
    try {
      final response = await http.get(
        Uri.parse('${ApiConfig.apiUrl}${ApiConfig.wards}'),
        headers: _headers,
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        final items = data['items'] as List<dynamic>? ?? data as List<dynamic>;
        return items.map((item) => Ward.fromJson(item)).toList();
      }
      return [];
    } catch (e) {
      debugPrint('List wards error: $e');
      return [];
    }
  }

  static Future<Map<String, dynamic>?> identifyWard(double lat, double lng) async {
    try {
      final response = await http.get(
        Uri.parse('${ApiConfig.apiUrl}${ApiConfig.wardIdentify}?lat=$lat&lng=$lng'),
        headers: _headers,
      );

      if (response.statusCode == 200) {
        return jsonDecode(response.body);
      }
      return null;
    } catch (e) {
      debugPrint('Identify ward error: $e');
      return null;
    }
  }

  // Issue Methods
  static Future<Map<String, dynamic>?> submitIssue({
    required String title,
    required double latitude,
    required double longitude,
    required String imagePath,
    String? wardId,
    String? category,
    String? priority,
    String? description,
  }) async {
    try {
      final request = http.MultipartRequest(
        'POST',
        Uri.parse('${ApiConfig.apiUrl}${ApiConfig.issues}'),
      );

      request.headers.addAll({
        if (_token != null) 'Authorization': 'Bearer $_token',
      });

      request.fields['title'] = title;
      request.fields['latitude'] = latitude.toString();
      request.fields['longitude'] = longitude.toString();
      if (wardId != null) request.fields['ward_id'] = wardId;
      if (category != null) {
        request.fields['issue_type'] = _normalizeIssueType(category);
      }
      if (description != null) request.fields['description'] = description;

      // Add image with explicit content type
      final mimeType = lookupMimeType(imagePath) ?? 'image/jpeg';
      final mimeTypeParts = mimeType.split('/');
      request.files.add(await http.MultipartFile.fromPath(
        'images',
        imagePath,
        contentType: MediaType(mimeTypeParts[0], mimeTypeParts[1]),
      ));

      debugPrint('Submitting issue with image: $imagePath (type: $mimeType)');

      final streamedResponse = await request.send().timeout(const Duration(seconds: 120));
      final response = await http.Response.fromStream(streamedResponse);

      if (response.statusCode == 200 || response.statusCode == 201) {
        return jsonDecode(response.body);
      }
      
      // Handle duplicate detection (409 Conflict)
      if (response.statusCode == 409) {
        try {
          final body = jsonDecode(response.body);
          final detail = body['detail'];
          if (detail is Map) {
            return {
              'error': 'duplicate_detected',
              'message': detail['message'] ?? 'Duplicate issue detected',
              'existing_tracking_id': detail['existing_tracking_id'],
              'similarity': detail['similarity'],
            };
          }
        } catch (_) {}
        return {'error': 'duplicate_detected', 'message': 'This issue has already been reported.'};
      }
      
      return null;
    } catch (e) {
      debugPrint('Submit issue error: $e');
      return null;
    }
  }

  static Future<List<Issue>> getMyReports() async {
    try {
      final response = await http.get(
        Uri.parse('${ApiConfig.apiUrl}${ApiConfig.myReports}'),
        headers: _headers,
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        final items = data['items'] as List<dynamic>? ?? [];
        return items.map((item) => Issue.fromJson(item)).toList();
      }
      return [];
    } catch (e) {
      debugPrint('Get my reports error: $e');
      return [];
    }
  }

  static Future<List<Issue>> getMyTasks() async {
    try {
      final response = await http.get(
        Uri.parse('${ApiConfig.apiUrl}${ApiConfig.myTasks}'),
        headers: _headers,
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        if (data is List) {
          return data.map((item) => Issue.fromJson(item)).toList();
        }
        return [];
      }
      return [];
    } catch (e) {
      debugPrint('Get my tasks error: $e');
      return [];
    }
  }

  static Future<List<Issue>> getWardIssues(String wardId) async {
    try {
      final response = await http.get(
        Uri.parse('${ApiConfig.apiUrl}/issues/ward/$wardId'),
        headers: _headers,
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        if (data is List) {
          return data.map((item) => Issue.fromJson(item)).toList();
        }
        return [];
      }
      return [];
    } catch (e) {
      debugPrint('Get ward issues error: $e');
      return [];
    }
  }

  static Future<Map<String, dynamic>?> resolveIssue({
    required String trackingId,
    required String imagePath,
    String? notes,
  }) async {
    try {
      final request = http.MultipartRequest(
        'POST',
        Uri.parse('${ApiConfig.apiUrl}${ApiConfig.resolveIssue(trackingId)}'),
      );

      request.headers.addAll({
        if (_token != null) 'Authorization': 'Bearer $_token',
      });
      
      if (notes != null) request.fields['notes'] = notes;

      request.files.add(await http.MultipartFile.fromPath('after_image', imagePath));

      final streamedResponse = await request.send();
      final response = await http.Response.fromStream(streamedResponse);

      if (response.statusCode == 200) {
        return jsonDecode(response.body);
      }
      return null;
    } catch (e) {
      debugPrint('Resolve issue error: $e');
      return null;
    }
  }

  // Fund Methods
  static Future<List<Fund>> getFunds() async {
    try {
      final response = await http.get(
        Uri.parse('${ApiConfig.apiUrl}${ApiConfig.funds}'),
        headers: _headers,
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        if (data is List) {
          return data.map((item) => Fund.fromJson(item)).toList();
        }
        return [];
      }
      return [];
    } catch (e) {
      debugPrint('Get funds error: $e');
      return [];
    }
  }

  static Future<Map<String, dynamic>?> uploadBill({
    required String trackingId,
    required String billPath,
    double? amount,
  }) async {
    try {
      final request = http.MultipartRequest(
        'POST',
        Uri.parse('${ApiConfig.apiUrl}${ApiConfig.uploadBill}'),
      );

      request.headers.addAll({
        if (_token != null) 'Authorization': 'Bearer $_token',
      });

      request.fields['issue_tracking_id'] = trackingId;
      if (amount != null) {
        request.fields['amount'] = amount.toString();
      }
      request.files.add(await http.MultipartFile.fromPath('bill_file', billPath));

      final streamedResponse = await request.send();
      final response = await http.Response.fromStream(streamedResponse);

      if (response.statusCode == 200) {
        return jsonDecode(response.body);
      }
      return null;
    } catch (e) {
      debugPrint('Upload bill error: $e');
      return null;
    }
  }

  // Geocoding
  static Future<String?> reverseGeocode(double lat, double lng) async {
    try {
      final response = await http.get(
        Uri.parse(
          'https://nominatim.openstreetmap.org/reverse?format=json&lat=$lat&lon=$lng&zoom=18&addressdetails=1',
        ),
        headers: {'User-Agent': 'CivicLens-App'},
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        return data['display_name'];
      }
      return null;
    } catch (e) {
      return null;
    }
  }

  static Future<Map<String, dynamic>> analyzeImage(String imagePath) async {
    final uri = Uri.parse('${ApiConfig.baseUrl}${ApiConfig.apiVersion}/issues/analyze');
    final request = http.MultipartRequest('POST', uri);

    if (_token != null) {
      request.headers['Authorization'] = 'Bearer $_token';
    }

    final mimeType = lookupMimeType(imagePath) ?? 'image/jpeg';
    final mimeTypeSplit = mimeType.split('/');

    request.files.add(await http.MultipartFile.fromPath(
      'file',
      imagePath,
      contentType: MediaType(mimeTypeSplit[0], mimeTypeSplit[1]),
    ));

    final streamedResponse = await request.send();
    final response = await http.Response.fromStream(streamedResponse);

    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    } else {
      throw Exception('Failed to analyze image: ${response.statusCode}');
    }
  }

  static String _normalizeIssueType(String value) {
    final normalized = value.trim().toLowerCase();
    if (normalized.isEmpty) return 'other';

    final underscored = normalized.replaceAll(RegExp(r'\s+'), '_');
    switch (underscored) {
      case 'streetlight':
      case 'street_light':
        return 'broken_streetlight';
      case 'garbage':
      case 'trash':
      case 'waste':
        return 'garbage_overflow';
      case 'road':
      case 'road_issue':
        return 'road_damage';
      case 'drain':
      case 'drainage':
      case 'drainage_blockage':
        return 'drainage_block';
      case 'manhole':
        return 'open_manhole';
      default:
        return underscored;
    }
  }
}
