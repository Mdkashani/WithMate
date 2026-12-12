import 'dart:math' as math;

import 'package:hive/hive.dart';

import '../models/trip_field_template.dart';

enum TripFieldType { origin, destination, fare }

class ScreenTextBlock {
  const ScreenTextBlock({
    required this.text,
    required this.left,
    required this.top,
    required this.right,
    required this.bottom,
  });
  final String text;
  final double left;
  final double top;
  final double right;
  final double bottom;

  double get centerX => (left + right) / 2;
  double get centerY => (top + bottom) / 2;
}

class TemplateLearningService {
  TemplateLearningService(this._box, {this.confirmationsNeeded = 3, this.maxDistanceRatio = 0.15});
  final Box<dynamic> _box;
  final int confirmationsNeeded;
  final double maxDistanceRatio;

  Future<TripFieldTemplate> confirm({
    required String appPackage,
    required TripFieldType field,
    required double xRatio,
    required double yRatio,
  }) async {
    if (xRatio < 0 || xRatio > 1 || yRatio < 0 || yRatio > 1) {
      throw ArgumentError('Field coordinates must be normalized to 0..1.');
    }
    final existing = _box.get(appPackage);
    final template = existing is TripFieldTemplate ? existing : TripFieldTemplate(
      appPackage: appPackage,
      originXRatio: 0, originYRatio: 0,
      destinationXRatio: 0, destinationYRatio: 0,
      fareXRatio: 0, fareYRatio: 0,
      confirmedCount: 0,
    );
    switch (field) {
      case TripFieldType.origin:
        template.originXRatio = xRatio;
        template.originYRatio = yRatio;
        template.originConfirmedCount++;
        break;
      case TripFieldType.destination:
        template.destinationXRatio = xRatio;
        template.destinationYRatio = yRatio;
        template.destinationConfirmedCount++;
        break;
      case TripFieldType.fare:
        template.fareXRatio = xRatio;
        template.fareYRatio = yRatio;
        template.fareConfirmedCount++;
        break;
    }
    template.confirmedCount++;
    await _box.put(appPackage, template);
    return template;
  }

  TripFieldTemplate? templateFor(String appPackage) {
    final value = _box.get(appPackage);
    return value is TripFieldTemplate ? value : null;
  }

  ScreenTextBlock? nearestBlock({
    required TripFieldTemplate template,
    required TripFieldType field,
    required List<ScreenTextBlock> blocks,
    required double screenWidth,
    required double screenHeight,
  }) {
    if (screenWidth <= 0 || screenHeight <= 0 || blocks.isEmpty) return null;
    final target = switch (field) {
      TripFieldType.origin => (template.originXRatio, template.originYRatio),
      TripFieldType.destination => (template.destinationXRatio, template.destinationYRatio),
      TripFieldType.fare => (template.fareXRatio, template.fareYRatio),
    };
    ScreenTextBlock? nearest;
    var bestDistance = double.infinity;
    for (final block in blocks) {
      if (block.text.trim().isEmpty) continue;
      final dx = block.centerX / screenWidth - target.$1;
      final dy = block.centerY / screenHeight - target.$2;
      final distance = math.sqrt(dx * dx + dy * dy);
      if (distance < bestDistance) {
        bestDistance = distance;
        nearest = block;
      }
    }
    return bestDistance <= maxDistanceRatio ? nearest : null;
  }
}
