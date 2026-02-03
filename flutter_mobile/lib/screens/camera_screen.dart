
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:geolocator/geolocator.dart';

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
          _error = 'Location services are disabled';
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
            _error = 'Location permission denied';
          });
          return;
        }
      }

      if (permission == LocationPermission.deniedForever) {
        setState(() {
          _gpsStatus = 'error';
          _error = 'Permission permanently denied';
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
          _error = 'Unable to get location';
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
                          )
                          .animate(target: _gpsStatus != 'locked' ? 1 : 0)
                          .shimmer(duration: 2.seconds),
                          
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
                                          : 'ACQUIRING SATELLITES...',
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
                                      ? 'Precision: ±${_position!.accuracy.toInt()}m'
                                      : _error ?? 'Triangulating position...',
                                  style: const TextStyle(
                                    fontSize: 11,
                                    color: AppColors.textSecondary,
                                  ),
                                ),
                              ],
                            ),
                          ),
                          
                          if (_gpsStatus == 'error')
                            IconButton(
                              onPressed: _acquireLocation,
                              icon: const Icon(Icons.refresh_rounded),
                              color: AppColors.textPrimary,
                              style: IconButton.styleFrom(
                                backgroundColor: AppColors.surfaceLight,
                              ),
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
                                    const Icon(
                                      Icons.place_outlined,
                                      size: 14,
                                      color: AppColors.textTertiary,
                                    ),
                                    const SizedBox(width: 6),
                                    Expanded(
                                      child: Text(
                                        _address!,
                                        style: const TextStyle(
                                          fontSize: 12,
                                          color: AppColors.textSecondary,
                                          height: 1.3,
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                              ],
                              // Ward Info Section
                              const Divider(height: 24, color: AppColors.surfaceLight),
                              Row(
                                children: [
                                  Icon(
                                    Icons.location_city_rounded,
                                    size: 14,
                                    color: _wardInfo != null && _wardInfo!['ward'] != null
                                        ? AppColors.success
                                        : AppColors.warning,
                                  ),
                                  const SizedBox(width: 6),
                                  Expanded(
                                    child: Text(
                                      _wardInfo != null && _wardInfo!['ward'] != null
                                          ? 'Ward: ${_wardInfo!['ward']}'
                                          : 'Ward: Detecting...',
                                      style: TextStyle(
                                        fontSize: 12,
                                        fontWeight: FontWeight.w600,
                                        color: _wardInfo != null && _wardInfo!['ward'] != null
                                            ? AppColors.success
                                            : AppColors.warning,
                                      ),
                                    ),
                                  ),
                                  if (_wardInfo != null && _wardInfo!['ward'] != null)
                                    Container(
                                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                      decoration: BoxDecoration(
                                        color: AppColors.success.withValues(alpha: 0.15),
                                        borderRadius: BorderRadius.circular(4),
                                      ),
                                      child: const Text(
                                        'LOCKED',
                                        style: TextStyle(
                                          fontSize: 9,
                                          fontWeight: FontWeight.w700,
                                          color: AppColors.success,
                                        ),
                                      ),
                                    )
                                  else
                                    Container(
                                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                      decoration: BoxDecoration(
                                        color: AppColors.warning.withValues(alpha: 0.15),
                                        borderRadius: BorderRadius.circular(4),
                                      ),
                                      child: const Text(
                                        'PENDING',
                                        style: TextStyle(
                                          fontSize: 9,
                                          fontWeight: FontWeight.w700,
                                          color: AppColors.warning,
                                        ),
                                      ),
                                    ),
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
