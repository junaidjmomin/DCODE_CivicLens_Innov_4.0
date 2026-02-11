import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'dart:ui';
import '../config/theme.dart';
import '../providers/auth_provider.dart';
import '../widgets/glass_card.dart';
import 'home_screen.dart';

class SurveyorLoginScreen extends StatefulWidget {
  const SurveyorLoginScreen({super.key});

  @override
  State<SurveyorLoginScreen> createState() => _SurveyorLoginScreenState();
}

class _SurveyorLoginScreenState extends State<SurveyorLoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _emailController = TextEditingController();
  final _aadharController = TextEditingController();
  final _passwordController = TextEditingController();
  bool _obscurePassword = true;
  bool _isLoading = false;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    // Pre-fill demo credentials for convenience
    _emailController.text = 'surveyor@civiclens.com';
    _passwordController.text = 'demo123';
  }

  @override
  void dispose() {
    _emailController.dispose();
    _aadharController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  Future<void> _login() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final authProvider = context.read<AuthProvider>();
      // We pass email and password, ignoring Aadhar for backend auth but collecting it in UI
      final success = await authProvider.loginAsSurveyorWithCredentials(
        _emailController.text.trim(),
        _passwordController.text.trim(),
      );

      if (success && mounted) {
        // Navigate to Home Screen (Surveyor Dashboard) after successful login
        Navigator.of(context).pushReplacement(
          MaterialPageRoute(builder: (_) => const HomeScreen()),
        );
      } else if (mounted) {
        setState(() {
          _errorMessage = authProvider.error ?? 'Invalid credentials or connection error';
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _errorMessage = 'Connection failed. Is the backend running?';
        });
      }
    } finally {
      if (mounted) {
        setState(() => _isLoading = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.background,
      body: Stack(
        children: [
          // Dynamic Background (Blue theme for Surveyor)
          Positioned(
            top: -100,
            right: -50,
            child: Container(
              width: 400,
              height: 400,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: AppColors.primary.withValues(alpha: 0.15),
              ),
            ).animate(onPlay: (controller) => controller.repeat(reverse: true))
             .scale(duration: 5.seconds, begin: const Offset(1, 1), end: const Offset(1.2, 1.2)),
          ),
          Positioned(
            bottom: -50,
            left: -100,
            child: Container(
              width: 500,
              height: 500,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: Colors.blueAccent.withValues(alpha: 0.1),
              ),
            ).animate(onPlay: (controller) => controller.repeat(reverse: true))
             .scale(delay: 2.seconds, duration: 6.seconds, begin: const Offset(1, 1), end: const Offset(1.1, 1.1)),
          ),
          
          // Blur Overlay
          BackdropFilter(
            filter: ImageFilter.blur(sigmaX: 50, sigmaY: 50),
            child: Container(color: Colors.transparent),
          ),

          // Main content
          SafeArea(
            child: SingleChildScrollView(
              padding: const EdgeInsets.symmetric(horizontal: 24),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const SizedBox(height: 20),
                  
                  // Back Button - aligned left
                  Align(
                    alignment: Alignment.centerLeft,
                    child: TextButton.icon(
                      onPressed: () => Navigator.pop(context),
                      icon: const Icon(Icons.arrow_back_ios_new_rounded, size: 16),
                      label: const Text('Back'),
                      style: TextButton.styleFrom(
                        foregroundColor: AppColors.textPrimary,
                        padding: EdgeInsets.zero,
                      ),
                    ),
                  ).animate().fadeIn().moveX(begin: -10, end: 0),
                  
                  const SizedBox(height: 40),
                  
                  // Header
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                        decoration: BoxDecoration(
                          color: AppColors.primary.withValues(alpha: 0.1),
                          borderRadius: BorderRadius.circular(20),
                          border: Border.all(color: AppColors.primary.withValues(alpha: 0.2)),
                        ),
                        child: const Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(Icons.radar_outlined, size: 14, color: AppColors.primary),
                            SizedBox(width: 8),
                            Text(
                              'SURVEYOR ACCESS',
                              style: TextStyle(
                                fontSize: 10,
                                fontWeight: FontWeight.bold,
                                color: AppColors.primary,
                                letterSpacing: 1.5,
                              ),
                            ),
                          ],
                        ),
                      ).animate().fadeIn().moveX(begin: -20, end: 0),
                      
                      const SizedBox(height: 24),
                      
                      const Text(
                        'Field Surveyor',
                        style: TextStyle(
                          fontSize: 38,
                          fontWeight: FontWeight.w300,
                          color: Colors.white,
                          letterSpacing: -1,
                          height: 1.1,
                        ),
                      ).animate().fadeIn(delay: 200.ms).moveX(begin: -20, end: 0),
                      
                      const Text(
                        'Login',
                        style: TextStyle(
                          fontSize: 38,
                          fontWeight: FontWeight.w900,
                          color: Colors.white,
                          letterSpacing: -1,
                          height: 1.1,
                        ),
                      ).animate().fadeIn(delay: 400.ms).moveX(begin: -20, end: 0),
                      
                      const SizedBox(height: 12),
                      Text(
                        'Sign in to report issues and verify field conditions.',
                        style: TextStyle(
                          fontSize: 15,
                          color: AppColors.textSecondary.withValues(alpha: 0.8),
                          height: 1.5,
                        ),
                      ).animate().fadeIn(delay: 600.ms),
                    ],
                  ),
                  
                  const SizedBox(height: 40),
                  
                  // Login Form
                  Form(
                    key: _formKey,
                    child: Column(
                      children: [
                        // Email Field
                        GlassCard(
                          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 4),
                          child: TextFormField(
                            controller: _emailController,
                            keyboardType: TextInputType.emailAddress,
                            style: const TextStyle(
                              fontSize: 16,
                              color: AppColors.textPrimary,
                            ),
                            decoration: InputDecoration(
                              hintText: 'Email Address',
                              hintStyle: TextStyle(
                                color: AppColors.textSecondary.withValues(alpha: 0.5),
                                fontSize: 16,
                              ),
                              border: InputBorder.none,
                              prefixIcon: Icon(
                                Icons.email_outlined,
                                color: AppColors.textSecondary.withValues(alpha: 0.5),
                                size: 22,
                              ),
                            ),
                            validator: (value) {
                              if (value == null || value.isEmpty) {
                                return 'Please enter your email';
                              }
                              return null;
                            },
                          ),
                        ).animate().fadeIn(delay: 700.ms).moveY(begin: 20, end: 0),
                        
                        const SizedBox(height: 16),

                        // Aadhaar Number Field (NEW)
                        GlassCard(
                          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 4),
                          child: TextFormField(
                            controller: _aadharController,
                            keyboardType: TextInputType.number,
                            maxLength: 12, // Standard Aadhaar length
                            style: const TextStyle(
                              fontSize: 16,
                              color: AppColors.textPrimary,
                              fontFamily: 'monospace',
                              letterSpacing: 1.2
                            ),
                            decoration: InputDecoration(
                              hintText: 'Aadhaar Number',
                              counterText: "", // Hide counter
                              hintStyle: TextStyle(
                                color: AppColors.textSecondary.withValues(alpha: 0.5),
                                fontSize: 16,
                                fontFamily: 'sans-serif', // Revert hint font
                                letterSpacing: 0
                              ),
                              border: InputBorder.none,
                              prefixIcon: Icon(
                                Icons.featured_video_outlined, // ID card icon
                                color: AppColors.textSecondary.withValues(alpha: 0.5),
                                size: 22,
                              ),
                            ),
                            validator: (value) {
                              if (value == null || value.isEmpty) {
                                return 'Please enter Aadhaar number';
                              }
                              if (value.length != 12) {
                                return 'Aadhaar must be 12 digits';
                              }
                              return null;
                            },
                          ),
                        ).animate().fadeIn(delay: 750.ms).moveY(begin: 20, end: 0),
                        
                        const SizedBox(height: 16),
                        
                        // Password Field
                        GlassCard(
                          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 4),
                          child: TextFormField(
                            controller: _passwordController,
                            obscureText: _obscurePassword,
                            style: const TextStyle(
                              fontSize: 16,
                              color: AppColors.textPrimary,
                            ),
                            decoration: InputDecoration(
                              hintText: 'Password',
                              hintStyle: TextStyle(
                                color: AppColors.textSecondary.withValues(alpha: 0.5),
                                fontSize: 16,
                              ),
                              border: InputBorder.none,
                              prefixIcon: Icon(
                                Icons.lock_outline,
                                color: AppColors.textSecondary.withValues(alpha: 0.5),
                                size: 22,
                              ),
                              suffixIcon: IconButton(
                                icon: Icon(
                                  _obscurePassword ? Icons.visibility_off_outlined : Icons.visibility_outlined,
                                  color: AppColors.textSecondary.withValues(alpha: 0.5),
                                  size: 22,
                                ),
                                onPressed: () {
                                  setState(() => _obscurePassword = !_obscurePassword);
                                },
                              ),
                            ),
                            validator: (value) {
                              if (value == null || value.isEmpty) {
                                return 'Please enter your password';
                              }
                              return null;
                            },
                          ),
                        ).animate().fadeIn(delay: 800.ms).moveY(begin: 20, end: 0),
                        
                        const SizedBox(height: 24),
                        
                        // Error Message
                        if (_errorMessage != null)
                          Container(
                            padding: const EdgeInsets.all(12),
                            decoration: BoxDecoration(
                              color: AppColors.error.withValues(alpha: 0.1),
                              borderRadius: BorderRadius.circular(12),
                              border: Border.all(color: AppColors.error.withValues(alpha: 0.3)),
                            ),
                            child: Row(
                              children: [
                                const Icon(Icons.error_outline, color: AppColors.error, size: 20),
                                const SizedBox(width: 10),
                                Expanded(
                                  child: Text(
                                    _errorMessage!,
                                    style: const TextStyle(
                                      color: AppColors.error,
                                      fontSize: 13,
                                    ),
                                  ),
                                ),
                              ],
                            ),
                          ).animate().fadeIn().shake(),
                        
                        if (_errorMessage != null) const SizedBox(height: 24),
                        
                        // Login Button
                        SizedBox(
                          width: double.infinity,
                          height: 56,
                          child: Container(
                            decoration: BoxDecoration(
                              borderRadius: BorderRadius.circular(16),
                              gradient: AppColors.primaryGradient,
                              boxShadow: [
                                BoxShadow(
                                  color: AppColors.primary.withValues(alpha: 0.4),
                                  blurRadius: 20,
                                  offset: const Offset(0, 8),
                                ),
                              ],
                            ),
                            child: ElevatedButton(
                              onPressed: _isLoading ? null : _login,
                              style: ElevatedButton.styleFrom(
                                backgroundColor: Colors.transparent,
                                shadowColor: Colors.transparent,
                                shape: RoundedRectangleBorder(
                                  borderRadius: BorderRadius.circular(16),
                                ),
                              ),
                              child: _isLoading
                                  ? const SizedBox(
                                      width: 24,
                                      height: 24,
                                      child: CircularProgressIndicator(
                                        strokeWidth: 2,
                                        color: Colors.white,
                                      ),
                                    )
                                  : const Row(
                                      mainAxisAlignment: MainAxisAlignment.center,
                                      children: [
                                        Icon(Icons.login_rounded, size: 20),
                                        SizedBox(width: 10),
                                        Text(
                                          'Sign In',
                                          style: TextStyle(
                                            fontSize: 17,
                                            fontWeight: FontWeight.w700,
                                          ),
                                        ),
                                      ],
                                    ),
                            ),
                          ),
                        ).animate().fadeIn(delay: 1000.ms).moveY(begin: 20, end: 0),
                        
                        const SizedBox(height: 32),
                        
                        // Demo Credentials Hint
                        GlassCard(
                          padding: const EdgeInsets.all(16),
                          borderColor: AppColors.info.withValues(alpha: 0.3),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                children: [
                                  Container(
                                    padding: const EdgeInsets.all(8),
                                    decoration: BoxDecoration(
                                      color: AppColors.info.withValues(alpha: 0.1),
                                      borderRadius: BorderRadius.circular(8),
                                    ),
                                    child: const Icon(
                                      Icons.info_outline_rounded,
                                      size: 18,
                                      color: AppColors.info,
                                    ),
                                  ),
                                  const SizedBox(width: 12),
                                  const Text(
                                    'Demo Credentials',
                                    style: TextStyle(
                                      fontSize: 14,
                                      fontWeight: FontWeight.w600,
                                      color: AppColors.textPrimary,
                                    ),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 12),
                              _buildCredentialRow('Email', 'surveyor@civiclens.com'),
                              const SizedBox(height: 8),
                              _buildCredentialRow('Password', 'demo123'),
                            ],
                          ),
                        ).animate().fadeIn(delay: 1200.ms),
                        
                        const SizedBox(height: 40),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildCredentialRow(String label, String value) {
    return Row(
      children: [
        SizedBox(
          width: 70,
          child: Text(
            label,
            style: TextStyle(
              fontSize: 12,
              color: AppColors.textSecondary.withValues(alpha: 0.7),
            ),
          ),
        ),
        Expanded(
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
            decoration: BoxDecoration(
              color: AppColors.surface,
              borderRadius: BorderRadius.circular(6),
            ),
            child: Text(
              value,
              style: const TextStyle(
                fontSize: 13,
                fontFamily: 'monospace',
                fontWeight: FontWeight.w600,
                color: AppColors.info,
              ),
            ),
          ),
        ),
      ],
    );
  }
}
