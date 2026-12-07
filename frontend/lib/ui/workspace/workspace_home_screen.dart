import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../../core/theme.dart';
import 'models/workspace_models.dart';
import 'repository/workspace_repository.dart';
import 'workspace_editor_screen.dart';
import 'workspace_execution_screen.dart';
import '../window/aegis_window_frame.dart';
import '../window/aegis_window_service.dart';

class WorkspaceHomeScreen extends StatefulWidget {
  const WorkspaceHomeScreen({super.key});

  @override
  State<WorkspaceHomeScreen> createState() => _WorkspaceHomeScreenState();
}

class _WorkspaceHomeScreenState extends State<WorkspaceHomeScreen> {
  final WorkspaceRepository _repository = WorkspaceRepository();
  List<Workspace> _workspaces = [];
  bool _isLoading = true;
  bool _hasError = false;
  String _loadingLabel = 'Starting Aegis...';

  @override
  void initState() {
    super.initState();
    _loadWorkspaces();
  }

  Future<void> _loadWorkspaces() async {
    setState(() {
      _isLoading = true;
      _hasError = false;
      _loadingLabel = 'Loading workspaces...';
    });

    try {
      final workspaces = await _repository.getWorkspaces();
      if (!mounted) return;
      setState(() {
        _workspaces = workspaces;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _hasError = true;
      });
      _showSnackbar('Failed to load workspaces');
    }
  }

