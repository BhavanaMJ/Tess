import 'package:flutter/material.dart';
import '../../core/auth/auth_service.dart';
import '../data/local/orna_database.dart';
import '../data/local/orna_local_repository.dart';
import '../theme/orna_theme.dart';
import 'orna_shell_screen.dart';

/// TESS launcher for the Orna catalogue. The sandbox is explicitly local
/// until the authenticated shared-backend sync contract is connected.
class OrnaModuleScreen extends StatefulWidget {
  const OrnaModuleScreen({super.key});

  @override
  State<OrnaModuleScreen> createState() => _OrnaModuleScreenState();
}

class _OrnaModuleScreenState extends State<OrnaModuleScreen> {
  final _database = OrnaDatabase();
  late Future<OrnaLocalRepository> _opening;

  @override
  void initState() {
    super.initState();
    _opening = _open();
  }

  Future<OrnaLocalRepository> _open() async {
    final user = AuthService().currentUser;
    if (user == null) throw StateError('Sign in to open your Orna catalogue.');
    await _database.open();
    final repository = OrnaLocalRepository(database: _database, userId: user.id);
    await repository.seedDefaultCategories();
    return repository;
  }

  @override
  void dispose() {
    _opening.then<void>((_) async { await _database.close(); }, onError: (Object _) async { await _database.close(); });
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Theme(
      data: Theme.of(context).brightness == Brightness.dark ? OrnaTheme.darkTheme : OrnaTheme.lightTheme,
      child: Scaffold(
        appBar: AppBar(title: const Text('Orna · Local catalogue')),
        body: FutureBuilder<OrnaLocalRepository>(
          future: _opening,
          builder: (context, snapshot) {
            if (snapshot.hasError) {
              return Center(child: Column(mainAxisSize: MainAxisSize.min, children: [
                const Text('Orna storage unavailable.'),
                TextButton(onPressed: () => setState(() => _opening = _open()), child: const Text('Retry')),
              ]));
            }
            if (!snapshot.hasData) return const Center(child: CircularProgressIndicator());
            return OrnaShellScreen(localRepository: snapshot.data!);
          },
        ),
      ),
    );
  }
}
