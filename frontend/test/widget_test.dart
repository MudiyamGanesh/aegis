import 'package:flutter_test/flutter_test.dart';

import 'package:frontend/main.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

void main() {
  testWidgets('Splash Screen loads', (WidgetTester tester) async {
    // Build our app and trigger a frame.
    await tester.pumpWidget(const ProviderScope(child: AegisApp()));

    // Verify that our branding exists initially
    expect(find.text('AEGIS'), findsOneWidget);

    // Let the splash screen timer expire
    await tester.pumpAndSettle(const Duration(seconds: 3));

    // Verify we transitioned to AppShell
    expect(find.text('Workspace Launcher Foundation'), findsOneWidget);
  });
}
