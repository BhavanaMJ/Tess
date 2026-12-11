import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../widgets/piggy_button.dart';
import '../models/dashboard_models.dart';

class QuickAddTransactionSheet extends StatefulWidget {
  final String initialType; // INCOME | EXPENSE
  final TransactionModel? existing;
  final List<CategoryModel> availableCategories;
  final Future<bool> Function({
    required String title,
    required String amount,
    required String transactionType,
    required String category,
    required String transactionDate,
    String? categoryId,
    String? subcategoryId,
    String? subcategory,
    String? transactionTime,
    String? paymentMethod,
    String? notes,
    Uint8List? attachmentBytes,
    String? attachmentFilename,
  }) onSubmit;

  const QuickAddTransactionSheet({
    super.key,
    required this.initialType,
    this.existing,
    this.availableCategories = const [],
    required this.onSubmit,
  });

  @override
  State<QuickAddTransactionSheet> createState() => _QuickAddTransactionSheetState();
}

class _QuickAddTransactionSheetState extends State<QuickAddTransactionSheet> {
  final _formKey = GlobalKey<FormState>();
  late final TextEditingController _titleCtrl;
  late final TextEditingController _amountCtrl;
  late final TextEditingController _notesCtrl;
  late final TextEditingController _subcatCtrl;
  late String _txType;
  late String _category;
  String? _categoryId;
  late String _paymentMethod;
  late DateTime _selectedDate;
  late TimeOfDay _selectedTime;
  Uint8List? _attachmentBytes;
  String? _attachmentFilename;
  bool _submitting = false;
  String? _error;

  static const _defaultIncomeCategories = [
    'Salary', 'Freelance', 'Business', 'Interest', 'Refund', 'Gift', 'Other Income',
  ];
  static const _defaultExpenseCategories = [
    'Food & Dining', 'Groceries', 'Transportation', 'Shopping', 'Bills & Utilities',
    'Rent', 'Healthcare', 'Education', 'Entertainment', 'Travel',
    'Personal Care', 'Home', 'Subscriptions', 'Gifts & Donations', 'Other',
  ];
  static const _paymentMethods = [
    'UPI', 'Cash', 'Bank Transfer', 'Debit Card', 'Credit Card', 'Other',
  ];

  @override
  void initState() {
    super.initState();
    final ex = widget.existing;
    _txType = ex?.transactionType ?? widget.initialType;
    _titleCtrl = TextEditingController(text: ex?.title ?? '');
    _amountCtrl = TextEditingController(text: ex?.amount ?? '');
    _notesCtrl = TextEditingController(text: ex?.notes ?? '');
    _subcatCtrl = TextEditingController(text: ex?.subcategory ?? '');
    _paymentMethod = (ex?.paymentMethod != null && _paymentMethods.contains(ex!.paymentMethod))
        ? ex.paymentMethod!
        : 'UPI';
    _selectedDate = ex != null
        ? (DateTime.tryParse(ex.transactionDate) ?? DateTime.now())
        : DateTime.now();
    _selectedTime = TimeOfDay.now();
    if (ex?.transactionTime != null && ex!.transactionTime!.contains(':')) {
      final parts = ex.transactionTime!.split(':');
      final h = int.tryParse(parts[0]);
      final m = int.tryParse(parts[1]);
      if (h != null && m != null) {
        _selectedTime = TimeOfDay(hour: h, minute: m);
      }
    }

    final cats = _categoryNamesForType(_txType);
    _category = (ex != null && cats.contains(ex.category)) ? ex.category : cats.first;
    _categoryId = ex?.categoryId;
  }

  List<String> _categoryNamesForType(String type) {
    final fromApi = widget.availableCategories
        .where((c) => c.transactionType == type)
        .map((c) => c.name)
        .toList();
    if (fromApi.isNotEmpty) return fromApi;
    return type == 'INCOME' ? _defaultIncomeCategories : _defaultExpenseCategories;
  }

  @override
  void dispose() {
    _titleCtrl.dispose();
    _amountCtrl.dispose();
    _notesCtrl.dispose();
    _subcatCtrl.dispose();
    super.dispose();
  }

