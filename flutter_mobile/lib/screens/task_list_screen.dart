import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:flutter_animate/flutter_animate.dart';
import '../config/theme.dart';
import '../models/models.dart';
import '../providers/auth_provider.dart';
import '../providers/issue_provider.dart';
import '../widgets/glass_card.dart';
import 'resolve_screen.dart';

class TaskListScreen extends StatefulWidget {
  const TaskListScreen({super.key});

  @override
  State<TaskListScreen> createState() => _TaskListScreenState();
}

class _TaskListScreenState extends State<TaskListScreen>
    with SingleTickerProviderStateMixin {
  late TabController _tabController;
  String _sortBy = 'priority';


  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 3, vsync: this);
    _loadTasks();
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  Future<void> _loadTasks() async {
    try {
      final authProvider = context.read<AuthProvider>();
      final issueProvider = context.read<IssueProvider>();
      
      // For engineers, load ward issues if a ward is selected
      final selectedWard = authProvider.selectedWard;
      if (selectedWard != null) {
        await issueProvider.loadWardIssues(selectedWard.id);
      } else {
        await issueProvider.loadMyTasks();
      }
    } catch (e) {
      debugPrint('Error loading tasks: $e');
    }
  }

  List<Issue> _filterTasks(List<Issue> tasks, String status) {
    return tasks.where((t) {
      final taskStatus = t.status.toLowerCase().replaceAll(' ', '_');
      switch (status) {
        case 'pending':
          return taskStatus == 'assigned' || 
                 taskStatus == 'pending' || 
                 taskStatus == 'reported' || 
                 taskStatus == 'ai_verified' || 
                 taskStatus == 'under_review';
        case 'in_progress':
          return taskStatus == 'in_progress';
        case 'completed':
          return taskStatus == 'work_completed' ||
                 taskStatus == 'resolved' || 
                 taskStatus == 'verified' || 
                 taskStatus == 'verified_resolved' ||
                 taskStatus == 'closed';
        default:
          return true;
      }
    }).toList();
  }

  List<Issue> _sortTasks(List<Issue> tasks) {
    final sorted = List<Issue>.from(tasks);
    switch (_sortBy) {
      case 'priority':
        final priorityOrder = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3};
        sorted.sort((a, b) {
          final pa = priorityOrder[a.priority.toLowerCase()] ?? 3;
          final pb = priorityOrder[b.priority.toLowerCase()] ?? 3;
          return pa.compareTo(pb);
        });
        break;
      case 'date':
        sorted.sort((a, b) {
          return b.createdAt.compareTo(a.createdAt);
        });
        break;
      case 'category':
        sorted.sort((a, b) => a.issueType.compareTo(b.issueType));
        break;
    }
    return sorted;
  }

  @override
  Widget build(BuildContext context) {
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
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      TextButton.icon(
                        onPressed: () => Navigator.pop(context),
                        icon: const Icon(Icons.arrow_back_ios, size: 16),
                        label: const Text('Back'),
                        style: TextButton.styleFrom(
                          foregroundColor: AppColors.primary,
                          padding: EdgeInsets.zero,
                        ),
                      ),
                      // Sort Dropdown
                      PopupMenuButton<String>(
                        initialValue: _sortBy,
                        onSelected: (value) => setState(() => _sortBy = value),
                        icon: const Icon(Icons.sort, color: AppColors.primary),
                        itemBuilder: (context) => [
                          const PopupMenuItem(
                            value: 'priority',
                            child: Row(
                              children: [
                                Icon(Icons.priority_high, size: 18),
                                SizedBox(width: 8),
                                Text('By Priority'),
                              ],
                            ),
                          ),
                          const PopupMenuItem(
                            value: 'date',
                            child: Row(
                              children: [
                                Icon(Icons.schedule, size: 18),
                                SizedBox(width: 8),
                                Text('By Date'),
                              ],
                            ),
                          ),
                          const PopupMenuItem(
                            value: 'category',
                            child: Row(
                              children: [
                                Icon(Icons.category, size: 18),
                                SizedBox(width: 8),
                                Text('By Category'),
                              ],
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  const Text(
                    'My Tasks',
                    style: TextStyle(
                      fontSize: 28,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Consumer<AuthProvider>(
                    builder: (context, auth, child) => Text(
                      'Ward: ${auth.selectedWard?.name ?? 'Not selected'}',
                      style: const TextStyle(
                        fontSize: 14,
                        color: AppColors.textSecondary,
                      ),
                    ),
                  ),
                ],
              ),
            ),

            // Tabs
            Container(
              margin: const EdgeInsets.symmetric(horizontal: 16),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(12),
              ),
              child: TabBar(
                controller: _tabController,
                indicator: BoxDecoration(
                  gradient: AppColors.primaryGradient,
                  borderRadius: BorderRadius.circular(10),
                ),
                indicatorSize: TabBarIndicatorSize.tab,
                labelColor: Colors.white,
                unselectedLabelColor: AppColors.textSecondary,
                dividerColor: Colors.transparent,
                labelStyle: const TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w600,
                ),
                tabs: const [
                  Tab(text: 'Pending'),
                  Tab(text: 'In Progress'),
                  Tab(text: 'Completed'),
                ],
              ),
            ),
            const SizedBox(height: 16),

            // Task List
            Expanded(
              child: Consumer<IssueProvider>(
                builder: (context, issueProvider, _) {
                  if (issueProvider.isLoading && issueProvider.myTasks.isEmpty) {
                    return const Center(
                      child: CircularProgressIndicator(color: AppColors.primary),
                    );
                  }

                  return TabBarView(
                    controller: _tabController,
                    children: [
                      _buildTaskList(
                        _sortTasks(_filterTasks(issueProvider.myTasks, 'pending')),
                        'pending',
                      ),
                      _buildTaskList(
                        _sortTasks(
                            _filterTasks(issueProvider.myTasks, 'in_progress')),
                        'in_progress',
                      ),
                      _buildTaskList(
                        _sortTasks(
                            _filterTasks(issueProvider.myTasks, 'completed')),
                        'completed',
                      ),
                    ],
                  );
                },
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildTaskList(List<Issue> tasks, String status) {
    if (tasks.isEmpty) {
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(
              status == 'pending'
                  ? Icons.inbox_rounded
                  : status == 'in_progress'
                      ? Icons.engineering_rounded
                      : Icons.check_circle_outline,
              size: 64,
              color: AppColors.textTertiary,
            ),
            const SizedBox(height: 16),
            Text(
              status == 'pending'
                  ? 'No pending tasks'
                  : status == 'in_progress'
                      ? 'No tasks in progress'
                      : 'No completed tasks',
              style: const TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w600,
                color: AppColors.textSecondary,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              status == 'pending'
                  ? 'New tasks will appear here'
                  : status == 'in_progress'
                      ? 'Start working on pending tasks'
                      : 'Resolved tasks will appear here',
              style: const TextStyle(
                fontSize: 13,
                color: AppColors.textTertiary,
              ),
            ),
          ],
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: _loadTasks,
      color: AppColors.primary,
      child: ListView.builder(
        padding: const EdgeInsets.symmetric(horizontal: 16),
        itemCount: tasks.length,
        itemBuilder: (context, index) {
          final task = tasks[index];
          return Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: _TaskCard(
              task: task,
              onTap: () async {
                final result = await Navigator.push<bool>(
                  context,
                  MaterialPageRoute(
                    builder: (_) => ResolveScreen(issue: task),
                  ),
                );
                // Reload tasks if the issue was resolved
                if (result == true) {
                  _loadTasks();
                }
              },
            ).animate().fadeIn(delay: Duration(milliseconds: 100 + (index * 50))).moveX(begin: 50, end: 0),
          );
        },
      ),
    );
  }
}

class _TaskCard extends StatelessWidget {
  final Issue task;
  final VoidCallback? onTap;

  const _TaskCard({required this.task, this.onTap});

  @override
  Widget build(BuildContext context) {
    final claimId = task.trackingId;
    final category = task.issueType.replaceAll('_', ' ').toUpperCase();
    final priority = task.priority;
    final status = task.status;
    final description = task.description ?? '';
    final address = task.address ?? 'Location unavailable';
    final createdAt = task.createdAt;
    
    // Estimated cost is not in Issue model currently, defaulting to null
    // We might need to add it to Issue model if needed.
    // final estimatedCost = task.estimatedCost;

    return GlassCard(
      onTap: onTap,
      borderColor: _getPriorityColor(priority),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Row(
                    children: [
                      Container(
                        width: 48,
                        height: 48,
                        decoration: BoxDecoration(
                          gradient: AppColors.primaryGradient,
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: Icon(
                          _getCategoryIcon(task.issueType),
                          color: Colors.white,
                          size: 24,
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
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                            const SizedBox(height: 2),
                            Text(
                              claimId,
                              style: const TextStyle(
                                fontSize: 12,
                                color: AppColors.textSecondary,
                                fontFamily: 'monospace',
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
                PriorityBadge(priority: priority),
              ],
            ),
            if (description.isNotEmpty) ...[
              const SizedBox(height: 12),
              Text(
                description,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  fontSize: 14,
                  color: AppColors.textSecondary,
                  height: 1.4,
                ),
              ),
            ],
            const SizedBox(height: 16),
            const Divider(color: AppColors.surfaceLight, height: 1),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: Row(
                    children: [
                      const Icon(
                        Icons.location_on_outlined,
                        size: 14,
                        color: AppColors.textTertiary,
                      ),
                      const SizedBox(width: 4),
                      Expanded(
                        child: Text(
                          address,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 12,
                            color: AppColors.textTertiary,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            if (task.department != null) ...[
              const SizedBox(height: 8),
              Row(
                children: [
                  const Icon(
                    Icons.business_outlined,
                    size: 14,
                    color: AppColors.primary,
                  ),
                  const SizedBox(width: 4),
                  Text(
                    task.department!,
                    style: const TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                      color: AppColors.primary,
                    ),
                  ),
                ],
              ),
            ],
            if (task.blockchainTxCreate != null) ...[
              const SizedBox(height: 12),
              GestureDetector(
                onTap: () {
                  Clipboard.setData(ClipboardData(text: task.blockchainTxCreate!));
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('Hash copied to clipboard')),
                  );
                },
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                  decoration: BoxDecoration(
                    color: AppColors.primary.withValues(alpha: 0.05),
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: AppColors.primary.withValues(alpha: 0.15)),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.verified_user_rounded, size: 14, color: AppColors.primary),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          'BC: ${task.blockchainTxCreate!}',
                          style: const TextStyle(
                            fontSize: 10,
                            fontFamily: 'monospace',
                            color: AppColors.textSecondary,
                            fontWeight: FontWeight.w500,
                            decoration: TextDecoration.underline,
                          ),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                      const Icon(Icons.open_in_new_rounded, size: 10, color: AppColors.primary),
                    ],
                  ),
                ),
              ),
            ],
            const SizedBox(height: 12),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                StatusChip(status: status),
                Text(
                  _formatDate(createdAt),
                  style: const TextStyle(
                    fontSize: 11,
                    color: AppColors.textTertiary,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            // Action Button
            SizedBox(
              width: double.infinity,
              child: ElevatedButton.icon(
                onPressed: onTap,
                icon: Icon(
                  _getStatusIcon(status),
                  size: 18,
                ),
                label: Text(_getActionText(status)),
                style: ElevatedButton.styleFrom(
                  backgroundColor: _getStatusColor(status),
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 12),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(10),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Color _getPriorityColor(String priority) {
    switch (priority.toLowerCase()) {
      case 'critical':
        return AppColors.priorityCritical;
      case 'high':
        return AppColors.priorityHigh;
      case 'medium':
        return AppColors.priorityMedium;
      default:
        return AppColors.priorityLow;
    }
  }

  IconData _getCategoryIcon(String category) {
    switch (category.toLowerCase()) {
      case 'pothole':
        return Icons.add_road;
      case 'broken_streetlight':
        return Icons.lightbulb_outline;
      case 'garbage':
        return Icons.delete_outline;
      case 'blocked_drain':
        return Icons.water_damage;
      default:
        return Icons.report_problem;
    }
  }

  String _formatDate(DateTime date) {
    return '${date.day}/${date.month}/${date.year}';
  }

  IconData _getStatusIcon(String status) {
    switch (status.toLowerCase()) {
      case 'pending':
        return Icons.play_arrow_rounded;
      case 'in_progress':
        return Icons.check_circle_outline;
      case 'resolved':
        return Icons.verified_user_outlined;
      default:
        return Icons.visibility_outlined;
    }
  }

  String _getActionText(String status) {
    switch (status.toLowerCase()) {
      case 'pending':
        return 'Start Task';
      case 'in_progress':
        return 'Mark as Resolved';
      case 'resolved':
        return 'View Details';
      default:
        return 'View';
    }
  }

  Color _getStatusColor(String status) {
    switch (status.toLowerCase()) {
      case 'pending':
        return AppColors.primary;
      case 'in_progress':
        return AppColors.success;
      case 'resolved':
      case 'completed':
        return AppColors.surfaceLight;
      default:
        return AppColors.surfaceLight;
    }
  }
}
