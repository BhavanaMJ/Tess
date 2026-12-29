/// Jewellery category owned by the Orna module.
class OrnaCategory {
  final String id;
  final String userId;
  final String name;
  final String? iconName;
  final bool isDefault;
  final int orderIndex;
  final bool isDeleted;
  final String createdAt;
  final String updatedAt;

  const OrnaCategory({
    required this.id,
    required this.userId,
    required this.name,
    this.iconName,
    this.isDefault = false,
    this.orderIndex = 0,
    this.isDeleted = false,
    required this.createdAt,
    required this.updatedAt,
  });

  factory OrnaCategory.fromMap(Map<String, Object?> map) {
    return OrnaCategory(
      id: map['id'] as String,
      userId: map['user_id'] as String,
      name: map['name'] as String,
      iconName: map['icon_name'] as String?,
      isDefault: (map['is_default'] as int? ?? 0) == 1,
      orderIndex: map['order_index'] as int? ?? 0,
      isDeleted: (map['is_deleted'] as int? ?? 0) == 1,
      createdAt: map['created_at'] as String,
      updatedAt: map['updated_at'] as String,
    );
  }

  Map<String, Object?> toMap() => {
        'id': id,
        'user_id': userId,
        'name': name,
        'icon_name': iconName,
        'is_default': isDefault ? 1 : 0,
        'order_index': orderIndex,
        'is_deleted': isDeleted ? 1 : 0,
        'created_at': createdAt,
        'updated_at': updatedAt,
      };

  OrnaCategory copyWith({
    String? name,
    String? iconName,
    int? orderIndex,
    bool? isDeleted,
    String? updatedAt,
  }) {
    return OrnaCategory(
      id: id,
      userId: userId,
      name: name ?? this.name,
      iconName: iconName ?? this.iconName,
      isDefault: isDefault,
      orderIndex: orderIndex ?? this.orderIndex,
      isDeleted: isDeleted ?? this.isDeleted,
      createdAt: createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
    );
  }
}

