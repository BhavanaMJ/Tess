import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../../data/local/orna_local_repository.dart';
import '../../domain/models/orna_item.dart';
import '../../domain/models/orna_photo.dart';
import '../../theme/orna_colors.dart';
import '../../widgets/orna_photo_thumbnail.dart';
import '../controller/orna_controller.dart';

class _GemstoneDraft {
  final TextEditingController stoneType;
  final TextEditingController cut;
  final TextEditingController caratWeight;
  final TextEditingController color;
  final TextEditingController clarity;
  final TextEditingController stoneCount;
  final TextEditingController setting;

  _GemstoneDraft({
    String stoneType = '',
    String cut = '',
    String caratWeight = '',
    String color = '',
    String clarity = '',
    String stoneCount = '',
    String setting = '',
  })  : stoneType = TextEditingController(text: stoneType),
        cut = TextEditingController(text: cut),
        caratWeight = TextEditingController(text: caratWeight),
        color = TextEditingController(text: color),
        clarity = TextEditingController(text: clarity),
        stoneCount = TextEditingController(text: stoneCount),
        setting = TextEditingController(text: setting);

  void dispose() {
    stoneType.dispose();
    cut.dispose();
    caratWeight.dispose();
    color.dispose();
    clarity.dispose();
    stoneCount.dispose();
    setting.dispose();
  }
}

/// ORN-02 (Add), ORN-03 (Photos), ORN-05 (Metal), ORN-06 (Gemstones), ORN-08 (Edit).
class OrnaItemFormScreen extends StatefulWidget {
  final OrnaController controller;
  final OrnaItem? existingItem;
  final ImagePicker? imagePicker;

  const OrnaItemFormScreen({
    super.key,
    required this.controller,
    this.existingItem,
    this.imagePicker,
  });

  @override
  State<OrnaItemFormScreen> createState() => _OrnaItemFormScreenState();
}

class _OrnaItemFormScreenState extends State<OrnaItemFormScreen> {
  final _formKey = GlobalKey<FormState>();
  late final ImagePicker _picker;

  late final TextEditingController _nameController;
  late final TextEditingController _notesController;
  late final TextEditingController _purchaseDateController;
  late final TextEditingController _purchasePriceController;
  late final TextEditingController _estimatedValueController;

  // Optional metal details
  bool _includeMetal = false;
  late final TextEditingController _metalTypeController;
  late final TextEditingController _metalPurityController;
  late final TextEditingController _metalWeightController;
  late final TextEditingController _metalHallmarkController;
  late final TextEditingController _metalFinishController;

  // Optional gemstone details
  final List<_GemstoneDraft> _gemstoneDrafts = [];

  // Photos
  late List<OrnaPhoto> _existingPhotos;
  final List<String> _removedPhotoIds = [];
  final List<String> _newPhotoPaths = [];

  String? _selectedCategoryId;
  bool _isSaving = false;
  String? _errorBanner;

  bool get _isEditing => widget.existingItem != null;

  @override
  void initState() {
    super.initState();
    _picker = widget.imagePicker ?? ImagePicker();
    final item = widget.existingItem;

    _nameController = TextEditingController(text: item?.name ?? '');
    _notesController = TextEditingController(text: item?.notes ?? '');
    _purchaseDateController =
        TextEditingController(text: item?.purchaseDate ?? '');
    _purchasePriceController =
        TextEditingController(text: item?.purchasePrice ?? '');
    _estimatedValueController =
        TextEditingController(text: item?.estimatedValue ?? '');
    _selectedCategoryId = item?.categoryId;

    _existingPhotos = List<OrnaPhoto>.from(item?.photos ?? const []);

    final metal = item?.metalDetails;
    _includeMetal = metal != null;
    _metalTypeController = TextEditingController(text: metal?.metalType ?? '');
    _metalPurityController = TextEditingController(text: metal?.purity ?? '');
    _metalWeightController = TextEditingController(
      text: metal?.weightGrams != null ? metal!.weightGrams.toString() : '',
    );
    _metalHallmarkController =
        TextEditingController(text: metal?.hallmark ?? '');
    _metalFinishController = TextEditingController(text: metal?.finish ?? '');

    if (item != null) {
      for (final gem in item.gemstoneDetails) {
        _gemstoneDrafts.add(
          _GemstoneDraft(
            stoneType: gem.stoneType,
            cut: gem.cut ?? '',
            caratWeight:
                gem.caratWeight != null ? gem.caratWeight.toString() : '',
            color: gem.color ?? '',
            clarity: gem.clarity ?? '',
            stoneCount: gem.stoneCount != null ? gem.stoneCount.toString() : '',
            setting: gem.setting ?? '',
          ),
        );
      }
    }
  }

