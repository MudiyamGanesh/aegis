import '../../../core/native_engine.dart';
import '../models/workspace_models.dart';

class WorkspaceRepository {
  static String backendBaseUrl = 'local://native';
  static final List<String> recentWorkspaceIds = [];

  final AegisNativeEngine _engine = AegisNativeEngine.instance;

  void recordRecentWorkspace(String workspaceId) {
    recentWorkspaceIds.remove(workspaceId);
    recentWorkspaceIds.insert(0, workspaceId);
    if (recentWorkspaceIds.length > 5) {
      recentWorkspaceIds.removeRange(5, recentWorkspaceIds.length);
    }
  }

  Future<Map<String, dynamic>> getHealth() async {
    return {'status': 'ok', 'app_name': 'Aegis', 'app_version': '1.0.0'};
  }

  Future<Map<String, dynamic>> getDiagnostics() async {
    final workspaces = await _engine.listWorkspaces();
    return {
      'status': 'ok',
      'app_name': 'Aegis',
      'app_version': '1.0.0',
      'workspace_count': workspaces.length,
      'workspace_storage_dir': _engine.storageDir.path,
      'recent_logs': <String>[],
    };
  }

  Future<List<Workspace>> getWorkspaces() => _engine.listWorkspaces();

  Future<Workspace> getWorkspace(String id) => _engine.getWorkspace(id);

  Future<Workspace> createWorkspace(String name, String description) =>
      _engine.createWorkspace(name, description);

  Future<Workspace> updateWorkspace(
    String id,
    String name,
    String description, [
    List<Resource>? resources,
  ]) =>
      _engine.updateWorkspace(id, name, description, resources);

  Future<void> deleteWorkspace(String id) => _engine.deleteWorkspace(id);

  Future<Workspace> togglePinWorkspace(String id) => _engine.togglePinWorkspace(id);

  Future<Resource> addResource(
    String workspaceId,
    String name,
    String resourceType,
    String providerType,
    String desiredState,
    Map<String, dynamic> config,
  ) =>
      _engine.addResource(workspaceId, name, resourceType, providerType, desiredState, config);

  Future<Resource> updateResource(
    String workspaceId,
    String resourceId,
    String name,
    String resourceType,
    String providerType,
    String desiredState,
    Map<String, dynamic> config,
  ) =>
      _engine.updateResource(
        workspaceId,
        resourceId,
        name,
        resourceType,
        providerType,
        desiredState,
        config,
      );

  Future<Map<String, dynamic>> executeWorkspace(
    String workspaceId, {
    void Function(Map<String, dynamic> event)? onEvent,
    Future<String> Function(Map<String, dynamic> healthInfo)? onHealthGate,
  }) =>
      _engine.executeWorkspace(workspaceId, onEvent: onEvent, onHealthGate: onHealthGate);

  Future<List<Map<String, dynamic>>> getRegisteredApps() => _engine.discoverApps();

  Future<List<Map<String, dynamic>>> getCapableApps(
    String targetType,
    String capability, {
    String? targetPath,
  }) async {
    final apps = await _engine.discoverApps();
    if (capability == 'website' || targetType == 'website') {
      return apps.where((a) => a['architecture'] == 'BROWSER_PROFILE').toList();
    }
    return apps;
  }

  Future<List<Map<String, dynamic>>> discoverApps() => _engine.discoverApps();

  Future<Map<String, dynamic>> registerApp(String name, String executablePath) =>
      _engine.registerApp(name, executablePath);

  Future<Map<String, dynamic>> getBrowsers() => _engine.getBrowsers();
}
