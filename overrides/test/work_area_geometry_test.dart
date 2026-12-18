import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/models/work_area.dart';
import 'package:withmate/utils/constants.dart';

void main(){
  group('WorkAreaGeometry',(){
    final square=[
      const GeoPoint(35.70,51.40),const GeoPoint(35.70,51.41),
      const GeoPoint(35.71,51.41),const GeoPoint(35.71,51.40),
    ];
    test('validates polygons and rejects insufficient or duplicate points',(){
      expect(WorkAreaGeometry.isValid(square),isTrue);
      expect(WorkAreaGeometry.isValid(square.take(2).toList()),isFalse);
      expect(WorkAreaGeometry.isValid(List.filled(4,square.first)),isFalse);
    });
    test('calculates centroid',(){
      final c=WorkAreaGeometry.centroid(square);
      expect(c.latitude,closeTo(35.705,.00001));
      expect(c.longitude,closeTo(51.405,.00001));
    });
    test('point in polygon',(){
      expect(WorkAreaGeometry.contains(square,const GeoPoint(35.705,51.405)),isTrue);
      expect(WorkAreaGeometry.contains(square,const GeoPoint(35.72,51.42)),isFalse);
    });
    test('rectangle from diagonal corners',(){
      final p=WorkAreaGeometry.rectangle(const GeoPoint(35.71,51.41),const GeoPoint(35.70,51.40));
      expect(p,hasLength(4));
      expect(WorkAreaGeometry.isValid(p),isTrue);
      expect(WorkAreaGeometry.contains(p,const GeoPoint(35.705,51.405)),isTrue);
    });
    test('simplifies freehand path',(){
      final trace=[
        const GeoPoint(35.70,51.40),const GeoPoint(35.70001,51.40001),
        const GeoPoint(35.70,51.41),const GeoPoint(35.71,51.41),const GeoPoint(35.71,51.40),
      ];
      final reduced=WorkAreaGeometry.simplify(trace,toleranceMeters:20);
      expect(reduced.length,lessThan(trace.length));
      expect(WorkAreaGeometry.isValid(reduced),isTrue);
    });
  });
}
