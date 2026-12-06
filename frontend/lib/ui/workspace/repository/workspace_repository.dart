import 'dart:convert';
import 'package:http/http.dart' as http;

import '../models/workspace_models.dart';

class WorkspaceRepository {
  static String backendBaseUrl = 'http://127.0.0.1:8000';
  static final List<String> recentWorkspaceIds = [];

  String get _baseUrl => backendBaseUrl;

  String webSocketEventsUrl(String workspaceId) {
    final uri = Uri.parse(_baseUrl);
    final wsScheme = uri.scheme == 'https' ? 'wss' : 'ws';
    return '$wsScheme://${uri.authority}/workspaces/$workspaceId/events';
  }

  void recordRecentWorkspace(String workspaceId) {
    recentWorkspaceIds.remove(workspaceId);
    recentWorkspaceIds.insert(0, workspaceId);
    if (recentWorkspaceIds.length > 5) {
      recentWorkspaceIds.removeRange(5, recentWorkspaceIds.length);
    }
  }

  Future<Map<String, dynamic>> getHealth() async {
    final response = await http.get(Uri.parse('$_baseUrl/health')).timeout(
      const Duration(seconds: 3),
    );
    if (response.statusCode == 200) {
      return json.decode(response.body) as Map<String, dynamic>;
    }
    throw Exception('Health check failed: ${response.statusCode}');
  }

  Future<Map<String, dynamic>> getDiagnostics() async {
    final response = await http.get(Uri.parse('$_baseUrl/diagnostics')).timeout(
      const Duration(seconds: 5),
    );
    if (response.statusCode == 200) {
      return json.decode(response.body) as Map<String, dynamic>;
    }
    throw Exception('Diagnostics failed: ${response.statusCode}');
  }

  String _extractErrorMessage(http.Response response, String defaultMessage) {
    try {
      final Map<String, dynamic> data = json.decode(response.body);
      if (data.containsKey('detail')) {
        return data['detail'].toString();
      }
    } catch (_) {}
    return '$defaultMessage. Status code: ${response.statusCode}';
  }

  Future<List<Workspace>> getWorkspaces() async {
    try {
      final response = await http
          .get(Uri.parse('$_baseUrl/workspaces'))
          .timeout(const Duration(seconds: 10));
      
      if (response.statusCode == 200) {
        final List<dynamic> data = json.decode(response.body);
        return data.map((json) => Workspace.fromJson(json)).toList();
      } else {
        throw Exception(_extractErrorMessage(response, 'Failed to load workspaces'));
      }
    } catch (e) {
      if (e is Exception && !e.toString().contains('Failed to connect to backend')) {
        rethrow;
      }
      throw Exception('Failed to connect to backend: $e');
    }
  }

  Future<Workspace> getWorkspace(String id) async {
    try {
      final response = await http
          .get(Uri.parse('$_baseUrl/workspaces/$id'))
          .timeout(const Duration(seconds: 10));
      
      if (response.statusCode == 200) {
        final Map<String, dynamic> data = json.decode(response.body);
        return Workspace.fromJson(data);
      } else {
        throw Exception(_extractErrorMessage(response, 'Failed to load workspace'));
      }
    } catch (e) {
      if (e is Exception && !e.toString().contains('Failed to connect to backend')) {
        rethrow;
      }
      throw Exception('Failed to connect to backend: $e');
    }
  }

  Future<Workspace> createWorkspace(String name, String description) async {
    try {
      final response = await http
          .post(
            Uri.parse('$_baseUrl/workspaces'),
            headers: {'Content-Type': 'application/json'},
            body: json.encode({
              'name': name,
              'description': description,
            }),
          )
          .timeout(const Duration(seconds: 10));
      
      if (response.statusCode == 200) {
        final Map<String, dynamic> data = json.decode(response.body);
        return Workspace.fromJson(data);
      } else {
        throw Exception(_extractErrorMessage(response, 'Failed to create workspace'));
      }
    } catch (e) {
      if (e is Exception && !e.toString().contains('Failed to connect to backend')) {
        rethrow;
      }
      throw Exception('Failed to connect to backend: $e');
    }
  }

  Future<Workspace> updateWorkspace(String id, String name, String description, [List<Resource>? resources]) async {
    try {
      final Map<String, dynamic> body = {
        'name': name,
        'description': description,
      };
      
      if (resources != null) {
        body['resources'] = resources.map((r) => {
          'id': r.id,
          'name': r.name,
          'resource_type': r.resourceType,
          'provider_type': r.providerType,
          'desired_state': r.desiredState,
          'config': r.config,
        }).toList();
      }

      final response = await http
          .put(
            Uri.parse('$_baseUrl/workspaces/$id'),
            headers: {'Content-Type': 'application/json'},
            body: json.encode(body),
          )
          .timeout(const Duration(seconds: 10));
      
      if (response.statusCode == 200) {
        final Map<String, dynamic> data = json.decode(response.body);
        return Workspace.fromJson(data);
      } else {
        throw Exception(_extractErrorMessage(response, 'Failed to update workspace'));
      }
    } catch (e) {
      if (e is Exception && !e.toString().contains('Failed to connect to backend')) {
        rethrow;
      }
      throw Exception('Failed to connect to backend: $e');
    }
  }

