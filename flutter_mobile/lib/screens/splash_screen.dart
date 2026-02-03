import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'dart:async';
import 'dart:ui';
import '../config/theme.dart';
import 'login_screen.dart';

class SplashScreen extends StatefulWidget {
  const SplashScreen({super.key});

  @override
  State<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends State<SplashScreen> {
  @override
  void initState() {
    super.initState();
    
    // Navigate after animations
    Timer(const Duration(milliseconds: 3500), () {
      if (mounted) {
        Navigator.of(context).pushReplacement(
          PageRouteBuilder(
            pageBuilder: (context, animation, secondaryAnimation) => const LoginScreen(),
            transitionsBuilder: (context, animation, secondaryAnimation, child) {
              return FadeTransition(opacity: animation, child: child);
            },
            transitionDuration: const Duration(milliseconds: 800),
          ),
        );
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.background,
      body: Stack(
        children: [
          // Dynamic Background Blobs
          Positioned(
            top: -100,
            left: -100,
            child: Container(
              width: 400,
              height: 400,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: AppColors.primary.withValues(alpha: 0.2),
              ),
            ).animate(onPlay: (controller) => controller.repeat(reverse: true))
             .scale(duration: 4.seconds, begin: const Offset(1, 1), end: const Offset(1.2, 1.2))
             .move(duration: 5.seconds, begin: const Offset(0, 0), end: const Offset(50, 50)),
          ),
          
          Positioned(
            bottom: -100,
            right: -100,
            child: Container(
              width: 350,
              height: 350,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: AppColors.accent.withValues(alpha: 0.2),
              ),
            ).animate(onPlay: (controller) => controller.repeat(reverse: true))
             .scale(delay: 1.seconds, duration: 4.seconds, begin: const Offset(1, 1), end: const Offset(1.3, 1.3))
             .move(delay: 1.seconds, duration: 5.seconds, begin: const Offset(0, 0), end: const Offset(-50, -50)),
          ),

          // Glass overlay for mesh effect
          BackdropFilter(
            filter: ImageFilter.blur(sigmaX: 60, sigmaY: 60),
            child: Container(color: Colors.transparent),
          ),

          // Content
          Center(
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                // Logo Container
                Container(
                  width: 140,
                  height: 140,
                  decoration: BoxDecoration(
                    gradient: AppColors.primaryGradient,
                    borderRadius: BorderRadius.circular(35),
                    boxShadow: [
                      BoxShadow(
                        color: AppColors.primary.withValues(alpha: 0.5),
                        blurRadius: 40,
                        spreadRadius: -5,
                      ),
                    ],
                  ),
                  child: const Icon(
                    Icons.security_rounded, // Changed icon to look more "verification" related
                    size: 70,
                    color: Colors.white,
                  ),
                )
                .animate()
                .fade(duration: 600.ms)
                .scale(duration: 800.ms, curve: Curves.elasticOut)
                .shimmer(delay: 1000.ms, duration: 1500.ms, color: Colors.white.withValues(alpha: 0.5)),

                const SizedBox(height: 40),

                // Title
                Text(
                  'CivicLens',
                  style: Theme.of(context).textTheme.displayLarge?.copyWith(
                    fontSize: 52,
                    letterSpacing: -1.5,
                  ),
                )
                .animate()
                .fadeIn(delay: 400.ms, duration: 600.ms)
                .moveY(begin: 20, end: 0, delay: 400.ms, curve: Curves.easeOut),

                const SizedBox(height: 8),

                // Subtitle
                Text(
                  'Infrastructure Verification Protocol',
                  style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                    color: AppColors.textSecondary,
                    letterSpacing: 2,
                    fontWeight: FontWeight.w500,
                  ),
                )
                .animate()
                .fadeIn(delay: 800.ms, duration: 600.ms)
                .moveY(begin: 10, end: 0, delay: 800.ms),

                const SizedBox(height: 60),

                // Loader or Status
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
                  decoration: BoxDecoration(
                    color: AppColors.surfaceLight.withValues(alpha: 0.5),
                    borderRadius: BorderRadius.circular(30),
                    border: Border.all(color: Colors.white.withValues(alpha: 0.1)),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: AppColors.accent,
                        ),
                      ),
                      const SizedBox(width: 12),
                      const Text(
                        'Initializing Core Systems...',
                        style: TextStyle(
                          color: AppColors.textSecondary,
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ],
                  ),
                )
                .animate()
                .fadeIn(delay: 1200.ms)
                .moveY(begin: 20, end: 0, delay: 1200.ms),
              ],
            ),
          ),
          
          // Version info
          Positioned(
            bottom: 40,
            left: 0,
            right: 0,
            child: Center(
              child: Text(
                'v1.0.0 • PROTOTYPE BUILD',
                style: TextStyle(
                  color: AppColors.textTertiary.withValues(alpha: 0.5),
                  fontSize: 10,
                  letterSpacing: 3,
                  fontWeight: FontWeight.bold,
                ),
              ).animate().fadeIn(delay: 2000.ms),
            ),
          ),
        ],
      ),
    );
  }
}
