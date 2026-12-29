import 'package:flutter/material.dart';

import '../data/local/orna_local_repository.dart';
import '../features/controller/orna_controller.dart';
import '../features/screens/orna_catalogue_screen.dart';
import '../features/screens/orna_categories_screen.dart';
import '../features/screens/orna_dashboard_screen.dart';
import '../features/screens/orna_item_form_screen.dart';
import '../theme/orna_colors.dart';

/// Main navigation shell for the standalone Orna application.
class OrnaShellScreen extends StatefulWidget {
  final OrnaLocalRepository localRepository;
  final OrnaController? controller;

  const OrnaShellScreen({
    super.key,
    required this.localRepository,
    this.controller,
  });

  @override
  State<OrnaShellScreen> createState() => _OrnaShellScreenState();
}

class _OrnaShellScreenState extends State<OrnaShellScreen> {
  int _index = 0;
  late final OrnaController _controller;
  late final bool _ownsController;

  @override
  void initState() {
    super.initState();
    _ownsController = widget.controller == null;
    _controller =
        widget.controller ?? OrnaController(repository: widget.localRepository);
    _controller.loadAll();
  }

  @override
  void dispose() {
    if (_ownsController) {
      _controller.dispose();
    }
    super.dispose();
  }

  void _openCatalogueWithCategory(String? categoryId) {
    _controller.selectCategoryFilter(categoryId);
    setState(() => _index = 1);
  }

  @override
  Widget build(BuildContext context) {
    final screens = [
      OrnaDashboardScreen(
        controller: _controller,
        onOpenCatalogue: () => _openCatalogueWithCategory(null),
        onOpenCategoryInCatalogue: _openCatalogueWithCategory,
      ),
      OrnaCatalogueScreen(controller: _controller),
      OrnaCategoriesScreen(
        controller: _controller,
        onSelectCategory: (catId) => _openCatalogueWithCategory(catId),
      ),
    ];

    return Scaffold(
      body: IndexedStack(index: _index, children: screens),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () {
          Navigator.of(context).push(
            MaterialPageRoute(
              builder: (_) => OrnaItemFormScreen(controller: _controller),
            ),
          );
        },
        backgroundColor: OrnaColors.warmGold,
        foregroundColor: Colors.white,
        icon: const Icon(Icons.add),
        label: const Text('Add Jewellery'),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        indicatorColor: OrnaColors.softGold.withValues(alpha: 0.5),
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.dashboard_outlined),
            selectedIcon: Icon(Icons.dashboard),
            label: 'Dashboard',
          ),
          NavigationDestination(
            icon: Icon(Icons.diamond_outlined),
            selectedIcon: Icon(Icons.diamond),
            label: 'Catalogue',
          ),
          NavigationDestination(
            icon: Icon(Icons.category_outlined),
            selectedIcon: Icon(Icons.category),
            label: 'Categories',
          ),
        ],
      ),
    );
  }
}