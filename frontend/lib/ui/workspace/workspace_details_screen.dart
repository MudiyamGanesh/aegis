import 'package:flutter/material.dart';

import '../../core/theme.dart';
import 'models/workspace_models.dart';
import 'repository/workspace_repository.dart';
import 'resource_builder_screen.dart';
import 'workspace_editor_screen.dart';
import '../window/aegis_window_frame.dart';
import '../window/aegis_window_service.dart';

class WorkspaceDetailsScreen extends StatefulWidget {
  final String workspaceId;

  const WorkspaceDetailsScreen({
    super.key,
    required this.workspaceId,
  });

  @override
  State<WorkspaceDetailsScreen> createState() => _WorkspaceDetailsScreenState();
}

class _WorkspaceDetailsScreenState extends State<WorkspaceDetailsScreen> {
  final WorkspaceRepository _repository = WorkspaceRepository();
  Workspace? _workspace;
  bool _isLoading = true;
  bool _hasError = false;

  @override
  void initState() {
    super.initState();
    _loadWorkspace();
  }

  Future<void> _loadWorkspace() async {
    setState(() {
      _isLoading = true;
      _hasError = false;
    });

    try {
      final workspace = await _repository.getWorkspace(widget.workspaceId);
      setState(() {
        _workspace = workspace;
        _isLoading = false;
      });
    } catch (e) {
      setState(() {
        _isLoading = false;
        _hasError = true;
      });
    }
  }

  Future<void> _handleEditWorkspace() async {
    if (_workspace == null) return;
    await AegisWindowService.instance.openManagementRoute(
      context,
      WorkspaceEditorScreen(workspace: _workspace),
    );
    if (mounted) {
      _loadWorkspace();
    }
  }

  Future<void> _handleAddResource() async {
    await _handleEditWorkspace();
  }

