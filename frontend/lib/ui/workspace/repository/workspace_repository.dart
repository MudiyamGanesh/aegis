import 'dart:convert';
import 'package:http/http.dart' as http;

import '../models/workspace_models.dart';

class WorkspaceRepository {
  final String _baseUrl = 'http://127.0.0.1:8000';

  Future<List<Workspace>> getWorkspaces() async {
    try {
      final response = await http.get(Uri.parse('$_baseUrl/workspaces'));
      
      if (response.statusCode == 200) {
        final List<dynamic> data = json.decode(response.body);
        return data.map((json) => Workspace.fromJson(json)).toList();
      } else {
        throw Exception('Failed to load workspaces. Status code: ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('Failed to connect to backend: $e');
    }
  }

  Future<Workspace> getWorkspace(String id) async {
    try {
      final response = await http.get(Uri.parse('$_baseUrl/workspaces/$id'));
      
      if (response.statusCode == 200) {
        final Map<String, dynamic> data = json.decode(response.body);
        return Workspace.fromJson(data);
      } else {
        throw Exception('Failed to load workspace. Status code: ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('Failed to connect to backend: $e');
    }
  }

  Future<Workspace> createWorkspace(String name, String description) async {
    try {
      final response = await http.post(
        Uri.parse('$_baseUrl/workspaces'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode({
          'name': name,
          'description': description,
        }),
      );
      
      if (response.statusCode == 200) {
        final Map<String, dynamic> data = json.decode(response.body);
        return Workspace.fromJson(data);
      } else {
        throw Exception('Failed to create workspace. Status code: ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('Failed to connect to backend: $e');
    }
  }

  Future<Workspace> updateWorkspace(String id, String name, String description) async {
    try {
      final response = await http.put(
        Uri.parse('$_baseUrl/workspaces/$id'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode({
          'name': name,
          'description': description,
        }),
      );
      
      if (response.statusCode == 200) {
        final Map<String, dynamic> data = json.decode(response.body);
        return Workspace.fromJson(data);
      } else {
        throw Exception('Failed to update workspace. Status code: ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('Failed to connect to backend: $e');
    }
  }

  Future<void> deleteWorkspace(String id) async {
    try {
      final response = await http.delete(
        Uri.parse('$_baseUrl/workspaces/$id'),
      );
      
      if (response.statusCode != 200 && response.statusCode != 204) {
        throw Exception('Failed to delete workspace. Status code: ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('Failed to connect to backend: $e');
    }
  }

  Future<Resource> addResource(String workspaceId, String name, String resourceType, String providerType, String desiredState) async {
    try {
      final response = await http.post(
        Uri.parse('$_baseUrl/workspaces/$workspaceId/resources'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode({
          'name': name,
          'resource_type': resourceType,
          'provider_type': providerType,
          'desired_state': desiredState,
        }),
      );
      
      if (response.statusCode == 200) {
        final Map<String, dynamic> data = json.decode(response.body);
        return Resource.fromJson(data);
      } else {
        throw Exception('Failed to add resource. Status code: ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('Failed to connect to backend: $e');
    }
  }

  Future<Resource> updateResource(String workspaceId, String resourceId, String name, String resourceType, String providerType, String desiredState) async {
    try {
      final response = await http.put(
        Uri.parse('$_baseUrl/workspaces/$workspaceId/resources/$resourceId'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode({
          'name': name,
          'resource_type': resourceType,
          'provider_type': providerType,
          'desired_state': desiredState,
        }),
      );
      
      if (response.statusCode == 200) {
        final Map<String, dynamic> data = json.decode(response.body);
        return Resource.fromJson(data);
      } else {
        throw Exception('Failed to update resource. Status code: ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('Failed to connect to backend: $e');
    }
  }
}
