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
    _isLoading = true;
    _error = null;
    notifyListeners();

    try {
      // Try to login first
      bool success = await ApiService.login('surveyor@civiclens.com', 'demo123');
      
      if (!success) {
        // Register and login
        await ApiService.register('Demo Surveyor', 'surveyor@civiclens.com', 'demo123', 'surveyor');
        success = await ApiService.login('surveyor@civiclens.com', 'demo123');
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
      bool success = await ApiService.login(email, 'demo123');
      
      if (!success) {
        await ApiService.register('Engineer ${ward.name}', email, 'demo123', 'engineer');
        success = await ApiService.login(email, 'demo123');
      }

      if (success) {
        _user = User(
          id: ApiService.currentUser!.id,
          name: ApiService.currentUser!.name,
          email: ApiService.currentUser!.email,
          role: 'ENGINEER',
          wardId: ward.id,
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
