import 'package:flutter/material.dart';
import 'package:tess/piggy/features/dashboard/screens/piggy_tools_hub_screen.dart';
import '../../core/auth/auth_service.dart';
import '../data/local/piggy_local_ledger_repository.dart';
import '../features/dashboard/controllers/piggy_dashboard_controller.dart';
import '../features/dashboard/screens/financial_analytics_screen.dart';
import '../features/dashboard/screens/financial_calendar_screen.dart';
import '../features/dashboard/screens/piggy_dashboard_screen.dart';
import '../features/dashboard/screens/transaction_history_screen.dart';
import '../features/dashboard/services/piggy_api_service.dart';
import '../theme/piggy_colors.dart';

class PiggyShellScreen extends StatefulWidget {
  final AuthService? authService;
  final PiggyApiService? apiService;

  final PiggyLocalLedgerRepository? localRepository;

  const PiggyShellScreen({
    super.key,
    this.authService,
    this.apiService,
    this.localRepository,
  });

  @override
  State<PiggyShellScreen> createState() => _PiggyShellScreenState();
}

class _PiggyShellScreenState extends State<PiggyShellScreen> {
  int _index = 0;
  late final PiggyDashboardController _controller;

  @override
  void initState() {
    super.initState();
    _controller = PiggyDashboardController(
      apiService: widget.apiService,
      localRepository: widget.localRepository,
    );
    _controller.loadDashboard();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final screens = [
      PiggyDashboardScreen(
        controller: _controller,
        apiService: widget.apiService,
        authService: widget.authService,
      ),
      TransactionHistoryScreen(
        controller: _controller,
        apiService: widget.apiService,
      ),
      FinancialCalendarScreen(
        controller: _controller,
        apiService: widget.apiService,
      ),
      FinancialAnalyticsScreen(
        controller: _controller,
        apiService: widget.apiService,
      ),
      PiggyToolsHubScreen(
        controller: _controller,
        apiService: widget.apiService,
      ),
    ];

    return Scaffold(
      body: IndexedStack(index: _index, children: screens),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        indicatorColor: PiggyColors.blushPink.withValues(alpha: 0.4),
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.dashboard_outlined),
            selectedIcon: Icon(Icons.dashboard_rounded),
            label: 'Dashboard',
          ),
          NavigationDestination(
            icon: Icon(Icons.receipt_long_outlined),
            selectedIcon: Icon(Icons.receipt_long_rounded),
            label: 'Activity',
          ),
          NavigationDestination(
            icon: Icon(Icons.calendar_month_outlined),
            selectedIcon: Icon(Icons.calendar_month_rounded),
            label: 'Calendar',
          ),
          NavigationDestination(
            icon: Icon(Icons.analytics_outlined),
            selectedIcon: Icon(Icons.analytics_rounded),
            label: 'Analytics',
          ),
          NavigationDestination(
            icon: Icon(Icons.apps_outlined),
            selectedIcon: Icon(Icons.apps_rounded),
            label: 'Tools',
          ),
        ],
      ),
    );
  }
}

