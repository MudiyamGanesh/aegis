import 'dart:async';

import '../models/workspace_models.dart';

class WorkspaceRepository {
  // Temporary mock data isolated for Phase 1 Step 1
  final List<Workspace> _mockWorkspaces = [
    const Workspace(
      id: 'demo-1',
      name: 'Demo Workspace',
      description: 'The initial vertical slice demo workspace',
      resourceCount: 4,
    ),
    const Workspace(
      id: 'dev-2',
      name: 'Development Environment',
      description: 'Local development services and databases',
      resourceCount: 7,
    ),
  ];

  // Simulating network delay
  Future<List<Workspace>> getWorkspaces() async {
    await Future.delayed(const Duration(milliseconds: 500));
    // To test empty state, return an empty list here:
    // return [];
    return _mockWorkspaces;
  }
}
