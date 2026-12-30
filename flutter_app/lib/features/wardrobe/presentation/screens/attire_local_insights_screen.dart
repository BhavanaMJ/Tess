import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../../data/local/attire_local_outfit_repository.dart';
import '../../domain/entities/garment.dart';

/// Local insights deliberately use only recorded catalogue data, not fixtures.
class AttireLocalInsightsScreen extends StatefulWidget {
  final AttireLocalOutfitRepository repository;
  const AttireLocalInsightsScreen({super.key, required this.repository});

  @override
  State<AttireLocalInsightsScreen> createState() => _AttireLocalInsightsScreenState();
}

class _AttireLocalInsightsScreenState extends State<AttireLocalInsightsScreen> {
  late Future<List<Garment>> _load;
  int _days = 30;
  String get _key => 'attire.unusedDays.${widget.repository.userId}';

  @override
  void initState() {
    super.initState();
    _load = _read();
  }

  Future<List<Garment>> _read() async {
    final prefs = await SharedPreferences.getInstance();
    final days = prefs.getInt(_key) ?? 30;
    _days = days.clamp(1, 3650).toInt();
    return widget.repository.garments();
  }

  Future<void> _changeDays() async {
    final input = TextEditingController(text: '$_days');
    final result = await showDialog<int>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Unused garment threshold'),
        content: TextField(
          controller: input,
          keyboardType: TextInputType.number,
          decoration: const InputDecoration(labelText: 'Days (1–3650)'),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
          FilledButton(onPressed: () {
            final n = int.tryParse(input.text);
            if (n != null && n >= 1 && n <= 3650) Navigator.pop(ctx, n);
          }, child: const Text('Save')),
        ],
      ),
    );
    input.dispose();
    if (result == null || !mounted) return;
    try {
      final prefs = await SharedPreferences.getInstance();
      if (!await prefs.setInt(_key, result)) throw StateError('Could not save threshold');
      if (mounted) setState(() => _days = result);
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Unable to save threshold')));
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Wardrobe Insights')),
    body: FutureBuilder<List<Garment>>(
      future: _load,
      builder: (context, snapshot) {
        if (snapshot.hasError) {
          return Center(child: OutlinedButton(onPressed: () =>
            setState(() => _load = _read()), child: const Text('Retry loading wardrobe')));
        }
        if (!snapshot.hasData) return const Center(child: CircularProgressIndicator());
        final items = snapshot.data!;
        final now = DateTime.now();
        final unused = items.where((g) =>
          now.difference((g.lastWornDate ?? g.createdAt).toLocal()).inDays >= _days).toList();
        final ranked = items.toList()..sort((a,b) => b.wearCount.compareTo(a.wearCount));
        final categories = <String,int>{};
        var totalCost = 0.0;
        var priced = 0;
        for (final g in items) {
          categories.update(g.mainCategory, (v)=>v+1, ifAbsent:()=>1);
          if (g.purchasePrice != null) {
            totalCost += g.purchasePrice!;
            priced++;
          }
        }
        return RefreshIndicator(
          onRefresh: () async {
            setState(() => _load = _read());
            try { await _load; } catch (_) { /* FutureBuilder displays the error. */ }
          },
          child: ListView(
            physics: const AlwaysScrollableScrollPhysics(),
            padding: const EdgeInsets.all(16),
            children: [
              Text('${items.length} garments · ${items.where((g)=>g.wearCount>0).length} worn',
                  style: Theme.of(context).textTheme.titleLarge),
              Text('Recorded purchase cost: ₹${totalCost.toStringAsFixed(2)} ($priced priced)'),
              const SizedBox(height: 16),
              Text('Categories', style: Theme.of(context).textTheme.titleMedium),
              ...categories.entries.map((e)=>ListTile(title: Text(e.key), trailing:Text('${e.value}'))),
              ListTile(title: Text('Unused for $_days days (${unused.length})'),
                trailing: const Icon(Icons.settings_outlined), onTap: _changeDays),
              if (unused.isEmpty) const Text('No garments meet this threshold.'),
              ...unused.map((g)=>ListTile(title:Text(g.name),subtitle:Text(
                g.lastWornDate == null ? 'No recorded wear' : 'Last worn ${g.lastWornDate!.toLocal().toIso8601String().split("T").first}'))),
              const Divider(),
              Text('Wear counts and cost per wear', style:Theme.of(context).textTheme.titleMedium),
              if (ranked.isEmpty) const Text('Add garments to see insights.'),
              ...ranked.map((g)=>ListTile(title:Text(g.name),
                subtitle:Text('${g.wearCount} recorded wears'),
                trailing:Text(g.purchasePrice != null && g.wearCount > 0
                  ? '₹${(g.purchasePrice! / g.wearCount).toStringAsFixed(2)}/wear' : '—'))),
            ],
          ),
        );
      },
    ),
  );
}
