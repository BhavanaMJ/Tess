import 'package:flutter/material.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../utils/currency_formatter.dart';
import '../../../widgets/piggy_mascot.dart';

class DashboardHeader extends StatelessWidget {
  final int unreadNotifications;
  final VoidCallback onNotificationsTap;
  final VoidCallback onSettingsTap;

  const DashboardHeader({
    super.key,
    required this.unreadNotifications,
    required this.onNotificationsTap,
    required this.onSettingsTap,
  });

  @override
  Widget build(BuildContext context) {
    final now = DateTime.now();
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);

    return Row(
      children: [
        const PiggyMascot(size: 46),
        const SizedBox(width: PiggySpacing.md),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                PiggyFormatter.greetingForHour(now.hour),
                style: PiggyTypography.heading(primary, fontSize: 20),
              ),
              const SizedBox(height: PiggySpacing.xxs),
              Text(
                PiggyFormatter.formatFullDate(now),
                style: PiggyTypography.caption(secondary, fontSize: 12),
              ),
            ],
          ),
        ),
        Stack(
          children: [
            IconButton(
              tooltip: 'Notifications',
              onPressed: onNotificationsTap,
              icon: Icon(Icons.notifications_none_rounded, color: primary),
            ),
            if (unreadNotifications > 0)
              Positioned(
                right: 8,
                top: 8,
                child: Container(
                  width: 9,
                  height: 9,
                  decoration: const BoxDecoration(
                    color: PiggyColors.coralPink,
                    shape: BoxShape.circle,
                  ),
                ),
              ),
          ],
        ),
        IconButton(
          tooltip: 'Settings',
          onPressed: onSettingsTap,
          icon: Icon(Icons.tune_rounded, color: primary),
        ),
      ],
    );
  }
}

