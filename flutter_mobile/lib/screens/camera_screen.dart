
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:geolocator/geolocator.dart';
import 'package:geolocator_android/geolocator_android.dart';

import 'package:flutter_animate/flutter_animate.dart';
import '../config/theme.dart';
import '../services/api_service.dart';

import '../widgets/glass_card.dart';
import 'analysis_screen.dart';

class CameraScreen extends StatefulWidget {
  const CameraScreen({super.key});

  @override
  State<CameraScreen> createState() => _CameraScreenState();
}

class _CameraScreenState extends State<CameraScreen> {
  String _gpsStatus = 'idle'; // idle, acquiring, locked, error
  Position? _position;
  String? _address;
  Map<String, dynamic>? _wardInfo;
  String? _error;

  @override
  void initState() {
    super.initState();
    _acquireLocation();
  }

  Future<void> _acquireLocation({bool force = false}) async {
    if (_gpsStatus == 'acquiring' && !force) return;

    debugPrint('CivicLens: Starting location acquisition...');
    if (mounted) {
      setState(() {
        _gpsStatus = 'acquiring';
        _error = null;
      });
    }

    try {
      bool serviceEnabled = await Geolocator.isLocationServiceEnabled();
      if (!serviceEnabled) {
        debugPrint('CivicLens: Location services disabled');
        setState(() { _gpsStatus = 'error'; _error = 'Location disabled'; });
        return;
      }

      LocationPermission permission = await Geolocator.checkPermission();
      debugPrint('CivicLens: Permission state: $permission');
      
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
        if (permission == LocationPermission.denied) {
          debugPrint('CivicLens: Permission denied');
          setState(() { _gpsStatus = 'error'; _error = 'Permission denied'; });
          return;
        }
      }

      if (permission == LocationPermission.deniedForever) {
        debugPrint('CivicLens: Permission permanently denied');
        setState(() { _gpsStatus = 'error'; _error = 'Permanent permission error'; });
        return;
      }

      // Step 1: Immediate last known position
      debugPrint('CivicLens: Fetching last known position...');
      final lastKnown = await Geolocator.getLastKnownPosition();
      if (lastKnown != null && mounted) {
        debugPrint('CivicLens: Last known: ${lastKnown.latitude}, ${lastKnown.longitude}');
        setState(() {
          _position = lastKnown;
          _gpsStatus = 'locked';
        });
        _updateAddressAndWard(lastKnown.latitude, lastKnown.longitude);
      }

      // Step 2: Fresh GPS Fix with high accuracy and Android-specific settings
      debugPrint('CivicLens: Requesting fresh GPS fix...');
      
      final androidSettings = AndroidSettings(
        accuracy: LocationAccuracy.high,
        distanceFilter: 0,
        forceLocationManager: true, // Vital for some Android devices
        intervalDuration: Duration(seconds: 5),
      );

      final position = await Geolocator.getCurrentPosition(
        locationSettings: androidSettings,
        timeLimit: const Duration(seconds: 12), // Faster primary timeout
      );

      debugPrint('CivicLens: Fresh fix: ${position.latitude}, ${position.longitude}');
      if (mounted) {
        setState(() {
          _position = position;
          _gpsStatus = 'locked';
        });
        _updateAddressAndWard(position.latitude, position.longitude);
      }
    } catch (e) {
      debugPrint('CivicLens: High accuracy error: $e. Trying coarse fallback...');
      try {
        final coarsePosition = await Geolocator.getCurrentPosition(
          locationSettings: const LocationSettings(
            accuracy: LocationAccuracy.low,
            distanceFilter: 0,
          ),
          timeLimit: const Duration(seconds: 10),
        );
        debugPrint('CivicLens: Coarse fix obtained.');
        if (mounted) {
          setState(() {
            _position = coarsePosition;
            _gpsStatus = 'locked';
          });
          _updateAddressAndWard(coarsePosition.latitude, coarsePosition.longitude);
        }
      } catch (e2) {
        debugPrint('CivicLens: Coarse fallback failed: $e2');
        if (mounted) {
          if (_position != null) {
            setState(() { _gpsStatus = 'locked'; });
          } else {
            setState(() {
              _gpsStatus = 'error';
              _error = 'GPS Signal Weak. Visit an open area.';
            });
          }
        }
      }
    }
  }

  Future<void> _updateAddressAndWard(double lat, double lng) async {
    final results = await Future.wait([
      ApiService.reverseGeocode(lat, lng),
      ApiService.identifyWard(lat, lng),
    ]);

    if (mounted) {
      setState(() {
        _address = results[0] as String?;
        _wardInfo = results[1] as Map<String, dynamic>?;
      });
    }
  }

  Future<void> _captureImage({bool fromGallery = false}) async {
    if (_position == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please wait for location lock')),
      );
      return;
    }

    final picker = ImagePicker();
    final XFile? image = await picker.pickImage(
      source: fromGallery ? ImageSource.gallery : ImageSource.camera,
      imageQuality: 85,
      maxWidth: 1920,
      maxHeight: 1920,
    );

    if (image != null && mounted) {
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => AnalysisScreen(
            imagePath: image.path,
            position: _position!,
            address: _address,
            wardInfo: _wardInfo,
          ),
        ),
      );
    }
  }

  void _showManualLocationDialog() {
    final latController = TextEditingController(text: _position?.latitude.toString() ?? '');
    final lngController = TextEditingController(text: _position?.longitude.toString() ?? '');

    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: AppColors.surface,
        title: const Text('Manual Coordinates (Debug)'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: latController,
              decoration: const InputDecoration(labelText: 'Latitude'),
              keyboardType: TextInputType.number,
            ),
            TextField(
              controller: lngController,
              decoration: const InputDecoration(labelText: 'Longitude'),
              keyboardType: TextInputType.number,
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            onPressed: () async {
              final lat = double.tryParse(latController.text);
              final lng = double.tryParse(lngController.text);
              if (lat != null && lng != null) {
                Navigator.pop(context);
                setState(() {
                  _gpsStatus = 'locked';
                  _position = Position(
                    latitude: lat,
                    longitude: lng,
                    timestamp: DateTime.now(),
                    accuracy: 0,
                    altitude: 0,
                    heading: 0,
                    speed: 0,
                    speedAccuracy: 0,
                    altitudeAccuracy: 0,
                    headingAccuracy: 0,
                  );
                });
                
                // Refresh ward info for these coordinates
                final wardInfo = await ApiService.identifyWard(lat, lng);
                final address = await ApiService.reverseGeocode(lat, lng);
                if (mounted) {
                  setState(() {
                    _wardInfo = wardInfo;
                    _address = address;
                  });
                }
              }
            },
            child: const Text('Override'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    debugPrint('CivicLens: CameraScreen build. GPS: $_gpsStatus, Pos: ${_position != null ? 'Yes' : 'No'}');
    final bool canCapture = _gpsStatus == 'locked' && _position != null;

    return Scaffold(
      backgroundColor: AppColors.background,
      body: SafeArea(
        child: Column(
          children: [
            // Header
            Padding(
              padding: const EdgeInsets.all(16),
              child: Row(
                children: [
                  IconButton(
                    onPressed: () => Navigator.pop(context),
                    icon: const Icon(Icons.arrow_back_ios_new_rounded, size: 20),
                    style: IconButton.styleFrom(
                      backgroundColor: AppColors.surface,
                      foregroundColor: AppColors.textPrimary,
                    ),
                  ),
                  const SizedBox(width: 16),
                  const Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Report Issue',
                        style: TextStyle(
                          fontSize: 24,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      Text(
                        'Geotagged Capture',
                        style: TextStyle(
                          fontSize: 12,
                          color: AppColors.textSecondary,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ).animate().fadeIn().moveY(begin: -20, end: 0),

            // GPS Status Card
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: GestureDetector(
                onLongPress: () => _showManualLocationDialog(),
                child: GlassCard(
                  borderColor: _gpsStatus == 'locked'
                      ? AppColors.success
                      : _gpsStatus == 'error'
                          ? AppColors.error
                          : AppColors.warning,
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      children: [
                        Row(
                          children: [
                            Container(
                              padding: const EdgeInsets.all(10),
                              decoration: BoxDecoration(
                                color: (_gpsStatus == 'locked'
                                        ? AppColors.success
                                        : _gpsStatus == 'error'
                                            ? AppColors.error
                                            : AppColors.warning)
                                    .withValues(alpha: 0.1),
                                borderRadius: BorderRadius.circular(12),
                              ),
                              child: Icon(
                                _gpsStatus == 'locked'
                                    ? Icons.my_location_rounded
                                    : _gpsStatus == 'error'
                                        ? Icons.location_off_rounded
                                        : Icons.satellite_alt_rounded,
                                color: _gpsStatus == 'locked'
                                    ? AppColors.success
                                    : _gpsStatus == 'error'
                                        ? AppColors.error
                                        : AppColors.warning,
                                size: 24,
                              ),
                            ).animate(target: _gpsStatus != 'locked' ? 1 : 0).shimmer(duration: 2.seconds),
                            const SizedBox(width: 12),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    _gpsStatus == 'locked'
                                        ? 'LOCATION LOCKED'
                                        : _gpsStatus == 'error'
                                            ? 'LOCATION ERROR'
                                            : 'ACQUIRING POSITION...',
                                    style: TextStyle(
                                      fontSize: 14,
                                      fontWeight: FontWeight.w800,
                                      color: _gpsStatus == 'locked'
                                          ? AppColors.success
                                          : _gpsStatus == 'error'
                                              ? AppColors.error
                                              : AppColors.warning,
                                      letterSpacing: 0.5,
                                    ),
                                  ),
                                  const SizedBox(height: 2),
                                  Text(
                                    _gpsStatus == 'locked'
                                        ? 'Precision: ±${_position?.accuracy.toInt() ?? 0}m'
                                        : _error ?? 'Optimizing satellite connection...',
                                    style: const TextStyle(
                                      fontSize: 11,
                                      color: AppColors.textSecondary,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                            if (_gpsStatus == 'error' || _gpsStatus == 'locked')
                              IconButton(
                                onPressed: () => _acquireLocation(force: true),
                                icon: const Icon(Icons.refresh_rounded),
                                color: AppColors.textPrimary,
                                style: IconButton.styleFrom(backgroundColor: AppColors.surfaceLight),
                                tooltip: 'Refresh GPS',
                              ),
                          ],
                        ),
                        if (_position != null) ...[
                          const SizedBox(height: 16),
                          Container(
                            padding: const EdgeInsets.all(12),
                            decoration: BoxDecoration(
                              color: AppColors.surface,
                              borderRadius: BorderRadius.circular(12),
                              border: Border.all(color: AppColors.surfaceLight),
                            ),
                            child: Column(
                              children: [
                                Row(
                                  children: [
                                    Expanded(
                                      child: _LocationDetail(
                                        label: 'LATITUDE',
                                        value: _position!.latitude.toStringAsFixed(6),
                                      ),
                                    ),
                                    Container(width: 1, height: 24, color: AppColors.surfaceLight),
                                    Expanded(
                                      child: _LocationDetail(
                                        label: 'LONGITUDE',
                                        value: _position!.longitude.toStringAsFixed(6),
                                      ),
                                    ),
                                  ],
                                ),
                                if (_address != null) ...[
                                  const Divider(height: 24, color: AppColors.surfaceLight),
                                  Row(
                                    crossAxisAlignment: CrossAxisAlignment.start,
                                    children: [
                                      const Icon(Icons.place_outlined, size: 14, color: AppColors.textTertiary),
                                      const SizedBox(width: 6),
                                      Expanded(
                                        child: Text(
                                          _address!,
                                          style: const TextStyle(fontSize: 12, color: AppColors.textSecondary, height: 1.3),
                                        ),
                                      ),
                                    ],
                                  ),
                                ],
                                const Divider(height: 24, color: AppColors.surfaceLight),
                                Row(
                                  children: [
                                    Icon(
                                      Icons.location_city_rounded,
                                      size: 14,
                                      color: _wardInfo != null && _wardInfo!['ward'] != null ? AppColors.success : AppColors.warning,
                                    ),
                                    const SizedBox(width: 6),
                                    Expanded(
                                      child: Text(
                                        _wardInfo != null && _wardInfo!['ward'] != null ? 'Ward: ${_wardInfo!['ward']}' : 'Ward: Detecting...',
                                        style: TextStyle(
                                          fontSize: 12,
                                          fontWeight: FontWeight.w600,
                                          color: _wardInfo != null && _wardInfo!['ward'] != null ? AppColors.success : AppColors.warning,
                                        ),
                                      ),
                                    ),
                                    if (_wardInfo != null && _wardInfo!['ward'] != null)
                                      _buildStatusBadge('LOCKED', AppColors.success)
                                    else
                                      _buildStatusBadge('PENDING', AppColors.warning),
                                  ],
                                ),
                              ],
                            ),
                          ),
                        ],
                      ],
                    ),
                  ),
                ),
              ).animate().fadeIn(delay: 200.ms).moveY(begin: 20, end: 0),
            ),

            // Main Action Area
            Expanded(
              child: Center(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    GestureDetector(
                      onTap: canCapture ? () => _captureImage() : null,
                      child: Stack(
                        alignment: Alignment.center,
                        children: [
                          if (canCapture)
                            Container(
                              width: 200,
                              height: 200,
                              decoration: BoxDecoration(
                                shape: BoxShape.circle,
                                color: AppColors.primary.withValues(alpha: 0.1),
                              ),
                            ).animate(onPlay: (c) => c.repeat(reverse: true))
                             .scale(begin: const Offset(1,1), end: const Offset(1.2, 1.2), duration: 2.seconds),
                             
                          Container(
                            width: 160,
                            height: 160,
                            decoration: BoxDecoration(
                              shape: BoxShape.circle,
                              gradient: canCapture ? AppColors.primaryGradient : null,
                              color: canCapture ? null : AppColors.surfaceLight,
                              boxShadow: canCapture
                                  ? [
                                      BoxShadow(
                                        color: AppColors.primary.withValues(alpha: 0.4),
                                        blurRadius: 40,
                                        spreadRadius: 0,
                                      ),
                                    ]
                                  : null,
                              border: Border.all(
                                color: canCapture ? Colors.white.withValues(alpha: 0.2) : Colors.transparent,
                                width: 4,
                              ),
                            ),
                            child: Icon(
                              Icons.camera_rounded,
                              size: 64,
                              color: canCapture ? Colors.white : AppColors.textTertiary,
                            ),
                          ),
                        ],
                      ),
                    ).animate().scale(delay: 400.ms, curve: Curves.elasticOut),
                    
                    const SizedBox(height: 32),
                    
                    TextButton.icon(
                      onPressed: canCapture ? () => _captureImage(fromGallery: true) : null,
                      icon: const Icon(Icons.photo_library_outlined),
                      label: const Text('UPLOAD FROM GALLERY'),
                      style: TextButton.styleFrom(
                        foregroundColor: canCapture ? AppColors.textPrimary : AppColors.textTertiary,
                        backgroundColor: AppColors.surface,
                        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(30)),
                      ),
                    ).animate().fadeIn(delay: 600.ms),
                    
                    const SizedBox(height: 24),
                    
                    Text(
                      canCapture
                          ? 'Ready to capture infrastructure data'
                          : 'Waiting for GPS signal...',
                      style: TextStyle(
                        fontSize: 12,
                        color: canCapture ? AppColors.success : AppColors.warning,
                        fontWeight: FontWeight.w600,
                        letterSpacing: 0.5,
                      ),
                    ).animate().fadeIn(delay: 800.ms),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildStatusBadge(String text, Color color) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.15),
        borderRadius: BorderRadius.circular(4),
      ),
      child: Text(
        text,
        style: TextStyle(
          fontSize: 9,
          fontWeight: FontWeight.w700,
          color: color,
        ),
      ),
    );
  }
}

class _LocationDetail extends StatelessWidget {
  final String label;
  final String value;

  const _LocationDetail({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Text(
          label,
          style: const TextStyle(
            fontSize: 9,
            fontWeight: FontWeight.w800,
            color: AppColors.textTertiary,
            letterSpacing: 1,
          ),
        ),
        const SizedBox(height: 4),
        Text(
          value,
          style: const TextStyle(
            fontSize: 14,
            fontWeight: FontWeight.w700,
            fontFamily: 'monospace',
            color: AppColors.textPrimary,
          ),
        ),
      ],
    );
  }
}
