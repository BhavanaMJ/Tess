import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../../../theme/piggy_colors.dart';
import '../../../theme/piggy_spacing.dart';
import '../../../theme/piggy_typography.dart';
import '../../../utils/currency_formatter.dart';
import '../../../widgets/piggy_card.dart';
import '../../../widgets/piggy_state_views.dart';
import '../models/dashboard_models.dart';

class IncomeExpenseChartCard extends StatefulWidget {
  final List<MonthlyChartPoint> series;
  final ReportingPeriod selectedPeriod;
  final ValueChanged<ReportingPeriod> onPeriodChanged;

  const IncomeExpenseChartCard({
    super.key,
    required this.series,
    required this.selectedPeriod,
    required this.onPeriodChanged,
  });

  @override
  State<IncomeExpenseChartCard> createState() => _IncomeExpenseChartCardState();
}

class _IncomeExpenseChartCardState extends State<IncomeExpenseChartCard> {
  int? _selectedIndex;

  bool get _hasAnyData => widget.series.any(
        (p) => p.incomeValue > 0 || p.expensesValue > 0,
      );

  @override
  Widget build(BuildContext context) {
    final primary = PiggyColors.primaryTextOf(context);
    final secondary = PiggyColors.secondaryTextOf(context);
    final selectedPoint = (_selectedIndex != null &&
            _selectedIndex! >= 0 &&
            _selectedIndex! < widget.series.length)
        ? widget.series[_selectedIndex!]
        : null;

    return PiggyCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Income vs Expenses', style: PiggyTypography.title(primary)),
                    const SizedBox(height: PiggySpacing.xxs),
                    Text(
                      'Tap any month bar to inspect values',
                      style: PiggyTypography.caption(secondary),
                    ),
                  ],
                ),
              ),
              _PeriodDropdown(
                selected: widget.selectedPeriod,
                onChanged: (p) {
                  setState(() => _selectedIndex = null);
                  widget.onPeriodChanged(p);
                },
              ),
            ],
          ),
          const SizedBox(height: PiggySpacing.md),
          const Row(
            children: [
              _LegendDot(color: PiggyColors.income, label: 'Income'),
              SizedBox(width: PiggySpacing.lg),
              _LegendDot(color: PiggyColors.expenses, label: 'Expenses'),
            ],
          ),
          if (!_hasAnyData)
            const PiggyEmptyState(
              icon: Icons.bar_chart_rounded,
              title: 'No chart records yet',
              message: 'Add income or expense transactions to compare monthly cashflow.',
            )
          else ...[
            if (selectedPoint != null) ...[
              const SizedBox(height: PiggySpacing.md),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: PiggySpacing.md,
                  vertical: PiggySpacing.sm,
                ),
                decoration: BoxDecoration(
                  color: PiggyColors.lavender.withValues(alpha: 0.25),
                  borderRadius: BorderRadius.circular(PiggyRadius.sm),
                ),
                child: Row(
                  children: [
                    Text(
                      selectedPoint.label,
                      style: PiggyTypography.body(primary, fontSize: 12, weight: FontWeight.w700),
                    ),
                    const Spacer(),
                    Text(
                      'In: ${PiggyFormatter.formatInr(selectedPoint.income, showDecimals: false)}',
                      style: PiggyTypography.monoAmount(PiggyColors.income, fontSize: 12),
                    ),
                    const SizedBox(width: PiggySpacing.md),
                    Text(
                      'Out: ${PiggyFormatter.formatInr(selectedPoint.expenses, showDecimals: false)}',
                      style: PiggyTypography.monoAmount(PiggyColors.expenses, fontSize: 12),
                    ),
                  ],
                ),
              ),
            ],
            const SizedBox(height: PiggySpacing.lg),
            SizedBox(
              height: 180,
              child: LayoutBuilder(
                builder: (context, constraints) {
                  const leftAxisWidth = 48.0;
                  final chartWidth = math.max(10.0, constraints.maxWidth - leftAxisWidth);
                  final maxVal = widget.series.fold<double>(
                    0.0,
                    (prev, e) => math.max(prev, math.max(e.incomeValue, e.expensesValue)),
                  );
                  final yMax = maxVal <= 0 ? 1000.0 : maxVal * 1.15;

                  return GestureDetector(
                    behavior: HitTestBehavior.opaque,
                    onTapDown: (details) {
                      final dx = details.localPosition.dx - leftAxisWidth;
                      if (dx < 0 || widget.series.isEmpty) return;
                      final slotW = chartWidth / widget.series.length;
                      final idx = (dx / slotW).floor().clamp(0, widget.series.length - 1);
                      setState(() {
                        _selectedIndex = _selectedIndex == idx ? null : idx;
                      });
                    },
                    child: CustomPaint(
                      size: Size(constraints.maxWidth, 180),
                      painter: _IncomeExpenseChartPainter(
                        series: widget.series,
                        yMax: yMax,
                        selectedIndex: _selectedIndex,
                        leftAxisWidth: leftAxisWidth,
                        gridColor: PiggyColors.borderOf(context),
                        labelColor: secondary,
                      ),
                    ),
                  );
                },
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _PeriodDropdown extends StatelessWidget {
  final ReportingPeriod selected;
  final ValueChanged<ReportingPeriod> onChanged;

  const _PeriodDropdown({required this.selected, required this.onChanged});

  @override
  Widget build(BuildContext context) {
    final primary = PiggyColors.primaryTextOf(context);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: PiggySpacing.sm),
      decoration: BoxDecoration(
        color: PiggyColors.surfaceOf(context),
        borderRadius: BorderRadius.circular(PiggyRadius.sm),
        border: Border.all(color: PiggyColors.borderOf(context)),
      ),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<ReportingPeriod>(
          value: selected,
          isDense: true,
          style: PiggyTypography.caption(primary, fontSize: 12),
          items: ReportingPeriod.values
              .map(
                (p) => DropdownMenuItem(
                  value: p,
                  child: Text(p.label),
                ),
              )
              .toList(),
          onChanged: (v) {
            if (v != null) onChanged(v);
          },
        ),
      ),
    );
  }
}

