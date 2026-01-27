class ApiConfig {
  // Use 10.0.2.2 for Android emulator, localhost for iOS simulator
  static const String baseUrl = 'http://10.0.2.2:8000';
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
  static const String register = '/auth/register';
  static const String wards = '/wards/';
  static const String wardIdentify = '/wards/identify';
  static const String issues = '/issues/';
  static const String myTasks = '/issues/my/tasks';
  static const String myReports = '/issues/my/reports';
  static const String funds = '/funds/';
  static const String uploadBill = '/funds/upload-bill';
  
  static String resolveIssue(String trackingId) => '/issues/$trackingId/resolve';
}
