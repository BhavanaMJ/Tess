/// Optional structured metal details for an Orna jewellery item.
class OrnaMetalDetails {
  final String id;
  final String itemId;
  final String userId;
  final String metalType;
  final String? purity;
  final double? weightGrams;
  final String? hallmark;
  final String? finish;
  final String? notes;
  final String createdAt;
  final String updatedAt;

  const OrnaMetalDetails({
    required this.id,
    required this.itemId,
    required this.userId,
    required this.metalType,
    this.purity,
    this.weightGrams,
    this.hallmark,
    this.finish,
    this.notes,
    required this.createdAt,
    required this.updatedAt,
  });

  factory OrnaMetalDetails.fromMap(Map<String, Object?> map) {
    return OrnaMetalDetails(
      id: map['id'] as String,
      itemId: map['item_id'] as String,
      userId: map['user_id'] as String,
      metalType: map['metal_type'] as String,
      purity: map['purity'] as String?,
      weightGrams: (map['weight_grams'] as num?)?.toDouble(),
      hallmark: map['hallmark'] as String?,
      finish: map['finish'] as String?,
      notes: map['notes'] as String?,
      createdAt: map['created_at'] as String,
      updatedAt: map['updated_at'] as String,
    );
  }

  Map<String, Object?> toMap() => {
        'id': id,
        'item_id': itemId,
        'user_id': userId,
        'metal_type': metalType,
        'purity': purity,
        'weight_grams': weightGrams,
        'hallmark': hallmark,
        'finish': finish,
        'notes': notes,
        'created_at': createdAt,
        'updated_at': updatedAt,
      };
}

