import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import '../../data/models/garment_candidate_model.dart';
import '../../data/services/wardrobe_capture_api_service.dart';
import '../../domain/entities/garment_candidate.dart';
import '../theme/wardrobe_theme.dart';
import '../widgets/garment_attribute_editor.dart';
import '../widgets/garment_candidate_card.dart';

/// Bulk Smart Wardrobe Import screen:
/// Scans `wardrobe_import/`, displays batch progress & duplicate flags,
/// and allows editing, excluding, and bulk-approving all detected garments.
class BulkImportScreen extends StatefulWidget {
  final WardrobeCaptureApiService? apiService;

  const BulkImportScreen({super.key, this.apiService});

  @override
  State<BulkImportScreen> createState() => _BulkImportScreenState();
}

class _BulkImportScreenState extends State<BulkImportScreen> {
  late final WardrobeCaptureApiService _api;
  final ImagePicker _picker = ImagePicker();

  bool _isScanning = false;
  bool _isConfirming = false;
  String? _errorMessage;
  Map<String, dynamic>? _batch;
  List<GarmentCandidate> _candidates = [];

  @override
  void initState() {
    super.initState();
    _api = widget.apiService ?? WardrobeCaptureApiService();
    _loadLatestBatch();
  }

  Future<void> _loadLatestBatch() async {
    try {
      final batches = await _api.listBulkImports();
      if (!mounted || batches.isEmpty) return;
      _applyBatch(batches.first);
    } catch (_) {
      // No existing batches or offline
    }
  }

  void _applyBatch(Map<String, dynamic> data) {
    final rawCands = (data['candidates'] as List<dynamic>?) ?? [];
    final parsed = rawCands
        .map((e) => GarmentCandidateModel.fromJson(e as Map<String, dynamic>)
            .toDomain())
        .toList();
    setState(() {
      _batch = data;
      _candidates = parsed;
    });
  }

