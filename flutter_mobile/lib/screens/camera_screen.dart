import 'dart:io';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:geolocator/geolocator.dart';
import 'package:provider/provider.dart';
import '../config/theme.dart';
import '../services/api_service.dart';
import '../providers/issue_provider.dart';
import '../widgets/glass_card.dart';
import 'analysis_screen.dart';

class CameraScreen extends StatefulWidget {
  const CameraScreen({super.key});

  @override
  State<CameraScreen> createState() => _CameraScreenState();
}

class _CameraScreenState extends State<CameraScreen> {
  String _gpsStatus = 'acquiring'; // acquiring, locked, error
  Position? _position;
  String? _address;
  Map<String, dynamic>? _wardInfo;
  String? _error;

  @override
  void initState() {
    super.initState();
    _acquireLocation();
  }

  Future<void> _acquireLocation() async {
    setState(() {
      _gpsStatus = 'acquiring';
      _error = null;
    });

    try {
      // Check if location services are enabled
      bool serviceEnabled = await Geolocator.isLocationServiceEnabled();
      if (!serviceEnabled) {
        setState(() {
          _gpsStatus = 'error';
          _error = 'Location services are disabled. Please enable GPS.';
        });
        return;
      }

      // Check permissions
      LocationPermission permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
        if (permission == LocationPermission.denied) {
          setState(() {
            _gpsStatus = 'error';
            _error = 'Location permission denied. Please grant access.';
          });
          return;
        }
      }

      if (permission == LocationPermission.deniedForever) {
        setState(() {
          _gpsStatus = 'error';
          _error = 'Location permission permanently denied. Enable in settings.';
        });
        return;
      }

      // Get position
      final position = await Geolocator.getCurrentPosition(
        desiredAccuracy: LocationAccuracy.high,
        timeLimit: const Duration(seconds: 15),
      );

      setState(() {
        _position = position;
        _gpsStatus = 'locked';
      });

      // Get address
      final address = await ApiService.reverseGeocode(
        position.latitude,
        position.longitude,
      );
      if (mounted && address != null) {
        setState(() => _address = address);
      }

      // Get ward info
      final wardInfo = await ApiService.identifyWard(
        position.latitude,
        position.longitude,
      );
      if (mounted && wardInfo != null) {
        setState(() => _wardInfo = wardInfo);
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _gpsStatus = 'error';
          _error = 'Unable to get location. Please try again.';
        });
      }
    }
  }

  Future<void> _captureImage({bool fromGallery = false}) async {
    if (_position == null) return;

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

  @override
  Widget build(BuildContext context) {
    final bool canCapture = _gpsStatus == 'locked' && _position != null;

    return Scaffold(
      backgroundColor: AppColors.background,
      body: SafeArea(
        child: Column(
          children: [
            // Header
            Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  TextButton.icon(
                    onPressed: () => Navigator.pop(context),
                    icon: const Icon(Icons.arrow_back_ios, size: 16),
                    label: const Text('Cancel'),
                    style: TextButton.styleFrom(
                      foregroundColor: AppColors.primary,
                      padding: EdgeInsets.zero,
                    ),
                  ),
                  const SizedBox(height: 12),
                  const Text(
                    'Report Issue',
                    style: TextStyle(
                      fontSize: 28,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 4),
                  const Text(
                    'Capture infrastructure defect with GPS tag',
                    style: TextStyle(
                      fontSize: 14,
                      color: AppColors.textSecondary,
                    ),
                  ),
                ],
              ),
            ),

            // GPS Status Card
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: GlassCard(
                borderColor: _gpsStatus == 'locked'
                    ? AppColors.success
                    : _gpsStatus == 'error'
                        ? AppColors.error
                        : AppColors.warning,
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Container(
                            width: 44,
                            height: 44,
                            decoration: BoxDecoration(
                              color: (_gpsStatus == 'locked'
                                      ? AppColors.success
                                      : _gpsStatus == 'error'
                                          ? AppColors.error
                                          : AppColors.warning)
                                  .withOpacity(0.2),
                              borderRadius: BorderRadius.circular(12),
                            ),
                            child: Icon(
                              _gpsStatus == 'locked'
                                  ? Icons.location_on
                                  : _gpsStatus == 'error'
                                      ? Icons.warning_rounded
                                      : Icons.satellite_alt,
                              color: _gpsStatus == 'locked'
                                  ? AppColors.success
                                  : _gpsStatus == 'error'
                                      ? AppColors.error
                                      : AppColors.warning,
                            ),
                          ),
                          const SizedBox(width: 12),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  _gpsStatus == 'locked'
                                      ? 'GPS LOCKED'
                                      : _gpsStatus == 'error'
                                          ? 'GPS ERROR'
                                          : 'ACQUIRING GPS...',
                                  style: TextStyle(
                                    fontSize: 14,
                                    fontWeight: FontWeight.w700,
                                    color: _gpsStatus == 'locked'
                                        ? AppColors.success
                                        : _gpsStatus == 'error'
                                            ? AppColors.error
                                            : AppColors.warning,
                                  ),
                                ),
                                const SizedBox(height: 2),
                                Text(
                                  _gpsStatus == 'locked'
                                      ? 'Accuracy: ±${_position!.accuracy.toStringAsFixed(0)}m'
                                      : _gpsStatus == 'error'
                                          ? _error ?? 'Location error'
                                          : 'Please wait...',
                                  style: const TextStyle(
                                    fontSize: 12,
                                    color: AppColors.textSecondary,
                                  ),
                                ),
                              ],
                            ),
                          ),
                          if (_gpsStatus == 'error')
                            IconButton(
                              onPressed: _acquireLocation,
                              icon: const Icon(Icons.refresh),
                              color: AppColors.primary,
                            ),
                        ],
                      ),
                      if (_position != null) ...[
                        const SizedBox(height: 16),
                        Row(
                          children: [
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  const Text(
                                    'LATITUDE',
                                    style: TextStyle(
                                      fontSize: 10,
                                      fontWeight: FontWeight.w700,
                                      color: AppColors.textSecondary,
                                    ),
                                  ),
                                  const SizedBox(height: 4),
                                  Text(
                                    _position!.latitude.toStringAsFixed(6),
                                    style: const TextStyle(
                                      fontSize: 15,
                                      fontWeight: FontWeight.w600,
                                      fontFamily: 'monospace',
                                    ),
                                  ),
                                ],
                              ),
                            ),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  const Text(
                                    'LONGITUDE',
                                    style: TextStyle(
                                      fontSize: 10,
                                      fontWeight: FontWeight.w700,
                                      color: AppColors.textSecondary,
                                    ),
                                  ),
                                  const SizedBox(height: 4),
                                  Text(
                                    _position!.longitude.toStringAsFixed(6),
                                    style: const TextStyle(
                                      fontSize: 15,
                                      fontWeight: FontWeight.w600,
                                      fontFamily: 'monospace',
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ),
                        if (_address != null) ...[
                          const SizedBox(height: 16),
                          const Divider(color: AppColors.surfaceLight),
                          const SizedBox(height: 12),
                          const Text(
                            'ADDRESS',
                            style: TextStyle(
                              fontSize: 10,
                              fontWeight: FontWeight.w700,
                              color: AppColors.textSecondary,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            _address!,
                            style: const TextStyle(
                              fontSize: 13,
                              color: AppColors.textPrimary,
                              height: 1.4,
                            ),
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                          ),
                        ],
                        if (_wardInfo != null) ...[
                          const SizedBox(height: 12),
                          Container(
                            padding: const EdgeInsets.all(12),
                            decoration: BoxDecoration(
                              color: AppColors.primary.withOpacity(0.1),
                              borderRadius: BorderRadius.circular(8),
                            ),
                            child: Row(
                              children: [
                                const Icon(
                                  Icons.location_city,
                                  size: 18,
                                  color: AppColors.primary,
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: Column(
                                    crossAxisAlignment: CrossAxisAlignment.start,
                                    children: [
                                      const Text(
                                        'WARD DETECTED',
                                        style: TextStyle(
                                          fontSize: 10,
                                          fontWeight: FontWeight.w700,
                                          color: AppColors.primary,
                                        ),
                                      ),
                                      Text(
                                        '${_wardInfo!['ward'] ?? 'Unknown'} (${_wardInfo!['code'] ?? ''}) - ${_wardInfo!['zone'] ?? ''}',
                                        style: const TextStyle(
                                          fontSize: 13,
                                          fontWeight: FontWeight.w600,
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ],
                    ],
                  ),
                ),
              ),
            ),

            // Camera Capture Area
            Expanded(
              child: Center(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    // Capture Button
                    GestureDetector(
                      onTap: canCapture ? () => _captureImage() : null,
                      child: AnimatedContainer(
                        duration: const Duration(milliseconds: 300),
                        width: 160,
                        height: 160,
                        decoration: BoxDecoration(
                          gradient: canCapture
                              ? AppColors.primaryGradient
                              : null,
                          color: canCapture ? null : AppColors.surface,
                          shape: BoxShape.circle,
                          boxShadow: canCapture
                              ? [
                                  BoxShadow(
                                    color: AppColors.primary.withOpacity(0.4),
                                    blurRadius: 30,
                                    spreadRadius: 5,
                                  ),
                                ]
                              : null,
                        ),
                        child: Column(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            Icon(
                              Icons.camera_alt_rounded,
                              size: 56,
                              color: canCapture
                                  ? Colors.white
                                  : AppColors.textTertiary,
                            ),
                            const SizedBox(height: 8),
                            Text(
                              canCapture ? 'TAP TO CAPTURE' : 'WAITING FOR GPS',
                              style: TextStyle(
                                fontSize: 11,
                                fontWeight: FontWeight.w700,
                                color: canCapture
                                    ? Colors.white
                                    : AppColors.textTertiary,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(height: 24),

                    // Gallery Button
                    TextButton.icon(
                      onPressed: canCapture ? () => _captureImage(fromGallery: true) : null,
                      icon: const Icon(Icons.photo_library_rounded),
                      label: const Text('Choose from Gallery'),
                      style: TextButton.styleFrom(
                        foregroundColor: canCapture
                            ? AppColors.primary
                            : AppColors.textTertiary,
                      ),
                    ),
                    const SizedBox(height: 16),

                    Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 40),
                      child: Text(
                        canCapture
                            ? 'GPS location will be automatically tagged to your photo'
                            : 'Please wait for GPS lock before capturing',
                        textAlign: TextAlign.center,
                        style: const TextStyle(
                          fontSize: 13,
                          color: AppColors.textSecondary,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