  @override
  void dispose() {
    _nameController.dispose();
    _notesController.dispose();
    _purchaseDateController.dispose();
    _purchasePriceController.dispose();
    _estimatedValueController.dispose();
    _metalTypeController.dispose();
    _metalPurityController.dispose();
    _metalWeightController.dispose();
    _metalHallmarkController.dispose();
    _metalFinishController.dispose();
    for (final g in _gemstoneDrafts) {
      g.dispose();
    }
    super.dispose();
  }

  Future<void> _pickPhoto(ImageSource source) async {
    try {
      final picked = await _picker.pickImage(source: source, imageQuality: 85);
      if (picked == null) return; // User cancelled
      setState(() {
        _newPhotoPaths.add(picked.path);
        _errorBanner = null;
      });
    } catch (e) {
      setState(() {
        _errorBanner =
            'Could not access ${source == ImageSource.camera ? 'camera' : 'gallery'}: $e';
      });
    }
  }

  Future<void> _pickPurchaseDate() async {
    final now = DateTime.now();
    final initial = DateTime.tryParse(_purchaseDateController.text) ?? now;
    final selected = await showDatePicker(
      context: context,
      initialDate: initial,
      firstDate: DateTime(1900),
      lastDate: DateTime(now.year + 1),
    );
    if (selected != null) {
      final m = selected.month.toString().padLeft(2, '0');
      final d = selected.day.toString().padLeft(2, '0');
      setState(() {
        _purchaseDateController.text = '${selected.year}-$m-$d';
      });
    }
  }

