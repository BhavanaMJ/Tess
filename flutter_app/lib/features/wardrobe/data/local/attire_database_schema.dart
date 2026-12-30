/// Versioned SQLite schema for Attire local database.
///
/// Mirrors the Wardrobe core tables (`wardrobe_categories`, `wardrobe_items`)
/// from backend migrations 001 and 003 without adding speculative sync tables.
class AttireDatabaseSchema {
  AttireDatabaseSchema._();

  static const int currentVersion = 4;

  static const Map<int, List<String>> migrations = {
    1: [
      '''
CREATE TABLE IF NOT EXISTS wardrobe_categories (
    id TEXT PRIMARY KEY,
    user_id TEXT,
    name TEXT NOT NULL,
    icon_name TEXT,
    parent_category_id TEXT,
    subcategories_json TEXT NOT NULL DEFAULT '[]',
    order_index INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
)
      ''',
      '''
CREATE INDEX IF NOT EXISTS idx_wardrobe_categories_order
    ON wardrobe_categories(order_index, name)
      ''',
      '''
CREATE TABLE IF NOT EXISTS wardrobe_items (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    name TEXT NOT NULL,
    main_category TEXT NOT NULL,
    subcategory TEXT,
    original_image_ref TEXT,
    processed_image_ref TEXT,
    thumbnail_ref TEXT,
    primary_color TEXT NOT NULL,
    secondary_colors_json TEXT NOT NULL DEFAULT '[]',
    pattern TEXT,
    fabric_material TEXT,
    neckline TEXT,
    sleeve_length TEXT,
    fit TEXT,
    silhouette TEXT,
    garment_length TEXT,
    size TEXT,
    brand TEXT,
    purchase_date TEXT,
    purchase_price REAL,
    occasions_json TEXT NOT NULL DEFAULT '[]',
    seasons_json TEXT NOT NULL DEFAULT '[]',
    laundry_status TEXT,
    is_favorite INTEGER NOT NULL DEFAULT 0,
    notes TEXT,
    wear_count INTEGER NOT NULL DEFAULT 0,
    wash_count INTEGER NOT NULL DEFAULT 0,
    last_worn_date TEXT,
    last_washed_date TEXT,
    active_batch_id TEXT,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
      ''',
      '''
CREATE INDEX IF NOT EXISTS idx_wardrobe_items_user_active
    ON wardrobe_items(user_id, is_deleted)
      ''',
      '''
CREATE INDEX IF NOT EXISTS idx_wardrobe_items_user_category
    ON wardrobe_items(user_id, is_deleted, main_category)
      ''',
      '''
CREATE INDEX IF NOT EXISTS idx_wardrobe_items_user_laundry
    ON wardrobe_items(user_id, is_deleted, laundry_status)
      ''',
      '''
CREATE INDEX IF NOT EXISTS idx_wardrobe_items_user_fav
    ON wardrobe_items(user_id, is_deleted, is_favorite)
      ''',
    ],
    2: [
      '''
CREATE TABLE IF NOT EXISTS attire_wear_events (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    garment_id TEXT NOT NULL,
    garment_name TEXT NOT NULL,
    worn_at TEXT NOT NULL,
    created_at TEXT NOT NULL
)
      ''',
      '''
CREATE INDEX IF NOT EXISTS idx_attire_wear_events_garment
    ON attire_wear_events(user_id, garment_id, worn_at DESC)
      ''',
    ],
    3: [
      """CREATE TABLE IF NOT EXISTS attire_laundry_batches (
        id TEXT PRIMARY KEY, user_id TEXT NOT NULL, name TEXT NOT NULL,
        status TEXT NOT NULL, notes TEXT, created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL, completed_at TEXT)""",
      """CREATE TABLE IF NOT EXISTS attire_laundry_members (
        id TEXT PRIMARY KEY, user_id TEXT NOT NULL, batch_id TEXT NOT NULL,
        garment_id TEXT NOT NULL, garment_name TEXT NOT NULL,
        garment_category TEXT, thumbnail_ref TEXT, status TEXT NOT NULL,
        current_status TEXT, added_at TEXT NOT NULL)""",
      """CREATE TABLE IF NOT EXISTS attire_laundry_history (
        id TEXT PRIMARY KEY, user_id TEXT NOT NULL, garment_id TEXT NOT NULL,
        batch_id TEXT, event_type TEXT NOT NULL, previous_status TEXT,
        new_status TEXT, source TEXT NOT NULL, notes TEXT, created_at TEXT NOT NULL)""",
      "CREATE INDEX IF NOT EXISTS idx_attire_laundry_batch ON attire_laundry_batches(user_id,status)",
      "CREATE INDEX IF NOT EXISTS idx_attire_laundry_member ON attire_laundry_members(user_id,batch_id)",
      "CREATE INDEX IF NOT EXISTS idx_attire_laundry_history ON attire_laundry_history(user_id,garment_id,created_at)",
    ],
    4: [
      """CREATE TABLE attire_outfits (
        id TEXT PRIMARY KEY, user_id TEXT NOT NULL, payload TEXT NOT NULL,
        is_deleted INTEGER NOT NULL DEFAULT 0)""",
      """CREATE TABLE attire_outfit_plans (
        id TEXT PRIMARY KEY, user_id TEXT NOT NULL, planned_date TEXT NOT NULL,
        payload TEXT NOT NULL)""",
      """CREATE TABLE attire_outfit_wears (
        id TEXT PRIMARY KEY, user_id TEXT NOT NULL, actual_date TEXT NOT NULL,
        plan_id TEXT, outfit_id TEXT, idempotency_key TEXT, payload TEXT NOT NULL,
        UNIQUE(user_id,idempotency_key))""",
      "ALTER TABLE attire_wear_events ADD COLUMN outfit_wear_id TEXT",
      "CREATE INDEX idx_attire_group_wear ON attire_wear_events(user_id,outfit_wear_id)",
      """CREATE TABLE attire_wear_baseline (
        user_id TEXT NOT NULL, garment_id TEXT NOT NULL, last_worn_date TEXT,
        PRIMARY KEY(user_id,garment_id))""",
      "CREATE INDEX idx_attire_plan_date ON attire_outfit_plans(user_id,planned_date)",
      "CREATE INDEX idx_attire_wear_date ON attire_outfit_wears(user_id,actual_date)",
    ],
  };
}
