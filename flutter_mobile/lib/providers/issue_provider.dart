import 'package:flutter/material.dart';
import '../models/models.dart';
import '../services/api_service.dart';

class IssueProvider with ChangeNotifier {
  List<Issue> _myReports = [];
  List<Issue> _myTasks = [];
  List<Fund> _funds = [];
  bool _isLoading = false;

  List<Issue> get myReports => _myReports;
  List<Issue> get myTasks => _myTasks;
  List<Fund> get funds => _funds;
  bool get isLoading => _isLoading;

  Future<void> loadMyReports() async {
    _isLoading = true;
    notifyListeners();

    _myReports = await ApiService.getMyReports();

    _isLoading = false;
    notifyListeners();
  }

  Future<void> loadMyTasks() async {
    _isLoading = true;
    notifyListeners();

    _myTasks = await ApiService.getMyTasks();

    _isLoading = false;
    notifyListeners();
  }

  Future<void> loadWardIssues(String wardId) async {
    _isLoading = true;
    notifyListeners();

    _myTasks = await ApiService.getWardIssues(wardId);

    _isLoading = false;
    notifyListeners();
  }

  Future<void> loadFunds() async {
    _isLoading = true;
    notifyListeners();

    _funds = await ApiService.getFunds();

    _isLoading = false;
    notifyListeners();
  }

  Future<Map<String, dynamic>?> submitIssue({
    required double lat,
    required double lng,
    required String imagePath,
    String? wardId,
    String? category,
    String? priority,
    String? description,
  }) async {
    final title = 'Issue at ${lat.toStringAsFixed(4)}, ${lng.toStringAsFixed(4)}';
    return await ApiService.submitIssue(
      title: title,
      latitude: lat,
      longitude: lng,
      imagePath: imagePath,
      wardId: wardId,
      category: category,
      priority: priority,
      description: description,
    );
  }

  Future<Map<String, dynamic>?> resolveIssue({
    required String claimId,
    required String imagePath,
    String? notes,
  }) async {
    return await ApiService.resolveIssue(
      trackingId: claimId,
      imagePath: imagePath,
      notes: notes,
    );
  }

  Future<Map<String, dynamic>?> uploadBill({
    required String claimId,
    required String imagePath,
    double? amount,
  }) async {
    return await ApiService.uploadBill(
      trackingId: claimId,
      billPath: imagePath,
      amount: amount,
    );
  }
}
