import '../../domain/entities/capture_job.dart';
import '../../domain/entities/garment_candidate.dart';
import '../../domain/repositories/wardrobe_capture_repository.dart';
import '../services/wardrobe_capture_api_service.dart';

class WardrobeCaptureRepositoryImpl implements WardrobeCaptureRepository {
  final WardrobeCaptureApiService _apiService;

  // Local fallback state for offline / unit test reliability
  final Map<String, CaptureJob> _jobsCache = {};
  final Map<String, List<GarmentCandidate>> _candidatesCache = {};

  WardrobeCaptureRepositoryImpl({WardrobeCaptureApiService? apiService})
      : _apiService = apiService ?? WardrobeCaptureApiService();

  @override
  Future<CaptureJob> uploadAndProcessCapture(
      List<int> imageBytes, String filename) async {
    final model = await _apiService.createJob(imageBytes, filename);
    final entity = model.toDomain();
    _jobsCache[entity.id] = entity;
    _candidatesCache[entity.id] = entity.candidates;
    return entity;
  }

  @override
  Future<CaptureJob> getJobStatus(String jobId) async {
    try {
      final model = await _apiService.getJob(jobId);
      final entity = model.toDomain();
      _jobsCache[jobId] = entity;
      return entity;
    } catch (e) {
      if (_jobsCache.containsKey(jobId)) {
        return _jobsCache[jobId]!;
      }
      rethrow;
    }
  }

  @override
  Future<List<GarmentCandidate>> getJobCandidates(String jobId) async {
    try {
      final models = await _apiService.getCandidates(jobId);
      final entities = models.map((m) => m.toDomain()).toList();
      _candidatesCache[jobId] = entities;
      return entities;
    } catch (e) {
      if (_candidatesCache.containsKey(jobId)) {
        return _candidatesCache[jobId]!;
      }
      return [];
    }
  }

  @override
  Future<GarmentCandidate> updateCandidate(
      String candidateId, Map<String, dynamic> delta) async {
    try {
      final model = await _apiService.patchCandidate(candidateId, delta);
      final entity = model.toDomain();

      // Update local cache
      for (final jobId in _candidatesCache.keys) {
        final list = _candidatesCache[jobId]!;
        final idx = list.indexWhere((c) => c.id == candidateId);
        if (idx != -1) {
          list[idx] = entity;
          break;
        }
      }
      return entity;
    } catch (e) {
      // Offline fallback mutation
      for (final jobId in _candidatesCache.keys) {
        final list = _candidatesCache[jobId]!;
        final idx = list.indexWhere((c) => c.id == candidateId);
        if (idx != -1) {
          final curr = list[idx];
          final updated = curr.copyWith(
            suggestedName: delta['suggested_name'] ?? curr.suggestedName,
            mainCategory: delta['main_category'] ?? curr.mainCategory,
            subcategory: delta['subcategory'] ?? curr.subcategory,
            primaryColor: delta['primary_color'] ?? curr.primaryColor,
            pattern: delta['pattern'] ?? curr.pattern,
            fabricMaterial: delta['fabric_material'] ?? curr.fabricMaterial,
            sleeveLength: delta['sleeve_length'] ?? curr.sleeveLength,
            neckline: delta['neckline'] ?? curr.neckline,
            fit: delta['fit'] ?? curr.fit,
            isIncluded: delta['is_included'] ?? curr.isIncluded,
            isApproved: delta['is_approved'] ?? curr.isApproved,
          );
          list[idx] = updated;
          return updated;
        }
      }
      rethrow;
    }
  }

  @override
  Future<GarmentCandidate> replaceCandidateImage(
      String candidateId, List<int> imageBytes, String filename) async {
    final model = await _apiService.replaceCandidateImage(
        candidateId, imageBytes, filename);
    final entity = model.toDomain();
    for (final jobId in _candidatesCache.keys) {
      final list = _candidatesCache[jobId]!;
      final idx = list.indexWhere((c) => c.id == candidateId);
      if (idx != -1) {
        list[idx] = entity;
        break;
      }
    }
    return entity;
  }

  @override
  Future<CaptureJob> retryJob(String jobId) async {
    final model = await _apiService.retryJob(jobId);
    final entity = model.toDomain();
    _jobsCache[jobId] = entity;
    _candidatesCache[jobId] = entity.candidates;
    return entity;
  }

  @override
  Future<Map<String, dynamic>> confirmJob(String jobId,
      {List<String>? candidateIds}) async {
    return await _apiService.confirmJob(jobId, candidateIds: candidateIds);
  }

  @override
  Future<Map<String, dynamic>> getJobDiagnostic(String jobId) async {
    try {
      return await _apiService.getJobDiagnostic(jobId);
    } catch (e) {
      final job = _jobsCache[jobId];
      final candidates = _candidatesCache[jobId] ?? [];
      final first = candidates.isNotEmpty ? candidates.first : null;
      return {
        'job_id': jobId,
        'user_id': job?.userId ?? 'dev_user',
        'original_image_ref': job?.originalImageRef ?? '',
        'mask_image_ref': null,
        'cutout_image_ref': null,
        'catalogue_image_ref': first?.processedImageRef,
        'provider_type': job?.providerType ?? 'DEVELOPMENT_LOCAL_OFFLINE',
        'quality_state': job?.qualityState ?? 'LOCAL_NEURAL_PROCESSING',
        'processing_time_ms': job?.processingTimeMs ?? 0,
        'vlm_status': 'OFFLINE_LOCAL',
        'warnings': <String>[],
        'extracted_attributes': first != null
            ? {
                'suggested_name': first.suggestedName,
                'main_category': first.mainCategory,
                'subcategory': first.subcategory,
                'primary_color': first.primaryColor,
                'pattern': first.pattern,
                'sleeve_length': first.sleeveLength,
              }
            : {},
      };
    }
  }
}
