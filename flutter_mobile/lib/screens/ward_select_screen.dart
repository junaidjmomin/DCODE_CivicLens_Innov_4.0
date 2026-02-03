import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:flutter_animate/flutter_animate.dart';
import '../config/theme.dart';
import '../providers/auth_provider.dart';
import '../models/models.dart';
import '../widgets/glass_card.dart';
import 'home_screen.dart';
import 'login_screen.dart';

class WardSelectScreen extends StatefulWidget {
  const WardSelectScreen({super.key});

  @override
  State<WardSelectScreen> createState() => _WardSelectScreenState();
}

class _WardSelectScreenState extends State<WardSelectScreen> {
  Ward? _selectedWard;

  @override
  void initState() {
    super.initState();
    context.read<AuthProvider>().loadWards();
  }

  void _continue() async {
    if (_selectedWard == null) return;
    
    final authProvider = context.read<AuthProvider>();
    
    // Just select the ward - user is already logged in
    authProvider.selectWard(_selectedWard!);
    
    // Navigate to home screen if user is logged in
    if (authProvider.user != null && mounted) {
      Navigator.of(context).pushAndRemoveUntil(
        MaterialPageRoute(builder: (_) => const HomeScreen()),
        (route) => false,
      );
    } else if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Please login first'),
          backgroundColor: AppColors.error,
        ),
      );
    }
  }

  void _goBackToLogin() {
    // Logout the user and go back to login screen
    context.read<AuthProvider>().logout();
    Navigator.of(context).pushAndRemoveUntil(
      MaterialPageRoute(builder: (_) => const LoginScreen()),
      (route) => false,
    );
  }

  @override
  Widget build(BuildContext context) {
    final authProvider = context.watch<AuthProvider>();
    final wards = authProvider.wards;
    
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, result) {
        if (!didPop) {
          _goBackToLogin();
        }
      },
      child: Scaffold(
        backgroundColor: AppColors.background,
        body: SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Back Button
                TextButton.icon(
                  onPressed: _goBackToLogin,
                  icon: const Icon(Icons.arrow_back_ios_new_rounded, size: 20),
                  label: const Text('Back'),
                  style: TextButton.styleFrom(
                    foregroundColor: AppColors.textPrimary,
                    padding: EdgeInsets.zero,
                  ),
                ).animate().fadeIn().moveX(begin: -10, end: 0),
                const SizedBox(height: 24),
                
                // Title
                const Text(
                  'Select Ward',
                  style: TextStyle(
                    fontSize: 34,
                    fontWeight: FontWeight.w900,
                    letterSpacing: -1,
                  ),
                ).animate().fadeIn(delay: 100.ms).slideX(),
                const SizedBox(height: 8),
                const Text(
                  'Please select your assigned administrative ward to access the engineer dashboard.',
                  style: TextStyle(
                    fontSize: 15,
                    color: AppColors.textSecondary,
                    height: 1.5,
                  ),
                ).animate().fadeIn(delay: 200.ms),
                const SizedBox(height: 32),
                
                // Ward Selector
                Expanded(
                  child: wards.isEmpty
                      ? Center(
                          child: Column(
                            mainAxisAlignment: MainAxisAlignment.center,
                            children: [
                              const CircularProgressIndicator(color: AppColors.primary),
                              const SizedBox(height: 16),
                              const Text(
                                'Loading Wards...',
                                style: TextStyle(color: AppColors.textSecondary),
                              ),
                            ].animate().fadeIn(),
                          ),
                        )
                      : ListView.builder(
                          itemCount: wards.length,
                          itemBuilder: (context, index) {
                            final ward = wards[index];
                            final isSelected = _selectedWard?.id == ward.id;
                            
                            return Padding(
                              padding: const EdgeInsets.only(bottom: 12),
                              child: GlassCard(
                                onTap: () {
                                  setState(() => _selectedWard = ward);
                                },
                                borderColor: isSelected ? AppColors.primary : null,
                                child: Padding(
                                  padding: const EdgeInsets.all(16),
                                  child: Row(
                                    children: [
                                      Container(
                                        width: 48,
                                        height: 48,
                                        decoration: BoxDecoration(
                                          color: isSelected
                                              ? AppColors.primary.withValues(alpha: 0.2)
                                              : AppColors.surfaceLight,
                                          borderRadius: BorderRadius.circular(12),
                                        ),
                                        child: Icon(
                                          Icons.location_city_rounded,
                                          color: isSelected
                                              ? AppColors.primary
                                              : AppColors.textSecondary,
                                        ),
                                      ),
                                      const SizedBox(width: 16),
                                      Expanded(
                                        child: Column(
                                          crossAxisAlignment: CrossAxisAlignment.start,
                                          children: [
                                            Text(
                                              ward.name,
                                              style: const TextStyle(
                                                fontSize: 16,
                                                fontWeight: FontWeight.w600,
                                              ),
                                            ),
                                            const SizedBox(height: 4),
                                            Text(
                                              '${ward.code} • ${ward.zone}',
                                              style: const TextStyle(
                                                fontSize: 13,
                                                color: AppColors.textSecondary,
                                              ),
                                            ),
                                          ],
                                        ),
                                      ),
                                      if (isSelected)
                                        Container(
                                          width: 24,
                                          height: 24,
                                          decoration: const BoxDecoration(
                                            color: AppColors.primary,
                                            shape: BoxShape.circle,
                                          ),
                                          child: const Icon(
                                            Icons.check,
                                            size: 16,
                                            color: Colors.white,
                                          ),
                                        ).animate().scale(curve: Curves.elasticOut),
                                    ],
                                  ),
                                ),
                              ),
                            ).animate().fadeIn(delay: Duration(milliseconds: 300 + (index * 50))).slideY(begin: 0.1, end: 0);
                          },
                        ),
                ),
                
                // Info Text
                if (_selectedWard != null)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 16),
                    child: Text(
                      'You are logging in as the designated engineer for ${_selectedWard!.name}.',
                      style: const TextStyle(
                        fontSize: 13,
                        color: AppColors.textSecondary,
                      ),
                    ),
                  ).animate().fadeIn(),
                
                // Continue Button
                SizedBox(
                  width: double.infinity,
                  height: 56,
                  child: ElevatedButton(
                    onPressed: _selectedWard == null || authProvider.isLoading
                        ? null
                        : _continue,
                    style: ElevatedButton.styleFrom(
                      backgroundColor: _selectedWard == null
                          ? AppColors.surface
                          : AppColors.primary,
                      disabledBackgroundColor: AppColors.surface,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(16),
                      ),
                      elevation: _selectedWard == null ? 0 : 4,
                    ),
                    child: authProvider.isLoading
                        ? const SizedBox(
                            width: 24,
                            height: 24,
                            child: CircularProgressIndicator(
                              strokeWidth: 2,
                              color: Colors.white,
                            ),
                          )
                        : Text(
                            'Access Dashboard',
                            style: TextStyle(
                              fontSize: 17,
                              fontWeight: FontWeight.w700,
                              color: _selectedWard == null ? AppColors.textTertiary : Colors.white,
                            ),
                          ),
                  ),
                ).animate().fadeIn(delay: 500.ms).moveY(begin: 20, end: 0),
                const SizedBox(height: 24),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