class _LegendDot extends StatelessWidget {
  final Color color;
  final String label;

  const _LegendDot({required this.color, required this.label});

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          width: 10,
          height: 10,
          decoration: BoxDecoration(color: color, borderRadius: BorderRadius.circular(3)),
        ),
        const SizedBox(width: PiggySpacing.xs),
        Text(label, style: PiggyTypography.caption(PiggyColors.secondaryTextOf(context))),
      ],
    );
  }
}

class _IncomeExpenseChartPainter extends CustomPainter {
  final List<MonthlyChartPoint> series;
  final double yMax;
  final int? selectedIndex;
  final double leftAxisWidth;
  final Color gridColor;
  final Color labelColor;

  _IncomeExpenseChartPainter({
    required this.series,
    required this.yMax,
    required this.selectedIndex,
    required this.leftAxisWidth,
    required this.gridColor,
    required this.labelColor,
  });

  @override
  void paint(Canvas canvas, Size size) {
    const topPad = 8.0;
    const bottomPad = 24.0;
    final chartH = size.height - topPad - bottomPad;
    final chartW = size.width - leftAxisWidth;

    final gridPaint = Paint()
      ..color = gridColor
      ..strokeWidth = 1;

    // 3 horizontal grid lines + Y-axis labels
    for (int i = 0; i <= 2; i++) {
      final frac = i / 2.0;
      final y = topPad + chartH * (1 - frac);
      canvas.drawLine(Offset(leftAxisWidth, y), Offset(size.width, y), gridPaint);

      final labelVal = yMax * frac;
      final tp = TextPainter(
        text: TextSpan(
          text: PiggyFormatter.formatCompactInr(labelVal),
          style: TextStyle(color: labelColor, fontSize: 10, fontFamily: PiggyTypography.monoFont),
        ),
        textDirection: TextDirection.ltr,
      )..layout(maxWidth: leftAxisWidth - 4);
      tp.paint(canvas, Offset(0, y - tp.height / 2));
    }

    if (series.isEmpty) return;

    final slotW = chartW / series.length;
    final barW = math.min(14.0, math.max(5.0, slotW * 0.24));
    const gap = 3.0;

    for (int i = 0; i < series.length; i++) {
      final item = series[i];
      final centerX = leftAxisWidth + slotW * (i + 0.5);
      final isSelected = selectedIndex == i;

      if (isSelected) {
        final highlightPaint = Paint()
          ..color = PiggyColors.lavender.withValues(alpha: 0.28);
        canvas.drawRRect(
          RRect.fromRectAndRadius(
            Rect.fromLTWH(
              leftAxisWidth + slotW * i + 2,
              topPad,
              slotW - 4,
              chartH,
            ),
            const Radius.circular(6),
          ),
          highlightPaint,
        );
      }

      final incH = (item.incomeValue / yMax).clamp(0.0, 1.0) * chartH;
      final expH = (item.expensesValue / yMax).clamp(0.0, 1.0) * chartH;

      final incRect = RRect.fromRectAndCorners(
        Rect.fromLTWH(centerX - barW - gap / 2, topPad + chartH - incH, barW, incH),
        topLeft: const Radius.circular(4),
        topRight: const Radius.circular(4),
      );
      final expRect = RRect.fromRectAndCorners(
        Rect.fromLTWH(centerX + gap / 2, topPad + chartH - expH, barW, expH),
        topLeft: const Radius.circular(4),
        topRight: const Radius.circular(4),
      );

      canvas.drawRRect(incRect, Paint()..color = PiggyColors.income);
      canvas.drawRRect(expRect, Paint()..color = PiggyColors.expenses);

      final xTp = TextPainter(
        text: TextSpan(
          text: item.label.split(' ').first,
          style: TextStyle(
            color: isSelected ? PiggyColors.coralPink : labelColor,
            fontSize: 10,
            fontWeight: isSelected ? FontWeight.w700 : FontWeight.w500,
          ),
        ),
        textDirection: TextDirection.ltr,
      )..layout(maxWidth: slotW);
      xTp.paint(canvas, Offset(centerX - xTp.width / 2, topPad + chartH + 6));
    }
  }

  @override
  bool shouldRepaint(covariant _IncomeExpenseChartPainter oldDelegate) =>
      oldDelegate.series != series ||
      oldDelegate.selectedIndex != selectedIndex ||
      oldDelegate.yMax != yMax;
}
