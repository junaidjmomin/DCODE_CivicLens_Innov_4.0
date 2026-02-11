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
  final TextEditingController _searchController = TextEditingController();
  String _searchQuery = '';

  @override
  void initState() {
    super.initState();
    context.read<AuthProvider>().loadWards();
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  List<Ward> _filterWards(List<Ward> wards) {
    if (_searchQuery.isEmpty) return wards;
    final query = _searchQuery.toLowerCase();
    return wards.where((ward) {
      return ward.name.toLowerCase().contains(query) ||
             ward.code.toLowerCase().contains(query) ||
             ward.zone.toLowerCase().contains(query);
    }).toList();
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
    final filteredWards = _filterWards(wards);
    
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
                const SizedBox(height: 20),

                // Search Bar
                Container(
                  decoration: BoxDecoration(
                    color: AppColors.surface,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(
                      color: _searchQuery.isNotEmpty
                          ? AppColors.primary.withValues(alpha: 0.4)
                          : AppColors.surfaceLight,
                      width: 1.5,
                    ),
                    boxShadow: [
                      BoxShadow(
                        color: Colors.black.withValues(alpha: 0.04),
                        blurRadius: 8,
                        offset: const Offset(0, 2),
                      ),
                    ],
                  ),
                  child: TextField(
                    controller: _searchController,
                    onChanged: (value) => setState(() => _searchQuery = value),
                    style: const TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w500,
                    ),
                    decoration: InputDecoration(
                      hintText: 'Search by ward name, code, or zone...',
                      hintStyle: TextStyle(
                        color: AppColors.textTertiary,
                        fontSize: 14,
                        fontWeight: FontWeight.w400,
                      ),
                      prefixIcon: Icon(
                        Icons.search_rounded,
                        color: _searchQuery.isNotEmpty
                            ? AppColors.primary
                            : AppColors.textTertiary,
                        size: 22,
                      ),
                      suffixIcon: _searchQuery.isNotEmpty
                          ? IconButton(
                              icon: const Icon(Icons.clear_rounded, size: 20),
                              color: AppColors.textSecondary,
                              onPressed: () {
                                _searchController.clear();
                                setState(() => _searchQuery = '');
                              },
                            )
                          : null,
                      border: InputBorder.none,
                      contentPadding: const EdgeInsets.symmetric(
                        horizontal: 16,
                        vertical: 14,
                      ),
                    ),
                  ),
                ).animate().fadeIn(delay: 250.ms).slideY(begin: 0.1, end: 0),

                // Results count
                if (_searchQuery.isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(top: 12, bottom: 4),
                    child: Text(
                      '${filteredWards.length} ward${filteredWards.length != 1 ? 's' : ''} found',
                      style: TextStyle(
                        fontSize: 13,
                        color: filteredWards.isEmpty
                            ? AppColors.error
                            : AppColors.textSecondary,
                        fontWeight: FontWeight.w500,
                      ),
                    ),
                  ).animate().fadeIn(),

                const SizedBox(height: 12),
                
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
                      : filteredWards.isEmpty
                          ? Center(
                              child: Column(
                                mainAxisAlignment: MainAxisAlignment.center,
                                children: [
                                  Icon(
                                    Icons.search_off_rounded,
                                    size: 48,
                                    color: AppColors.textTertiary,
                                  ),
                                  const SizedBox(height: 12),
                                  Text(
                                    'No wards match "$_searchQuery"',
                                    style: const TextStyle(
                                      fontSize: 15,
                                      color: AppColors.textSecondary,
                                    ),
                                  ),
                                  const SizedBox(height: 8),
                                  TextButton(
                                    onPressed: () {
                                      _searchController.clear();
                                      setState(() => _searchQuery = '');
                                    },
                                    child: const Text('Clear Search'),
                                  ),
                                ],
                              ).animate().fadeIn(),
                            )
                          : ListView.builder(
                              itemCount: filteredWards.length,
                              itemBuilder: (context, index) {
                                final ward = filteredWards[index];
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
                                ).animate().fadeIn(delay: Duration(milliseconds: 100 + (index * 30))).slideY(begin: 0.1, end: 0);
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