  void _showSnackbar(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message)),
    );
  }

  Future<void> _handleCreateWorkspace() async {
    final result = await AegisWindowService.instance.openManagementRoute(
      context,
      const WorkspaceEditorScreen(),
    );
    
    if (result is Workspace) {
      if (!mounted) return;
      _loadWorkspaces();
    } else if (mounted) {
      _loadWorkspaces();
    }
  }

  Future<void> _handleLaunch(Workspace workspace) async {
    await AegisWindowService.instance.openExecutionRoute(
      context,
      WorkspaceExecutionScreen(workspace: workspace),
    );
    if (mounted) {
      _loadWorkspaces();
    }
  }

  Future<void> _handleTogglePin(Workspace workspace) async {
    try {
      await _repository.togglePinWorkspace(workspace.id);
      if (mounted) _loadWorkspaces();
    } catch (e) {
      if (mounted) _showSnackbar('Failed to update pin');
    }
  }

  Future<void> _handleEdit(Workspace workspace) async {
    try {
      final fullWorkspace = await _repository.getWorkspace(workspace.id);
      if (!mounted) return;
      await AegisWindowService.instance.openManagementRoute(
        context,
        WorkspaceEditorScreen(workspace: fullWorkspace),
      );
      if (mounted) {
        _loadWorkspaces();
      }
    } catch (e) {
      if (mounted) {
        _showSnackbar('Failed to load workspace for editing');
      }
    }
  }

  Future<void> _handleDelete(Workspace workspace) async {
    bool isDeleting = false;
    String? errorText;

    await showDialog(
      context: context,
      barrierDismissible: false,
      builder: (context) {
        return StatefulBuilder(
          builder: (context, setDialogState) {
            return AlertDialog(
              backgroundColor: AegisTheme.surface,
              title: Text(
                'Delete Workspace',
                style: GoogleFonts.lexend(
                  color: AegisTheme.textPrimary,
                  fontWeight: FontWeight.w600,
                ),
              ),
              content: SizedBox(
                width: 400,
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (errorText != null) ...[
                      Text(
                        errorText!,
                        style: const TextStyle(color: Colors.redAccent, fontSize: 14),
                      ),
                      const SizedBox(height: 16),
                    ],
                    Text(
                      'Are you sure you want to delete "${workspace.name}"?',
                      style: const TextStyle(
                        color: AegisTheme.textPrimary,
                        fontSize: 16,
                      ),
                    ),
                    const SizedBox(height: 8),
                    const Text(
                      'This action will permanently remove the saved workspace and cannot be undone.',
                      style: TextStyle(
                        color: AegisTheme.textSecondary,
                        fontSize: 14,
                      ),
                    ),
                  ],
                ),
              ),
              actions: [
                TextButton(
                  onPressed: isDeleting ? null : () => Navigator.of(context).pop(),
                  style: TextButton.styleFrom(
                    foregroundColor: AegisTheme.textSecondary,
                  ),
                  child: const Text('Cancel'),
                ),
                TextButton(
                  onPressed: isDeleting
                      ? null
                      : () async {
                          setDialogState(() {
                            isDeleting = true;
                            errorText = null;
                          });
                          
                          try {
                            await _repository.deleteWorkspace(workspace.id);
                            if (context.mounted) {
                              Navigator.of(context).pop(true);
                            }
                          } catch (e) {
                            setDialogState(() {
                              isDeleting = false;
                              errorText = 'Failed to delete workspace';
                            });
                          }
                        },
                  style: TextButton.styleFrom(
                    foregroundColor: Colors.redAccent,
                  ),
                  child: isDeleting
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            valueColor: AlwaysStoppedAnimation<Color>(Colors.redAccent),
                          ),
                        )
                      : const Text('Delete', style: TextStyle(fontWeight: FontWeight.bold)),
                ),
              ],
            );
          },
        );
      },
    ).then((deleted) {
      if (deleted == true) {
        _loadWorkspaces();
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: AegisWindowService.instance,
      builder: (context, _) {
        if (AegisWindowService.instance.isExecutionMode) {
          return const SizedBox.shrink();
        }
        return AegisWindowFrame(
      isLauncher: true,
      child: Scaffold(
        backgroundColor: Colors.transparent,
        body: Center(
          child: SizedBox(
            width: 380,
            child: Stack(
              children: [
                Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    if (_isLoading)
                      Expanded(
                        child: Center(
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const CircularProgressIndicator(
                                strokeWidth: 2.5,
                                valueColor: AlwaysStoppedAnimation<Color>(AegisTheme.aegisBlue),
                              ),
                              const SizedBox(height: 14),
                              Text(
                                _loadingLabel,
                                style: const TextStyle(
                                  color: AegisTheme.textSecondary,
                                  fontSize: 13,
                                ),
                              ),
                            ],
                          ),
                        ),
                      )
                    else if (_hasError)
                      Expanded(child: _buildErrorState())
                    else if (_workspaces.isEmpty)
                      Expanded(child: _buildEmptyState())
                    else
                      Expanded(child: _buildWorkspaceList()),
                  ],
                ),
                if (!_isLoading && !_hasError)
                  Positioned(
                    bottom: 16,
                    right: 16,
                    child: _buildFloatingActionButton(),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
      },
    );
  }

  Widget _buildFloatingActionButton() {
    return Material(
      color: AegisTheme.surface,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(8),
        side: const BorderSide(color: Colors.white10),
      ),
      elevation: 3,
      child: InkWell(
        onTap: _handleCreateWorkspace,
        borderRadius: BorderRadius.circular(8),
        child: const Padding(
          padding: EdgeInsets.symmetric(horizontal: 14.0, vertical: 9.0),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.add, size: 16, color: AegisTheme.aegisBlue),
              SizedBox(width: 6),
              Text(
                'New Workspace',
                style: TextStyle(
                  color: AegisTheme.aegisBlue,
                  fontWeight: FontWeight.w600,
                  fontSize: 13,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildErrorState() {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(Icons.cloud_off, size: 40, color: AegisTheme.textSecondary),
          const SizedBox(height: 12),
          const Text(
            'Unable to connect',
            style: TextStyle(
              color: AegisTheme.textPrimary,
              fontSize: 15,
              fontWeight: FontWeight.w500,
            ),
          ),
          const SizedBox(height: 6),
          const Text(
            'Could not reach the Aegis backend.',
            style: TextStyle(
              color: AegisTheme.textSecondary,
              fontSize: 13,
            ),
          ),
          const SizedBox(height: 16),
          OutlinedButton.icon(
            onPressed: _loadWorkspaces,
            icon: const Icon(Icons.refresh, size: 14),
            label: const Text('Retry'),
            style: OutlinedButton.styleFrom(
              foregroundColor: AegisTheme.textPrimary,
              side: const BorderSide(color: AegisTheme.textSecondary),
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildEmptyState() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.only(bottom: 16.0),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(Icons.workspaces_outline, size: 40, color: AegisTheme.textSecondary),
            const SizedBox(height: 12),
            const Text(
              'No workspaces yet',
              style: TextStyle(
                color: AegisTheme.textPrimary,
                fontSize: 15,
                fontWeight: FontWeight.w500,
              ),
            ),
            const SizedBox(height: 6),
            const Text(
              'Create your first workspace to get started.',
              style: TextStyle(
                color: AegisTheme.textSecondary,
                fontSize: 13,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildWorkspaceList() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 10),
          child: Text(
            'WORKSPACES',
            style: TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.bold,
              letterSpacing: 1.2,
              color: AegisTheme.textSecondary,
            ),
          ),
        ),
        Expanded(
          child: ScrollConfiguration(
            behavior: ScrollConfiguration.of(context).copyWith(scrollbars: false),
            child: ListView.separated(
              padding: const EdgeInsets.only(bottom: 64),
              itemCount: _workspaces.length,
              separatorBuilder: (context, index) => const Divider(indent: 20, endIndent: 20),
              itemBuilder: (context, index) {
                return _buildWorkspaceRow(_workspaces[index]);
              },
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildWorkspaceRow(Workspace workspace) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 20.0, vertical: 14.0),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    if (workspace.isPinned) ...[
                      const Icon(Icons.push_pin, size: 13, color: AegisTheme.aegisBlue),
                      const SizedBox(width: 6),
                    ],
                    Expanded(
                      child: Text(
                        workspace.name,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontSize: 15,
                          fontWeight: FontWeight.w500,
                          color: AegisTheme.textPrimary,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 4),
                Text(
                  workspace.description,
                  style: const TextStyle(
                    fontSize: 14,
                    color: AegisTheme.textSecondary,
                  ),
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                ),
                const SizedBox(height: 8),
                Text(
                  '${workspace.resourceCount} resource${workspace.resourceCount == 1 ? '' : 's'}',
                  style: const TextStyle(
                    fontSize: 12,
                    color: AegisTheme.textSecondary,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 16),
          Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              PopupMenuButton<String>(
                icon: const Icon(Icons.more_vert, size: 20, color: AegisTheme.textSecondary),
                splashRadius: 20,
                padding: EdgeInsets.zero,
                onSelected: (value) {
                  if (value == 'pin') {
                    _handleTogglePin(workspace);
                  } else if (value == 'edit') {
                    _handleEdit(workspace);
                  } else if (value == 'delete') {
                    _handleDelete(workspace);
                  }
                },
                itemBuilder: (context) => [
                  PopupMenuItem(
                    value: 'pin',
                    child: Row(
                      children: [
                        Icon(
                          workspace.isPinned ? Icons.push_pin_outlined : Icons.push_pin,
                          size: 16,
                        ),
                        const SizedBox(width: 12),
                        Text(workspace.isPinned ? 'Unpin' : 'Pin to Top'),
                      ],
                    ),
                  ),
                  const PopupMenuItem(
                    value: 'edit',
                    child: Row(
                      children: [
                        Icon(Icons.edit, size: 16),
                        SizedBox(width: 12),
                        Text('Edit'),
                      ],
                    ),
                  ),
                  const PopupMenuItem(
                    value: 'delete',
                    child: Row(
                      children: [
                        Icon(Icons.delete, size: 16, color: Colors.redAccent),
                        SizedBox(width: 12),
                        Text('Delete', style: TextStyle(color: Colors.redAccent)),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              OutlinedButton(
                onPressed: () => _handleLaunch(workspace),
                style: OutlinedButton.styleFrom(
                  foregroundColor: AegisTheme.aegisBlue,
                  side: const BorderSide(color: AegisTheme.aegisBlue),
                  padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                  minimumSize: Size.zero,
                  tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                ),
                child: const Text('Launch', style: TextStyle(fontWeight: FontWeight.w500)),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
