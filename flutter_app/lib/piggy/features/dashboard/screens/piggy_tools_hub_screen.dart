import 'package:flutter/material.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/screens/affordability_checker_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/budget_overview_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/challenges_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/emergency_fund_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/financial_analytics_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/financial_health_score_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/financial_intelligence_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/financial_journal_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/recurring_transactions_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/savings_goals_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/savings_streaks_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/what_if_simulator_screen.dart';
import 'package:tess/piggy/features/dashboard/screens/wishlist_planner_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_colors.dart';
import 'package:tess/piggy/theme/piggy_spacing.dart';

class PiggyToolsHubScreen extends StatelessWidget {
  final PiggyDashboardController controller;
  final PiggyApiService? apiService;

  const PiggyToolsHubScreen({
    super.key,
    required this.controller,
    this.apiService,
  });

  void _open(BuildContext context, Widget screen) {
    Navigator.of(context).push(MaterialPageRoute(builder: (_) => screen));
  }

  @override
  Widget build(BuildContext context) {
    final api = apiService ?? PiggyApiService();
    return Scaffold(
      appBar: AppBar(title: const Text('Piggy Tools')),
      body: ListView(
        padding: const EdgeInsets.all(PiggySpacing.md),
        children: [
          _Section(
            title: 'Financial Intelligence',
            items: [
              _ToolItem(
                icon: Icons.auto_awesome_outlined,
                color: PiggyColors.information,
                title: 'Financial Intelligence',
                subtitle: 'Deterministic spending & savings insights',
                onTap: () => _open(
                  context,
                  FinancialIntelligenceScreen(
                      controller: controller, apiService: api),
                ),
              ),
              _ToolItem(
                icon: Icons.health_and_safety_outlined,
                color: PiggyColors.income,
                title: 'Financial Health Score',
                subtitle: 'Wellness score & dimension breakdown',
                onTap: () => _open(
                  context,
                  FinancialHealthScoreScreen(
                      controller: controller, apiService: api),
                ),
              ),
              _ToolItem(
                icon: Icons.analytics_outlined,
                color: PiggyColors.coralPink,
                title: 'Financial Analytics',
                subtitle: 'Income, expense & category trends',
                onTap: () => _open(
                  context,
                  FinancialAnalyticsScreen(
                      controller: controller, apiService: api),
                ),
              ),
            ],
          ),
          _Section(
            title: 'Planning & Purchasing',
            items: [
              _ToolItem(
                icon: Icons.shopping_bag_outlined,
                color: PiggyColors.coralPink,
                title: 'Wishlist & Purchase Planner',
                subtitle: 'Save items, plan purchases & track readiness',
                onTap: () => _open(
                  context,
                  WishlistPlannerScreen(
                      controller: controller, apiService: api),
                ),
              ),
              _ToolItem(
                icon: Icons.calculate_outlined,
                color: PiggyColors.warning,
                title: 'Purchase Affordability Checker',
                subtitle: 'Evaluate immediate or installment impact',
                onTap: () => _open(
                  context,
                  AffordabilityCheckerScreen(
                      controller: controller, apiService: api),
                ),
              ),
              _ToolItem(
                icon: Icons.science_outlined,
                color: PiggyColors.information,
                title: 'What-if Simulator',
                subtitle: 'Hypothetical projections isolated from ledgers',
                onTap: () => _open(
                  context,
                  WhatIfSimulatorScreen(
                      controller: controller, apiService: api),
                ),
              ),
            ],
          ),
          _Section(
            title: 'Saving & Motivation',
            items: [
              _ToolItem(
                icon: Icons.savings_outlined,
                color: PiggyColors.income,
                title: 'Savings Jars',
                subtitle: 'Goal-based jars & contribution history',
                onTap: () => _open(
                  context,
                  SavingsGoalsScreen(controller: controller, apiService: api),
                ),
              ),
              _ToolItem(
                icon: Icons.emoji_events_outlined,
                color: PiggyColors.warning,
                title: 'Savings Challenges',
                subtitle: 'Time-bound saving & no-spend challenges',
                onTap: () => _open(
                  context,
                  ChallengesScreen(controller: controller, apiService: api),
                ),
              ),
              _ToolItem(
                icon: Icons.local_fire_department_outlined,
                color: PiggyColors.expenses,
                title: 'Savings Streaks',
                subtitle: 'Daily, weekly & monthly saving consistency',
                onTap: () => _open(
                  context,
                  SavingsStreaksScreen(
                      controller: controller, apiService: api),
                ),
              ),
              _ToolItem(
                icon: Icons.shield_outlined,
                color: PiggyColors.income,
                title: 'Emergency Fund Tracker',
                subtitle: 'Protected reserve & essential coverage',
                onTap: () => _open(
                  context,
                  EmergencyFundScreen(controller: controller, apiService: api),
                ),
              ),
            ],
          ),
          _Section(
            title: 'Personal Finance Records',
            items: [
              _ToolItem(
                icon: Icons.pie_chart_outline,
                color: PiggyColors.information,
                title: 'Budget Planner',
                subtitle: 'Monthly & category spending limits',
                onTap: () => _open(
                  context,
                  BudgetOverviewScreen(controller: controller, apiService: api),
                ),
              ),
              _ToolItem(
                icon: Icons.repeat_rounded,
                color: PiggyColors.coralPink,
                title: 'Recurring Transactions',
                subtitle: 'Scheduled bills, income & pending approvals',
                onTap: () => _open(
                  context,
                  RecurringTransactionsScreen(
                      controller: controller, apiService: api),
                ),
              ),
              _ToolItem(
                icon: Icons.menu_book_outlined,
                color: PiggyColors.income,
                title: 'Financial Journal',
                subtitle: 'Private reflections & financial decisions',
                onTap: () => _open(
                  context,
                  FinancialJournalScreen(
                      controller: controller, apiService: api),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _Section extends StatelessWidget {
  final String title;
  final List<_ToolItem> items;

  const _Section({required this.title, required this.items});

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(vertical: PiggySpacing.xs),
          child: Text(title, style: Theme.of(context).textTheme.titleMedium),
        ),
        ...items,
        const SizedBox(height: PiggySpacing.md),
      ],
    );
  }
}

class _ToolItem extends StatelessWidget {
  final IconData icon;
  final Color color;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  const _ToolItem({
    required this.icon,
    required this.color,
    required this.title,
    required this.subtitle,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: const EdgeInsets.only(bottom: PiggySpacing.xs),
      child: ListTile(
        leading: CircleAvatar(
          backgroundColor: color.withValues(alpha: 0.15),
          child: Icon(icon, color: color),
        ),
        title: Text(title),
        subtitle: Text(subtitle),
        trailing: const Icon(Icons.chevron_right),
        onTap: onTap,
      ),
    );
  }
}

