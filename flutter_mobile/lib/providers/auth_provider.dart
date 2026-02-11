import 'package:flutter/material.dart';
import '../models/models.dart';
import '../services/api_service.dart';

class AuthProvider with ChangeNotifier {
  User? _user;
  bool _isLoading = false;
  String? _error;
  List<Ward> _wards = [];

  User? get user => _user;
  bool get isLoading => _isLoading;
  bool get isLoggedIn => _user != null;
  String? get error => _error;
  List<Ward> get wards => _wards;
  Ward? _selectedWard;
  Ward? get selectedWard => _selectedWard;

  void selectWard(Ward ward) {
    _selectedWard = ward;
    notifyListeners();
  }

  Future<void> init() async {
    await ApiService.init();
    _user = ApiService.currentUser;
    notifyListeners();
  }

  Future<bool> loginAsSurveyor() async {
    return loginAsSurveyorWithCredentials('surveyor@civiclens.com', 'demo123');
  }

  Future<bool> loginAsSurveyorWithCredentials(String email, String password) async {
    _isLoading = true;
    _error = null;
    notifyListeners();

    try {
      // Try to login first
      bool success = await ApiService.loginSurveyor(email, password);
      
      if (!success) {
        // Register and login (auto-register for demo)
        await ApiService.registerSurveyor('Surveyor', email, password);
        success = await ApiService.loginSurveyor(email, password);
      }

      if (success) {
        _user = ApiService.currentUser;
        _user = User(
          id: _user!.id,
          name: _user!.name,
          email: _user!.email,
          role: 'SURVEYOR',
        );
      }

      _isLoading = false;
      notifyListeners();
      return success;
    } catch (e) {
      _error = e.toString();
      _isLoading = false;
      notifyListeners();
      return false;
    }
  }

  Future<bool> loginAsEngineer(Ward ward) async {
    _isLoading = true;
    _error = null;
    notifyListeners();

    try {
      final email = 'engineer.${ward.code.toLowerCase()}@civiclens.com';
      bool success = await ApiService.loginEngineer(email, 'demo123');
      
      if (!success) {
        await ApiService.registerEngineer('Engineer ${ward.name}', email, 'demo123');
        success = await ApiService.loginEngineer(email, 'demo123');
      }

      if (success) {
        _user = User(
          id: ApiService.currentUser!.id,
          name: ApiService.currentUser!.name,
          email: ApiService.currentUser!.email,
          role: 'ENGINEER',
          wardId: ward.id,
        );
        _selectedWard = ward;
      }

      _isLoading = false;
      notifyListeners();
      return success;
    } catch (e) {
      _error = e.toString();
      _isLoading = false;
      notifyListeners();
      return false;
    }
  }

  Future<bool> loginAsEngineerWithCredentials(String email, String password) async {
    _isLoading = true;
    _error = null;
    notifyListeners();

    try {
      bool success = await ApiService.loginEngineer(email, password);
      
      if (!success) {
        // Try registering if login failed (for demo purposes)
        final name = email.split('@').first.replaceAll('.', ' ').split(' ').map(
          (word) => word.isNotEmpty ? '${word[0].toUpperCase()}${word.substring(1)}' : ''
        ).join(' ');
        await ApiService.registerEngineer(name, email, password);
        success = await ApiService.loginEngineer(email, password);
      }

      if (success) {
        _user = User(
          id: ApiService.currentUser!.id,
          name: ApiService.currentUser!.name,
          email: ApiService.currentUser!.email,
          role: 'ENGINEER',
          wardId: ApiService.currentWard?.id,
        );
        
        // Set the selected ward from the login response
        if (ApiService.currentWard != null) {
          _selectedWard = ApiService.currentWard;
          print('Engineer ward set: ${_selectedWard?.name} (${_selectedWard?.code})');
        }
      }

      _isLoading = false;
      notifyListeners();
      return success;
    } catch (e) {
      _error = e.toString();
      _isLoading = false;
      notifyListeners();
      return false;
    }
  }

  /// Simplified demo login for engineers - uses hardcoded demo credentials
  Future<bool> loginAsEngineerDemo() async {
    _isLoading = true;
    _error = null;
    notifyListeners();

    try {
      const email = 'engineer@civiclens.com';
      const password = 'engineer123';
      
      print('Engineer login: Attempting login for $email');
      bool success = await ApiService.loginEngineer(email, password);
      print('Engineer login result: $success');
      
      if (!success) {
        // Register demo engineer and login
        print('Engineer login: Attempting to register...');
        final regResult = await ApiService.registerEngineer('Ward Engineer', email, password);
        print('Engineer register result: $regResult');
        
        // Try login again after registration attempt
        success = await ApiService.loginEngineer(email, password);
        print('Engineer login after register: $success');
      }

      if (success) {
        _user = User(
          id: ApiService.currentUser!.id,
          name: ApiService.currentUser!.name,
          email: ApiService.currentUser!.email,
          role: 'ENGINEER',
        );
        print('Engineer login: SUCCESS - User set');
      } else {
        print('Engineer login: FAILED - Could not authenticate');
      }

      _isLoading = false;
      notifyListeners();
      return success;
    } catch (e) {
      print('Engineer login: EXCEPTION - $e');
      _error = e.toString();
      _isLoading = false;
      notifyListeners();
      return false;
    }
  }

  Future<void> loadWards() async {
    _wards = await ApiService.listWards();
    notifyListeners();
  }

  Future<void> logout() async {
    await ApiService.logout();
    _user = null;
    notifyListeners();
  }
}
