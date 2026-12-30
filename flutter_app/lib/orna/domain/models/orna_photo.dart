/// Photo reference associated with an Orna jewellery item.
class OrnaPhoto {
  final String id;
  final String itemId;
  final String userId;
  final String localPath;
  final String? remoteUrl;
  final int sortOrder;
  final bool isDeleted;
  final String createdAt;

  const OrnaPhoto({
    required this.id,
    required this.itemId,
    required this.userId,
    required this.localPath,
    this.remoteUrl,
    this.sortOrder = 0,
    this.isDeleted = false,
    required this.createdAt,
  });

  factory OrnaPhoto.fromMap(Map<String, Object?> map) {
    return OrnaPhoto(
      id: map['id'] as String,
      itemId: map['item_id'] as String,
      userId: map['user_id'] as String,
      localPath: map['local_path'] as String,
      remoteUrl: map['remote_url'] as String?,
      sortOrder: map['sort_order'] as int? ?? 0,
      isDeleted: (map['is_deleted'] as int? ?? 0) == 1,
      createdAt: map['created_at'] as String,
    );
  }

  Map<String, Object?> toMap() => {
        'id': id,
        'item_id': itemId,
        'user_id': userId,
        'local_path': localPath,
        'remote_url': remoteUrl,
        'sort_order': sortOrder,
        'is_deleted': isDeleted ? 1 : 0,
        'created_at': createdAt,
      };
}

