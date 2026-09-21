import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/ui/workspace/models/workspace_models.dart';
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

  testWidgets('WorkspaceEditorScreen displays all 4 core areas', (
    WidgetTester tester,
  ) async {
    await tester.pumpWidget(const MaterialApp(home: WorkspaceEditorScreen()));

    // Area 1: Workspace Details
    expect(find.text('WORKSPACE DETAILS'), findsOneWidget);
    expect(find.text('Workspace Name'), findsOneWidget);

    // Area 2: Resource Area
    expect(find.text('RESOURCES'), findsOneWidget);
    expect(find.text('Add Applications & Contexts'), findsOneWidget);

    // Area 3: Added Resources
    expect(find.text('ADDED RESOURCES'), findsOneWidget);
    expect(find.text('No resources added yet'), findsOneWidget);

    // Area 4: Execution Flow
    expect(find.text('EXECUTION FLOW'), findsOneWidget);
    expect(
      find.text('Execution sequence will be displayed here once resources are added.'),
      findsOneWidget,
    );
  });

  testWidgets('Inline resource addition switches state inline and adds resource', (
    WidgetTester tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1200, 900));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(const MaterialApp(home: WorkspaceEditorScreen()));

    // Click Add Resource button to open inline resource form
    await tester.tap(find.text('Add Resource').first);
    await tester.pumpAndSettle();

    // Verify inline form is displayed
    expect(find.text('INLINE RESOURCE CONFIGURATION'), findsOneWidget);
    expect(find.text('1. SELECT APPLICATION'), findsOneWidget);
    // Context is hidden before an application is selected
    expect(find.text('2. CONFIGURE CONTEXT'), findsNothing);
    expect(find.text('Cancel'), findsOneWidget);
    expect(find.text('Discover Applications'), findsNothing);

    // Select application from automatically populated application list
    await tester.tap(find.widgetWithText(ChoiceChip, 'Visual Studio Code'));
    await tester.pumpAndSettle();

    // Now Context is revealed
    expect(find.text('2. CONFIGURE CONTEXT'), findsOneWidget);
    expect(find.text('Add to Workspace'), findsOneWidget);

    // Select 'File / Folder' context chip
    await tester.tap(find.text('File / Folder'));
    await tester.pumpAndSettle();

    // Enter folder path
    await tester.enterText(find.widgetWithText(TextFormField, 'Folder Path'), r'C:\dev\aegis');
    await tester.pumpAndSettle();

    // Enter resource display name
    await tester.enterText(
      find.widgetWithText(TextFormField, 'Resource Display Name'),
      'Aegis Project Folder',
    );
    await tester.pumpAndSettle();

    // Ensure Add to Workspace button is visible and tap it
    await tester.ensureVisible(find.text('Add to Workspace'));
    await tester.tap(find.text('Add to Workspace'));
    await tester.pumpAndSettle();

    // Inline form should close and return to normal state
    expect(find.text('INLINE RESOURCE CONFIGURATION'), findsNothing);
    expect(find.text('+ Add More'), findsOneWidget);

    // Resource should appear in Added Resources area
    expect(find.text('Aegis Project Folder'), findsWidgets);
    expect(find.textContaining(r'Folder: C:\dev\aegis'), findsWidgets);

    // Resource should also appear in Execution Flow with Step 1
    expect(find.text('1'), findsOneWidget);
  });

  testWidgets('Supports multiple resources with distinct contexts', (
    WidgetTester tester,
  ) async {
    // Create pre-populated workspace with two distinct contexts for the same application
    const res1 = Resource(
      id: 'res-1',
      name: 'VS Code (Backend)',
      resourceType: 'application_project',
      providerType: 'intent',
      desiredState: 'ready',
      retryPolicy: RetryPolicy(maxAttempts: 3, timeoutSeconds: 300.0),
      config: {
        'app_path': r'C:\tools\code.exe',
        'project_path': r'C:\projects\backend',
        'context': {
          'context_type': 'file_folder',
          'path': r'C:\projects\backend',
          'is_folder': true,
        },
      },
    );

    const res2 = Resource(
      id: 'res-2',
      name: 'VS Code (Frontend)',
      resourceType: 'application_project',
      providerType: 'intent',
      desiredState: 'ready',
      retryPolicy: RetryPolicy(maxAttempts: 3, timeoutSeconds: 300.0),
      config: {
        'app_path': r'C:\tools\code.exe',
        'project_path': r'C:\projects\frontend',
        'context': {
          'context_type': 'file_folder',
          'path': r'C:\projects\frontend',
          'is_folder': true,
        },
      },
    );

    const ws = Workspace(
      id: 'ws-123',
      name: 'Fullstack Workspace',
      description: 'Dev environment with backend and frontend',
      resourceCount: 2,
      resources: [res1, res2],
    );

    await tester.pumpWidget(const MaterialApp(home: WorkspaceEditorScreen(workspace: ws)));
    await tester.pumpAndSettle();

    // Header should indicate Edit Workspace
    expect(find.text('Edit Workspace'), findsWidgets);
    expect(find.text('Fullstack Workspace'), findsOneWidget);
    expect(find.text('Dev environment with backend and frontend'), findsOneWidget);

    // Both resources should be distinct in Added Resources
    expect(find.text('VS Code (Backend)'), findsWidgets);
    expect(find.textContaining(r'Folder: C:\projects\backend'), findsWidgets);
    expect(find.text('VS Code (Frontend)'), findsWidgets);
    expect(find.textContaining(r'Folder: C:\projects\frontend'), findsWidgets);

    // Both resources should be visible in Execution Flow as Stage 1 and Stage 2
    expect(find.text('Stage 1'), findsOneWidget);
    expect(find.text('Stage 2'), findsOneWidget);
    expect(find.text('Workspace Root: Fullstack Workspace'), findsOneWidget);
  });

  testWidgets('Added Resources reorders resources and Execution Flow renders tree', (
    WidgetTester tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1200, 900));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    const resA = Resource(
      id: 'res-a',
      name: 'Step A - Database',
      resourceType: 'application',
      providerType: 'intent',
      desiredState: 'ready',
      retryPolicy: RetryPolicy(maxAttempts: 3, timeoutSeconds: 300.0),
      config: {'app_path': 'db.exe'},
    );

    const resB = Resource(
      id: 'res-b',
      name: 'Step B - Web Server',
      resourceType: 'application',
      providerType: 'intent',
      desiredState: 'ready',
      retryPolicy: RetryPolicy(maxAttempts: 3, timeoutSeconds: 300.0),
      config: {'app_path': 'server.exe'},
    );

    const ws = Workspace(
      id: 'ws-order',
      name: 'Ordered Pipeline',
      description: 'Pipeline execution test',
      resourceCount: 2,
      resources: [resA, resB],
    );

    await tester.pumpWidget(const MaterialApp(home: WorkspaceEditorScreen(workspace: ws)));
    await tester.pumpAndSettle();

    // Verify ReorderableListView exists in Added Resources
    expect(find.byType(ReorderableListView), findsOneWidget);
    expect(find.text('Step A - Database'), findsWidgets);
    expect(find.text('Step B - Web Server'), findsWidgets);

    // Verify Execution Flow renders tree hierarchy
    expect(find.text('EXECUTION FLOW'), findsOneWidget);
    expect(find.text('Workspace Root: Ordered Pipeline'), findsOneWidget);
    expect(find.text('Stage 1'), findsOneWidget);
    expect(find.text('Stage 2'), findsOneWidget);
    expect(find.text('├──'), findsOneWidget);
    expect(find.text('└──'), findsOneWidget);

    // Verify each resource row has exactly ONE drag handle (left-side only, no duplicate on the right)
    expect(find.byIcon(Icons.drag_handle), findsNWidgets(2));
    expect(find.byIcon(Icons.delete_outline), findsNWidgets(2));

    // Perform reorder by dragging first item after the second item
    final firstItemFinder = find.byIcon(Icons.drag_handle).first;
    final secondItemFinder = find.byIcon(Icons.drag_handle).last;

    final TestGesture gesture = await tester.startGesture(tester.getCenter(firstItemFinder));
    await tester.pump(const Duration(milliseconds: 300));
    await gesture.moveTo(tester.getCenter(secondItemFinder) + const Offset(0, 40));
    await tester.pumpAndSettle();
    await gesture.up();
    await tester.pumpAndSettle();

    // Both resources should still be present in the workspace
    expect(find.text('Step A - Database'), findsWidgets);
    expect(find.text('Step B - Web Server'), findsWidgets);

    // Verify delete button is unobstructed and removes the item cleanly
    await tester.tap(find.byIcon(Icons.delete_outline).first);
    await tester.pumpAndSettle();

    // After deleting one resource, exactly 1 resource remains with 1 drag handle and 1 delete icon
    expect(find.byIcon(Icons.drag_handle), findsOneWidget);
    expect(find.byIcon(Icons.delete_outline), findsOneWidget);
  });

  testWidgets('Inline resource configuration filters Context options based on Application Intelligence', (
    WidgetTester tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(1200, 900));
    addTearDown(() => tester.binding.setSurfaceSize(null));

    await tester.pumpWidget(const MaterialApp(home: WorkspaceEditorScreen()));
    await tester.pumpAndSettle();

    // Open inline form
    await tester.tap(find.text('Add Resource').first);
    await tester.pumpAndSettle();

    // Verify NO Discover Applications button is present
    expect(find.text('Discover Applications'), findsNothing);

    // Context section must NOT appear before application selection
    expect(find.text('2. CONFIGURE CONTEXT'), findsNothing);
    expect(find.text('Application Only'), findsNothing);
    expect(find.text('File / Folder'), findsNothing);

    // Search filters loaded applications
    final searchFinder = find.widgetWithText(TextFormField, 'Search applications (e.g., Code, Chrome, Terminal)...');
    await tester.enterText(searchFinder, 'Visual Studio Code');
    await tester.pumpAndSettle();

    // Select the filtered application
    await tester.tap(find.widgetWithText(ChoiceChip, 'Visual Studio Code'));
    await tester.pumpAndSettle();

    // Now Context section is revealed
    expect(find.text('2. CONFIGURE CONTEXT'), findsOneWidget);

    // Context options should only include relevant ones (Application Only and File / Folder)
    // and must NOT show unrelated VM, Website, Vault, or Documents
    expect(find.text('Application Only'), findsOneWidget);
    expect(find.text('File / Folder'), findsOneWidget);
    expect(find.text('Virtual Machine'), findsNothing);
    expect(find.text('Website'), findsNothing);
    expect(find.text('Vault'), findsNothing);
    expect(find.text('Documents'), findsNothing);

    // Changing selected application to Google Chrome refreshes Context options
    await tester.enterText(searchFinder, 'Chrome');
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(ChoiceChip, 'Google Chrome'));
    await tester.pumpAndSettle();

    // Chrome reveals website and browser options, but NOT File/Folder or VM
    expect(find.text('Application Only'), findsOneWidget);
    expect(find.text('Website'), findsOneWidget);
    expect(find.text('Browser + Website'), findsOneWidget);
    expect(find.text('Browser + Profile + Website'), findsOneWidget);
    expect(find.text('File / Folder'), findsNothing);
    expect(find.text('Virtual Machine'), findsNothing);
  });

  testWidgets('Execution Flow tree renders pre-execution warnings for incomplete configurations', (
    WidgetTester tester,
  ) async {
    // Resource with missing target path
    const invalidRes = Resource(
      id: 'res-invalid',
      name: 'Unconfigured Code',
      resourceType: 'application_project',
      providerType: 'intent',
      desiredState: 'ready',
      retryPolicy: RetryPolicy(maxAttempts: 3, timeoutSeconds: 300.0),
      config: {
        'app_path': 'code.exe',
        'context': {
          'context_type': 'file_folder',
          'path': '', // Missing path!
        },
      },
    );

    const ws = Workspace(
      id: 'ws-invalid',
      name: 'Incomplete Workspace',
      description: 'Test validation warnings',
      resourceCount: 1,
      resources: [invalidRes],
    );

    await tester.pumpWidget(const MaterialApp(home: WorkspaceEditorScreen(workspace: ws)));
    await tester.pumpAndSettle();

    // Verify execution tree detects and displays pre-execution warning
    expect(find.text('Pre-Execution Warnings'), findsOneWidget);
    expect(find.text('Validation Issue'), findsOneWidget);
    expect(find.textContaining('Target file/folder path missing'), findsOneWidget);
  });
}
