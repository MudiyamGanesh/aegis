import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../../core/theme.dart';
import 'models/workspace_models.dart';
import 'repository/workspace_repository.dart';

class ResourceBuilderScreen extends StatefulWidget {
  final String workspaceId;
  final Resource? resource;

  const ResourceBuilderScreen({
    super.key,
    required this.workspaceId,
    this.resource,
  });

  @override
  State<ResourceBuilderScreen> createState() => _ResourceBuilderScreenState();
}

class _ResourceBuilderScreenState extends State<ResourceBuilderScreen> {
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _resourceTypeController = TextEditingController();
  final _providerTypeController = TextEditingController();
  
  String _desiredState = 'present';
  
  final List<String> _desiredStateOptions = [
    'present',
    'absent',
    'ready',
    'running',
    'stopped',
  ];

  bool _isSaving = false;
  String? _errorText;

  final WorkspaceRepository _repository = WorkspaceRepository();

  @override
  void initState() {
    super.initState();
    if (widget.resource != null) {
      _nameController.text = widget.resource!.name;
      _resourceTypeController.text = widget.resource!.resourceType;
      _providerTypeController.text = widget.resource!.providerType;
      _desiredState = widget.resource!.desiredState;
    }
  }

  @override
  void dispose() {
    _nameController.dispose();
    _resourceTypeController.dispose();
    _providerTypeController.dispose();
    super.dispose();
  }

