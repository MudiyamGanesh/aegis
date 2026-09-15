import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/ui/workspace/workspace_editor_screen.dart';

void main() {
  testWidgets('WorkspaceEditorScreen renders correctly', (
    WidgetTester tester,
  ) async {
    await tester.pumpWidget(const MaterialApp(home: WorkspaceEditorScreen()));

    expect(find.text('Create Workspace'), findsWidgets);
    expect(find.text('Workspace Name'), findsOneWidget);
    expect(find.text('Description (Optional)'), findsOneWidget);
    expect(find.text('No resources added yet'), findsOneWidget);
    expect(find.text('Add Resource'), findsWidgets);
    expect(find.text('Save'), findsWidgets);
  });

  testWidgets('WorkspaceEditorScreen validation works', (
    WidgetTester tester,
  ) async {
    await tester.pumpWidget(const MaterialApp(home: WorkspaceEditorScreen()));

    // Tap Save without entering a name
    await tester.tap(find.text('Save').last);
    await tester.pump();

    // Expect validation error
    expect(find.text('Workspace name is required'), findsOneWidget);
  });
}
