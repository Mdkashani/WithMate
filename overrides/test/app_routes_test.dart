import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/app_routes.dart';

void main() {
  test('both scheduled notification destinations are registered', () {
    final routes = buildWithMateRoutes();
    expect(routes.keys, containsAll(['/dailyQuestions', '/checkIn']));
  });
}