  Future<void> _handleSave() async {
    if (!_formKey.currentState!.validate()) {
      return;
    }

    setState(() {
      _isSaving = true;
      _errorText = null;
    });

    try {
      if (widget.resource != null) {
        await _repository.updateResource(
          widget.workspaceId,
          widget.resource!.id,
          _nameController.text.trim(),
          _resourceTypeController.text.trim(),
          _providerTypeController.text.trim(),
          _desiredState,
        );
      } else {
        await _repository.addResource(
          widget.workspaceId,
          _nameController.text.trim(),
          _resourceTypeController.text.trim(),
          _providerTypeController.text.trim(),
          _desiredState,
        );
      }

      if (mounted) {
        Navigator.of(context).pop(true);
      }
    } catch (e) {
      setState(() {
        _isSaving = false;
        _errorText = 'Failed to add resource. Please try again.';
      });
    }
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
            Expanded(
              child: _buildForm(),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildTopArea() {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 24.0, vertical: 16.0),
      child: Row(
        children: [
          IconButton(
            icon: const Icon(Icons.arrow_back, color: AegisTheme.textSecondary),
            onPressed: () => Navigator.of(context).pop(),
            splashRadius: 24,
            padding: EdgeInsets.zero,
            constraints: const BoxConstraints(),
          ),
          const SizedBox(width: 16),
          Expanded(
            child: Text(
              widget.resource != null ? 'Edit Resource' : 'Add Resource',
              style: GoogleFonts.lexend(
                fontSize: 20,
                fontWeight: FontWeight.bold,
                color: AegisTheme.textPrimary,
              ),
            ),
          ),
          TextButton.icon(
            onPressed: _isSaving ? null : _handleSave,
            icon: _isSaving
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(
                      strokeWidth: 2,
                      valueColor: AlwaysStoppedAnimation<Color>(AegisTheme.aegisBlue),
                    ),
                  )
                : const Icon(Icons.check, size: 18),
            label: Text(
              _isSaving ? 'Saving...' : (widget.resource != null ? 'Save Changes' : 'Save Resource'),
              style: const TextStyle(fontWeight: FontWeight.bold),
            ),
            style: TextButton.styleFrom(
              foregroundColor: AegisTheme.aegisBlue,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildForm() {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(24.0),
      child: Center(
        child: Container(
          constraints: const BoxConstraints(maxWidth: 600),
          child: Form(
            key: _formKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (_errorText != null) ...[
                  Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: Colors.redAccent.withValues(alpha: 0.1),
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: Colors.redAccent.withValues(alpha: 0.5)),
                    ),
                    child: Row(
                      children: [
                        const Icon(Icons.error_outline, color: Colors.redAccent, size: 20),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Text(
                            _errorText!,
                            style: const TextStyle(color: Colors.redAccent),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 24),
                ],
                
                Text(
                  'BASIC CONFIGURATION',
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.bold,
                    letterSpacing: 1.2,
                    color: AegisTheme.textSecondary,
                  ),
                ),
                const SizedBox(height: 16),
                
                TextFormField(
                  controller: _nameController,
                  style: const TextStyle(color: AegisTheme.textPrimary),
                  decoration: const InputDecoration(
                    labelText: 'Resource Name',
                    hintText: 'e.g., db-container, setup-script',
                    labelStyle: TextStyle(color: AegisTheme.textSecondary),
                    hintStyle: TextStyle(color: Colors.white24),
                    enabledBorder: OutlineInputBorder(
                      borderSide: BorderSide(color: Colors.white24),
                    ),
                    focusedBorder: OutlineInputBorder(
                      borderSide: BorderSide(color: AegisTheme.aegisBlue),
                    ),
                  ),
                  validator: (value) {
                    if (value == null || value.trim().isEmpty) {
                      return 'Resource name is required';
                    }
                    return null;
                  },
                ),
                const SizedBox(height: 24),
                
                Row(
                  children: [
                    Expanded(
                      child: TextFormField(
                        controller: _resourceTypeController,
                        style: const TextStyle(color: AegisTheme.textPrimary),
                        decoration: const InputDecoration(
                          labelText: 'Resource Type',
                          hintText: 'e.g., application, command',
                          labelStyle: TextStyle(color: AegisTheme.textSecondary),
                          hintStyle: TextStyle(color: Colors.white24),
                          enabledBorder: OutlineInputBorder(
                            borderSide: BorderSide(color: Colors.white24),
                          ),
                          focusedBorder: OutlineInputBorder(
                            borderSide: BorderSide(color: AegisTheme.aegisBlue),
                          ),
                        ),
                        validator: (value) {
                          if (value == null || value.trim().isEmpty) {
                            return 'Resource type is required';
                          }
                          return null;
                        },
                      ),
                    ),
                    const SizedBox(width: 16),
                    Expanded(
                      child: TextFormField(
                        controller: _providerTypeController,
                        style: const TextStyle(color: AegisTheme.textPrimary),
                        decoration: const InputDecoration(
                          labelText: 'Provider Type',
                          hintText: 'e.g., generic_application, subprocess',
                          labelStyle: TextStyle(color: AegisTheme.textSecondary),
                          hintStyle: TextStyle(color: Colors.white24),
                          enabledBorder: OutlineInputBorder(
                            borderSide: BorderSide(color: Colors.white24),
                          ),
                          focusedBorder: OutlineInputBorder(
                            borderSide: BorderSide(color: AegisTheme.aegisBlue),
                          ),
                        ),
                        validator: (value) {
                          if (value == null || value.trim().isEmpty) {
                            return 'Provider type is required';
                          }
                          return null;
                        },
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 24),
                
                DropdownButtonFormField<String>(
                  initialValue: _desiredState,
                  dropdownColor: AegisTheme.surface,
                  style: const TextStyle(color: AegisTheme.textPrimary),
                  decoration: const InputDecoration(
                    labelText: 'Desired State',
                    labelStyle: TextStyle(color: AegisTheme.textSecondary),
                    enabledBorder: OutlineInputBorder(
                      borderSide: BorderSide(color: Colors.white24),
                    ),
                    focusedBorder: OutlineInputBorder(
                      borderSide: BorderSide(color: AegisTheme.aegisBlue),
                    ),
                  ),
                  items: _desiredStateOptions.map((String state) {
                    return DropdownMenuItem(
                      value: state,
                      child: Text(state),
                    );
                  }).toList(),
                  onChanged: (String? newValue) {
                    if (newValue != null) {
                      setState(() {
                        _desiredState = newValue;
                      });
                    }
                  },
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
