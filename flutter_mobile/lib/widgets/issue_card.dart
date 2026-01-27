import 'package:flutter/material.dart';
import '../config/theme.dart';
import '../models/models.dart';
import 'glass_card.dart';

class IssueCard extends StatelessWidget {
  final Issue issue;
  final VoidCallback? onTap;
  final bool showStatus;
  final bool compact;

  const IssueCard({
    super.key,
    required this.issue,
    this.onTap,
    this.showStatus = true,
    this.compact = false,
  });

  @override
  Widget build(BuildContext context) {
    // Model uses camelCase, but UI expected usage might differ.
    // Converting Issue fields to display values.
    final claimId = issue.trackingId;
    final category = _formatCategory(issue.issueType);
    final priority = issue.priority;
    final status = issue.status;
    final description = issue.description ?? '';
    final createdAt = issue.createdAt;

    return GlassCard(
      onTap: onTap,
      child: Padding(
        padding: EdgeInsets.all(compact ? 12 : 16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Expanded(
                  child: Row(
                    children: [
                      Container(
                        width: compact ? 36 : 44,
                        height: compact ? 36 : 44,
                        decoration: BoxDecoration(
                          gradient: AppColors.primaryGradient,
                          borderRadius: BorderRadius.circular(10),
                        ),
                        child: Icon(
                          _getCategoryIcon(issue.issueType),
                          color: Colors.white,
                          size: compact ? 18 : 22,
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              category,
                              style: TextStyle(
                                fontSize: compact ? 14 : 15,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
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
            if (description.isNotEmpty && !compact) ...[
              const SizedBox(height: 12),
              Text(
                description,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  fontSize: 13,
                  color: AppColors.textSecondary,
                  height: 1.4,
                ),
              ),
            ],
            if (showStatus) ...[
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
            ],
          ],
        ),
      ),
    );
  }

  String _formatCategory(String type) {
    return type.split('_').map((word) => 
      word.isNotEmpty ? '${word[0].toUpperCase()}${word.substring(1).toLowerCase()}' : ''
    ).join(' ');
  }

  IconData _getCategoryIcon(String category) {
    switch (category.toLowerCase()) {
      case 'pothole':
      case 'road_damage':
        return Icons.add_road;
      case 'streetlight':
      case 'broken_streetlight':
        return Icons.lightbulb_outline;
      case 'drainage':
      case 'blocked_drain':
        return Icons.water_damage;
      case 'garbage':
      case 'waste':
        return Icons.delete_outline;
      case 'water_leak':
        return Icons.water_drop;
      case 'illegal_construction':
        return Icons.domain_disabled;
      default:
        return Icons.report_problem;
    }
  }

  String _formatDate(DateTime date) {
    final now = DateTime.now();
    final diff = now.difference(date);

    if (diff.inDays == 0) {
      if (diff.inHours == 0) {
        return '${diff.inMinutes}m ago';
      }
      return '${diff.inHours}h ago';
    } else if (diff.inDays == 1) {
      return 'Yesterday';
    } else if (diff.inDays < 7) {
      return '${diff.inDays}d ago';
    } else {
      return '${date.day}/${date.month}/${date.year}';
    }
  }
}
