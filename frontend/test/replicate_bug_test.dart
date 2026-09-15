import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/ui/workspace/repository/workspace_repository.dart';
import 'package:frontend/ui/workspace/models/workspace_models.dart';

void main() {
  test('replicate create, add, update, list flow', () async {
    final repo = WorkspaceRepository();
    
    // 1. Create workspace
    var ws = await repo.createWorkspace('Test Bug Replicate', 'Desc');
    print('1. Created WS ID: ${ws.id}');
    
    // 2. Add resource sequentially like in _saveWorkspace for new workspace
    await repo.addResource(
      ws.id,
      'My Browser',
      'browser',
      'profile',
      'ready',
      {'url': 'https://google.com'}
    );
    print('2. Added resource via addResource');
    
    // 3. getWorkspace (like _saveWorkspace does at the end)
    ws = await repo.getWorkspace(ws.id);
    print('3. getWorkspace resourceCount: ${ws.resourceCount}, resources list length: ${ws.resources.length}');
    
    // 4. Test Launch happens, so _persistedWorkspaceId is set.
    // Now user clicks save, which triggers updateWorkspace.
    await repo.updateWorkspace(ws.id, ws.name, ws.description, ws.resources);
    print('4. Called updateWorkspace with ${ws.resources.length} resources');
    
    // 5. list workspaces
    final list = await repo.getWorkspaces();
    final updatedWs = list.firstWhere((w) => w.id == ws.id);
    print('5. Final list resourceCount: ${updatedWs.resourceCount}');
    
    expect(updatedWs.resourceCount, 1);
  });
}