  Future<void> deleteWorkspace(String id) async {
    try {
      final response = await http
          .delete(Uri.parse('$_baseUrl/workspaces/$id'))
          .timeout(const Duration(seconds: 10));
      
      if (response.statusCode != 200 && response.statusCode != 204) {
        throw Exception(_extractErrorMessage(response, 'Failed to delete workspace'));
      }
    } catch (e) {
      if (e is Exception && !e.toString().contains('Failed to connect to backend')) {
        rethrow;
      }
      throw Exception('Failed to connect to backend: $e');
    }
  }

  Future<Resource> addResource(String workspaceId, String name, String resourceType, String providerType, String desiredState, Map<String, dynamic> config) async {
    try {
      final response = await http.post(
        Uri.parse('$_baseUrl/workspaces/$workspaceId/resources'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode({
          'name': name,
          'resource_type': resourceType,
          'provider_type': providerType,
          'desired_state': desiredState,
          'config': config,
        }),
      );
      
      if (response.statusCode == 200) {
        final Map<String, dynamic> data = json.decode(response.body);
        return Resource.fromJson(data);
      } else {
        throw Exception(_extractErrorMessage(response, 'Failed to add resource'));
      }
    } catch (e) {
      if (e is Exception && !e.toString().contains('Failed to connect to backend')) {
        rethrow;
      }
      throw Exception('Failed to connect to backend: $e');
    }
  }

  Future<Resource> updateResource(String workspaceId, String resourceId, String name, String resourceType, String providerType, String desiredState, Map<String, dynamic> config) async {
    try {
      final response = await http.put(
        Uri.parse('$_baseUrl/workspaces/$workspaceId/resources/$resourceId'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode({
          'name': name,
          'resource_type': resourceType,
          'provider_type': providerType,
          'desired_state': desiredState,
          'config': config,
        }),
      );
      
      if (response.statusCode == 200) {
        final Map<String, dynamic> data = json.decode(response.body);
        return Resource.fromJson(data);
      } else {
        throw Exception(_extractErrorMessage(response, 'Failed to update resource'));
      }
    } catch (e) {
      if (e is Exception && !e.toString().contains('Failed to connect to backend')) {
        rethrow;
      }
      throw Exception('Failed to connect to backend: $e');
    }
  }

  Future<Map<String, dynamic>> executeWorkspace(String workspaceId) async {
    try {
      final response = await http
          .post(
            Uri.parse('$_baseUrl/workspaces/$workspaceId/execute'),
          )
          .timeout(const Duration(seconds: 90));
      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception(_extractErrorMessage(response, 'Failed to execute workspace'));
      }
    } catch (e) {
      if (e is Exception && !e.toString().contains('Failed to connect to backend')) {
        rethrow;
      }
      throw Exception('Failed to connect to backend: $e');
    }
  }

  Future<List<Map<String, dynamic>>> getRegisteredApps() async {
    try {
      final response = await http.get(Uri.parse('$_baseUrl/registry/apps'));
      if (response.statusCode == 200) {
        return List<Map<String, dynamic>>.from(json.decode(response.body));
      }
      return [];
    } catch (e) {
      return [];
    }
  }

  Future<List<Map<String, dynamic>>> getCapableApps(String targetType, String capability, {String? targetPath}) async {
    try {
      String url = '$_baseUrl/registry/apps/capable?target_type=$targetType&capability=$capability';
      if (targetPath != null && targetPath.isNotEmpty) {
        url += '&target_path=${Uri.encodeQueryComponent(targetPath)}';
      }
      final response = await http.get(Uri.parse(url));
      if (response.statusCode == 200) {
        return List<Map<String, dynamic>>.from(json.decode(response.body));
      }
      return [];
    } catch (e) {
      return [];
    }
  }

  Future<List<Map<String, dynamic>>> discoverApps() async {
    try {
      final response = await http.get(Uri.parse('$_baseUrl/registry/apps/discover'));
      if (response.statusCode == 200) {
        return List<Map<String, dynamic>>.from(json.decode(response.body));
      }
      return [];
    } catch (e) {
      return [];
    }
  }

  Future<Map<String, dynamic>> registerApp(String name, String executablePath) async {
    try {
      // Create a basic ID from name
      final id = name.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]'), '-');
      final response = await http.post(
        Uri.parse('$_baseUrl/registry/apps'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode({
          'id': id,
          'display_name': name,
          'executable_path': executablePath,
          'source': 'manual',
        }),
      );
      if (response.statusCode == 200) {
        return json.decode(response.body);
      }
      throw Exception(_extractErrorMessage(response, 'Failed to register application'));
    } catch (e) {
      if (e is Exception && !e.toString().contains('Failed to connect to backend')) {
        rethrow;
      }
      throw Exception('Failed to connect to backend: $e');
    }
  }

  Future<Map<String, dynamic>> getBrowsers() async {
    try {
      final response = await http.get(Uri.parse('$_baseUrl/registry/apps/browsers'));
      if (response.statusCode == 200) {
        return json.decode(response.body);
      }
      return {'browsers': [], 'default_browser': ''};
    } catch (e) {
      return {'browsers': [], 'default_browser': ''};
    }
  }
}
