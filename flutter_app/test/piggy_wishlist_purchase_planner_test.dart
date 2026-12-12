import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:tess/piggy/features/dashboard/controllers/piggy_dashboard_controller.dart';
import 'package:tess/piggy/features/dashboard/models/dashboard_models.dart';
import 'package:tess/piggy/features/dashboard/screens/wishlist_planner_screen.dart';
import 'package:tess/piggy/features/dashboard/services/piggy_api_service.dart';
import 'package:tess/piggy/theme/piggy_theme.dart';

class _FakeWishlistApiService extends PiggyApiService {
  bool completed = false;

  @override
  Future<List<WishlistItemModel>> listWishlistItems({
    String? search,
    String? priority,
    String? status,
  }) async {
    return [
      WishlistItemModel(
        id: 'wish-1',
        name: 'Desk Lamp',
        estimatedPrice: '2000.00',
        category: 'Shopping',
        priority: 'HIGH',
        status: completed ? 'PURCHASED' : 'WISHLIST',
      ),
    ];
  }

  @override
  Future<AffordabilityAssessmentModel> assessWishlistAffordability(
    String itemId, {
    String? linkedJarId,
  }) async {
    return const AffordabilityAssessmentModel(
      wishlistItemId: 'wish-1',
      estimatedPrice: '2000.00',
      availableBalance: '15000.00',
      linkedJarBalance: '0.00',
      upcomingBillsTotal: '0.00',
      pendingRecurringTotal: '0.00',
      remainingProjectedBalance: '13000.00',
      outcome: 'COMFORTABLE',
      explanation: 'You have ₹13,000.00 remaining after this purchase.',
      limitations: 'Read-only estimate.',
    );
  }

  @override
  Future<WishlistItemModel> completeWishlistPurchase(
    String itemId, {
    required String actualPrice,
    String category = 'Shopping',
    String? purchaseDate,
    String? notes,
  }) async {
    completed = true;
    return const WishlistItemModel(
      id: 'wish-1',
      name: 'Desk Lamp',
      estimatedPrice: '2000.00',
      actualPrice: '2000.00',
      category: 'Shopping',
      priority: 'HIGH',
      status: 'PURCHASED',
    );
  }
}

void main() {
  testWidgets(
      'WishlistPlannerScreen renders items, checks affordability, and completes purchase',
      (tester) async {
    final api = _FakeWishlistApiService();
    final controller = PiggyDashboardController(apiService: api);

    await tester.pumpWidget(
      MaterialApp(
        theme: PiggyTheme.lightTheme,
        home: WishlistPlannerScreen(
          controller: controller,
          apiService: api,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Wishlist & Purchase Planner'), findsOneWidget);
    expect(find.text('Desk Lamp'), findsOneWidget);

    await tester.tap(find.text('Check Affordability'));
    await tester.pumpAndSettle();
    expect(find.text('COMFORTABLE'), findsOneWidget);
    Navigator.of(tester.element(find.text('COMFORTABLE'))).pop();
    await tester.pumpAndSettle();

    await tester.tap(find.text('Mark Purchased'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Confirm Purchase'));
    await tester.pumpAndSettle();

    expect(api.completed, isTrue);
  });
}