  Future<void> _startOrResumeScan({String? batchId}) async {
    setState(() {
      _isScanning = true;
      _errorMessage = null;
    });
    try {
      final res = await _api.startBulkImport(
        folderPath: 'wardrobe_import',
        batchId: batchId,
      );
      if (!mounted) return;
      _applyBatch(res);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _errorMessage = e.toString();
      });
    } finally {
      if (mounted) {
        setState(() => _isScanning = false);
      }
    }
  }

  Future<void> _toggleInclude(GarmentCandidate cand) async {
    final next = !cand.isIncluded;
    setState(() {
      final idx = _candidates.indexWhere((c) => c.id == cand.id);
      if (idx != -1) _candidates[idx] = cand.copyWith(isIncluded: next);
    });
    try {
      await _api.patchCandidate(cand.id, {'is_included': next});
    } catch (e) {
      if (mounted) {
        setState(() => _errorMessage = 'Failed to update candidate: $e');
      }
    }
  }

  Future<void> _editCandidate(GarmentCandidate cand) async {
    await showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: WardrobeTheme.elevatedSurface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (_) => GarmentAttributeEditor(
        candidate: cand,
        onSave: (updated) async {
          setState(() {
            final idx = _candidates.indexWhere((c) => c.id == updated.id);
            if (idx != -1) _candidates[idx] = updated;
          });
          try {
            await _api.patchCandidate(updated.id, {
              'suggested_name': updated.suggestedName,
              'main_category': updated.mainCategory,
              'subcategory': updated.subcategory,
              'primary_color': updated.primaryColor,
              'pattern': updated.pattern,
              'fabric_material': updated.fabricMaterial,
              'sleeve_length': updated.sleeveLength,
              'neckline': updated.neckline,
              'fit': updated.fit,
              'size': updated.size,
              'brand': updated.brand,
            });
          } catch (e) {
            if (mounted) {
              setState(() => _errorMessage = 'Failed to save edits: $e');
            }
          }
        },
      ),
    );
  }

  Future<void> _replaceImage(GarmentCandidate cand) async {
    final file = await _picker.pickImage(
      source: ImageSource.gallery,
      maxWidth: 1600,
      maxHeight: 1600,
      imageQuality: 90,
    );
    if (file == null) return;
    try {
      final bytes = await file.readAsBytes();
      final updatedModel =
          await _api.replaceCandidateImage(cand.id, bytes, file.name);
      if (!mounted) return;
      final updated = updatedModel.toDomain();
      setState(() {
        final idx = _candidates.indexWhere((c) => c.id == cand.id);
        if (idx != -1) _candidates[idx] = updated;
      });
    } catch (e) {
      if (mounted) {
        setState(() => _errorMessage = 'Failed to replace image: $e');
      }
    }
  }

  Future<void> _bulkApprove() async {
    final batchId = _batch?['id']?.toString();
    if (batchId == null) return;
    final selectedIds = _candidates
        .where((c) => c.isIncluded && !c.isApproved)
        .map((c) => c.id)
        .toList();
    if (selectedIds.isEmpty) return;

    setState(() {
      _isConfirming = true;
      _errorMessage = null;
    });
    try {
      final res =
          await _api.confirmBulkImport(batchId, candidateIds: selectedIds);
      if (!mounted) return;
      final count = res['registered_count'] ?? 0;
      if (res['success'] == true) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            backgroundColor: WardrobeTheme.elevatedSurface,
            content: Text(
              'Registered $count garments to My Wardrobe!',
              style: TextStyle(
                  color: WardrobeTheme.textPrimary, fontWeight: FontWeight.w600),
            ),
          ),
        );
        Navigator.of(context).popUntil((route) => route.isFirst);
      } else {
        setState(() {
          _errorMessage =
              res['message']?.toString() ?? 'Some registrations failed.';
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() => _errorMessage = 'Bulk approval failed: $e');
      }
    } finally {
      if (mounted) setState(() => _isConfirming = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final includedCount =
        _candidates.where((c) => c.isIncluded && !c.isApproved).length;

    return Scaffold(
      backgroundColor: WardrobeTheme.voidBg,
      appBar: AppBar(
        backgroundColor: WardrobeTheme.voidBg,
        elevation: 0,
        leading: IconButton(
          icon: Icon(Icons.arrow_back, color: WardrobeTheme.textPrimary),
          onPressed: () => Navigator.of(context).pop(),
        ),
        title: Text(
          'Bulk Folder Import',
          style: TextStyle(
            fontSize: 18,
            fontWeight: FontWeight.w800,
            color: WardrobeTheme.textPrimary,
          ),
        ),
      ),
      body: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: WardrobeTheme.spatialSurface,
              border: Border(
                  bottom: BorderSide(color: WardrobeTheme.borderSubtle)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Source: wardrobe_import/',
                  style: TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w700,
                      color: WardrobeTheme.textPrimary),
                ),
                const SizedBox(height: 6),
                if (_batch != null)
                  Text(
                    'Discovered: ${_batch!['total_discovered']} • Processed: ${_batch!['images_processed']} • Failed: ${_batch!['images_failed']} • Detected: ${_batch!['garments_detected']} • Duplicates: ${_batch!['duplicates_flagged']}',
                    style: TextStyle(
                        fontSize: 12, color: WardrobeTheme.textSecondary),
                  ),
                const SizedBox(height: 12),
                ElevatedButton.icon(
                  onPressed: _isScanning ? null : () => _startOrResumeScan(),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: WardrobeTheme.electricCyan,
                    foregroundColor: Colors.black,
                    padding: const EdgeInsets.symmetric(
                        horizontal: 16, vertical: 12),
                  ),
                  icon: _isScanning
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.folder_open_rounded),
                  label: Text(
                    _isScanning
                        ? 'Scanning & Detecting...'
                        : 'Scan & Process wardrobe_import/',
                    style: const TextStyle(fontWeight: FontWeight.w700),
                  ),
                ),
              ],
            ),
          ),
          if (_errorMessage != null)
            Container(
              margin: const EdgeInsets.all(12),
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: WardrobeTheme.statusCritical.withValues(alpha: 0.15),
                borderRadius: BorderRadius.circular(8),
              ),
              child: Text(
                _errorMessage!,
                style: TextStyle(
                    fontSize: 12, color: WardrobeTheme.statusCritical),
              ),
            ),
          Expanded(
            child: _candidates.isEmpty
                ? Center(
                    child: Text(
                      'Place garment photos in wardrobe_import/ and tap Scan.',
                      style: TextStyle(color: WardrobeTheme.textMuted),
                    ),
                  )
                : ListView.builder(
                    padding: const EdgeInsets.all(16),
                    itemCount: _candidates.length,
                    itemBuilder: (_, i) {
                      final cand = _candidates[i];
                      return GarmentCandidateCard(
                        candidate: cand,
                        onToggleInclude: () => _toggleInclude(cand),
                        onEdit: () => _editCandidate(cand),
                        onReplaceImage: () => _replaceImage(cand),
                      );
                    },
                  ),
          ),
          if (_candidates.isNotEmpty)
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: WardrobeTheme.elevatedSurface,
                border:
                    Border(top: BorderSide(color: WardrobeTheme.borderSubtle)),
              ),
              child: SafeArea(
                child: ElevatedButton(
                  onPressed:
                      _isConfirming || includedCount == 0 ? null : _bulkApprove,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: WardrobeTheme.electricViolet,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(vertical: 14),
                  ),
                  child: _isConfirming
                      ? const SizedBox(
                          width: 20,
                          height: 20,
                          child: CircularProgressIndicator(
                              strokeWidth: 2, color: Colors.white),
                        )
                      : Text(
                          'Approve & Register $includedCount Garments',
                          style: const TextStyle(
                              fontSize: 15, fontWeight: FontWeight.w700),
                        ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

