class User {
  final String id;
  final String name;
  final String email;
  final String role;
  final String? wardId;

  User({
    required this.id,
    required this.name,
    required this.email,
    required this.role,
    this.wardId,
  });

  factory User.fromJson(Map<String, dynamic> json) {
    return User(
      id: json['id']?.toString() ?? '',
      name: json['name'] ?? '',
      email: json['email'] ?? '',
      role: json['role'] ?? 'SURVEYOR',
      wardId: json['ward_id']?.toString(),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'email': email,
      'role': role,
      'ward_id': wardId,
    };
  }

  bool get isSurveyor => role.toUpperCase() == 'SURVEYOR';
  bool get isEngineer => role.toUpperCase() == 'ENGINEER';
}

class Ward {
  final String id;
  final String name;
  final String code;
  final String zone;

  Ward({
    required this.id,
    required this.name,
    required this.code,
    required this.zone,
  });

  factory Ward.fromJson(Map<String, dynamic> json) {
    return Ward(
      id: json['id']?.toString() ?? '',
      name: json['name'] ?? '',
      code: json['code'] ?? '',
      zone: json['zone'] ?? '',
    );
  }
}

class Issue {
  final String id;
  final String trackingId;
  final String title;
  final String? description;
  final String issueType;
  final String status;
  final String priority;
  final double latitude;
  final double longitude;
  final String? address;
  final List<String> imageUrls;
  final double? riskScore;
  final Map<String, dynamic>? aiAnalysis;
  final DateTime createdAt;
  final String? wardId;

  Issue({
    required this.id,
    required this.trackingId,
    required this.title,
    this.description,
    required this.issueType,
    required this.status,
    required this.priority,
    required this.latitude,
    required this.longitude,
    this.address,
    required this.imageUrls,
    this.riskScore,
    this.aiAnalysis,
    required this.createdAt,
    this.wardId,
  });

  factory Issue.fromJson(Map<String, dynamic> json) {
    return Issue(
      id: json['id']?.toString() ?? '',
      trackingId: json['tracking_id'] ?? '',
      title: json['title'] ?? '',
      description: json['description'],
      issueType: json['issue_type'] ?? 'unknown',
      status: json['status'] ?? 'pending',
      priority: json['priority'] ?? 'medium',
      latitude: (json['latitude'] as num?)?.toDouble() ?? 0.0,
      longitude: (json['longitude'] as num?)?.toDouble() ?? 0.0,
      address: json['address'],
      imageUrls: (json['image_urls'] as List<dynamic>?)?.cast<String>() ?? [],
      riskScore: (json['risk_score'] as num?)?.toDouble(),
      aiAnalysis: json['ai_analysis'] as Map<String, dynamic>?,
      createdAt: DateTime.tryParse(json['created_at'] ?? '') ?? DateTime.now(),
      wardId: json['ward_id']?.toString(),
    );
  }

  String get displayType => issueType.replaceAll('_', ' ').toUpperCase();
  String get displayStatus => status.replaceAll('_', ' ').toUpperCase();
}

class Fund {
  final String id;
  final String issueTrackingId;
  final String status;
  final double? approvedAmount;
  final String? contractorName;
  final String? gstNumber;

  Fund({
    required this.id,
    required this.issueTrackingId,
    required this.status,
    this.approvedAmount,
    this.contractorName,
    this.gstNumber,
  });

  factory Fund.fromJson(Map<String, dynamic> json) {
    return Fund(
      id: json['id']?.toString() ?? '',
      issueTrackingId: json['issue_tracking_id'] ?? '',
      status: json['status'] ?? 'pending',
      approvedAmount: (json['approved_amount'] as num?)?.toDouble(),
      contractorName: json['contractor_name'],
      gstNumber: json['gst_number'],
    );
  }
}

class LocationData {
  final double latitude;
  final double longitude;
  final double? accuracy;
  final double? altitude;
  final DateTime timestamp;

  LocationData({
    required this.latitude,
    required this.longitude,
    this.accuracy,
    this.altitude,
    required this.timestamp,
  });
}
