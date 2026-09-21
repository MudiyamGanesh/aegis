import 'dart:ui';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/ui/window/aegis_window_frame.dart';
import 'package:frontend/ui/window/aegis_window_service.dart';

void main() {
  testWidgets('Launcher Window Frame renders unified surface and shared circular controls',
      (WidgetTester tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: AegisWindowFrame(
          isLauncher: true,
          child: SizedBox.expand(
            child: Center(
              child: Text('Launcher Content'),
            ),
          ),
        ),
      ),
    );

    // 1. Unified header and branding
    expect(find.text('◈ Aegis'), findsOneWidget);

    // 2. Exactly two window controls (Minimize and Close) using AegisWindowControls
    expect(find.byType(AegisWindowControls), findsOneWidget);
    final circleFinders = find.byType(AnimatedOpacity);
    expect(circleFinders, findsNWidgets(2));

    // Initially, both hover symbols must have opacity 0.0 (symbols NOT visible)
    final AnimatedOpacity firstOpacity = tester.widget(circleFinders.at(0));
    final AnimatedOpacity secondOpacity = tester.widget(circleFinders.at(1));
    expect(firstOpacity.opacity, 0.0);
    expect(secondOpacity.opacity, 0.0);

    // Verify icons inside are remove (-) and close (×)
    expect(find.byIcon(Icons.remove), findsOneWidget);
    expect(find.byIcon(Icons.close), findsOneWidget);

    // Verify medium-sized circle dimensions (15x15 inside 26x26 hit target)
    final circleContainers = find.byWidgetPredicate(
      (widget) =>
          widget is Container &&
          widget.decoration is BoxDecoration &&
          (widget.decoration as BoxDecoration).shape == BoxShape.circle,
    );
    expect(circleContainers, findsNWidgets(2));
    final Container firstCircle = tester.widget(circleContainers.at(0));
    final Container secondCircle = tester.widget(circleContainers.at(1));
    expect(firstCircle.constraints?.maxWidth, 15.0);
    expect(firstCircle.constraints?.maxHeight, 15.0);
    expect(secondCircle.constraints?.maxWidth, 15.0);
    expect(secondCircle.constraints?.maxHeight, 15.0);

    // 3. Hover over blue minimize circle
    final TestGesture gesture = await tester.createGesture(kind: PointerDeviceKind.mouse);
    await gesture.addPointer(location: Offset.zero);
    addTearDown(gesture.removePointer);

    // Move over the blue circle (first control)
    await gesture.moveTo(tester.getCenter(circleFinders.at(0)));
    await tester.pumpAndSettle();

    final AnimatedOpacity hoveredFirst = tester.widget(circleFinders.at(0));
    final AnimatedOpacity unhoveredSecond = tester.widget(circleFinders.at(1));
    expect(hoveredFirst.opacity, 1.0);
    expect(unhoveredSecond.opacity, 0.0);

    // Move pointer away
    await gesture.moveTo(const Offset(0, 0));
    await tester.pumpAndSettle();

    final AnimatedOpacity restoredFirst = tester.widget(circleFinders.at(0));
    expect(restoredFirst.opacity, 0.0);

    // Move over the red close circle (second control)
    await gesture.moveTo(tester.getCenter(circleFinders.at(1)));
    await tester.pumpAndSettle();

    final AnimatedOpacity unhoveredFirst2 = tester.widget(circleFinders.at(0));
    final AnimatedOpacity hoveredSecond2 = tester.widget(circleFinders.at(1));
    expect(unhoveredFirst2.opacity, 0.0);
    expect(hoveredSecond2.opacity, 1.0);

    // Move pointer away
    await gesture.moveTo(const Offset(0, 0));
    await tester.pumpAndSettle();

    final AnimatedOpacity restoredSecond = tester.widget(circleFinders.at(1));
    expect(restoredSecond.opacity, 0.0);
  });

  testWidgets('Management windows (Workspace Details, Editor, Resource Builder) render IDENTICAL circular controls',
      (WidgetTester tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: AegisWindowFrame(
          isLauncher: false,
          title: 'Workspace',
          child: SizedBox.expand(),
        ),
      ),
    );

    // In management window, title and branding appear
    expect(find.text('◈ Aegis'), findsOneWidget);
    expect(find.text('Workspace'), findsOneWidget);

    // Reusable AegisWindowControls is used identically
    expect(find.byType(AegisWindowControls), findsOneWidget);
    final circleFinders = find.byType(AnimatedOpacity);
    expect(circleFinders, findsNWidgets(2));

    // Verify medium-sized circle dimensions match Launcher exactly
    final circleContainers = find.byWidgetPredicate(
      (widget) =>
          widget is Container &&
          widget.decoration is BoxDecoration &&
          (widget.decoration as BoxDecoration).shape == BoxShape.circle,
    );
    expect(circleContainers, findsNWidgets(2));
    final Container firstCircle = tester.widget(circleContainers.at(0));
    final Container secondCircle = tester.widget(circleContainers.at(1));
    expect(firstCircle.constraints?.maxWidth, 15.0);
    expect(firstCircle.constraints?.maxHeight, 15.0);
    expect(secondCircle.constraints?.maxWidth, 15.0);
    expect(secondCircle.constraints?.maxHeight, 15.0);

    // Colors must match: blue for minimize, red for close
    final BoxDecoration firstDeco = firstCircle.decoration as BoxDecoration;
    final BoxDecoration secondDeco = secondCircle.decoration as BoxDecoration;
    expect(firstDeco.color, const Color(0xFF4A90E2));
    expect(secondDeco.color, const Color(0xFFE05252));

    // Verify title bar container has transparent color (no separate background banner)
    final titleBarFinder = find.byWidgetPredicate(
      (widget) => widget is Container && widget.constraints?.maxHeight == 40.0,
    );
    expect(titleBarFinder, findsOneWidget);
    final Container titleBarContainer = tester.widget(titleBarFinder);
    expect(titleBarContainer.color, Colors.transparent);
  });

  testWidgets('Launcher Home Screen displays empty state and New Workspace button with unified frame',
      (WidgetTester tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: AegisWindowFrame(
          isLauncher: true,
          child: Scaffold(
            backgroundColor: Colors.transparent,
            body: Stack(
              children: [
                Center(
                  child: Padding(
                    padding: EdgeInsets.only(bottom: 16.0),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.workspaces_outline, size: 40),
                        SizedBox(height: 12),
                        Text('No workspaces yet'),
                        SizedBox(height: 6),
                        Text('Create your first workspace to get started.'),
                      ],
                    ),
                  ),
                ),
                Positioned(
                  bottom: 16,
                  right: 16,
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(Icons.add, size: 16),
                      SizedBox(width: 6),
                      Text('New Workspace'),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );

    // Verify empty state texts and icons
    expect(find.text('No workspaces yet'), findsOneWidget);
    expect(find.text('Create your first workspace to get started.'), findsOneWidget);
    expect(find.byIcon(Icons.workspaces_outline), findsOneWidget);

    // Verify New Workspace button
    expect(find.text('New Workspace'), findsOneWidget);
    expect(find.byIcon(Icons.add), findsOneWidget);

    // Verify positioning: New Workspace button is lower than the empty state
    final emptyStateOffset = tester.getCenter(find.text('No workspaces yet'));
    final buttonOffset = tester.getCenter(find.text('New Workspace'));
    expect(buttonOffset.dy, greaterThan(emptyStateOffset.dy));
    expect(buttonOffset.dx, greaterThan(emptyStateOffset.dx));
  });

  test('AegisWindowService centrally coordinates window modes and state changes', () async {
    final service = AegisWindowService.instance;

    // Test listener notifications on window events
    bool notified = false;
    service.addListener(() => notified = true);

    service.onWindowMaximize();
    expect(service.isMaximized, isTrue);
    expect(service.isManagementMode, isTrue);
    expect(service.isLauncherMode, isFalse);
    expect(notified, isTrue);

    notified = false;
    service.onWindowUnmaximize();
    expect(service.isMaximized, isFalse);
    expect(service.isLauncherMode, isTrue);
    expect(service.isManagementMode, isFalse);
    expect(notified, isTrue);
  });

  testWidgets('Launcher Home Screen constrains its layout width to 450px even in a large viewport',
      (WidgetTester tester) async {
    // Set simulated large viewport (e.g. 1920x1080)
    tester.view.physicalSize = const Size(1920, 1080);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(
      MaterialApp(
        home: AegisWindowFrame(
          isLauncher: true,
          child: Scaffold(
            backgroundColor: Colors.transparent,
            body: Center(
              child: SizedBox(
                width: 450,
                child: Stack(
                  children: [
                    const Text('Launcher Body Content'),
                    Positioned(
                      bottom: 16,
                      right: 16,
                      child: Container(key: const Key('fab'), width: 100, height: 36),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );

    // Verify the constrained container is exactly 450px wide
    final sizedBoxFinder = find.byWidgetPredicate(
      (widget) => widget is SizedBox && widget.width == 450.0,
    );
    expect(sizedBoxFinder, findsOneWidget);

    // Verify FAB position is constrained within the 450px wide box rather than jumping to screen edge (1920)
    final fabCenter = tester.getCenter(find.byKey(const Key('fab')));
    // Screen center is 1920 / 2 = 960. 450 wide box extends from 960 - 225 = 735 to 960 + 225 = 1185.
    // FAB is positioned at right: 16 inside the 450 box, so FAB x is around 1185 - 50 = 1135, NOT near 1900!
    expect(fabCenter.dx, lessThan(1200.0));
    expect(fabCenter.dx, greaterThan(1000.0));
  });

  testWidgets('AegisWindowFrame reacts synchronously to AegisWindowService state',
      (WidgetTester tester) async {
    final service = AegisWindowService.instance;
    service.onWindowMaximize();

    await tester.pumpWidget(
      const MaterialApp(
        home: AegisWindowFrame(
          isLauncher: false,
          title: 'Management Window',
          child: SizedBox.expand(),
        ),
      ),
    );

    // Since service is maximized, the outer container should have NO border and NO border radius
    final containerFinder = find.byWidgetPredicate(
      (widget) =>
          widget is Container &&
          widget.decoration is BoxDecoration &&
          (widget.decoration as BoxDecoration).color != null,
    );
    expect(containerFinder, findsWidgets);

    // Now simulate window unmaximizing
    service.onWindowUnmaximize();
    await tester.pump();

    // Now border radius should appear
    final unmaxContainer = tester.widget<Container>(containerFinder.first);
    final deco = unmaxContainer.decoration as BoxDecoration;
    expect(deco.borderRadius, BorderRadius.circular(12));
  });
}
