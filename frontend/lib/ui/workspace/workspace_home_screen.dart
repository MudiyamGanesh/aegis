import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:window_manager/window_manager.dart';

import '../../core/theme.dart';
import 'models/workspace_models.dart';
import 'repository/workspace_repository.dart';
import 'workspace_details_screen.dart';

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

  @override
  void initState() {
    super.initState();
    _loadWorkspaces();
  }

  Future<void> _loadWorkspaces() async {
    setState(() {
      _isLoading = true;
      _hasError = false;
    });
    
    try {
      final workspaces = await _repository.getWorkspaces();
      setState(() {
        _workspaces = workspaces;
        _isLoading = false;
      });
    } catch (e) {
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
    final nameController = TextEditingController();
    final descriptionController = TextEditingController();
    final formKey = GlobalKey<FormState>();
    bool isCreating = false;
    String? errorText;

    if (!mounted) return;

    await showDialog(
      context: context,
      barrierDismissible: false,
      builder: (context) {
        return StatefulBuilder(
          builder: (context, setDialogState) {
            return AlertDialog(
              backgroundColor: AegisTheme.surface,
              title: Text(
                'Create Workspace',
                style: GoogleFonts.lexend(
                  color: AegisTheme.textPrimary,
                  fontWeight: FontWeight.w600,
                ),
              ),
              content: Form(
                key: formKey,
                child: SizedBox(
                  width: 400,
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      if (errorText != null) ...[
                        Text(
                          errorText!,
                          style: const TextStyle(color: Colors.redAccent, fontSize: 14),
                        ),
                        const SizedBox(height: 16),
                      ],
                      TextFormField(
                        controller: nameController,
                        style: const TextStyle(color: AegisTheme.textPrimary),
                        decoration: const InputDecoration(
                          labelText: 'Workspace Name',
                          labelStyle: TextStyle(color: AegisTheme.textSecondary),
                          enabledBorder: OutlineInputBorder(
                            borderSide: BorderSide(color: Colors.white24),
                          ),
                          focusedBorder: OutlineInputBorder(
                            borderSide: BorderSide(color: AegisTheme.aegisBlue),
                          ),
                        ),
                        validator: (value) {
                          if (value == null || value.trim().isEmpty) {
                            return 'Workspace name is required';
                          }
                          return null;
                        },
                      ),
                      const SizedBox(height: 16),
                      TextFormField(
                        controller: descriptionController,
                        style: const TextStyle(color: AegisTheme.textPrimary),
                        decoration: const InputDecoration(
                          labelText: 'Description (Optional)',
                          labelStyle: TextStyle(color: AegisTheme.textSecondary),
                          enabledBorder: OutlineInputBorder(
                            borderSide: BorderSide(color: Colors.white24),
                          ),
                          focusedBorder: OutlineInputBorder(
                            borderSide: BorderSide(color: AegisTheme.aegisBlue),
                          ),
                        ),
                        maxLines: 2,
                      ),
                    ],
                  ),
                ),
              ),
              actions: [
                TextButton(
                  onPressed: isCreating ? null : () => Navigator.of(context).pop(),
                  style: TextButton.styleFrom(
                    foregroundColor: AegisTheme.textSecondary,
                  ),
                  child: const Text('Cancel'),
                ),
                TextButton(
                  onPressed: isCreating
                      ? null
                      : () async {
                          if (formKey.currentState!.validate()) {
                            setDialogState(() {
                              isCreating = true;
                              errorText = null;
                            });
                                                        try {
                                final newWorkspace = await _repository.createWorkspace(
                                  nameController.text.trim(),
                                  descriptionController.text.trim(),
                                );
                                if (context.mounted) {
                                  Navigator.of(context).pop(newWorkspace);
                                }
                            } catch (e) {
                              setDialogState(() {
                                isCreating = false;
                                errorText = 'Failed to create workspace';
                              });
                            }
                          }
                        },
                  style: TextButton.styleFrom(
                    foregroundColor: AegisTheme.aegisBlue,
                  ),
                  child: isCreating
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            valueColor: AlwaysStoppedAnimation<Color>(AegisTheme.aegisBlue),
                          ),
                        )
                      : const Text('Create Workspace', style: TextStyle(fontWeight: FontWeight.bold)),
                ),
              ],
            );
          },
        );
      },
    ).then((result) async {
      if (result is Workspace) {
        if (!mounted) return;
        _handleOpenWorkspace(result);
      }
    });
  }

  Future<void> _handleLaunch(Workspace workspace) async {
    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (context) => AlertDialog(
        backgroundColor: AegisTheme.surface,
        content: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const CircularProgressIndicator(valueColor: AlwaysStoppedAnimation<Color>(AegisTheme.aegisBlue)),
            const SizedBox(width: 16),
            Text('Launching ${workspace.name}...', style: const TextStyle(color: AegisTheme.textPrimary)),
          ],
        ),
      ),
    );

    try {
      final result = await _repository.executeWorkspace(workspace.id);
      if (mounted) {
        Navigator.of(context).pop(); // Dismiss loading dialog
        _showExecutionResultDialog(result);
      }
    } catch (e) {
      if (mounted) {
        Navigator.of(context).pop(); // Dismiss loading dialog
        _showSnackbar('Failed to launch: $e');
      }
    }
  }

  void _showExecutionResultDialog(Map<String, dynamic> result) {
    final status = result['status'] as String;
    final isSuccess = status.toLowerCase() == 'success' || status.toLowerCase() == 'ready';
    final resourceResults = result['resource_results'] as Map<String, dynamic>? ?? {};

    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: AegisTheme.surface,
        title: Row(
          children: [
            Icon(
              isSuccess ? Icons.check_circle : Icons.error,
              color: isSuccess ? Colors.green : Colors.redAccent,
            ),
            const SizedBox(width: 8),
            Text(
              'Workspace: ${isSuccess ? "READY" : "FAILED"}',
              style: GoogleFonts.lexend(
                color: AegisTheme.textPrimary,
                fontWeight: FontWeight.w600,
              ),
            ),
          ],
        ),
        content: SizedBox(
          width: 400,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                result['workspace_name'] ?? 'Workspace',
                style: const TextStyle(color: AegisTheme.textSecondary, fontSize: 14),
              ),
              const SizedBox(height: 16),
              const Divider(),
              const SizedBox(height: 8),
              if (resourceResults.isEmpty)
                const Text('No resources executed.', style: TextStyle(color: AegisTheme.textSecondary)),
              ...resourceResults.values.map((res) {
                final resStatus = res['status'] as String;
                final resSuccess = resStatus.toLowerCase() == 'success' || resStatus.toLowerCase() == 'ready';
                final resName = res['resource_name'] ?? 'Unknown Resource';
                final resMsg = res['message'] ?? '';
                return Padding(
                  padding: const EdgeInsets.only(bottom: 12.0),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Icon(
                        resSuccess ? Icons.check : (resStatus.toLowerCase() == 'skipped' ? Icons.skip_next : Icons.close),
                        color: resSuccess ? Colors.green : (resStatus.toLowerCase() == 'skipped' ? Colors.grey : Colors.redAccent),
                        size: 16,
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              resName,
                              style: TextStyle(
                                color: AegisTheme.textPrimary,
                                fontWeight: FontWeight.w500,
                                decoration: resStatus.toLowerCase() == 'skipped' ? TextDecoration.lineThrough : null,
                              ),
                            ),
                            if (resMsg.isNotEmpty) ...[
                              const SizedBox(height: 4),
                              Text(
                                resMsg,
                                style: const TextStyle(color: AegisTheme.textSecondary, fontSize: 12),
                              ),
                            ],
                          ],
                        ),
                      ),
                    ],
                  ),
                );
              }),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            style: TextButton.styleFrom(foregroundColor: AegisTheme.aegisBlue),
            child: const Text('Close'),
          ),
        ],
      ),
    );
  }

  Future<void> _handleOpenWorkspace(Workspace workspace) async {
    await windowManager.setAlwaysOnTop(false);
    await windowManager.setResizable(true);
    await windowManager.maximize();
    
    if (!mounted) return;
    
    await Navigator.of(context).push(
      MaterialPageRoute(
        builder: (context) => WorkspaceDetailsScreen(workspaceId: workspace.id),
      ),
    );
    
    await windowManager.unmaximize();
    await windowManager.setResizable(false);
    await windowManager.setAlwaysOnTop(true);
    
    if (mounted) {
      _loadWorkspaces();
    }
  }

  Future<void> _handleEdit(Workspace workspace) async {
    final nameController = TextEditingController(text: workspace.name);
    final descriptionController = TextEditingController(text: workspace.description);
    final formKey = GlobalKey<FormState>();
    bool isSaving = false;
    String? errorText;

    if (!mounted) return;

    await showDialog(
      context: context,
      barrierDismissible: false,
      builder: (context) {
        return StatefulBuilder(
          builder: (context, setDialogState) {
            return AlertDialog(
              backgroundColor: AegisTheme.surface,
              title: Text(
                'Edit Workspace',
                style: GoogleFonts.lexend(
                  color: AegisTheme.textPrimary,
                  fontWeight: FontWeight.w600,
                ),
              ),
              content: Form(
                key: formKey,
                child: SizedBox(
                  width: 400,
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      if (errorText != null) ...[
                        Text(
                          errorText!,
                          style: const TextStyle(color: Colors.redAccent, fontSize: 14),
                        ),
                        const SizedBox(height: 16),
                      ],
                      TextFormField(
                        controller: nameController,
                        style: const TextStyle(color: AegisTheme.textPrimary),
                        decoration: const InputDecoration(
                          labelText: 'Workspace Name',
                          labelStyle: TextStyle(color: AegisTheme.textSecondary),
                          enabledBorder: OutlineInputBorder(
                            borderSide: BorderSide(color: Colors.white24),
                          ),
                          focusedBorder: OutlineInputBorder(
                            borderSide: BorderSide(color: AegisTheme.aegisBlue),
                          ),
                        ),
                        validator: (value) {
                          if (value == null || value.trim().isEmpty) {
                            return 'Workspace name is required';
                          }
                          return null;
                        },
                      ),
                      const SizedBox(height: 16),
                      TextFormField(
                        controller: descriptionController,
                        style: const TextStyle(color: AegisTheme.textPrimary),
                        decoration: const InputDecoration(
                          labelText: 'Description (Optional)',
                          labelStyle: TextStyle(color: AegisTheme.textSecondary),
                          enabledBorder: OutlineInputBorder(
                            borderSide: BorderSide(color: Colors.white24),
                          ),
                          focusedBorder: OutlineInputBorder(
                            borderSide: BorderSide(color: AegisTheme.aegisBlue),
                          ),
                        ),
                        maxLines: 2,
                      ),
                    ],
                  ),
                ),
              ),
              actions: [
                TextButton(
                  onPressed: isSaving ? null : () => Navigator.of(context).pop(),
                  style: TextButton.styleFrom(
                    foregroundColor: AegisTheme.textSecondary,
                  ),
                  child: const Text('Cancel'),
                ),
                TextButton(
                  onPressed: isSaving
                      ? null
                      : () async {
                          if (formKey.currentState!.validate()) {
                            setDialogState(() {
                              isSaving = true;
                              errorText = null;
                            });
                                                        try {
                                final updatedWorkspace = await _repository.updateWorkspace(
                                  workspace.id,
                                  nameController.text.trim(),
                                  descriptionController.text.trim(),
                                );
                                if (context.mounted) {
                                  Navigator.of(context).pop(updatedWorkspace);
                                }
                            } catch (e) {
                              setDialogState(() {
                                isSaving = false;
                                errorText = 'Failed to update workspace';
                              });
                            }
                          }
                        },
                  style: TextButton.styleFrom(
                    foregroundColor: AegisTheme.aegisBlue,
                  ),
                  child: isSaving
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            valueColor: AlwaysStoppedAnimation<Color>(AegisTheme.aegisBlue),
                          ),
                        )
                      : const Text('Save', style: TextStyle(fontWeight: FontWeight.bold)),
                ),
              ],
            );
          },
        );
      },
    ).then((result) async {
      if (result is Workspace) {
        if (mounted) {
          _loadWorkspaces();
        }
      }
    });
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
    return Scaffold(
      body: SafeArea(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            _buildTopArea(),
            const Divider(),
            if (_isLoading)
              const Expanded(child: Center(child: CircularProgressIndicator()))
            else if (_hasError)
              Expanded(child: _buildErrorState())
            else if (_workspaces.isEmpty)
              Expanded(child: _buildEmptyState())
            else
              Expanded(child: _buildWorkspaceList()),
          ],
        ),
      ),
    );
  }

  Widget _buildTopArea() {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 24.0, vertical: 16.0),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(
            'Aegis',
            style: GoogleFonts.comfortaa(
              fontSize: 24,
              fontWeight: FontWeight.bold,
              color: AegisTheme.textPrimary,
            ),
          ),
          TextButton.icon(
            onPressed: _handleCreateWorkspace,
            icon: const Icon(Icons.add, size: 18),
            label: const Text('New Workspace'),
            style: TextButton.styleFrom(
              foregroundColor: AegisTheme.aegisBlue,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildErrorState() {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(Icons.cloud_off, size: 48, color: AegisTheme.textSecondary),
          const SizedBox(height: 16),
          Text(
            'Unable to connect',
            style: TextStyle(
              color: AegisTheme.textPrimary,
              fontSize: 16,
              fontWeight: FontWeight.w500,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            'Could not reach the Aegis backend.',
            style: TextStyle(
              color: AegisTheme.textSecondary,
              fontSize: 14,
            ),
          ),
          const SizedBox(height: 24),
          OutlinedButton.icon(
            onPressed: _loadWorkspaces,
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

  Widget _buildEmptyState() {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(Icons.workspaces_outline, size: 48, color: AegisTheme.textSecondary),
          const SizedBox(height: 16),
          Text(
            'No workspaces yet',
            style: TextStyle(
              color: AegisTheme.textPrimary,
              fontSize: 16,
              fontWeight: FontWeight.w500,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            'Create your first workspace to get started.',
            style: TextStyle(
              color: AegisTheme.textSecondary,
              fontSize: 14,
            ),
          ),
          const SizedBox(height: 24),
          TextButton(
            onPressed: _handleCreateWorkspace,
            style: TextButton.styleFrom(
              foregroundColor: AegisTheme.aegisBlue,
            ),
            child: const Text('+ New Workspace'),
          ),
        ],
      ),
    );
  }

  Widget _buildWorkspaceList() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(24, 24, 24, 16),
          child: Text(
            'WORKSPACES',
            style: TextStyle(
              fontSize: 12,
              fontWeight: FontWeight.bold,
              letterSpacing: 1.2,
              color: AegisTheme.textSecondary,
            ),
          ),
        ),
        Expanded(
          child: ListView.separated(
            padding: EdgeInsets.zero,
            itemCount: _workspaces.length,
            separatorBuilder: (context, index) => const Divider(indent: 24, endIndent: 24),
            itemBuilder: (context, index) {
              return _buildWorkspaceRow(_workspaces[index]);
            },
          ),
        ),
      ],
    );
  }

  Widget _buildWorkspaceRow(Workspace workspace) {
    return InkWell(
      onTap: () => _handleOpenWorkspace(workspace),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 24.0, vertical: 16.0),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  workspace.name,
                  style: const TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w500,
                    color: AegisTheme.textPrimary,
                  ),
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
                  if (value == 'edit') {
                    _handleEdit(workspace);
                  } else if (value == 'delete') {
                    _handleDelete(workspace);
                  }
                },
                itemBuilder: (context) => [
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
    ),
    );
  }
}
