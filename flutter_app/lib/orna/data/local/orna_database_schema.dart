/// Versioned SQLite schema for Orna's independent on-device database (`orna_local.db`).
class OrnaDatabaseSchema {
  OrnaDatabaseSchema._();

  static const int currentVersion = 2;

  static const List<Map<String, Object>> defaultCategories = [
    {
      'id': 'orna_cat_rings',
      'name': 'Rings',
      'icon_name': 'circle_outlined',
      'order_index': 1
    },
    {
      'id': 'orna_cat_necklaces',
      'name': 'Necklaces',
      'icon_name': 'auto_awesome',
      'order_index': 2
    },
    {
      'id': 'orna_cat_earrings',
      'name': 'Earrings',
      'icon_name': 'earbuds',
      'order_index': 3
    },
    {
      'id': 'orna_cat_bracelets',
      'name': 'Bracelets',
      'icon_name': 'watch',
      'order_index': 4
    },
    {
      'id': 'orna_cat_bangles',
      'name': 'Bangles',
      'icon_name': 'panorama_fish_eye',
      'order_index': 5
    },
    {
      'id': 'orna_cat_pendants',
      'name': 'Pendants',
      'icon_name': 'diamond_outlined',
      'order_index': 6
    },
    {
      'id': 'orna_cat_chains',
      'name': 'Chains',
      'icon_name': 'link',
      'order_index': 7
    },
    {
      'id': 'orna_cat_sets',
      'name': 'Sets',
      'icon_name': 'grid_view',
      'order_index': 8
    },
    {
      'id': 'orna_cat_anklets',
      'name': 'Anklets',
      'icon_name': 'flare',
      'order_index': 9
    },
    {
      'id': 'orna_cat_other',
      'name': 'Other',
      'icon_name': 'category_outlined',
      'order_index': 10
    },
  ];

  static const Map<int, List<String>> migrations = {
    1: [
      '''
CREATE TABLE IF NOT EXISTS orna_categories (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    name TEXT NOT NULL,
    icon_name TEXT,
    is_default INTEGER NOT NULL DEFAULT 0,
    order_index INTEGER NOT NULL DEFAULT 0,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
      ''',
      '''
CREATE INDEX IF NOT EXISTS idx_orna_categories_user_active
    ON orna_categories(user_id, is_deleted, order_index)
      ''',
      '''
CREATE TABLE IF NOT EXISTS orna_items (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    name TEXT NOT NULL,
    category_id TEXT,
    notes TEXT,
    purchase_date TEXT,
    purchase_price TEXT,
    estimated_value TEXT,
    currency TEXT NOT NULL DEFAULT 'INR',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (category_id) REFERENCES orna_categories(id) ON DELETE SET NULL
)
      ''',
      '''
CREATE INDEX IF NOT EXISTS idx_orna_items_user_active
    ON orna_items(user_id, is_deleted, updated_at DESC)
      ''',
      '''
CREATE INDEX IF NOT EXISTS idx_orna_items_category
    ON orna_items(user_id, category_id, is_deleted)
      ''',
      '''
CREATE TABLE IF NOT EXISTS orna_photos (
    id TEXT PRIMARY KEY,
    item_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    local_path TEXT NOT NULL,
    remote_url TEXT,
    sort_order INTEGER NOT NULL DEFAULT 0,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (item_id) REFERENCES orna_items(id) ON DELETE CASCADE
)
      ''',
      '''
CREATE INDEX IF NOT EXISTS idx_orna_photos_item_active
    ON orna_photos(item_id, is_deleted, sort_order)
      ''',
      '''
CREATE TABLE IF NOT EXISTS orna_metal_details (
    id TEXT PRIMARY KEY,
    item_id TEXT NOT NULL UNIQUE,
    user_id TEXT NOT NULL,
    metal_type TEXT NOT NULL,
    purity TEXT,
    weight_grams REAL,
    hallmark TEXT,
    finish TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (item_id) REFERENCES orna_items(id) ON DELETE CASCADE
)
      ''',
      '''
CREATE TABLE IF NOT EXISTS orna_gemstone_details (
    id TEXT PRIMARY KEY,
    item_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    stone_type TEXT NOT NULL,
    cut TEXT,
    carat_weight REAL,
    color TEXT,
    clarity TEXT,
    stone_count INTEGER,
    setting TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (item_id) REFERENCES orna_items(id) ON DELETE CASCADE
)
      ''',
      '''
CREATE INDEX IF NOT EXISTS idx_orna_gemstones_item
    ON orna_gemstone_details(item_id)
      ''',
    ],
    2: [
      '''
CREATE TABLE IF NOT EXISTS orna_wear_events (
    event_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    item_id TEXT NOT NULL,
    item_name TEXT NOT NULL,
    worn_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (event_id, item_id)
)
      ''',
      '''
CREATE INDEX IF NOT EXISTS idx_orna_wear_events_user_item
    ON orna_wear_events(user_id, item_id, worn_at DESC)
      ''',
    ],
  };
}