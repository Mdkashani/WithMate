import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/services/neshan_service.dart';

void main() {
  group('Neshan encoded route geometry', () {
    test('decodes an encoded overview polyline into latitude/longitude points', () {
      final points = NeshanService.decodePolyline('_p~iF~ps|U_ulLnnqC_mqNvxq`@');
      expect(points, hasLength(3));
      expect(points[0][0], closeTo(38.5, 1e-5));
      expect(points[0][1], closeTo(-120.2, 1e-5));
      expect(points[1][0], closeTo(40.7, 1e-5));
      expect(points[1][1], closeTo(-120.95, 1e-5));
      expect(points[2][0], closeTo(43.252, 1e-5));
      expect(points[2][1], closeTo(-126.453, 1e-5));
    });

    test('rejects truncated route geometry', () {
      expect(() => NeshanService.decodePolyline('_p'), throwsFormatException);
    });
  });
}
