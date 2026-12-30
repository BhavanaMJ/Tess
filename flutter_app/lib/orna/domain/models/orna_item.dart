import 'orna_gemstone_details.dart';
import 'orna_metal_details.dart';
import 'orna_photo.dart';

/// Core jewellery item entity owned by the Orna module.
class OrnaItem {
  final String id;
  final String userId;
  final String name;
  final String? categoryId;
  final String? categoryName;
  final String? notes;
  final String? purchaseDate;
  final String? purchasePrice;
  final String? estimatedValue;
  final String currency;
  final bool isDeleted;
  final String createdAt;
  final String updatedAt;

  // Hydrated relationships
  final List<OrnaPhoto> photos;
  final OrnaMetalDetails? metalDetails;
  final List<OrnaGemstoneDetails> gemstoneDetails;

  const OrnaItem({
    required this.id,
    required this.userId,
    required this.name,
    this.categoryId,
    this.categoryName,
    this.notes,
    this.purchaseDate,
    this.purchasePrice,
    this.estimatedValue,
    this.currency = 'INR',
    this.isDeleted = false,
    required this.createdAt,
    required this.updatedAt,
    this.photos = const [],
    this.metalDetails,
    this.gemstoneDetails = const [],
  });

  factory OrnaItem.fromMap(
    Map<String, Object?> map, {
    String? categoryName,
    List<OrnaPhoto> photos = const [],
    OrnaMetalDetails? metalDetails,
    List<OrnaGemstoneDetails> gemstoneDetails = const [],
  }) {
    return OrnaItem(
      id: map['id'] as String,
      userId: map['user_id'] as String,
      name: map['name'] as String,
      categoryId: map['category_id'] as String?,
      categoryName: categoryName ?? map['category_name'] as String?,
      notes: map['notes'] as String?,
      purchaseDate: map['purchase_date'] as String?,
      purchasePrice: map['purchase_price'] as String?,
      estimatedValue: map['estimated_value'] as String?,
      currency: map['currency'] as String? ?? 'INR',
      isDeleted: (map['is_deleted'] as int? ?? 0) == 1,
      createdAt: map['created_at'] as String,
      updatedAt: map['updated_at'] as String,
      photos: photos,
      metalDetails: metalDetails,
      gemstoneDetails: gemstoneDetails,
    );
  }

  /// Case-insensitive token search across the hydrated catalogue attributes.
  /// Every token must match at least one field.
  bool matchesSearch(String query) {
    final tokens = query.trim().toLowerCase().split(RegExp(r'\s+'))
        .where((token) => token.isNotEmpty);
    final fields = <String?>[
      name, categoryName, notes, metalDetails?.metalType,
      metalDetails?.purity, metalDetails?.finish,
      ...gemstoneDetails.expand((gem) => [gem.stoneType, gem.color, gem.cut, gem.setting]),
    ].whereType<String>().map((field) => field.toLowerCase()).toList();
    return tokens.every((token) => fields.any((field) => field.contains(token)));
  }

  Map<String, Object?> toMap() => {
        'id': id,
        'user_id': userId,
        'name': name,
        'category_id': categoryId,
        'notes': notes,
        'purchase_date': purchaseDate,
        'purchase_price': purchasePrice,
        'estimated_value': estimatedValue,
        'currency': currency,
        'is_deleted': isDeleted ? 1 : 0,
        'created_at': createdAt,
        'updated_at': updatedAt,
      };
}

