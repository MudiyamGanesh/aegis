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
}