  @override
  Widget build(BuildContext context) {
    return AegisWindowFrame(
      title: 'Workspace',
      child: PopScope(
        canPop: false,
        onPopInvokedWithResult: (didPop, result) async {
          if (didPop) return;
          await AegisWindowService.instance.popToLauncher(context);
        },
        child: Scaffold(
          backgroundColor: Colors.transparent,
          body: SafeArea(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                _buildTopArea(),
              if (_isLoading)
                const Expanded(child: Center(child: CircularProgressIndicator()))
              else if (_hasError)
                Expanded(child: _buildErrorState())
              else
                Expanded(child: _buildContent()),
            ],
          ),
        ),
      ),
    ));
  }

  Widget _buildTopArea() {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 24.0, vertical: 16.0),
      child: Row(
        children: [
          IconButton(
            icon: const Icon(Icons.arrow_back, color: AegisTheme.textSecondary),
            onPressed: () => AegisWindowService.instance.popToLauncher(context),
            splashRadius: 24,
            padding: EdgeInsets.zero,
            constraints: const BoxConstraints(),
          ),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (_workspace != null) ...[
                  Text(
                    _workspace!.name,
                    style: const TextStyle(
                      fontSize: 20,
                      fontWeight: FontWeight.bold,
                      color: AegisTheme.textPrimary,
                    ),
                  ),
                  if (_workspace!.description.isNotEmpty) ...[
                    const SizedBox(height: 4),
                    Text(
                      _workspace!.description,
                      style: const TextStyle(
                        fontSize: 14,
                        color: AegisTheme.textSecondary,
                      ),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ]
                ] else
                  const Text(
                    'Loading...',
                    style: TextStyle(
                      fontSize: 20,
                      fontWeight: FontWeight.bold,
                      color: AegisTheme.textPrimary,
                    ),
                  ),
              ],
            ),
          ),
          if (_workspace != null) ...[
            TextButton.icon(
              onPressed: _handleEditWorkspace,
              icon: const Icon(Icons.edit_outlined, size: 16),
              label: const Text('Edit'),
              style: TextButton.styleFrom(
                foregroundColor: AegisTheme.textSecondary,
              ),
            ),
            const SizedBox(width: 8),
            TextButton.icon(
              onPressed: _handleAddResource,
              icon: const Icon(Icons.add, size: 18),
              label: const Text('Add Resource'),
              style: TextButton.styleFrom(
                foregroundColor: AegisTheme.aegisBlue,
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildErrorState() {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(Icons.error_outline, size: 48, color: AegisTheme.textSecondary),
          const SizedBox(height: 16),
          const Text(
            'Failed to load workspace',
            style: TextStyle(
              color: AegisTheme.textPrimary,
              fontSize: 16,
              fontWeight: FontWeight.w500,
            ),
          ),
          const SizedBox(height: 24),
          OutlinedButton.icon(
            onPressed: _loadWorkspace,
            icon: const Icon(Icons.refresh, size: 16),
            label: const Text('Retry'),
            style: OutlinedButton.styleFrom(
              foregroundColor: AegisTheme.textPrimary,
              side: const BorderSide(color: AegisTheme.textSecondary),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildContent() {
    final resources = _workspace!.resources;

    if (resources.isEmpty) {
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(Icons.layers_clear, size: 48, color: AegisTheme.textSecondary.withValues(alpha: 0.5)),
            const SizedBox(height: 16),
            const Text(
              'No resources configured',
              style: TextStyle(
                color: AegisTheme.textPrimary,
                fontSize: 16,
                fontWeight: FontWeight.w500,
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'This workspace is currently empty.',
              style: TextStyle(
                color: AegisTheme.textSecondary,
                fontSize: 14,
              ),
            ),
            const SizedBox(height: 24),
            TextButton(
              onPressed: _handleAddResource,
              style: TextButton.styleFrom(
                foregroundColor: AegisTheme.aegisBlue,
              ),
              child: const Text('+ Add Resource'),
            ),
          ],
        ),
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(24, 24, 24, 16),
          child: Row(
            children: [
              Text(
                'RESOURCES',
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.bold,
                  letterSpacing: 1.2,
                  color: AegisTheme.textSecondary,
                ),
              ),
              const Spacer(),
              Text(
                '${resources.length} item${resources.length == 1 ? '' : 's'}',
                style: TextStyle(
                  fontSize: 12,
                  color: AegisTheme.textSecondary,
                ),
              ),
            ],
          ),
        ),
        Expanded(
          child: ListView.separated(
            padding: EdgeInsets.zero,
            itemCount: resources.length,
            separatorBuilder: (context, index) => const Divider(indent: 24, endIndent: 24),
            itemBuilder: (context, index) {
              final resource = resources[index];
              return Padding(
                padding: const EdgeInsets.symmetric(horizontal: 24.0, vertical: 16.0),
                child: Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(
                        color: AegisTheme.surface,
                        borderRadius: BorderRadius.circular(8),
                        border: Border.all(color: Colors.white10),
                      ),
                      child: Icon(
                        Icons.widgets_outlined,
                        color: AegisTheme.aegisBlue,
                        size: 24,
                      ),
                    ),
                    const SizedBox(width: 16),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            resource.name,
                            style: const TextStyle(
                              fontSize: 16,
                              fontWeight: FontWeight.w500,
                              color: AegisTheme.textPrimary,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Row(
                            children: [
                              Text(
                                'Type: ${resource.resourceType}',
                                style: const TextStyle(
                                  fontSize: 12,
                                  color: AegisTheme.textSecondary,
                                ),
                              ),
                              const SizedBox(width: 12),
                              Text(
                                'State: ${resource.desiredState}',
                                style: const TextStyle(
                                  fontSize: 12,
                                  color: AegisTheme.textSecondary,
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                    IconButton(
                      icon: const Icon(Icons.edit, color: AegisTheme.textSecondary, size: 20),
                      onPressed: () async {
                        final result = await Navigator.of(context).push(
                          MaterialPageRoute(
                            builder: (context) => ResourceBuilderScreen(
                              workspaceId: widget.workspaceId,
                              resource: resource,
                            ),
                          ),
                        );
                        if (result == true) {
                          _loadWorkspace();
                        }
                      },
                      splashRadius: 24,
                    ),
                  ],
                ),
              );
            },
          ),
        ),
      ],
    );
  }
}
