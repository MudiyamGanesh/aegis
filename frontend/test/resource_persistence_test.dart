import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/ui/workspace/repository/workspace_repository.dart';
import 'package:frontend/ui/workspace/models/workspace_models.dart';

void main() {
  test('workspace update with resources', () async {
    final repo = WorkspaceRepository();
    
    // 1. Create workspace
    final ws = await repo.createWorkspace('Test Update Flutter', 'Desc');
    
    // 2. Draft resource
    final resources = [
      Resource(
        id: '12345',
        name: 'My Browser',
        resourceType: 'browser',
        providerType: 'profile',
        desiredState: 'ready',
        retryPolicy: RetryPolicy(maxAttempts: 3, timeoutSeconds: 300),
        config: {'url': 'https://google.com'}
      )
    ];
    
    // 3. Update workspace
    await repo.updateWorkspace(ws.id, 'Test Update Flutter', 'Desc', resources);
    
    // 4. Fetch list
    final workspaces = await repo.getWorkspaces();
    final updatedWs = workspaces.firstWhere((w) => w.id == ws.id);
    print('Found workspace after update resourceCount: ${updatedWs.resourceCount}');
    
    expect(updatedWs.resourceCount, 1);
  });
}
