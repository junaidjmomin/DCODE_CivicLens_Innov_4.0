import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart';
import 'package:mime/mime.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../config/api_config.dart';
import '../models/models.dart';

class ApiService {
  static String? _token;
  static User? _currentUser;

  static String? get token => _token;
  static User? get currentUser => _currentUser;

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
      print('Login error: $e');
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
      print('Register error: $e');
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
      print('List wards error: $e');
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
      print('Identify ward error: $e');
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
      if (category != null) request.fields['category'] = category;
      if (priority != null) request.fields['priority'] = priority;
      if (description != null) request.fields['description'] = description;

      request.files.add(await http.MultipartFile.fromPath('images', imagePath));

      final streamedResponse = await request.send();
      final response = await http.Response.fromStream(streamedResponse);

      if (response.statusCode == 200 || response.statusCode == 201) {
        return jsonDecode(response.body);
      }
      return null;
    } catch (e) {
      print('Submit issue error: $e');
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
      print('Get my reports error: $e');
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
      print('Get my tasks error: $e');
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
      print('Resolve issue error: $e');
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
      print('Get funds error: $e');
      return [];
    }
  }

  static Future<Map<String, dynamic>?> uploadBill({
    required String trackingId,
    required String billPath,
    required double amount,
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
      request.fields['amount'] = amount.toString();
      request.files.add(await http.MultipartFile.fromPath('bill_file', billPath));

      final streamedResponse = await request.send();
      final response = await http.Response.fromStream(streamedResponse);

      if (response.statusCode == 200) {
        return jsonDecode(response.body);
      }
      return null;
    } catch (e) {
      print('Upload bill error: $e');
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
}
