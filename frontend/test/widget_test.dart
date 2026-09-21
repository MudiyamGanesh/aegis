import 'package:flutter_test/flutter_test.dart';

import 'package:frontend/main.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

void main() {
  testWidgets('AegisApp loads with WorkspaceHomeScreen', (WidgetTester tester) async {
    // Build our app and trigger a frame.
    await tester.pumpWidget(const ProviderScope(child: AegisApp()));

    // Verify that our branding exists initially
    expect(find.text('◈ Aegis'), findsOneWidget);
  });
}
