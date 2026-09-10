import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../../core/app_search.dart';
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
  
  // Specific intent fields
  final _urlController = TextEditingController();
  final _pathController = TextEditingController();
  final _commandController = TextEditingController();
  final _cwdController = TextEditingController();
  final _appManualPathController = TextEditingController();

  String _selectedIntent = 'Application';
  final List<String> _intents = ['Application', 'Website', 'Folder', 'File', 'Command'];

  bool _isSaving = false;
  String? _errorText;
  
  // Application Discovery
  List<Map<String, dynamic>> _knownApps = [];
  List<Map<String, dynamic>> _filteredApps = [];
  String? _selectedAppPath;
  String? _selectedAppName;
  bool _isLoadingApps = true;
  bool _isDiscovering = false;
  bool _isManualMode = false;
  final _searchController = TextEditingController();

  final WorkspaceRepository _repository = WorkspaceRepository();

  @override
  void initState() {
    super.initState();
    _loadApps();
    
    if (widget.resource != null) {
      _nameController.text = widget.resource!.name;
      
      // Reverse map the intent
      final res = widget.resource!;
      if (res.resourceType == 'application') {
        _selectedIntent = 'Application';
        _selectedAppPath = res.config['executable'] as String?;
        // If not in known apps, we'll select manual after load
        if (_selectedAppPath != null) {
          _appManualPathController.text = _selectedAppPath!;
        }
      } else if (res.resourceType == 'website') {
        _selectedIntent = 'Website';
        final args = res.config['args'] as List<dynamic>?;
        if (args != null && args.isNotEmpty) {
          _urlController.text = args[0] as String;
        }
      } else if (res.resourceType == 'folder') {
        _selectedIntent = 'Folder';
        final args = res.config['args'] as List<dynamic>?;
        if (args != null && args.isNotEmpty) {
          _pathController.text = args[0] as String;
        }
      } else if (res.resourceType == 'file') {
        _selectedIntent = 'File';
        final args = res.config['args'] as List<dynamic>?;
        if (args != null && args.isNotEmpty) {
          _pathController.text = args[0] as String;
        }
      } else if (res.resourceType == 'command') {
        _selectedIntent = 'Command';
        _commandController.text = res.config['command'] as String? ?? '';
        _cwdController.text = res.config['cwd'] as String? ?? '';
      }
    }
  }

  Future<void> _loadApps() async {
    setState(() => _isLoadingApps = true);
    try {
      final apps = await _repository.getRegisteredApps();
      setState(() {
        _knownApps = apps;
        _filteredApps = List.from(apps);
        _isLoadingApps = false;
        
        // Ensure selected path is valid or set to manual
        if (_selectedIntent == 'Application' && _selectedAppPath != null) {
          final foundApp = apps.where((a) => a['executable_path'] == _selectedAppPath).toList();
          if (foundApp.isEmpty) {
             _isManualMode = true;
          } else {
             _selectedAppName = foundApp.first['display_name'];
          }
        }
      });
      // Fire discovery silently in the background to ensure it's fresh
      _discoverAppsSilent();
    } catch (e) {
      setState(() => _isLoadingApps = false);
    }
  }
  
  Future<void> _discoverAppsSilent() async {
    setState(() => _isDiscovering = true);
    try {
      final apps = await _repository.discoverApps();
      if (!mounted) return;
      setState(() {
        _knownApps = apps;
        _filterApps(_searchController.text);
        _isDiscovering = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _isDiscovering = false);
    }
  }

  void _filterApps(String query) {
    setState(() {
      _filteredApps = AppSearch.search(_knownApps, query);
    });
  }
  
  Future<void> _discoverApps() async {
    setState(() => _isDiscovering = true);
    try {
      final apps = await _repository.discoverApps();
      setState(() {
        _knownApps = apps;
        _filterApps(_searchController.text);
        _isDiscovering = false;
      });
      // Optionally show a snackbar
      if (mounted) {
         ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Discovered ${apps.length} applications')));
      }
    } catch (e) {
      setState(() => _isDiscovering = false);
    }
  }

  @override
  void dispose() {
    _searchController.dispose();
    _nameController.dispose();
    _urlController.dispose();
    _pathController.dispose();
    _commandController.dispose();
    _cwdController.dispose();
    _appManualPathController.dispose();
    super.dispose();
  }

  Future<void> _handleSave() async {
    if (!_formKey.currentState!.validate()) {
      return;
    }

    if (_selectedIntent == 'Application' && !_isManualMode && (_selectedAppPath == null || _selectedAppPath!.isEmpty)) {
      setState(() => _errorText = 'Please select an application or choose manual configuration.');
      return;
    }

    setState(() {
      _isSaving = true;
      _errorText = null;
    });

    try {
      String resourceType = '';
      String providerType = '';
      Map<String, dynamic> config = {};
      String desiredState = 'ready';

      switch (_selectedIntent) {
        case 'Application':
          resourceType = 'application';
          providerType = 'generic_application';
          String execPath = _selectedAppPath ?? '';
          if (_isManualMode) {
            execPath = _appManualPathController.text.trim();
            // Try to register it
            try {
              await _repository.registerApp(_nameController.text.trim(), execPath);
            } catch (_) {} // Ignore if fails, we still save the workspace resource
          }
          
          if (execPath.startsWith('shell:AppsFolder\\')) {
            config = {'executable': 'explorer.exe', 'args': [execPath]};
          } else {
            config = {'executable': execPath};
          }
          desiredState = 'running'; // Apps usually want to be running
          break;
        case 'Website':
          resourceType = 'website';
          providerType = 'generic_application';
          config = {'executable': 'explorer', 'args': [_urlController.text.trim()]};
          desiredState = 'ready';
          break;
        case 'Folder':
          resourceType = 'folder';
          providerType = 'generic_application';
          config = {'executable': 'explorer', 'args': [_pathController.text.trim()]};
          desiredState = 'ready';
          break;
        case 'File':
          resourceType = 'file';
          providerType = 'generic_application';
          config = {'executable': 'explorer', 'args': [_pathController.text.trim()]};
          desiredState = 'ready';
          break;
        case 'Command':
          resourceType = 'command';
          providerType = 'command';
          config = {
            'command': _commandController.text.trim(),
          };
          if (_cwdController.text.trim().isNotEmpty) {
            config['cwd'] = _cwdController.text.trim();
          }
          desiredState = 'ready';
          break;
      }

      if (widget.resource != null) {
        await _repository.updateResource(
          widget.workspaceId,
          widget.resource!.id,
          _nameController.text.trim(),
          resourceType,
          providerType,
          desiredState,
          config,
        );
      } else {
        await _repository.addResource(
          widget.workspaceId,
          _nameController.text.trim(),
          resourceType,
          providerType,
          desiredState,
          config,
        );
      }

      if (mounted) {
        Navigator.of(context).pop(true);
      }
    } catch (e) {
      setState(() {
        _isSaving = false;
        _errorText = 'Failed to save resource: $e';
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
              _isSaving ? 'Saving...' : 'Save',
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
                  'WHAT DO YOU WANT TO ADD?',
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.bold,
                    letterSpacing: 1.2,
                    color: AegisTheme.textSecondary,
                  ),
                ),
                const SizedBox(height: 16),
                
                DropdownButtonFormField<String>(
                  initialValue: _selectedIntent,
                  dropdownColor: AegisTheme.surface,
                  style: const TextStyle(color: AegisTheme.textPrimary),
                  decoration: const InputDecoration(
                    labelText: 'Resource Category',
                    labelStyle: TextStyle(color: AegisTheme.textSecondary),
                    enabledBorder: OutlineInputBorder(
                      borderSide: BorderSide(color: Colors.white24),
                    ),
                    focusedBorder: OutlineInputBorder(
                      borderSide: BorderSide(color: AegisTheme.aegisBlue),
                    ),
                  ),
                  items: _intents.map((String intent) {
                    return DropdownMenuItem(
                      value: intent,
                      child: Text(intent),
                    );
                  }).toList(),
                  onChanged: (String? newValue) {
                    if (newValue != null) {
                      setState(() {
                        _selectedIntent = newValue;
                        // Reset name if it's empty to give a hint
                        if (_nameController.text.isEmpty) {
                           _nameController.text = 'My $newValue';
                        }
                      });
                    }
                  },
                ),
                
                const SizedBox(height: 24),
                
                TextFormField(
                  controller: _nameController,
                  style: const TextStyle(color: AegisTheme.textPrimary),
                  decoration: const InputDecoration(
                    labelText: 'Resource Name',
                    hintText: 'e.g., My Application',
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
                
                const SizedBox(height: 32),
                
                Text(
                  'CONFIGURATION',
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.bold,
                    letterSpacing: 1.2,
                    color: AegisTheme.textSecondary,
                  ),
                ),
                const SizedBox(height: 16),
                
                _buildIntentFields(),
              ],
            ),
          ),
        ),
      ),
    );
  }
  
  Widget _buildIntentFields() {
    switch (_selectedIntent) {
      case 'Application':
        return _buildApplicationFields();
      case 'Website':
        return _buildWebsiteFields();
      case 'Folder':
      case 'File':
        return _buildPathFields();
      case 'Command':
        return _buildCommandFields();
      default:
        return const SizedBox.shrink();
    }
  }

  Widget _buildApplicationFields() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (!_isManualMode && _selectedAppPath != null) ...[
          // Selected App View
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: AegisTheme.surface,
              borderRadius: BorderRadius.circular(8),
              border: Border.all(color: AegisTheme.aegisBlue.withValues(alpha: 0.3)),
            ),
            child: Row(
              children: [
                const Icon(Icons.apps, color: AegisTheme.aegisBlue),
                const SizedBox(width: 16),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        _selectedAppName ?? 'Selected Application',
                        style: const TextStyle(fontWeight: FontWeight.bold, color: AegisTheme.textPrimary),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'Will be launched by Aegis',
                        style: TextStyle(fontSize: 12, color: AegisTheme.textSecondary),
                      ),
                    ],
                  ),
                ),
                TextButton(
                  onPressed: () {
                    setState(() {
                      _selectedAppPath = null;
                      _selectedAppName = null;
                    });
                  },
                  child: const Text('Change'),
                ),
              ],
            ),
          ),
        ],

        if (!_isManualMode && _selectedAppPath == null) ...[
          // Search View
          Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _searchController,
                  style: const TextStyle(color: AegisTheme.textPrimary),
                  decoration: InputDecoration(
                    hintText: 'Search applications...',
                    hintStyle: const TextStyle(color: Colors.white24),
                    prefixIcon: const Icon(Icons.search, color: AegisTheme.textSecondary),
                    suffixIcon: _isDiscovering 
                        ? Container(
                            padding: const EdgeInsets.all(12),
                            child: const CircularProgressIndicator(strokeWidth: 2),
                          ) 
                        : null,
                    enabledBorder: const OutlineInputBorder(
                      borderSide: BorderSide(color: Colors.white24),
                    ),
                    focusedBorder: const OutlineInputBorder(
                      borderSide: BorderSide(color: AegisTheme.aegisBlue),
                    ),
                  ),
                  onChanged: _filterApps,
                ),
              ),
              const SizedBox(width: 16),
              IconButton(
                onPressed: _isDiscovering ? null : _discoverApps,
                icon: const Icon(Icons.refresh),
                tooltip: 'Refresh application list',
                color: AegisTheme.textSecondary,
              ),
            ],
          ),
          const SizedBox(height: 16),
          
          if (_isLoadingApps)
             const Center(child: Padding(padding: EdgeInsets.all(24.0), child: CircularProgressIndicator()))
          else if (_filteredApps.isEmpty)
             const Center(child: Padding(padding: EdgeInsets.all(24.0), child: Text('No applications found', style: TextStyle(color: AegisTheme.textSecondary))))
          else
            Container(
              height: 300,
              decoration: BoxDecoration(
                border: Border.all(color: Colors.white10),
                borderRadius: BorderRadius.circular(8),
              ),
              child: ListView.builder(
                itemCount: _filteredApps.length,
                itemBuilder: (context, index) {
                  final app = _filteredApps[index];
                  final valid = app['is_valid'] ?? true;
                  final name = app['display_name'] ?? 'Unknown App';
                  final path = app['executable_path'] ?? '';
                  final publisher = app['publisher'];
                  
                  return ListTile(
                    title: Text(
                      name,
                      style: TextStyle(color: valid ? AegisTheme.textPrimary : Colors.redAccent),
                    ),
                    subtitle: publisher != null ? Text(publisher, style: const TextStyle(color: AegisTheme.textSecondary, fontSize: 12)) : null,
                    trailing: !valid ? const Icon(Icons.warning, color: Colors.redAccent, size: 16) : null,
                    onTap: () {
                      setState(() {
                        _selectedAppPath = path;
                        _selectedAppName = name;
                        
                        // Auto-fill name if it hasn't been changed from default
                        if (_nameController.text == 'My Application' || _nameController.text.isEmpty) {
                           _nameController.text = name;
                        }
                      });
                    },
                  );
                },
              ),
            ),
            
          const SizedBox(height: 16),
          Align(
            alignment: Alignment.centerLeft,
            child: TextButton.icon(
              onPressed: () {
                setState(() {
                  _isManualMode = true;
                  _selectedAppPath = null;
                  _selectedAppName = null;
                });
              },
              icon: const Icon(Icons.edit, size: 16),
              label: const Text('Configure Application Manually'),
              style: TextButton.styleFrom(
                foregroundColor: AegisTheme.textSecondary,
              ),
            ),
          ),
        ],
        
        
        if (_isManualMode) ...[
          TextFormField(
            controller: _appManualPathController,
            style: const TextStyle(color: AegisTheme.textPrimary),
            decoration: const InputDecoration(
              labelText: 'Executable Path',
              hintText: 'e.g., C:\\Program Files\\MyApp\\app.exe',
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
                return 'Executable path is required';
              }
              return null;
            },
          ),
          const SizedBox(height: 8),
          const Text(
            'This application will be saved to the global registry for future use.',
            style: TextStyle(fontSize: 12, color: AegisTheme.textSecondary),
          ),
          const SizedBox(height: 16),
          Align(
            alignment: Alignment.centerLeft,
            child: TextButton.icon(
              onPressed: () {
                setState(() {
                  _isManualMode = false;
                });
              },
              icon: const Icon(Icons.list, size: 16),
              label: const Text('Choose from Discovered Applications'),
              style: TextButton.styleFrom(
                foregroundColor: AegisTheme.aegisBlue,
              ),
            ),
          ),
        ],
      ],
    );
  }

  Widget _buildWebsiteFields() {
    return TextFormField(
      controller: _urlController,
      style: const TextStyle(color: AegisTheme.textPrimary),
      decoration: const InputDecoration(
        labelText: 'Website URL',
        hintText: 'https://github.com',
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
          return 'URL is required';
        }
        if (!value.startsWith('http://') && !value.startsWith('https://')) {
          return 'URL must start with http:// or https://';
        }
        return null;
      },
    );
  }

  Widget _buildPathFields() {
    return TextFormField(
      controller: _pathController,
      style: const TextStyle(color: AegisTheme.textPrimary),
      decoration: InputDecoration(
        labelText: 'Path',
        hintText: _selectedIntent == 'Folder' ? 'D:\\Projects\\MyApp' : 'D:\\Projects\\MyApp\\README.md',
        labelStyle: const TextStyle(color: AegisTheme.textSecondary),
        hintStyle: const TextStyle(color: Colors.white24),
        enabledBorder: const OutlineInputBorder(
          borderSide: BorderSide(color: Colors.white24),
        ),
        focusedBorder: const OutlineInputBorder(
          borderSide: BorderSide(color: AegisTheme.aegisBlue),
        ),
      ),
      validator: (value) {
        if (value == null || value.trim().isEmpty) {
          return 'Path is required';
        }
        return null;
      },
    );
  }

  Widget _buildCommandFields() {
    return Column(
      children: [
        TextFormField(
          controller: _commandController,
          style: const TextStyle(color: AegisTheme.textPrimary),
          decoration: const InputDecoration(
            labelText: 'Command',
            hintText: 'npm run dev',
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
              return 'Command is required';
            }
            return null;
          },
        ),
        const SizedBox(height: 16),
        TextFormField(
          controller: _cwdController,
          style: const TextStyle(color: AegisTheme.textPrimary),
          decoration: const InputDecoration(
            labelText: 'Working Directory (Optional)',
            hintText: 'D:\\Projects\\MyApp',
            labelStyle: TextStyle(color: AegisTheme.textSecondary),
            hintStyle: TextStyle(color: Colors.white24),
            enabledBorder: OutlineInputBorder(
              borderSide: BorderSide(color: Colors.white24),
            ),
            focusedBorder: OutlineInputBorder(
              borderSide: BorderSide(color: AegisTheme.aegisBlue),
            ),
          ),
        ),
      ],
    );
  }
}
