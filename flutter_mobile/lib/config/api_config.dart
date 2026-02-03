class ApiConfig {
  // Use your computer's local IP address for physical device testing
  static const String baseUrl = 'http://10.149.215.174:8000'; // Your computer's local network IP
  static const String apiVersion = '/api/v1';
  
  static String get apiUrl => '$baseUrl$apiVersion';
  
  // WebSocket URL
  static String wsUrl(String userId) {
    final wsProtocol = baseUrl.startsWith('https') ? 'wss' : 'ws';
    final host = baseUrl.replaceAll(RegExp(r'https?://'), '');
    return '$wsProtocol://$host/ws/mobile/$userId';
  }
  
  // Endpoints
  static const String login = '/auth/login';
  static const String loginSurveyor = '/auth/login/surveyor';
  static const String loginEngineer = '/auth/login/engineer';
  static const String register = '/auth/register';
  static const String registerSurveyor = '/auth/register/surveyor';
  static const String registerEngineer = '/auth/register/engineer';
  static const String wards = '/wards/';
  static const String wardIdentify = '/wards/identify';
  static const String issues = '/issues/';
  static const String myTasks = '/issues/my/tasks';
  static const String myReports = '/issues/my/reports';
  static const String funds = '/funds/';
  static const String uploadBill = '/funds/upload-bill';
  
  static String resolveIssue(String trackingId) => '/issues/$trackingId/resolve';
}
