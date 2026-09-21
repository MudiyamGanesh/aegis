import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/ui/workspace/models/workspace_models.dart';
import 'package:frontend/ui/workspace/repository/workspace_repository.dart';

void main() {
  group('Workspace Editor Lifecycle Integration Tests', () {
    test('Create flow: create -> add resource with Context -> add second resource -> reorder -> save', () async {
      final repo = WorkspaceRepository();

      // 1. Create workspace
      final ws = await repo.createWorkspace(
        'Integration Test Pipeline',
        'Initial description for pipeline',
      );
      expect(ws.id, isNotEmpty);

      // 2. Configure Resource 1: Application + File/Folder Context
      const res1 = Resource(
        id: 'temp-res-1',
        name: 'VS Code (Backend Folder)',
        resourceType: 'application_project',
        providerType: 'intent',
        desiredState: 'ready',
        retryPolicy: RetryPolicy(maxAttempts: 3, timeoutSeconds: 300.0),
        config: {
          'app_path': r'C:\tools\code.exe',
          'executable': r'C:\tools\code.exe',
          'project_path': r'C:\dev\backend',
          'target_type': 'Folder',
          'context': {
            'context_type': 'file_folder',
            'path': r'C:\dev\backend',
            'is_folder': true,
          },
        },
      );

      // 3. Configure Resource 2: Application + Browser Profile Website Context
      const res2 = Resource(
        id: 'temp-res-2',
        name: 'Chrome (Docs Profile)',
        resourceType: 'browser_website',
        providerType: 'intent',
        desiredState: 'ready',
        retryPolicy: RetryPolicy(maxAttempts: 3, timeoutSeconds: 300.0),
        config: {
          'app_path': 'chrome.exe',
          'executable': 'chrome.exe',
          'browser': 'Google Chrome',
          'profile': 'Default',
          'url': 'https://github.com/MudiyamGanesh/aegis',
          'context': {
            'context_type': 'browser_profile_website',
            'browser': 'Google Chrome',
            'profile': 'Default',
            'url': 'https://github.com/MudiyamGanesh/aegis',
          },
        },
      );

      // 4. Reorder: put res2 first, then res1
      final reorderedResources = [res2, res1];

      // 5. Save to backend
      final savedWs = await repo.updateWorkspace(
        ws.id,
        'Integration Test Pipeline Updated',
        'Updated description after reordering',
        reorderedResources,
      );

      // 6. Verify saved workspace
      expect(savedWs.name, 'Integration Test Pipeline Updated');
      expect(savedWs.description, 'Updated description after reordering');

      // Fetch fresh from backend
      final fetchedWs = await repo.getWorkspace(ws.id);
      expect(fetchedWs.resources.length, 2);

      // Verify order is strictly preserved
      expect(fetchedWs.resources[0].name, 'Chrome (Docs Profile)');
      expect(fetchedWs.resources[0].config['context']['context_type'], 'browser_profile_website');
      expect(fetchedWs.resources[0].config['context']['profile'], 'Default');
      expect(fetchedWs.resources[0].config['context']['url'], 'https://github.com/MudiyamGanesh/aegis');

      expect(fetchedWs.resources[1].name, 'VS Code (Backend Folder)');
      expect(fetchedWs.resources[1].config['context']['context_type'], 'file_folder');
      expect(fetchedWs.resources[1].config['context']['path'], r'C:\dev\backend');
      expect(fetchedWs.resources[1].config['context']['is_folder'], true);

      // Clean up test workspace
      await repo.deleteWorkspace(ws.id);
    });

    test('Edit flow: load existing workspace -> preserve resources, contexts, and order -> add VM resource -> save', () async {
      final repo = WorkspaceRepository();

      // 1. Setup existing workspace with initial resource
      final initialWs = await repo.createWorkspace('Existing Workspace To Edit', 'Pre-existing');
      const initialRes = Resource(
        id: 'init-res',
        name: 'Obsidian Vault',
        resourceType: 'application',
        providerType: 'intent',
        desiredState: 'ready',
        retryPolicy: RetryPolicy(maxAttempts: 3, timeoutSeconds: 300.0),
        config: {
          'app_path': 'obsidian.exe',
          'vault_name': 'KnowledgeBase',
          'context': {
            'context_type': 'vault',
            'vault_name': 'KnowledgeBase',
            'path': r'C:\vaults\kb',
          },
        },
      );
      await repo.updateWorkspace(initialWs.id, initialWs.name, initialWs.description, [initialRes]);

      // 2. Load existing workspace (as Edit mode does)
      final loadedWs = await repo.getWorkspace(initialWs.id);
      expect(loadedWs.resources.length, 1);
      expect(loadedWs.resources.first.name, 'Obsidian Vault');
      expect(loadedWs.resources.first.config['context']['vault_name'], 'KnowledgeBase');

      // 3. Edit workspace: add a new VM resource
      const vmRes = Resource(
        id: 'vm-res',
        name: 'Ubuntu VM',
        resourceType: 'application',
        providerType: 'intent',
        desiredState: 'ready',
        retryPolicy: RetryPolicy(maxAttempts: 3, timeoutSeconds: 300.0),
        config: {
          'app_path': 'virtualbox.exe',
          'vm_name': 'dev-box-linux',
          'context': {
            'context_type': 'virtual_machine',
            'vm_name': 'dev-box-linux',
          },
        },
      );

      final editedResources = List<Resource>.from(loadedWs.resources)..add(vmRes);

      // 4. Save edited workspace
      await repo.updateWorkspace(
        initialWs.id,
        'Renamed Edited Workspace',
        'Edited description with VM added',
        editedResources,
      );

      // 5. Verify all resources, contexts, and order are preserved
      final reloadedWs = await repo.getWorkspace(initialWs.id);
      expect(reloadedWs.name, 'Renamed Edited Workspace');
      expect(reloadedWs.description, 'Edited description with VM added');
      expect(reloadedWs.resources.length, 2);

      // Resource 1 preserved
      expect(reloadedWs.resources[0].name, 'Obsidian Vault');
      expect(reloadedWs.resources[0].config['context']['context_type'], 'vault');
      expect(reloadedWs.resources[0].config['context']['vault_name'], 'KnowledgeBase');

      // Resource 2 preserved
      expect(reloadedWs.resources[1].name, 'Ubuntu VM');
      expect(reloadedWs.resources[1].config['context']['context_type'], 'virtual_machine');
      expect(reloadedWs.resources[1].config['context']['vm_name'], 'dev-box-linux');

      // Clean up
      await repo.deleteWorkspace(initialWs.id);
    });
  });
}
