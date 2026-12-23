import 'package:flutter_test/flutter_test.dart';
import 'package:w_ai_worker/main.dart';

void main() {
  testWidgets('worker opens in explicitly labelled demo mode', (tester) async {
    await tester.pumpWidget(const WorkerApp());
    await tester.pumpAndSettle();
    expect(find.text('DEMO'), findsOneWidget);
    expect(find.text('Continue inspection'), findsOneWidget);
    await tester.tap(find.text('Continue inspection'));
    await tester.pumpAndSettle();
    expect(find.text('Worker observation (°C)'), findsOneWidget);
    expect(find.text('Evidence missing'), findsOneWidget);
  });
}