  Future<void> _save() async {
    if (_isSaving) return;
    if (!(_formKey.currentState?.validate() ?? false)) return;

    setState(() {
      _isSaving = true;
      _errorBanner = null;
    });

    try {
      OrnaMetalInput? metalInput;
      if (_includeMetal && _metalTypeController.text.trim().isNotEmpty) {
        final weightText = _metalWeightController.text.trim();
        final weight = weightText.isEmpty ? null : double.tryParse(weightText);
        if (weightText.isNotEmpty && (weight == null || weight < 0)) {
          throw const OrnaValidationException(
              'Enter a valid non-negative metal weight in grams.');
        }
        metalInput = OrnaMetalInput(
          metalType: _metalTypeController.text.trim(),
          purity: _metalPurityController.text,
          weightGrams: weight,
          hallmark: _metalHallmarkController.text,
          finish: _metalFinishController.text,
        );
      }

      final gemInputs = <OrnaGemstoneInput>[];
      for (final draft in _gemstoneDrafts) {
        if (draft.stoneType.text.trim().isEmpty) continue;
        final caratText = draft.caratWeight.text.trim();
        final carat = caratText.isEmpty ? null : double.tryParse(caratText);
        if (caratText.isNotEmpty && (carat == null || carat < 0)) {
          throw const OrnaValidationException(
              'Enter a valid non-negative gemstone carat weight.');
        }
        final countText = draft.stoneCount.text.trim();
        final count = countText.isEmpty ? null : int.tryParse(countText);
        if (countText.isNotEmpty && (count == null || count <= 0)) {
          throw const OrnaValidationException(
              'Gemstone count must be a positive whole number.');
        }
        gemInputs.add(
          OrnaGemstoneInput(
            stoneType: draft.stoneType.text.trim(),
            cut: draft.cut.text,
            caratWeight: carat,
            color: draft.color.text,
            clarity: draft.clarity.text,
            stoneCount: count,
            setting: draft.setting.text,
          ),
        );
      }

      if (_isEditing) {
        final updated = await widget.controller.updateItem(
          itemId: widget.existingItem!.id,
          name: _nameController.text,
          categoryId: _selectedCategoryId,
          notes: _notesController.text,
          purchaseDate: _purchaseDateController.text,
          purchasePrice: _purchasePriceController.text,
          estimatedValue: _estimatedValueController.text,
          newPhotoSourcePaths: _newPhotoPaths,
          removePhotoIds: _removedPhotoIds,
          clearMetalDetails: !_includeMetal || metalInput == null,
          metalDetails: metalInput,
          replaceGemstones: true,
          gemstoneDetails: gemInputs,
        );
        if (mounted) {
          Navigator.of(context).pop(updated);
        }
      } else {
        final created = await widget.controller.createItem(
          name: _nameController.text,
          categoryId: _selectedCategoryId,
          notes: _notesController.text,
          purchaseDate: _purchaseDateController.text,
          purchasePrice: _purchasePriceController.text,
          estimatedValue: _estimatedValueController.text,
          photoSourcePaths: _newPhotoPaths,
          metalDetails: metalInput,
          gemstoneDetails: gemInputs,
        );
        if (mounted) {
          Navigator.of(context).pop(created);
        }
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _errorBanner = e.toString();
        });
      }
    } finally {
      if (mounted) {
        setState(() {
          _isSaving = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final categories = widget.controller.categories;
    final hasValidSelectedCat = _selectedCategoryId != null &&
        categories.any((c) => c.id == _selectedCategoryId);
    final dropdownCategory = hasValidSelectedCat ? _selectedCategoryId : null;

    return Scaffold(
      appBar: AppBar(
        title: Text(_isEditing ? 'Edit Jewellery' : 'Add Jewellery'),
      ),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            if (_errorBanner != null) ...[
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: OrnaColors.rubyError.withValues(alpha: 0.1),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: OrnaColors.rubyError),
                ),
                child: Text(
                  _errorBanner!,
                  style: const TextStyle(color: OrnaColors.rubyError),
                ),
              ),
              const SizedBox(height: 16),
            ],
            TextFormField(
              controller: _nameController,
              decoration: const InputDecoration(
                labelText: 'Jewellery Name *',
                hintText: 'e.g. Temple Gold Necklace',
              ),
              validator: (val) => (val == null || val.trim().isEmpty)
                  ? 'Please enter a jewellery name.'
                  : null,
            ),
            const SizedBox(height: 14),
            DropdownButtonFormField<String?>(
              initialValue: dropdownCategory,
              decoration:
                  const InputDecoration(labelText: 'Category (Optional)'),
              items: [
                const DropdownMenuItem<String?>(
                    value: null, child: Text('Uncategorized')),
                ...categories.map(
                  (c) => DropdownMenuItem<String?>(
                      value: c.id, child: Text(c.name)),
                ),
              ],
              onChanged: (val) => setState(() => _selectedCategoryId = val),
            ),
            const SizedBox(height: 14),
            TextFormField(
              controller: _notesController,
              maxLines: 3,
              decoration: const InputDecoration(
                labelText: 'Description / Notes (Optional)',
                hintText: 'Occasion, heirloom history, care notes...',
              ),
            ),
            const SizedBox(height: 20),

            // ORN-03: Photos Section
            Text('Photos (Optional)',
                style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                ..._existingPhotos.map(
                  (photo) => Stack(
                    children: [
                      OrnaPhotoThumbnail(
                          localPath: photo.localPath, width: 84, height: 84),
                      Positioned(
                        top: 2,
                        right: 2,
                        child: InkWell(
                          onTap: () {
                            setState(() {
                              _existingPhotos
                                  .removeWhere((p) => p.id == photo.id);
                              _removedPhotoIds.add(photo.id);
                            });
                          },
                          child: const CircleAvatar(
                            radius: 12,
                            backgroundColor: Colors.black54,
                            child: Icon(Icons.close,
                                size: 14, color: Colors.white),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
                ..._newPhotoPaths.asMap().entries.map(
                      (entry) => Stack(
                        children: [
                          OrnaPhotoThumbnail(
                              localPath: entry.value, width: 84, height: 84),
                          Positioned(
                            top: 2,
                            right: 2,
                            child: InkWell(
                              onTap: () => setState(
                                  () => _newPhotoPaths.removeAt(entry.key)),
                              child: const CircleAvatar(
                                radius: 12,
                                backgroundColor: Colors.black54,
                                child: Icon(Icons.close,
                                    size: 14, color: Colors.white),
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
              ],
            ),
            const SizedBox(height: 8),
            Row(
              children: [
                OutlinedButton.icon(
                  onPressed: () => _pickPhoto(ImageSource.gallery),
                  icon: const Icon(Icons.photo_library_outlined),
                  label: const Text('Gallery'),
                ),
                const SizedBox(width: 12),
                OutlinedButton.icon(
                  onPressed: () => _pickPhoto(ImageSource.camera),
                  icon: const Icon(Icons.camera_alt_outlined),
                  label: const Text('Camera'),
                ),
              ],
            ),
            const SizedBox(height: 20),

            // Purchase & Valuation (Optional, INR)
            Text('Purchase & Valuation (Optional)',
                style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(
                  child: TextFormField(
                    controller: _purchasePriceController,
                    keyboardType:
                        const TextInputType.numberWithOptions(decimal: true),
                    decoration: const InputDecoration(
                      labelText: 'Purchase Price (₹)',
                    ),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: TextFormField(
                    controller: _estimatedValueController,
                    keyboardType:
                        const TextInputType.numberWithOptions(decimal: true),
                    decoration: const InputDecoration(
                      labelText: 'Estimated Value (₹)',
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _purchaseDateController,
              readOnly: true,
              onTap: _pickPurchaseDate,
              decoration: InputDecoration(
                labelText: 'Purchase Date (Optional)',
                hintText: 'YYYY-MM-DD',
                suffixIcon: _purchaseDateController.text.isEmpty
                    ? const Icon(Icons.calendar_today_outlined)
                    : IconButton(
                        icon: const Icon(Icons.clear),
                        onPressed: () =>
                            setState(() => _purchaseDateController.clear()),
                      ),
              ),
            ),
            const SizedBox(height: 20),

            // ORN-05: Optional Metal Details
            Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    SwitchListTile(
                      contentPadding: EdgeInsets.zero,
                      title: const Text('Metal Details (Optional)'),
                      subtitle: const Text(
                          'Only add if known; purity is never required'),
                      value: _includeMetal,
                      onChanged: (val) => setState(() => _includeMetal = val),
                    ),
                    if (_includeMetal) ...[
                      const SizedBox(height: 8),
                      TextFormField(
                        controller: _metalTypeController,
                        decoration: const InputDecoration(
                          labelText: 'Metal Type *',
                          hintText: 'e.g. Gold, Silver, Platinum, Brass',
                        ),
                        validator: (val) {
                          if (_includeMetal &&
                              (val == null || val.trim().isEmpty)) {
                            return 'Enter metal type or turn off Metal Details.';
                          }
                          return null;
                        },
                      ),
                      const SizedBox(height: 10),
                      Row(
                        children: [
                          Expanded(
                            child: TextFormField(
                              controller: _metalPurityController,
                              decoration: const InputDecoration(
                                labelText: 'Purity / Karat',
                                hintText: 'e.g. 22K, 925',
                              ),
                            ),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: TextFormField(
                              controller: _metalWeightController,
                              keyboardType:
                                  const TextInputType.numberWithOptions(
                                      decimal: true),
                              decoration: const InputDecoration(
                                labelText: 'Weight (g)',
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 10),
                      Row(
                        children: [
                          Expanded(
                            child: TextFormField(
                              controller: _metalHallmarkController,
                              decoration: const InputDecoration(
                                labelText: 'Hallmark',
                                hintText: 'e.g. BIS 916',
                              ),
                            ),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: TextFormField(
                              controller: _metalFinishController,
                              decoration: const InputDecoration(
                                labelText: 'Finish',
                                hintText: 'e.g. Antique, Matte',
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      TextButton.icon(
                        onPressed: () {
                          setState(() {
                            _includeMetal = false;
                            _metalTypeController.clear();
                            _metalPurityController.clear();
                            _metalWeightController.clear();
                            _metalHallmarkController.clear();
                            _metalFinishController.clear();
                          });
                        },
                        icon: const Icon(Icons.clear),
                        label: const Text('Clear Metal Details'),
                      ),
                    ],
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),

            // ORN-06: Optional Gemstone Details
            Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Text(
                          'Gemstone Details (Optional)',
                          style: TextStyle(
                              fontWeight: FontWeight.w600, fontSize: 16),
                        ),
                        TextButton.icon(
                          onPressed: () => setState(
                              () => _gemstoneDrafts.add(_GemstoneDraft())),
                          icon: const Icon(Icons.add),
                          label: const Text('Add Stone'),
                        ),
                      ],
                    ),
                    if (_gemstoneDrafts.isEmpty)
                      const Padding(
                        padding: EdgeInsets.only(bottom: 4),
                        child: Text(
                            'No gemstones added. You can add them anytime.'),
                      ),
                    ..._gemstoneDrafts.asMap().entries.map((entry) {
                      final idx = entry.key;
                      final draft = entry.value;
                      return Padding(
                        padding: const EdgeInsets.only(top: 12),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Text('Gemstone #${idx + 1}',
                                    style: const TextStyle(
                                        fontWeight: FontWeight.w600)),
                                IconButton(
                                  tooltip: 'Remove Gemstone',
                                  icon: const Icon(Icons.delete_outline,
                                      color: OrnaColors.rubyError),
                                  onPressed: () {
                                    setState(() {
                                      final removed =
                                          _gemstoneDrafts.removeAt(idx);
                                      removed.dispose();
                                    });
                                  },
                                ),
                              ],
                            ),
                            TextFormField(
                              controller: draft.stoneType,
                              decoration: const InputDecoration(
                                labelText: 'Stone Type *',
                                hintText: 'e.g. Diamond, Ruby, Pearl, Emerald',
                              ),
                              validator: (val) {
                                if (val == null || val.trim().isEmpty) {
                                  return 'Enter stone type or remove this gemstone.';
                                }
                                return null;
                              },
                            ),
                            const SizedBox(height: 8),
                            Row(
                              children: [
                                Expanded(
                                  child: TextFormField(
                                    controller: draft.cut,
                                    decoration: const InputDecoration(
                                        labelText: 'Cut / Shape'),
                                  ),
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: TextFormField(
                                    controller: draft.caratWeight,
                                    keyboardType:
                                        const TextInputType.numberWithOptions(
                                            decimal: true),
                                    decoration: const InputDecoration(
                                        labelText: 'Carat Weight'),
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 8),
                            Row(
                              children: [
                                Expanded(
                                  child: TextFormField(
                                    controller: draft.color,
                                    decoration: const InputDecoration(
                                        labelText: 'Colour'),
                                  ),
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: TextFormField(
                                    controller: draft.clarity,
                                    decoration: const InputDecoration(
                                        labelText: 'Clarity'),
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 8),
                            Row(
                              children: [
                                Expanded(
                                  child: TextFormField(
                                    controller: draft.stoneCount,
                                    keyboardType: TextInputType.number,
                                    decoration: const InputDecoration(
                                        labelText: 'Count'),
                                  ),
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: TextFormField(
                                    controller: draft.setting,
                                    decoration: const InputDecoration(
                                        labelText: 'Setting'),
                                  ),
                                ),
                              ],
                            ),
                          ],
                        ),
                      );
                    }),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 24),

            FilledButton(
              onPressed: _isSaving ? null : _save,
              style: FilledButton.styleFrom(
                  minimumSize: const Size.fromHeight(50)),
              child: _isSaving
                  ? const SizedBox(
                      height: 20,
                      width: 20,
                      child: CircularProgressIndicator(
                          strokeWidth: 2, color: Colors.white),
                    )
                  : Text(_isEditing ? 'Save Changes' : 'Save Jewellery'),
            ),
            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }
}