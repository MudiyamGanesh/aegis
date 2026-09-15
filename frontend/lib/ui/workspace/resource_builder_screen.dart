import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:file_picker/file_picker.dart';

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
  final _projectPathController = TextEditingController();

  String _selectedIntent = 'Application';
  final List<String> _intents = ['Application', 'Application + Project', 'Website', 'Browser + Website', 'File'];
  String _targetType = 'Folder';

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

  List<String> _availableBrowsers = ['Google Chrome'];
  final WorkspaceRepository _repository = WorkspaceRepository();

  @override
  void initState() {
    super.initState();
    _loadApps();
    _loadBrowsers();
    
    if (widget.resource != null) {
      _nameController.text = widget.resource!.name;
      
      final res = widget.resource!;
      if (res.resourceType == 'application') {
        _selectedIntent = 'Application';
        _selectedAppPath = res.config['app_path'] as String?;
        if (_selectedAppPath != null) {
          _appManualPathController.text = _selectedAppPath!;
        }
      } else if (res.resourceType == 'application_project') {
        _selectedIntent = 'Application + Project';
        _selectedAppPath = res.config['app_path'] as String?;
        if (res.config.containsKey('project_path')) {
          _projectPathController.text = res.config['project_path'] as String;
        }
        if (_selectedAppPath != null) {
          _appManualPathController.text = _selectedAppPath!;
        }
      } else if (res.resourceType == 'website') {
        _selectedIntent = 'Website';
        _urlController.text = res.config['url'] as String? ?? '';
      } else if (res.resourceType == 'browser_website') {
        _selectedIntent = 'Browser + Website';
        _urlController.text = res.config['url'] as String? ?? '';
        _browserController.text = res.config['browser'] as String? ?? '';
      } else if (res.resourceType == 'file') {
        _selectedIntent = 'File';
        _pathController.text = res.config['path'] as String? ?? '';
      }
    }
  }

  Future<void> _loadApps() async {
    setState(() => _isLoadingApps = true);
    try {
      final apps = await _repository.getRegisteredApps();
      setState(() {
        _knownApps = apps;
        _isLoadingApps = false;
        
        // Ensure selected path is valid or set to manual
        if ((_selectedIntent == 'Application' || _selectedIntent == 'Application + Project') && _selectedAppPath != null) {
          final foundApp = apps.where((a) => a['executable_path'] == _selectedAppPath).toList();
          if (foundApp.isEmpty) {
             _isManualMode = true;
          } else {
             _selectedAppName = foundApp.first['display_name'];
          }
        }
        _filterApps(_searchController.text);
      });
    } catch (e) {
      setState(() => _isLoadingApps = false);
    }
  }

  Future<void> _loadBrowsers() async {
    try {
      final data = await _repository.getBrowsers();
      if (!mounted) return;
      setState(() {
        _availableBrowsers = List<String>.from(data['browsers'] ?? []);
        if (_availableBrowsers.isEmpty) {
          _availableBrowsers = ['Google Chrome', 'Microsoft Edge'];
        }
        
        if (_browserController.text.isEmpty && data['default_browser'] != null && data['default_browser'].toString().isNotEmpty) {
          _browserController.text = data['default_browser'];
        } else if (_browserController.text.isEmpty) {
           _browserController.text = _availableBrowsers.first;
        }
      });
    } catch (e) {
      // Keep default
    }
  }
  

  void _filterApps(String query) {
    setState(() {
      var baseApps = _knownApps;
      if (_selectedIntent == 'Application + Project') {
        baseApps = _knownApps.where((app) {
          final caps = app['capabilities'] as Map<String, dynamic>?;
          if (caps == null) return false;
          final canFile = caps['open_file'] == 'SUPPORTED';
          final canFolder = caps['open_folder'] == 'SUPPORTED';
          return canFile || canFolder;
        }).toList();
      }
      _filteredApps = AppSearch.search(baseApps, query);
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

  final _browserController = TextEditingController();

  @override
  void dispose() {
    _searchController.dispose();
    _nameController.dispose();
    _urlController.dispose();
    _pathController.dispose();
    _commandController.dispose();
    _cwdController.dispose();
    _appManualPathController.dispose();
    _projectPathController.dispose();
    _browserController.dispose();
    super.dispose();
  }

  Future<void> _pickPath(TextEditingController controller, {bool folderOnly = false}) async {
    try {
      String? path;
      if (folderOnly) {
        path = await FilePicker.platform.getDirectoryPath(dialogTitle: 'Select Folder');
      } else {
        FilePickerResult? result = await FilePicker.platform.pickFiles(dialogTitle: 'Select File or Folder');
        if (result != null) {
          path = result.files.single.path;
        }
      }
      
      if (path != null) {
        controller.text = path.replaceAll('"', '');
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Failed to pick path: $e')));
      }
    }
  }

  Future<void> _handleSave() async {
    if (!_formKey.currentState!.validate()) {
      return;
    }

    if ((_selectedIntent == 'Application' || _selectedIntent == 'Application + Project') && !_isManualMode && (_selectedAppPath == null || _selectedAppPath!.isEmpty)) {
      setState(() => _errorText = 'Please select an application or choose manual configuration.');
      return;
    }

    if (_selectedIntent == 'Application + Project') {
      String pathToCheck = _isManualMode ? _appManualPathController.text.trim() : (_selectedAppPath ?? '');
      if (pathToCheck.startsWith('shell:AppsFolder')) {
        setState(() => _errorText = 'Windows Store apps (shell:AppsFolder) do not support passing a project or arguments. Please select a standard application or choose "Application" instead of "Application + Project".');
        return;
      }
    }

    setState(() {
      _isSaving = true;
      _errorText = null;
    });

    try {
      String resourceType = '';
      String providerType = 'intent';
      Map<String, dynamic> config = {};
      String desiredState = 'ready';

      switch (_selectedIntent) {
        case 'Application':
        case 'Application + Project':
          resourceType = _selectedIntent == 'Application' ? 'application' : 'application_project';
          String execPath = _selectedAppPath ?? '';
          if (_isManualMode) {
            execPath = _appManualPathController.text.trim();
            // Try to register it and get the generated id
            try {
              final result = await _repository.registerApp(_nameController.text.trim(), execPath);
              config = {'app_id': result['id']};
            } catch (_) {
              config = {'app_path': execPath};
            }
          } else {
             final foundApp = _knownApps.where((a) => a['executable_path'] == _selectedAppPath).toList();
             if (foundApp.isNotEmpty) {
                 config = {
                   'app_id': foundApp.first['id'],
                   'app_path': foundApp.first['executable_path']
                 };
             } else {
                 config = {'app_path': execPath};
             }
          }
          
          if (_selectedIntent == 'Application + Project' && _projectPathController.text.trim().isNotEmpty) {
             config['project_path'] = _projectPathController.text.trim();
          }
          break;
        case 'Website':
          resourceType = 'website';
          config = {'url': _urlController.text.trim()};
          break;
        case 'Browser + Website':
          resourceType = 'browser_website';
          config = {
            'url': _urlController.text.trim(),
            'browser': _browserController.text.trim(),
          };
          break;
        case 'File':
          resourceType = 'file';
          config = {'path': _pathController.text.trim()};
          break;
        case 'Command':
          resourceType = 'command';
          config = {
            'command': _commandController.text.trim(),
          };
          if (_cwdController.text.trim().isNotEmpty) {
            config['cwd'] = _cwdController.text.trim();
          }
          break;
      }

      if (widget.workspaceId.isEmpty) {
        // Draft mode - workspace not yet created on backend
        final newResource = Resource(
          id: DateTime.now().millisecondsSinceEpoch.toString(),
          name: _nameController.text.trim(),
          resourceType: resourceType,
          providerType: providerType,
          desiredState: desiredState,
          retryPolicy: const RetryPolicy(maxAttempts: 3, timeoutSeconds: 300.0),
          config: config,
        );
        if (mounted) {
          Navigator.of(context).pop(newResource);
        }
        return;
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
                        
                        // Clear selected app if it doesn't meet the new intent's capability requirements
                        if (_selectedIntent == 'Application + Project' && _selectedAppPath != null) {
                            final foundApp = _knownApps.firstWhere((a) => a['executable_path'] == _selectedAppPath, orElse: () => <String, dynamic>{});
                            if (foundApp.isNotEmpty) {
                                final caps = foundApp['capabilities'] as Map<String, dynamic>?;
                                final canFile = caps?['open_file'] == 'SUPPORTED';
                                final canFolder = caps?['open_folder'] == 'SUPPORTED';
                                if (!canFile && !canFolder) {
                                    _selectedAppPath = null;
                                    _selectedAppName = null;
                                }
                            }
                        }
                        _filterApps(_searchController.text);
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
        return _buildApplicationFields(withProject: false);
      case 'Application + Project':
        return _buildApplicationFields(withProject: true);
      case 'Website':
        return _buildWebsiteFields();
      case 'Browser + Website':
        return _buildBrowserWebsiteFields();
      case 'File':
        return _buildPathFields(folderOnly: false);
      case 'Command':
        return _buildCommandFields();
      default:
        return const SizedBox.shrink();
    }
  }

  Widget _buildApplicationFields({required bool withProject}) {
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
            ],
          ),
          const SizedBox(height: 16),
          
          if (_isLoadingApps)
             const Center(child: Padding(padding: EdgeInsets.all(24.0), child: CircularProgressIndicator()))
          else if (_filteredApps.isEmpty)
             Center(
               child: Padding(
                 padding: const EdgeInsets.all(24.0), 
                 child: Text(_isDiscovering ? 'Discovering applications...' : 'No applications found', style: const TextStyle(color: AegisTheme.textSecondary))
               )
             )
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
                        
                        final caps = app['capabilities'] as Map<String, dynamic>?;
                        final canFolder = caps?['open_folder'] != 'UNSUPPORTED';
                        final canFile = caps?['open_file'] != 'UNSUPPORTED';
                        
                        // Default to Folder if supported/unknown and it has Folder evidence, 
                        // else default to File if supported/unknown.
                        if (caps?['open_folder'] == 'SUPPORTED') {
                          _targetType = 'Folder';
                        } else if (caps?['open_file'] == 'SUPPORTED') {
                          _targetType = 'File';
                        } else if (canFolder) {
                          _targetType = 'Folder';
                        } else if (canFile) {
                          _targetType = 'File';
                        }
                        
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
            child: Wrap(
              spacing: 16,
              runSpacing: 16,
              children: [
                TextButton.icon(
                  onPressed: _isDiscovering ? null : _discoverApps,
                  icon: _isDiscovering 
                      ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                      : const Icon(Icons.search, size: 16),
                  label: Text(_isDiscovering ? 'Discovering...' : 'Discover New Applications'),
                  style: TextButton.styleFrom(
                    foregroundColor: AegisTheme.aegisBlue,
                  ),
                ),
                TextButton.icon(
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
              ],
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
        
        if (withProject) ...[
          const SizedBox(height: 24),
          if (!_isManualMode && _selectedAppPath != null) ...[
            Text('TARGET TYPE', style: TextStyle(color: AegisTheme.textSecondary, fontSize: 12, fontWeight: FontWeight.bold, letterSpacing: 1.2)),
            const SizedBox(height: 8),
            Builder(
              builder: (context) {
                final foundApp = _knownApps.firstWhere((a) => a['executable_path'] == _selectedAppPath, orElse: () => <String, dynamic>{});
                final caps = foundApp['capabilities'] as Map<String, dynamic>?;
                final canFolder = caps?['open_folder'] != 'UNSUPPORTED';
                final canFile = caps?['open_file'] != 'UNSUPPORTED';
                
                return Row(
                  children: [
                    if (canFolder)
                      Padding(
                        padding: const EdgeInsets.only(right: 16.0),
                        child: ChoiceChip(
                          label: const Text('Folder'),
                          selected: _targetType == 'Folder',
                          onSelected: (selected) {
                            if (selected) setState(() => _targetType = 'Folder');
                          },
                          selectedColor: AegisTheme.aegisBlue.withValues(alpha: 0.2),
                          backgroundColor: AegisTheme.surface,
                        ),
                      ),
                    if (canFile)
                      ChoiceChip(
                        label: const Text('File'),
                        selected: _targetType == 'File',
                        onSelected: (selected) {
                          if (selected) setState(() => _targetType = 'File');
                        },
                        selectedColor: AegisTheme.aegisBlue.withValues(alpha: 0.2),
                        backgroundColor: AegisTheme.surface,
                      ),
                  ],
                );
              }
            ),
            const SizedBox(height: 16),
          ],
          
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: TextFormField(
                  controller: _projectPathController,
                  style: const TextStyle(color: AegisTheme.textPrimary),
                  decoration: InputDecoration(
                    labelText: _isManualMode ? 'Project Target' : 'Project $_targetType to Open',
                    hintText: _targetType == 'Folder' ? 'e.g., D:\\Projects\\MyApp' : 'e.g., D:\\Projects\\MyApp\\file.txt',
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
                      return 'Project path is required';
                    }
                    return null;
                  },
                ),
              ),
              const SizedBox(width: 16),
              Padding(
                padding: const EdgeInsets.only(top: 4.0),
                child: ElevatedButton.icon(
                  onPressed: () => _pickPath(_projectPathController, folderOnly: _targetType == 'Folder'),
                  icon: Icon(_targetType == 'Folder' ? Icons.folder_open : Icons.insert_drive_file),
                  label: const Text('Browse'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AegisTheme.surface,
                    foregroundColor: AegisTheme.aegisBlue,
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
                    side: BorderSide(color: AegisTheme.aegisBlue.withValues(alpha: 0.5)),
                  ),
                ),
              ),

            ],
          ),
        ],
      ],
    );
  }

  Widget _buildBrowserWebsiteFields() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        DropdownButtonFormField<String>(
          initialValue: _browserController.text.isNotEmpty ? _browserController.text : null,
          dropdownColor: AegisTheme.surface,
          style: const TextStyle(color: AegisTheme.textPrimary),
          decoration: const InputDecoration(
            labelText: 'Browser',
            labelStyle: TextStyle(color: AegisTheme.textSecondary),
            enabledBorder: OutlineInputBorder(
              borderSide: BorderSide(color: Colors.white24),
            ),
            focusedBorder: OutlineInputBorder(
              borderSide: BorderSide(color: AegisTheme.aegisBlue),
            ),
          ),
          items: _availableBrowsers.map((String browser) {
            return DropdownMenuItem(
              value: browser,
              child: Text(browser),
            );
          }).toList(),
          onChanged: (String? newValue) {
            if (newValue != null) {
              setState(() {
                _browserController.text = newValue;
              });
            }
          },
        ),
        const SizedBox(height: 24),
        _buildWebsiteFields(),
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

  Widget _buildPathFields({required bool folderOnly}) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(
          child: TextFormField(
            controller: _pathController,
            style: const TextStyle(color: AegisTheme.textPrimary),
            decoration: InputDecoration(
              labelText: folderOnly ? 'Folder Path' : 'File Path',
              hintText: folderOnly ? 'D:\\Projects\\MyApp' : 'D:\\Projects\\MyApp\\README.md',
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
          ),
        ),
        const SizedBox(width: 16),
        Padding(
          padding: const EdgeInsets.only(top: 4.0),
          child: ElevatedButton.icon(
            onPressed: () => _pickPath(_pathController, folderOnly: folderOnly),
            icon: Icon(folderOnly ? Icons.folder_open : Icons.file_present),
            label: const Text('Browse'),
            style: ElevatedButton.styleFrom(
              backgroundColor: AegisTheme.surface,
              foregroundColor: AegisTheme.aegisBlue,
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
              side: BorderSide(color: AegisTheme.aegisBlue.withValues(alpha: 0.5)),
            ),
          ),
        ),
      ],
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
