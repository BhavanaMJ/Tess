import 'package:flutter/material.dart';
import '../../core/auth/auth_service.dart';
import '../../core/auth/auth_state.dart';
import '../config/piggy_config.dart';
import '../data/local/piggy_local_ledger_repository.dart';
import 'piggy_shell_screen.dart';
import '../theme/piggy_colors.dart';
import '../theme/piggy_spacing.dart';
import '../theme/piggy_theme.dart';
import '../theme/piggy_theme_controller.dart';
import '../theme/piggy_typography.dart';
import '../widgets/piggy_button.dart';
import '../widgets/piggy_card.dart';
import '../widgets/piggy_mascot.dart';

/// Independent Root Widget for the Piggy Flutter Application.
/// Uses Piggy Pastel theme, Piggy routes, and reuses TESS AuthService.
class PiggyApp extends StatelessWidget {
  final PiggyConfig? config;
  final AuthService? authService;
  final Widget? authenticatedHome;
  final PiggyLocalLedgerRepository? localRepository;

  const PiggyApp({
    super.key,
    this.config,
    this.authService,
    this.authenticatedHome,
    this.localRepository,
  });

  @override
  Widget build(BuildContext context) {
    final cfg = config ?? PiggyConfig.development();
    return AnimatedBuilder(
      animation: PiggyThemeController.instance,
      builder: (context, _) {
        return MaterialApp(
          title: cfg.appName,
          debugShowCheckedModeBanner: false,
          theme: PiggyTheme.lightTheme,
          darkTheme: PiggyTheme.darkTheme,
          themeMode: PiggyThemeController.instance.themeMode,
          home: config?.useLocalDatabase == true
              ? (authenticatedHome ??
                  PiggyShellScreen(
                    authService: authService,
                    localRepository: localRepository,
                  ))
              : PiggyAuthGate(
                  config: cfg,
                  authService: authService,
                  authenticatedHome: authenticatedHome,
                ),
        );
      },
    );
  }
}

class PiggyAuthGate extends StatelessWidget {
  final PiggyConfig config;
  final AuthService? authService;
  final Widget? authenticatedHome;

  const PiggyAuthGate({
    super.key,
    required this.config,
    this.authService,
    this.authenticatedHome,
  });

  @override
  Widget build(BuildContext context) {
    final service = authService ?? AuthService();

    return StreamBuilder<TessAuthState>(
      stream: service.authStateChanges,
      builder: (context, snapshot) {
        final isAuthed = (snapshot.hasData && snapshot.data!.isAuthenticated) ||
            (snapshot.connectionState == ConnectionState.waiting && service.isAuthenticated);

        if (isAuthed) {
          return authenticatedHome ?? PiggyShellScreen(authService: service);
        }
        return _PiggyLoginScreen(config: config, authService: service);
      },
    );
  }
}

class _PiggyLoginScreen extends StatefulWidget {
  final PiggyConfig config;
  final AuthService authService;

  const _PiggyLoginScreen({required this.config, required this.authService});

  @override
  State<_PiggyLoginScreen> createState() => _PiggyLoginScreenState();
}

class _PiggyLoginScreenState extends State<_PiggyLoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _emailCtrl = TextEditingController();
  final _passCtrl = TextEditingController();
  bool _loading = false;
  String? _error;

  @override
  void dispose() {
    _emailCtrl.dispose();
    _passCtrl.dispose();
    super.dispose();
  }

  Future<void> _signIn() async {
    if (_loading) return;
    if (!(_formKey.currentState?.validate() ?? false)) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      await widget.authService.signInWithPassword(
        email: _emailCtrl.text.trim(),
        password: _passCtrl.text,
      );
    } catch (e) {
      if (mounted) {
        setState(() {
          _error = e.toString().replaceFirst('Exception: ', '');
          _loading = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);

    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(PiggySpacing.xl),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 400),
              child: PiggyCard(
                child: Form(
                  key: _formKey,
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const PiggyMascot(size: 72),
                      const SizedBox(height: PiggySpacing.md),
                      Text(widget.config.appName, style: PiggyTypography.heading(primary, fontSize: 24)),
                      const SizedBox(height: PiggySpacing.xs),
                      Text(widget.config.tagline, style: PiggyTypography.body(secondary)),
                      const SizedBox(height: PiggySpacing.xl),
                      TextFormField(
                        controller: _emailCtrl,
                        keyboardType: TextInputType.emailAddress,
                        decoration: const InputDecoration(labelText: 'Email'),
                        validator: (v) =>
                            (v == null || !v.contains('@')) ? 'Enter a valid email' : null,
                      ),
                      const SizedBox(height: PiggySpacing.md),
                      TextFormField(
                        controller: _passCtrl,
                        obscureText: true,
                        decoration: const InputDecoration(labelText: 'Password'),
                        validator: (v) =>
                            (v == null || v.isEmpty) ? 'Enter your password' : null,
                      ),
                      if (_error != null) ...[
                        const SizedBox(height: PiggySpacing.sm),
                        Text(_error!, style: PiggyTypography.caption(PiggyColors.expenses)),
                      ],
                      const SizedBox(height: PiggySpacing.lg),
                      PiggyButton(
                        label: 'Sign In to Piggy',
                        expanded: true,
                        isLoading: _loading,
                        onPressed: _signIn,
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