  String _isoDate(DateTime d) {
    final m = d.month.toString().padLeft(2, '0');
    final day = d.day.toString().padLeft(2, '0');
    return '${d.year}-$m-$day';
  }

  String _isoTime(TimeOfDay t) =>
      '${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}';

  Future<void> _pickAttachment(ImageSource source) async {
    try {
      final picker = ImagePicker();
      final file = await picker.pickImage(source: source, imageQuality: 85);
      if (file == null) return;
      final bytes = await file.readAsBytes();
      if (mounted) {
        setState(() {
          _attachmentBytes = bytes;
          _attachmentFilename = file.name;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() => _error = 'Could not pick image: $e');
      }
    }
  }

  Future<void> _handleSave() async {
    if (_submitting) return;
    if (!(_formKey.currentState?.validate() ?? false)) return;

    setState(() {
      _submitting = true;
      _error = null;
    });

    final matchedCat = widget.availableCategories
        .where((c) => c.transactionType == _txType && c.name == _category)
        .firstOrNull;

    try {
      final ok = await widget.onSubmit(
        title: _titleCtrl.text.trim(),
        amount: _amountCtrl.text.trim(),
        transactionType: _txType,
        category: _category,
        categoryId: matchedCat?.id ?? _categoryId,
        subcategory: _subcatCtrl.text.trim().isEmpty ? null : _subcatCtrl.text.trim(),
        transactionDate: _isoDate(_selectedDate),
        transactionTime: _isoTime(_selectedTime),
        paymentMethod: _paymentMethod,
        notes: _notesCtrl.text.trim().isEmpty ? null : _notesCtrl.text.trim(),
        attachmentBytes: _attachmentBytes,
        attachmentFilename: _attachmentFilename,
      );
      if (ok && mounted) {
        Navigator.of(context).pop(true);
      }
    } catch (e) {
      if (mounted) {
        setState(() => _error = e.toString());
      }
    } finally {
      if (mounted) {
        setState(() => _submitting = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final cats = _categoryNamesForType(_txType);
    if (!cats.contains(_category)) {
      _category = cats.first;
    }

    return Padding(
      padding: EdgeInsets.only(
        left: PiggySpacing.lg,
        right: PiggySpacing.lg,
        top: PiggySpacing.lg,
        bottom: MediaQuery.of(context).viewInsets.bottom + PiggySpacing.lg,
      ),
      child: Form(
        key: _formKey,
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                widget.existing != null
                    ? 'Edit Transaction'
                    : (_txType == 'INCOME' ? 'Quick-Add Income' : 'Quick-Add Expense'),
                style: PiggyTypography.heading(PiggyColors.primaryTextOf(context), fontSize: 18),
              ),
              const SizedBox(height: PiggySpacing.md),
              SegmentedButton<String>(
                segments: const [
                  ButtonSegment(value: 'INCOME', label: Text('Income')),
                  ButtonSegment(value: 'EXPENSE', label: Text('Expense')),
                ],
                selected: {_txType == 'INCOME' ? 'INCOME' : 'EXPENSE'},
                onSelectionChanged: (s) {
                  setState(() {
                    _txType = s.first;
                    _category = _categoryNamesForType(_txType).first;
                    _categoryId = null;
                  });
                },
              ),
              const SizedBox(height: PiggySpacing.md),
              TextFormField(
                controller: _titleCtrl,
                decoration: const InputDecoration(labelText: 'Title'),
                validator: (v) => (v == null || v.trim().isEmpty) ? 'Enter a title' : null,
              ),
              const SizedBox(height: PiggySpacing.md),
              TextFormField(
                controller: _amountCtrl,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                decoration: const InputDecoration(labelText: 'Amount (INR ₹)', prefixText: '₹ '),
                validator: (v) {
                  final parsed = double.tryParse((v ?? '').trim());
                  if (parsed == null || parsed <= 0) {
                    return 'Enter an amount greater than 0';
                  }
                  return null;
                },
              ),
              const SizedBox(height: PiggySpacing.md),
              Row(
                children: [
                  Expanded(
                    child: DropdownButtonFormField<String>(
                      initialValue: _category,
                      isExpanded: true,
                      decoration: const InputDecoration(labelText: 'Category'),
                      items: cats
                          .map((c) => DropdownMenuItem(value: c, child: Text(c, overflow: TextOverflow.ellipsis)))
                          .toList(),
                      onChanged: (v) {
                        if (v != null) setState(() => _category = v);
                      },
                    ),
                  ),
                  const SizedBox(width: PiggySpacing.md),
                  Expanded(
                    child: DropdownButtonFormField<String>(
                      initialValue: _paymentMethod,
                      isExpanded: true,
                      decoration: const InputDecoration(labelText: 'Method'),
                      items: _paymentMethods
                          .map((m) => DropdownMenuItem(value: m, child: Text(m, overflow: TextOverflow.ellipsis)))
                          .toList(),
                      onChanged: (v) {
                        if (v != null) setState(() => _paymentMethod = v);
                      },
                    ),
                  ),
                ],
              ),
              const SizedBox(height: PiggySpacing.md),
              TextFormField(
                controller: _subcatCtrl,
                decoration: const InputDecoration(labelText: 'Subcategory (optional)'),
              ),
              const SizedBox(height: PiggySpacing.md),
              Row(
                children: [
                  Expanded(
                    child: InkWell(
                      onTap: () async {
                        final picked = await showDatePicker(
                          context: context,
                          initialDate: _selectedDate,
                          firstDate: DateTime(2020),
                          lastDate: DateTime(2035),
                        );
                        if (picked != null) setState(() => _selectedDate = picked);
                      },
                      child: InputDecorator(
                        decoration: const InputDecoration(
                          labelText: 'Date',
                          suffixIcon: Icon(Icons.calendar_today_outlined, size: 16),
                        ),
                        child: Text(_isoDate(_selectedDate)),
                      ),
                    ),
                  ),
                  const SizedBox(width: PiggySpacing.md),
                  Expanded(
                    child: InkWell(
                      onTap: () async {
                        final picked = await showTimePicker(
                          context: context,
                          initialTime: _selectedTime,
                        );
                        if (picked != null) setState(() => _selectedTime = picked);
                      },
                      child: InputDecorator(
                        decoration: const InputDecoration(
                          labelText: 'Time',
                          suffixIcon: Icon(Icons.access_time_rounded, size: 16),
                        ),
                        child: Text(_isoTime(_selectedTime)),
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: PiggySpacing.md),
              TextFormField(
                controller: _notesCtrl,
                decoration: const InputDecoration(labelText: 'Notes (optional)'),
                maxLines: 2,
              ),
              const SizedBox(height: PiggySpacing.md),
              Row(
                children: [
                  OutlinedButton.icon(
                    onPressed: () => _pickAttachment(ImageSource.gallery),
                    icon: const Icon(Icons.attach_file_rounded, size: 18),
                    label: Text(_attachmentFilename == null ? 'Attach Receipt' : 'Change Receipt'),
                  ),
                  if (_attachmentFilename != null) ...[
                    const SizedBox(width: PiggySpacing.sm),
                    Expanded(
                      child: Text(
                        _attachmentFilename!,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: PiggyTypography.caption(PiggyColors.secondaryTextOf(context)),
                      ),
                    ),
                    IconButton(
                      tooltip: 'Remove attachment',
                      icon: const Icon(Icons.close_rounded, size: 18),
                      onPressed: () => setState(() {
                        _attachmentBytes = null;
                        _attachmentFilename = null;
                      }),
                    ),
                  ],
                ],
              ),
              if (_error != null) ...[
                const SizedBox(height: PiggySpacing.sm),
                Text(_error!, style: PiggyTypography.caption(PiggyColors.expenses)),
              ],
              const SizedBox(height: PiggySpacing.lg),
              PiggyButton(
                label: widget.existing != null ? 'Save Changes' : 'Save Transaction',
                expanded: true,
                isLoading: _submitting,
                onPressed: _handleSave,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
