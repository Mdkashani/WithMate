import 'dart:math' as math;
import '../utils/constants.dart';

class WorkArea {
  final String id, name, source;
  final List<GeoPoint> points;
  final DateTime createdAt;
  const WorkArea({required this.id, required this.name, required this.points, required this.createdAt, this.source = 'user_drawn'});
  GeoPoint get center => WorkAreaGeometry.centroid(points);
  Map<String, dynamic> toJson() => {
    'id': id, 'name': name, 'source': source, 'createdAt': createdAt.toIso8601String(),
    'points': points.map((p) => {'lat': p.latitude, 'lng': p.longitude}).toList(),
  };
  factory WorkArea.fromJson(Map<String, dynamic> json) {
    final raw = json['points'];
    if (raw is! List) throw const FormatException('Invalid work-area points');
    final points = raw.map((item) {
      if (item is! Map || item['lat'] is! num || item['lng'] is! num) throw const FormatException('Invalid work-area coordinates');
      return GeoPoint((item['lat'] as num).toDouble(), (item['lng'] as num).toDouble());
    }).toList(growable: false);
    return WorkArea(
      id: json['id']?.toString() ?? '', name: json['name']?.toString() ?? '',
      points: points, createdAt: DateTime.tryParse(json['createdAt']?.toString() ?? '') ?? DateTime.fromMillisecondsSinceEpoch(0),
      source: json['source']?.toString() ?? 'user_drawn',
    );
  }
}

class WorkAreaGeometry {
  static bool isValid(List<GeoPoint> points) {
    if (points.length < 3 || points.length > 250) return false;
    final unique = <String>{};
    for (final p in points) {
      if (!p.latitude.isFinite || !p.longitude.isFinite || p.latitude < -90 || p.latitude > 90 || p.longitude < -180 || p.longitude > 180) return false;
      unique.add(p.latitude.toStringAsFixed(6) + ',' + p.longitude.toStringAsFixed(6));
    }
    return unique.length >= 3 && signedArea(points).abs() > 0.00000001;
  }
  static double signedArea(List<GeoPoint> points) {
    if (points.length < 3) return 0;
    var area = 0.0;
    for (var i = 0; i < points.length; i++) {
      final a = points[i], b = points[(i + 1) % points.length];
      area += a.longitude * b.latitude - b.longitude * a.latitude;
    }
    return area / 2;
  }
  static GeoPoint centroid(List<GeoPoint> points) {
    if (points.isEmpty) return const GeoPoint(0, 0);
    final area2 = signedArea(points) * 2;
    if (area2.abs() < 1e-12) {
      return GeoPoint(points.map((p) => p.latitude).reduce((a,b) => a+b) / points.length,
        points.map((p) => p.longitude).reduce((a,b) => a+b) / points.length);
    }
    var lat = 0.0, lng = 0.0;
    for (var i = 0; i < points.length; i++) {
      final a = points[i], b = points[(i + 1) % points.length];
      final cross = a.longitude * b.latitude - b.longitude * a.latitude;
      lng += (a.longitude + b.longitude) * cross;
      lat += (a.latitude + b.latitude) * cross;
    }
    return GeoPoint(lat / (3 * area2), lng / (3 * area2));
  }
  static bool contains(List<GeoPoint> polygon, GeoPoint point) {
    if (polygon.length < 3) return false;
    var inside = false;
    for (var i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
      final a = polygon[i], b = polygon[j];
      final crosses = ((a.latitude > point.latitude) != (b.latitude > point.latitude)) &&
        (point.longitude < (b.longitude - a.longitude) * (point.latitude - a.latitude) / (b.latitude - a.latitude) + a.longitude);
      if (crosses) inside = !inside;
    }
    return inside;
  }
  static List<GeoPoint> rectangle(GeoPoint a, GeoPoint b) {
    final south = math.min(a.latitude,b.latitude), north = math.max(a.latitude,b.latitude);
    final west = math.min(a.longitude,b.longitude), east = math.max(a.longitude,b.longitude);
    return [GeoPoint(south,west), GeoPoint(south,east), GeoPoint(north,east), GeoPoint(north,west)];
  }
  static double distanceMeters(GeoPoint a, GeoPoint b) {
    const radius = 6371000.0;
    double rad(double v) => v * math.pi / 180;
    final dLat = rad(b.latitude-a.latitude), dLng = rad(b.longitude-a.longitude);
    final h = math.pow(math.sin(dLat/2),2) + math.cos(rad(a.latitude))*math.cos(rad(b.latitude))*math.pow(math.sin(dLng/2),2);
    return radius * 2 * math.asin(math.sqrt(h));
  }
  static List<GeoPoint> simplify(List<GeoPoint> points, {double toleranceMeters = 18}) {
    if (points.length <= 3) return List.unmodifiable(points);
    final filtered = <GeoPoint>[points.first];
    for (final p in points.skip(1)) {
      if (distanceMeters(filtered.last,p) >= toleranceMeters) filtered.add(p);
    }
    if (distanceMeters(filtered.last,points.last) > 1) filtered.add(points.last);
    if (filtered.length <= 250) return List.unmodifiable(filtered);
    final stride = (filtered.length / 250).ceil();
    final reduced = <GeoPoint>[for (var i=0; i<filtered.length; i+=stride) filtered[i]];
    if (reduced.last != filtered.last) reduced.add(filtered.last);
    return List.unmodifiable(reduced);
  }
}
