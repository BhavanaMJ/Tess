/// Optional structured gemstone details for an Orna jewellery item.
class OrnaGemstoneDetails {
  final String id;
  final String itemId;
  final String userId;
  final String stoneType;
  final String? cut;
  final double? caratWeight;
  final String? color;
  final String? clarity;
  final int? stoneCount;
  final String? setting;
  final String? notes;
  final String createdAt;
  final String updatedAt;

  const OrnaGemstoneDetails({
    required this.id,
    required this.itemId,
    required this.userId,
    required this.stoneType,
    this.cut,
    this.caratWeight,
    this.color,
    this.clarity,
    this.stoneCount,
    this.setting,
    this.notes,
    required this.createdAt,
    required this.updatedAt,
  });

  factory OrnaGemstoneDetails.fromMap(Map<String, Object?> map) {
    return OrnaGemstoneDetails(
      id: map['id'] as String,
      itemId: map['item_id'] as String,
      userId: map['user_id'] as String,
      stoneType: map['stone_type'] as String,
      cut: map['cut'] as String?,
      caratWeight: (map['carat_weight'] as num?)?.toDouble(),
      color: map['color'] as String?,
      clarity: map['clarity'] as String?,
      stoneCount: map['stone_count'] as int?,
      setting: map['setting'] as String?,
      notes: map['notes'] as String?,
      createdAt: map['created_at'] as String,
      updatedAt: map['updated_at'] as String,
    );
  }

  Map<String, Object?> toMap() => {
        'id': id,
        'item_id': itemId,
        'user_id': userId,
        'stone_type': stoneType,
        'cut': cut,
        'carat_weight': caratWeight,
        'color': color,
        'clarity': clarity,
        'stone_count': stoneCount,
        'setting': setting,
        'notes': notes,
        'created_at': createdAt,
        'updated_at': updatedAt,
      };
}

