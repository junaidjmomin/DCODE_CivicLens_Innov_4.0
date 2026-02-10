import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:image_picker/image_picker.dart';
import 'package:file_picker/file_picker.dart';
import 'package:provider/provider.dart';
import 'package:flutter_animate/flutter_animate.dart';
import '../config/api_config.dart';
import '../config/theme.dart';
import '../models/models.dart';
import '../providers/issue_provider.dart';
import '../providers/auth_provider.dart';
import '../widgets/glass_card.dart';

class ResolveScreen extends StatefulWidget {
  final Issue issue;

  const ResolveScreen({super.key, required this.issue});

  @override
  State<ResolveScreen> createState() => _ResolveScreenState();
}

class _ResolveScreenState extends State<ResolveScreen> {
  final _billAmountController = TextEditingController();
  final _descriptionController = TextEditingController();
  XFile? _proofImage;
  File? _billFile;
  String? _billFileName;
  bool _isBillPdf = false;
  String _stage = 'details'; // details, uploading, resolved
  String? _error;
  Map<String, dynamic>? _extractedBillData;

  Future<void> _pickProofImage() async {
    final source = await showModalBottomSheet<ImageSource>(
      context: context,
      backgroundColor: AppColors.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (ctx) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 16),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                width: 40,
                height: 4,
                decoration: BoxDecoration(
                  color: AppColors.textTertiary,
                  borderRadius: BorderRadius.circular(2),
                ),
              ),
              const SizedBox(height: 16),
              const Text(
                'Select Image Source',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 16),
              ListTile(
                leading: Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: AppColors.primary.withValues(alpha: 0.1),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: const Icon(Icons.camera_alt_rounded, color: AppColors.primary),
                ),
                title: const Text('Camera'),
                subtitle: const Text('Take a photo now', style: TextStyle(fontSize: 12, color: AppColors.textSecondary)),
                onTap: () => Navigator.pop(ctx, ImageSource.camera),
              ),
              ListTile(
                leading: Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: AppColors.success.withValues(alpha: 0.1),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: const Icon(Icons.photo_library_rounded, color: AppColors.success),
                ),
                title: const Text('Gallery'),
                subtitle: const Text('Choose from gallery', style: TextStyle(fontSize: 12, color: AppColors.textSecondary)),
                onTap: () => Navigator.pop(ctx, ImageSource.gallery),
              ),
            ],
          ),
        ),
      ),
    );

    if (source == null) return;

    final picker = ImagePicker();
    final image = await picker.pickImage(
      source: source,
      imageQuality: 80,
    );

    if (image != null && mounted) {
      setState(() => _proofImage = image);
    }
  }

  Future<void> _pickBillFile() async {
    final choice = await showModalBottomSheet<String>(
      context: context,
      backgroundColor: AppColors.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (ctx) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 16),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                width: 40,
                height: 4,
                decoration: BoxDecoration(
                  color: AppColors.textTertiary,
                  borderRadius: BorderRadius.circular(2),
                ),
              ),
              const SizedBox(height: 16),
              const Text(
                'Upload Bill',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 16),
              ListTile(
                leading: Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: AppColors.error.withValues(alpha: 0.1),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: const Icon(Icons.picture_as_pdf_rounded, color: AppColors.error),
                ),
                title: const Text('PDF Document'),
                subtitle: const Text('Upload invoice/bill as PDF', style: TextStyle(fontSize: 12, color: AppColors.textSecondary)),
                onTap: () => Navigator.pop(ctx, 'pdf'),
              ),
              ListTile(
                leading: Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: AppColors.primary.withValues(alpha: 0.1),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: const Icon(Icons.camera_alt_rounded, color: AppColors.primary),
                ),
                title: const Text('Camera'),
                subtitle: const Text('Take photo of bill', style: TextStyle(fontSize: 12, color: AppColors.textSecondary)),
                onTap: () => Navigator.pop(ctx, 'camera'),
              ),
              ListTile(
                leading: Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: AppColors.success.withValues(alpha: 0.1),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: const Icon(Icons.photo_library_rounded, color: AppColors.success),
                ),
                title: const Text('Gallery'),
                subtitle: const Text('Choose bill image from gallery', style: TextStyle(fontSize: 12, color: AppColors.textSecondary)),
                onTap: () => Navigator.pop(ctx, 'gallery'),
              ),
            ],
          ),
        ),
      ),
    );

    if (choice == null) return;

    if (choice == 'pdf') {
      final result = await FilePicker.platform.pickFiles(
        type: FileType.custom,
        allowedExtensions: ['pdf'],
      );
      if (result != null && result.files.single.path != null && mounted) {
        setState(() {
          _billFile = File(result.files.single.path!);
          _billFileName = result.files.single.name;
          _isBillPdf = true;
        });
      }
    } else {
      final source = choice == 'camera' ? ImageSource.camera : ImageSource.gallery;
      final picker = ImagePicker();
      final image = await picker.pickImage(source: source, imageQuality: 80);
      if (image != null && mounted) {
        setState(() {
          _billFile = File(image.path);
          _billFileName = image.name;
          _isBillPdf = false;
        });
      }
    }
  }

  Future<void> _submitResolution() async {
    if (_proofImage == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please capture a proof image')),
      );
      return;
    }

    setState(() => _stage = 'uploading');

    try {
      final issueProvider = context.read<IssueProvider>();
      final claimId = widget.issue.trackingId;

      // 1. Submit resolution
      final result = await issueProvider.resolveIssue(
        claimId: claimId,
        imagePath: _proofImage!.path,
        notes: _descriptionController.text,
      );

      // Check if AI verification passed
      final status = result?['status'] ?? 'failed';
      if (status == 'rejected' || status == 'failed') {
        // Resolution was rejected - show reasons to user
        final reasons = (result?['rejection_reasons'] as List<dynamic>?)
            ?.map((r) => r.toString())
            .toList() ?? ['Verification failed'];
        final recommendations = (result?['recommendations'] as List<dynamic>?)
            ?.map((r) => r.toString())
            .toList() ?? [];
        
        if (mounted) {
          setState(() {
            _stage = 'details';
          });
          
          // Show rejection dialog
          showDialog(
            context: context,
            builder: (ctx) => AlertDialog(
              backgroundColor: AppColors.card,
              title: const Row(
                children: [
                  Icon(Icons.warning_amber_rounded, color: Colors.orange, size: 28),
                  SizedBox(width: 8),
                  Expanded(child: Text('Verification Failed', style: TextStyle(fontSize: 18))),
                ],
              ),
              content: SingleChildScrollView(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Text('The AI could not verify complete resolution:', 
                      style: TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
                    const SizedBox(height: 12),
                    ...reasons.map((r) => Padding(
                      padding: const EdgeInsets.only(bottom: 6),
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Icon(Icons.close, color: Colors.red, size: 16),
                          const SizedBox(width: 6),
                          Expanded(child: Text(r, style: const TextStyle(fontSize: 13))),
                        ],
                      ),
                    )),
                    if (recommendations.isNotEmpty) ...[
                      const SizedBox(height: 16),
                      const Text('What to do:', 
                        style: TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
                      const SizedBox(height: 8),
                      ...recommendations.map((r) => Padding(
                        padding: const EdgeInsets.only(bottom: 4),
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Icon(Icons.lightbulb_outline, color: Colors.amber, size: 16),
                            const SizedBox(width: 6),
                            Expanded(child: Text(r, style: const TextStyle(fontSize: 12))),
                          ],
                        ),
                      )),
                    ],
                  ],
                ),
              ),
              actions: [
                TextButton(
                  onPressed: () => Navigator.pop(ctx),
                  child: const Text('OK, I\'ll resubmit'),
                ),
              ],
            ),
          );
        }
        return;
      }

      // 2. Upload bill if provided (only on success)
      if (_billFile != null) {
        final amount = double.tryParse(_billAmountController.text);
        final result = await issueProvider.uploadBill(
          claimId: claimId,
          imagePath: _billFile!.path,
          amount: amount,
        );
        if (result != null && mounted) {
          setState(() => _extractedBillData = result['audit_data'] as Map<String, dynamic>?);
          // Auto-fill amount from AI extraction if user didn't enter one
          if (_billAmountController.text.isEmpty && result['audit_data'] != null) {
            final extracted = result['audit_data'] as Map<String, dynamic>;
            final totalAmt = extracted['total_amount'];
            if (totalAmt != null && totalAmt != 0.0) {
              _billAmountController.text = totalAmt.toString();
            }
          }
        }
      }

      if (mounted) {
        // Reload the task list before going back
        await context.read<IssueProvider>().loadWardIssues(
          context.read<AuthProvider>().selectedWard?.id ?? '',
        );
        setState(() => _stage = 'resolved');
        await Future.delayed(const Duration(seconds: 2));
        if (mounted) {
          Navigator.of(context).pop(true); // Return true to indicate task was completed
        }
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _error = e.toString();
          _stage = 'details';
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_stage == 'uploading') return _buildLoadingState();
    if (_stage == 'resolved') return _buildSuccessState();

    final category = widget.issue.issueType.replaceAll('_', ' ').toUpperCase();
    final claimId = widget.issue.trackingId;
    final department = widget.issue.department;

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
                  TextButton.icon(
                    onPressed: () => Navigator.pop(context),
                    icon: const Icon(Icons.arrow_back_ios_new_rounded, size: 20),
                    label: const Text('Cancel'),
                    style: TextButton.styleFrom(
                      foregroundColor: AppColors.textPrimary,
                      padding: EdgeInsets.zero,
                    ),
                  ),
                ],
              ),
            ).animate().fadeIn().moveY(begin: -10, end: 0),

            Expanded(
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    // Issue Summary
                    GlassCard(
                      child: Padding(
                        padding: const EdgeInsets.all(16),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                Container(
                                  padding: const EdgeInsets.all(8),
                                  decoration: BoxDecoration(
                                    color: AppColors.primary.withValues(alpha: 0.1),
                                    borderRadius: BorderRadius.circular(8),
                                  ),
                                  child: const Icon(
                                    Icons.engineering_rounded,
                                    color: AppColors.primary,
                                    size: 20,
                                  ),
                                ),
                                const SizedBox(width: 12),
                                Expanded(
                                  child: Column(
                                    crossAxisAlignment: CrossAxisAlignment.start,
                                    children: [
                                      Text(
                                        category,
                                        style: const TextStyle(
                                          fontSize: 16,
                                          fontWeight: FontWeight.w700,
                                        ),
                                      ),
                                      Text(
                                        'Ticket #$claimId',
                                        style: const TextStyle(
                                          fontSize: 12,
                                          fontFamily: 'monospace',
                                          color: AppColors.textSecondary,
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
                              ],
                            ),
                            if (widget.issue.blockchainTxCreate != null) ...[
                              const SizedBox(height: 12),
                              GestureDetector(
                                onTap: () {
                                  Clipboard.setData(ClipboardData(text: widget.issue.blockchainTxCreate!));
                                  ScaffoldMessenger.of(context).showSnackBar(
                                    const SnackBar(content: Text('Hash copied to clipboard')),
                                  );
                                },
                                child: Row(
                                  children: [
                                    const Icon(
                                      Icons.verified_user_rounded,
                                      size: 14,
                                      color: AppColors.primary,
                                    ),
                                    const SizedBox(width: 8),
                                    Expanded(
                                      child: Text(
                                        'BC: ${widget.issue.blockchainTxCreate!}',
                                        style: const TextStyle(
                                          fontSize: 10,
                                          fontFamily: 'monospace',
                                          color: AppColors.textTertiary,
                                          decoration: TextDecoration.underline,
                                        ),
                                        maxLines: 1,
                                        overflow: TextOverflow.ellipsis,
                                      ),
                                    ),
                                    const SizedBox(width: 4),
                                    const Icon(
                                      Icons.open_in_new_rounded,
                                      size: 10,
                                      color: AppColors.primary,
                                    ),
                                  ],
                                ),
                              ),
                            ],
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(height: 24),

                    // Before/After Images Section
                    const Text(
                      'Before & After Comparison',
                      style: TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w700,
                        color: AppColors.textSecondary,
                        letterSpacing: 0.5,
                      ),
                    ).animate().fadeIn(delay: 150.ms),
                    const SizedBox(height: 12),
                    
                    // Before/After side by side
                    Row(
                      children: [
                        // Before Image (Original Issue)
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Text(
                                'BEFORE',
                                style: TextStyle(
                                  fontSize: 11,
                                  fontWeight: FontWeight.w700,
                                  color: AppColors.error,
                                  letterSpacing: 1,
                                ),
                              ),
                              const SizedBox(height: 8),
                              Container(
                                height: 140,
                                decoration: BoxDecoration(
                                  color: AppColors.surface,
                                  borderRadius: BorderRadius.circular(12),
                                  border: Border.all(
                                    color: AppColors.error.withValues(alpha: 0.3),
                                    width: 2,
                                  ),
                                ),
                                child: ClipRRect(
                                  borderRadius: BorderRadius.circular(10),
                                  child: widget.issue.imageUrls.isNotEmpty
                                      ? Image.network(
                                          widget.issue.getFullImageUrl(widget.issue.imageUrls.first),
                                          fit: BoxFit.cover,
                                          width: double.infinity,
                                          errorBuilder: (context, error, stackTrace) => const Center(
                                            child: Icon(
                                              Icons.broken_image_rounded,
                                              color: AppColors.textTertiary,
                                              size: 32,
                                            ),
                                          ),
                                        )
                                      : const Center(
                                          child: Column(
                                            mainAxisAlignment: MainAxisAlignment.center,
                                            children: [
                                              Icon(Icons.image_not_supported, color: AppColors.textTertiary),
                                              SizedBox(height: 4),
                                              Text(
                                                'No image',
                                                style: TextStyle(fontSize: 10, color: AppColors.textTertiary),
                                              ),
                                            ],
                                          ),
                                        ),
                                ),
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(width: 12),
                        // After Image (Resolution Proof)
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Text(
                                'AFTER',
                                style: TextStyle(
                                  fontSize: 11,
                                  fontWeight: FontWeight.w700,
                                  color: AppColors.success,
                                  letterSpacing: 1,
                                ),
                              ),
                              const SizedBox(height: 8),
                              GestureDetector(
                                onTap: _pickProofImage,
                                child: Container(
                                  height: 140,
                                  decoration: BoxDecoration(
                                    color: AppColors.surface,
                                    borderRadius: BorderRadius.circular(12),
                                    border: Border.all(
                                      color: _proofImage != null
                                          ? AppColors.success
                                          : AppColors.surfaceLight,
                                      width: 2,
                                    ),
                                  ),
                                  child: _proofImage != null
                                      ? ClipRRect(
                                          borderRadius: BorderRadius.circular(10),
                                          child: Stack(
                                            fit: StackFit.expand,
                                            children: [
                                              Image.file(
                                                File(_proofImage!.path),
                                                fit: BoxFit.cover,
                                              ),
                                              Container(
                                                color: Colors.black.withValues(alpha: 0.2),
                                                child: const Center(
                                                  child: Icon(
                                                    Icons.check_circle,
                                                    color: AppColors.success,
                                                    size: 32,
                                                  ),
                                                ),
                                              ),
                                            ],
                                          ),
                                        )
                                      : Column(
                                          mainAxisAlignment: MainAxisAlignment.center,
                                          children: [
                                            Container(
                                              padding: const EdgeInsets.all(10),
                                              decoration: BoxDecoration(
                                                color: AppColors.success.withValues(alpha: 0.1),
                                                shape: BoxShape.circle,
                                              ),
                                              child: const Icon(
                                                Icons.add_a_photo_rounded,
                                                color: AppColors.success,
                                                size: 24,
                                              ),
                                            ),
                                            const SizedBox(height: 8),
                                            const Text(
                                              'Tap to capture',
                                              style: TextStyle(
                                                fontSize: 11,
                                                fontWeight: FontWeight.w600,
                                                color: AppColors.success,
                                              ),
                                            ),
                                          ],
                                        ),
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ).animate().fadeIn(delay: 200.ms),
                    const SizedBox(height: 24),

                    // Bill Upload (Optional)
                    const Text(
                      'Expenses (Optional)',
                      style: TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w700,
                        color: AppColors.textSecondary,
                        letterSpacing: 0.5,
                      ),
                    ).animate().fadeIn(delay: 400.ms),
                    const SizedBox(height: 12),
                    Row(
                      children: [
                        Expanded(
                          flex: 2,
                          child: GestureDetector(
                            onTap: _pickBillFile,
                            child: Container(
                              height: 100,
                              decoration: BoxDecoration(
                                color: AppColors.surface,
                                borderRadius: BorderRadius.circular(12),
                                border: Border.all(
                                  color: _billFile != null
                                      ? AppColors.info
                                      : AppColors.surfaceLight,
                                ),
                              ),
                              child: _billFile != null
                                  ? ClipRRect(
                                      borderRadius: BorderRadius.circular(10),
                                      child: _isBillPdf
                                          ? Column(
                                              mainAxisAlignment: MainAxisAlignment.center,
                                              children: [
                                                const Icon(
                                                  Icons.picture_as_pdf_rounded,
                                                  color: AppColors.error,
                                                  size: 32,
                                                ),
                                                const SizedBox(height: 4),
                                                Padding(
                                                  padding: const EdgeInsets.symmetric(horizontal: 8),
                                                  child: Text(
                                                    _billFileName ?? 'bill.pdf',
                                                    style: const TextStyle(
                                                      fontSize: 10,
                                                      color: AppColors.textSecondary,
                                                    ),
                                                    maxLines: 2,
                                                    overflow: TextOverflow.ellipsis,
                                                    textAlign: TextAlign.center,
                                                  ),
                                                ),
                                              ],
                                            )
                                          : Image.file(
                                              _billFile!,
                                              fit: BoxFit.cover,
                                              width: double.infinity,
                                              height: double.infinity,
                                            ),
                                    )
                                  : const Column(
                                      mainAxisAlignment:
                                          MainAxisAlignment.center,
                                      children: [
                                        Icon(
                                          Icons.receipt_long_rounded,
                                          color: AppColors.textTertiary,
                                        ),
                                        SizedBox(height: 4),
                                        Text(
                                          'Upload Bill',
                                          style: TextStyle(
                                            fontSize: 11,
                                            color: AppColors.textTertiary,
                                          ),
                                        ),
                                        Text(
                                          'PDF / Image',
                                          style: TextStyle(
                                            fontSize: 9,
                                            color: AppColors.textTertiary,
                                          ),
                                        ),
                                      ],
                                    ),
                            ),
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          flex: 3,
                          child: Container(
                             height: 100,
                             alignment: Alignment.center,
                             child: TextField(
                              controller: _billAmountController,
                              keyboardType: TextInputType.number,
                              style: const TextStyle(fontWeight: FontWeight.w600),
                              decoration: InputDecoration(
                                labelText: 'Amount (₹)',
                                hintText: '0.00',
                                filled: true,
                                fillColor: AppColors.surface,
                                border: OutlineInputBorder(
                                  borderRadius: BorderRadius.circular(12),
                                  borderSide: BorderSide.none,
                                ),
                                contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 20),
                              ),
                            ),
                          ),
                        ),
                      ],
                    ).animate().fadeIn(delay: 500.ms).slideX(),
                    const SizedBox(height: 24),

                    // Notes
                    const Text(
                      'Resolution Notes',
                      style: TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w700,
                        color: AppColors.textSecondary,
                        letterSpacing: 0.5,
                      ),
                    ).animate().fadeIn(delay: 600.ms),
                    const SizedBox(height: 12),
                    TextField(
                      controller: _descriptionController,
                      maxLines: 4,
                      style: const TextStyle(fontSize: 15),
                      decoration: InputDecoration(
                        hintText: 'Describe the work done...',
                        filled: true,
                        fillColor: AppColors.surface,
                        border: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(12),
                          borderSide: BorderSide.none,
                        ),
                      ),
                    ).animate().fadeIn(delay: 700.ms),
                    const SizedBox(height: 32),

                    // Error Message
                    if (_error != null)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 16),
                        child: Text(
                          _error!,
                          style: const TextStyle(
                            color: AppColors.error,
                            fontSize: 13,
                          ),
                          textAlign: TextAlign.center,
                        ),
                      ),

                    // Submit Button
                    Container(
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
                        onPressed: _submitResolution,
                        style: ElevatedButton.styleFrom(
                          backgroundColor: Colors.transparent,
                          shadowColor: Colors.transparent,
                          padding: const EdgeInsets.symmetric(vertical: 18),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(16),
                          ),
                        ),
                        child: const Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            Icon(Icons.check_circle_rounded, size: 20),
                            SizedBox(width: 8),
                            Text(
                              'Complete Task',
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ).animate().fadeIn(delay: 800.ms).moveY(begin: 20, end: 0),
                    const SizedBox(height: 20),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildLoadingState() {
    return Scaffold(
      backgroundColor: AppColors.background,
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const CircularProgressIndicator(color: AppColors.primary),
            const SizedBox(height: 24),
            const Text(
              'Uploading Resolution',
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.w700,
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'Updating blockchain records...',
              style: TextStyle(color: AppColors.textSecondary),
            ),
          ].animate(interval: 200.ms).fadeIn().slideY(begin: 0.2, end: 0),
        ),
      ),
    );
  }

  Widget _buildSuccessState() {
    return Scaffold(
      backgroundColor: AppColors.background,
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: AppColors.success.withValues(alpha: 0.1),
                shape: BoxShape.circle,
              ),
              child: const Icon(
                Icons.check_circle_rounded,
                color: AppColors.success,
                size: 60,
              ),
            ).animate().scale(curve: Curves.elasticOut),
            const SizedBox(height: 24),
            const Text(
              'Task Completed!',
              style: TextStyle(
                fontSize: 24,
                fontWeight: FontWeight.w700,
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'Resolution has been verified and recorded.',
              style: TextStyle(color: AppColors.textSecondary),
            ),
          ].animate(interval: 200.ms).fadeIn().slideY(begin: 0.2, end: 0),
        ),
      ),
    );
  }
}
