import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/main.dart';

void main() {
  testWidgets('bootstrap app renders WithMate', (tester) async {
    await tester.pumpWidget(const WithMateBootstrapApp());

    expect(find.text('WithMate'), findsOneWidget);
  });
}
