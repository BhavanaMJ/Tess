import 'orna_item.dart';

class OrnaCategoryCount {
  final String? categoryId;
  final String categoryName;
  final int count;

  const OrnaCategoryCount({
    required this.categoryId,
    required this.categoryName,
    required this.count,
  });
}

class OrnaMetalSummary {
  final String metalType;
  final int itemCount;
  final double? totalWeightGrams;

  const OrnaMetalSummary({
    required this.metalType,
    required this.itemCount,
    this.totalWeightGrams,
  });
}

/// Aggregated dashboard summary derived strictly from persisted Orna SQLite rows.
class OrnaDashboardSummary {
  final int totalItems;
  final List<OrnaCategoryCount> categoryCounts;
  final int itemsWithPurchasePriceCount;
  final String? totalPurchaseValue;
  final int itemsWithEstimatedValueCount;
  final String? totalEstimatedValue;
  final List<OrnaMetalSummary> metalSummaries;
  final int itemsWithPhotosCount;
  final int itemsWithGemstonesCount;
  final List<OrnaItem> recentItems;

  const OrnaDashboardSummary({
    required this.totalItems,
    required this.categoryCounts,
    required this.itemsWithPurchasePriceCount,
    this.totalPurchaseValue,
    required this.itemsWithEstimatedValueCount,
    this.totalEstimatedValue,
    required this.metalSummaries,
    required this.itemsWithPhotosCount,
    required this.itemsWithGemstonesCount,
    required this.recentItems,
  });

  static const empty = OrnaDashboardSummary(
    totalItems: 0,
    categoryCounts: [],
    itemsWithPurchasePriceCount: 0,
    itemsWithEstimatedValueCount: 0,
    metalSummaries: [],
    itemsWithPhotosCount: 0,
    itemsWithGemstonesCount: 0,
    recentItems: [],
  );
}

