import 'package:flutter/material.dart';
import '../../../../core/auth/auth_service.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_theme_controller.dart';
import '../../../theme/piggy_typography.dart';
import '../../../widgets/piggy_button.dart';
import '../../../widgets/piggy_card.dart';

class PiggySettingsScreen extends StatelessWidget {
  final AuthService? authService;
  final bool isLocalMode;

  const PiggySettingsScreen({
    super.key,
    this.authService,
    this.isLocalMode = false,
  });

  @override
  Widget build(BuildContext context) {
    final auth = authService ?? AuthService();
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);

    return Scaffold(
      appBar: AppBar(title: const Text('Piggy Settings')),
      body: AnimatedBuilder(
        animation: PiggyThemeController.instance,
        builder: (context, _) {
          final mode = PiggyThemeController.instance.themeMode;
          return ListView(
            padding: const EdgeInsets.all(PiggySpacing.lg),
            children: [
              PiggyCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Appearance', style: PiggyTypography.title(primary)),
                    const SizedBox(height: PiggySpacing.sm),
                    SegmentedButton<ThemeMode>(
                      segments: const [
                        ButtonSegment(
                            value: ThemeMode.system, label: Text('System')),
                        ButtonSegment(
                            value: ThemeMode.light, label: Text('Light')),
                        ButtonSegment(
                            value: ThemeMode.dark, label: Text('Dark')),
                      ],
                      selected: {mode},
                      onSelectionChanged: (s) =>
                          PiggyThemeController.instance.setThemeMode(s.first),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: PiggySpacing.md),
              PiggyCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Currency & Locale',
                        style: PiggyTypography.title(primary)),
                    const SizedBox(height: PiggySpacing.xs),
                    Text('Indian Rupee (INR ₹) · en-IN',
                        style: PiggyTypography.body(secondary)),
                  ],
                ),
              ),
              const SizedBox(height: PiggySpacing.md),
              PiggyCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Account', style: PiggyTypography.title(primary)),
                    const SizedBox(height: PiggySpacing.xs),
                    Text(
                      isLocalMode
                          ? 'Local Offline Mode (On-Device SQLite)'
                          : (auth.currentUser?.email ??
                              'Authenticated Session'),
                      style: PiggyTypography.body(secondary),
                    ),
                    if (!isLocalMode) ...[
                      const SizedBox(height: PiggySpacing.md),
                      PiggyButton(
                        label: 'Sign Out',
                        icon: Icons.logout_rounded,
                        variant: PiggyButtonVariant.expense,
                        expanded: true,
                        onPressed: () async {
                          await auth.signOut();
                          if (context.mounted) {
                            Navigator.of(context).popUntil((r) => r.isFirst);
                          }
                        },
                      ),
                    ],
                  ],
                ),
              ),
            ],
          );
        },
      ),
    );
  }
}
