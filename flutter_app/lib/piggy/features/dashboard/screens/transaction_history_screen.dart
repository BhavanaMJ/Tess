import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../utils/csv_saver.dart';
import '../../../utils/currency_formatter.dart';
import '../../../widgets/piggy_button.dart';
import '../../../widgets/piggy_card.dart';
import '../../../widgets/piggy_state_views.dart';
import '../controllers/piggy_dashboard_controller.dart';
import '../models/dashboard_models.dart';
import '../services/piggy_api_service.dart';
import '../widgets/categories_sheet.dart';
import '../widgets/quick_add_transaction_sheet.dart';
import 'recurring_transactions_screen.dart';

class TransactionHistoryScreen extends StatefulWidget {
  final PiggyDashboardController controller;
  final PiggyApiService? apiService;

  const TransactionHistoryScreen({
    super.key,
    required this.controller,
    this.apiService,
  });

  @override
  State<TransactionHistoryScreen> createState() =>
      _TransactionHistoryScreenState();
}

class _TransactionHistoryScreenState extends State<TransactionHistoryScreen> {
  late final PiggyApiService _api;
  final TextEditingController _searchCtrl = TextEditingController();
  String? _filterType;
  String? _filterMethod;
  String? _startDate;
  String? _endDate;
  String _sortBy = 'newest';
  static const int _pageSize = 30;
  int _offset = 0;
  bool _hasMore = false;
  List<TransactionModel> _items = [];
  List<CategoryModel> _categories = [];
  bool _loading = true;
  bool _loadingMore = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _api = widget.apiService ?? PiggyApiService();
    _loadInitial();
  }

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  Future<void> _loadInitial() async {
    setState(() {
      _loading = true;
      _error = null;
      _offset = 0;
    });
    try {
      final localRepo = widget.controller.localRepository;
      final list = localRepo != null
          ? await localRepo.listTransactions(
              q: _searchCtrl.text,
              transactionType: _filterType,
              paymentMethod: _filterMethod,
              startDate: _startDate,
              endDate: _endDate,
              sortBy: _sortBy,
              limit: _pageSize,
              offset: 0,
            )
          : await _api.listTransactions(
              q: _searchCtrl.text,
              transactionType: _filterType,
              paymentMethod: _filterMethod,
              startDate: _startDate,
              endDate: _endDate,
              sortBy: _sortBy,
              limit: _pageSize,
              offset: 0,
            );
      List<CategoryModel> cats = _categories;
      if (cats.isEmpty) {
        try {
          cats = localRepo != null
              ? await localRepo.listCategories()
              : await _api.listCategories();
        } catch (_) {}
      }
      if (mounted) {
        setState(() {
          _items = list;
          _categories = cats;
          _hasMore = list.length >= _pageSize;
        });
      }
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _loadMore() async {
    if (_loadingMore || !_hasMore) return;
    setState(() => _loadingMore = true);
    try {
      final nextOffset = _offset + _pageSize;
      final localRepo = widget.controller.localRepository;
      final more = localRepo != null
          ? await localRepo.listTransactions(
              q: _searchCtrl.text,
              transactionType: _filterType,
              paymentMethod: _filterMethod,
              startDate: _startDate,
              endDate: _endDate,
              sortBy: _sortBy,
              limit: _pageSize,
              offset: nextOffset,
            )
          : await _api.listTransactions(
              q: _searchCtrl.text,
              transactionType: _filterType,
              paymentMethod: _filterMethod,
              startDate: _startDate,
              endDate: _endDate,
              sortBy: _sortBy,
              limit: _pageSize,
              offset: nextOffset,
            );
      if (mounted) {
        setState(() {
          _offset = nextOffset;
          _items.addAll(more);
          _hasMore = more.length >= _pageSize;
        });
      }
    } finally {
      if (mounted) setState(() => _loadingMore = false);
    }
  }

  Future<void> _exportCsv() async {
    try {
      final localRepo = widget.controller.localRepository;
      final String csvText;
      if (localRepo != null) {
        csvText = await localRepo.exportTransactionsCsv(
          q: _searchCtrl.text,
          transactionType: _filterType,
          paymentMethod: _filterMethod,
          startDate: _startDate,
          endDate: _endDate,
          sortBy: _sortBy,
        );
      } else {
        csvText = await _api.exportTransactionsCsv(
          q: _searchCtrl.text,
          transactionType: _filterType,
          paymentMethod: _filterMethod,
          startDate: _startDate,
          endDate: _endDate,
          sortBy: _sortBy,
        );
      }
      final today = DateTime.now().toIso8601String().split('T').first;
      final filename = 'piggy_transactions_$today.csv';
      final savedPath = await saveCsvFile(filename, csvText);
      await Clipboard.setData(ClipboardData(text: csvText));
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            savedPath != null
                ? 'CSV saved ($savedPath) & copied to clipboard.'
                : 'CSV exported and copied to clipboard.',
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Export failed: $e')),
      );
    }
  }

  Future<void> _pickDateRange() async {
    if (_startDate != null && _endDate != null) {
      setState(() {
        _startDate = null;
        _endDate = null;
      });
      await _loadInitial();
      return;
    }
    final picked = await showDateRangePicker(
      context: context,
      firstDate: DateTime(2020),
      lastDate: DateTime(2035),
    );
    if (picked != null) {
      setState(() {
        _startDate = picked.start.toIso8601String().split('T').first;
        _endDate = picked.end.toIso8601String().split('T').first;
      });
      await _loadInitial();
    }
  }

  Future<void> _openCategoriesSheet() async {
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (_) => CategoriesSheet(controller: widget.controller),
    );
    try {
      final cats = await widget.controller.listCategories();
      if (mounted) {
        setState(() => _categories = cats);
      }
    } catch (_) {}
    await _loadInitial();
  }

  Future<void> _openQuickAdd(String initialType,
      {TransactionModel? existing}) async {
    final saved = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (_) => QuickAddTransactionSheet(
        initialType: initialType,
        existing: existing,
        availableCategories: _categories,
        onSubmit: ({
          required title,
          required amount,
          required transactionType,
          required category,
          required transactionDate,
          categoryId,
          subcategoryId,
          subcategory,
          transactionTime,
          paymentMethod,
          notes,
          attachmentBytes,
          attachmentFilename,
        }) {
          if (existing != null) {
            return widget.controller.editTransaction(
              existing.id,
              title: title,
              amount: amount,
              transactionType: transactionType,
              category: category,
              categoryId: categoryId,
              subcategoryId: subcategoryId,
              subcategory: subcategory,
              transactionDate: transactionDate,
              transactionTime: transactionTime,
              paymentMethod: paymentMethod,
              notes: notes,
              attachmentBytes: attachmentBytes,
              attachmentFilename: attachmentFilename,
            );
          }
          return widget.controller.addTransaction(
            title: title,
            amount: amount,
            transactionType: transactionType,
            category: category,
            categoryId: categoryId,
            subcategoryId: subcategoryId,
            subcategory: subcategory,
            transactionDate: transactionDate,
            transactionTime: transactionTime,
            paymentMethod: paymentMethod,
            notes: notes,
            attachmentBytes: attachmentBytes,
            attachmentFilename: attachmentFilename,
          );
        },
      ),
    );
    if (saved == true) {
      await _loadInitial();
    }
  }

  Future<void> _confirmDelete(TransactionModel tx) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Delete Transaction?'),
        content: Text(
            'Delete "${tx.title}" (${PiggyFormatter.formatInr(tx.amount)})?'),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx, false),
              child: const Text('Cancel')),
          ElevatedButton(
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Delete'),
          ),
        ],
      ),
    );
    if (confirmed == true) {
      await widget.controller.deleteTransaction(tx.id);
      await _loadInitial();
    }
  }

  void _openDetails(TransactionModel tx) {
    showModalBottomSheet<void>(
      context: context,
      builder: (ctx) => Padding(
        padding: const EdgeInsets.all(PiggySpacing.lg),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(tx.title,
                style: PiggyTypography.heading(PiggyColors.primaryTextOf(ctx),
                    fontSize: 18)),
            const SizedBox(height: PiggySpacing.xs),
            Text(
              '${tx.transactionType} · ${tx.category}${tx.subcategory != null ? ' / ${tx.subcategory}' : ''}',
              style: PiggyTypography.body(PiggyColors.secondaryTextOf(ctx)),
            ),
            const SizedBox(height: PiggySpacing.xs),
            Text(
              '${PiggyFormatter.formatIsoDate(tx.transactionDate)}${tx.paymentMethod != null ? ' · ${tx.paymentMethod}' : ''}',
              style: PiggyTypography.caption(PiggyColors.secondaryTextOf(ctx)),
            ),
            const SizedBox(height: PiggySpacing.md),
            Text(
              PiggyFormatter.formatInr(tx.amount),
              style: PiggyTypography.displayAmount(
                  PiggyColors.primaryTextOf(ctx),
                  fontSize: 24),
            ),
            if (tx.notes != null && tx.notes!.isNotEmpty) ...[
              const SizedBox(height: PiggySpacing.sm),
              Text(tx.notes!,
                  style:
                      PiggyTypography.body(PiggyColors.secondaryTextOf(ctx))),
            ],
            if (tx.attachmentCount > 0) ...[
              const SizedBox(height: PiggySpacing.sm),
              FutureBuilder<List<AttachmentModel>>(
                future: widget.controller.listAttachments(tx.id),
                builder: (context, snap) {
                  if (snap.connectionState == ConnectionState.waiting) {
                    return const LinearProgressIndicator();
                  }
                  final atts = snap.data ?? const <AttachmentModel>[];
                  if (atts.isEmpty) {
                    return Text(
                      '${tx.attachmentCount} receipt attachment(s)',
                      style: PiggyTypography.caption(PiggyColors.information),
                    );
                  }
                  return Wrap(
                    spacing: PiggySpacing.sm,
                    runSpacing: PiggySpacing.xs,
                    children: atts.map((att) {
                      final lowerName = att.filename.toLowerCase();
                      final isImage = att.contentType.startsWith('image/') ||
                          lowerName.endsWith('.jpg') ||
                          lowerName.endsWith('.jpeg') ||
                          lowerName.endsWith('.png') ||
                          lowerName.endsWith('.webp') ||
                          lowerName.endsWith('.gif');
                      return ActionChip(
                        avatar: Icon(
                          isImage
                              ? Icons.image_outlined
                              : Icons.picture_as_pdf_outlined,
                          size: 16,
                          color: PiggyColors.information,
                        ),
                        label:
                            Text(att.filename, overflow: TextOverflow.ellipsis),
                        onPressed: () async {
                          if (!isImage) {
                            ScaffoldMessenger.of(ctx).showSnackBar(
                              SnackBar(
                                  content: Text(
                                      'Preview not supported for ${att.filename}')),
                            );
                            return;
                          }
                          try {
                            final bytes = await widget.controller
                                .getAttachmentBytes(att.id);
                            if (!ctx.mounted) return;
                            showDialog<void>(
                              context: ctx,
                              builder: (dialogCtx) => Dialog(
                                child: Column(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    ConstrainedBox(
                                      constraints:
                                          const BoxConstraints(maxHeight: 420),
                                      child: Image.memory(bytes,
                                          fit: BoxFit.contain),
                                    ),
                                    TextButton(
                                      onPressed: () => Navigator.pop(dialogCtx),
                                      child: const Text('Close'),
                                    ),
                                  ],
                                ),
                              ),
                            );
                          } catch (e) {
                            if (!ctx.mounted) return;
                            ScaffoldMessenger.of(ctx).showSnackBar(
                              SnackBar(
                                  content:
                                      Text('Could not load attachment: $e')),
                            );
                          }
                        },
                      );
                    }).toList(),
                  );
                },
              ),
            ],
            const SizedBox(height: PiggySpacing.lg),
            Row(
              children: [
                Expanded(
                  child: PiggyButton(
                    label: 'Edit',
                    icon: Icons.edit_outlined,
                    variant: PiggyButtonVariant.secondary,
                    onPressed: () {
                      Navigator.pop(ctx);
                      _openQuickAdd(tx.transactionType, existing: tx);
                    },
                  ),
                ),
                const SizedBox(width: PiggySpacing.md),
                Expanded(
                  child: PiggyButton(
                    label: 'Delete',
                    icon: Icons.delete_outline_rounded,
                    variant: PiggyButtonVariant.expense,
                    onPressed: () {
                      Navigator.pop(ctx);
                      _confirmDelete(tx);
                    },
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Activity'),
        actions: [
          IconButton(
            tooltip: 'Categories',
            icon: const Icon(Icons.category_outlined),
            onPressed: _openCategoriesSheet,
          ),
          IconButton(
            tooltip: 'Recurring',
            icon: const Icon(Icons.autorenew_rounded),
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(
                builder: (_) => RecurringTransactionsScreen(
                  controller: widget.controller,
                  apiService: _api,
                ),
              ),
            ),
          ),
          IconButton(
            tooltip: 'Export CSV',
            icon: const Icon(Icons.download_rounded),
            onPressed: _exportCsv,
          ),
          IconButton(
            tooltip: 'Add Transaction',
            icon: const Icon(Icons.add_rounded),
            onPressed: () => _openQuickAdd('EXPENSE'),
          ),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(
              PiggySpacing.lg,
              PiggySpacing.sm,
              PiggySpacing.lg,
              PiggySpacing.xs,
            ),
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _searchCtrl,
                    decoration: InputDecoration(
                      hintText: 'Search description, notes, category...',
                      prefixIcon: const Icon(Icons.search_rounded, size: 20),
                      suffixIcon: _searchCtrl.text.isNotEmpty
                          ? IconButton(
                              icon: const Icon(Icons.clear_rounded, size: 18),
                              onPressed: () {
                                _searchCtrl.clear();
                                _loadInitial();
                              },
                            )
                          : null,
                      isDense: true,
                    ),
                    onSubmitted: (_) => _loadInitial(),
                  ),
                ),
                const SizedBox(width: PiggySpacing.sm),
                PopupMenuButton<String>(
                  tooltip: 'Sort',
                  icon: const Icon(Icons.sort_rounded),
                  onSelected: (v) {
                    _sortBy = v;
                    _loadInitial();
                  },
                  itemBuilder: (_) => const [
                    PopupMenuItem(value: 'newest', child: Text('Newest first')),
                    PopupMenuItem(value: 'oldest', child: Text('Oldest first')),
                    PopupMenuItem(
                        value: 'highest_amount', child: Text('Highest amount')),
                    PopupMenuItem(
                        value: 'lowest_amount', child: Text('Lowest amount')),
                  ],
                ),
              ],
            ),
          ),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(
              horizontal: PiggySpacing.lg,
              vertical: PiggySpacing.xs,
            ),
            child: Row(
              children: [
                _FilterChip(
                  label: 'All',
                  selected: _filterType == null &&
                      _filterMethod == null &&
                      _startDate == null,
                  onTap: () {
                    _filterType = null;
                    _filterMethod = null;
                    _startDate = null;
                    _endDate = null;
                    _loadInitial();
                  },
                ),
                const SizedBox(width: PiggySpacing.sm),
                _FilterChip(
                  label: 'Income',
                  selected: _filterType == 'INCOME',
                  onTap: () {
                    _filterType = _filterType == 'INCOME' ? null : 'INCOME';
                    _loadInitial();
                  },
                ),
                const SizedBox(width: PiggySpacing.sm),
                _FilterChip(
                  label: 'Expenses',
                  selected: _filterType == 'EXPENSE',
                  onTap: () {
                    _filterType = _filterType == 'EXPENSE' ? null : 'EXPENSE';
                    _loadInitial();
                  },
                ),
                const SizedBox(width: PiggySpacing.sm),
                _FilterChip(
                  label: 'UPI',
                  selected: _filterMethod == 'UPI',
                  onTap: () {
                    _filterMethod = _filterMethod == 'UPI' ? null : 'UPI';
                    _loadInitial();
                  },
                ),
                const SizedBox(width: PiggySpacing.sm),
                _FilterChip(
                  label: 'Cash',
                  selected: _filterMethod == 'Cash',
                  onTap: () {
                    _filterMethod = _filterMethod == 'Cash' ? null : 'Cash';
                    _loadInitial();
                  },
                ),
                const SizedBox(width: PiggySpacing.sm),
                _FilterChip(
                  label: (_startDate != null && _endDate != null)
                      ? '$_startDate → $_endDate'
                      : 'Date Range',
                  selected: _startDate != null && _endDate != null,
                  onTap: _pickDateRange,
                ),
              ],
            ),
          ),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : _error != null
                    ? PiggyErrorState(message: _error!, onRetry: _loadInitial)
                    : _items.isEmpty
                        ? const Center(
                            child: PiggyEmptyState(
                              icon: Icons.receipt_long_outlined,
                              title: 'No matching transactions',
                              message:
                                  'Try changing search/filters or add a new transaction.',
                            ),
                          )
                        : RefreshIndicator(
                            onRefresh: _loadInitial,
                            child: ListView.builder(
                              padding: const EdgeInsets.all(PiggySpacing.lg),
                              itemCount: _items.length + (_hasMore ? 1 : 0),
                              itemBuilder: (context, index) {
                                if (index == _items.length) {
                                  return Padding(
                                    padding: const EdgeInsets.only(
                                        top: PiggySpacing.md),
                                    child: PiggyButton(
                                      label: 'Load More',
                                      variant: PiggyButtonVariant.secondary,
                                      isLoading: _loadingMore,
                                      expanded: true,
                                      onPressed: _loadMore,
                                    ),
                                  );
                                }
                                final tx = _items[index];
                                final showDateHeader = index == 0 ||
                                    _items[index - 1].transactionDate !=
                                        tx.transactionDate;
                                final color = tx.isIncome
                                    ? PiggyColors.income
                                    : (tx.isExpense
                                        ? PiggyColors.expenses
                                        : PiggyColors.information);

                                return Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    if (showDateHeader) ...[
                                      if (index > 0)
                                        const SizedBox(height: PiggySpacing.md),
                                      Padding(
                                        padding: const EdgeInsets.only(
                                            bottom: PiggySpacing.xs),
                                        child: Text(
                                          PiggyFormatter.formatIsoDate(
                                              tx.transactionDate),
                                          style: PiggyTypography.caption(
                                              secondary,
                                              fontSize: 12),
                                        ),
                                      ),
                                    ],
                                    Padding(
                                      padding: const EdgeInsets.only(
                                          bottom: PiggySpacing.sm),
                                      child: PiggyCard(
                                        onTap: () => _openDetails(tx),
                                        padding: const EdgeInsets.all(
                                            PiggySpacing.md),
                                        child: Row(
                                          children: [
                                            Expanded(
                                              child: Column(
                                                crossAxisAlignment:
                                                    CrossAxisAlignment.start,
                                                children: [
                                                  Text(
                                                    tx.title,
                                                    style: PiggyTypography.body(
                                                        primary,
                                                        fontSize: 14,
                                                        weight:
                                                            FontWeight.w600),
                                                  ),
                                                  Text(
                                                    [
                                                      tx.category,
                                                      if (tx.paymentMethod !=
                                                          null)
                                                        tx.paymentMethod!,
                                                      if (tx.attachmentCount >
                                                          0)
                                                        '${tx.attachmentCount} file',
                                                    ].join(' · '),
                                                    style:
                                                        PiggyTypography.caption(
                                                            secondary),
                                                  ),
                                                ],
                                              ),
                                            ),
                                            Text(
                                              '${tx.isIncome ? '+' : (tx.isExpense ? '-' : '')}${PiggyFormatter.formatInr(tx.amount)}',
                                              style: PiggyTypography.monoAmount(
                                                  color,
                                                  fontSize: 14),
                                            ),
                                          ],
                                        ),
                                      ),
                                    ),
                                  ],
                                );
                              },
                            ),
                          ),
          ),
        ],
      ),
    );
  }
}

class _FilterChip extends StatelessWidget {
  final String label;
  final bool selected;
  final VoidCallback onTap;

  const _FilterChip({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return FilterChip(
      label: Text(label),
      selected: selected,
      onSelected: (_) => onTap(),
      selectedColor: PiggyColors.blushPink.withValues(alpha: 0.45),
    );
  }
}
