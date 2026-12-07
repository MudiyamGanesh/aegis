import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:file_picker/file_picker.dart';

import '../../core/app_search.dart';
import '../../core/theme.dart';
import 'models/workspace_models.dart';
import 'repository/workspace_repository.dart';
import '../window/aegis_window_frame.dart';
import '../window/aegis_window_service.dart';

const List<Map<String, dynamic>> _defaultDiscoveredApps = [
  {
    'id': 'vscode',
    'display_name': 'Visual Studio Code',
    'executable_path': r'C:\Users\Public\AppData\Local\Programs\Microsoft VS Code\Code.exe',
    'architecture': 'FOLDER_WORKSPACE',
    'supported_contexts': ['none', 'file_folder'],
  },
  {
    'id': 'chrome',
    'display_name': 'Google Chrome',
    'executable_path': r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    'architecture': 'BROWSER_PROFILE',
    'supported_contexts': ['none', 'website'],
  },
  {
    'id': 'obsidian',
    'display_name': 'Obsidian',
    'executable_path': r'C:\Users\Public\AppData\Local\Obsidian\Obsidian.exe',
    'architecture': 'VAULT_KNOWLEDGE',
    'supported_contexts': ['none', 'vault', 'file_folder'],
  },
  {
    'id': 'virtualbox',
    'display_name': 'Oracle VirtualBox',
    'executable_path': r'C:\Program Files\Oracle\VirtualBox\VirtualBox.exe',
    'architecture': 'MANAGED_RESOURCE',
    'supported_contexts': ['none', 'virtual_machine'],
  },
];

class WorkspaceEditorScreen extends StatefulWidget {
  final Workspace? workspace;
  final WorkspaceRepository? repository;
  final List<Map<String, dynamic>>? initialApps;

  const WorkspaceEditorScreen({
    super.key,
    this.workspace,
    this.repository,
    this.initialApps,
  });

  @override
  State<WorkspaceEditorScreen> createState() => _WorkspaceEditorScreenState();
}

class _WorkspaceEditorScreenState extends State<WorkspaceEditorScreen> {
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _descriptionController = TextEditingController();
  final List<Resource> _resources = [];
  late final WorkspaceRepository _repository;

  bool get _hasSelectedApp =>
      _selectedApp != null ||
      (_selectedAppPath != null && _selectedAppPath!.isNotEmpty) ||
      (_isManualExec && _manualExecController.text.trim().isNotEmpty);

  bool _isSaving = false;
  bool _isLaunching = false;
  String? _errorText;
  String? _persistedWorkspaceId;

  late bool _isNewWorkspace;
  late String _originalName;
  late String _originalDescription;
  late List<Resource> _originalResources;
  bool _isDirty = false;
  bool _testLaunchHappened = false;

  // ---------------------------------------------------------------------------
  // Inline Resource Addition & Context Configuration State
  // ---------------------------------------------------------------------------
  bool _isAddingResource = false;
  int _rightTabIndex = 0; // 0 = Resources, 1 = Execution Flow
  int? _editingResourceIndex;
  final _inlineFormKey = GlobalKey<FormState>();
  final _appSearchController = TextEditingController();
  final _resourceNameController = TextEditingController();
  final _manualExecController = TextEditingController();

  // Context Fields
  String _selectedContextType = 'none'; // 'none', 'file_folder', 'folder_only', 'file_only', 'website'
  final _contextPathController = TextEditingController();
  bool _isFolder = true;
  final _contextUrlController = TextEditingController();
  final _contextBrowserController = TextEditingController();
  final _contextProfileController = TextEditingController();
  final _contextTabGroupController = TextEditingController();
  final _contextGroupUrlsController = TextEditingController();
  final _contextVmController = TextEditingController();
  final _contextVaultNameController = TextEditingController();
  final _contextVaultPathController = TextEditingController();
  final _contextDocumentsController = TextEditingController();

  // Application Discovery & Intelligence
  bool _isDiscovering = false;
  List<Map<String, dynamic>> _knownApps = [];
  List<Map<String, dynamic>> _filteredApps = [];
  Map<String, dynamic>? _selectedApp;
  String? _selectedAppPath;
  String? _selectedAppName;
  bool _isManualExec = false;
  List<String> _availableBrowsers = ['Google Chrome', 'Microsoft Edge'];

  @override
  void initState() {
    super.initState();
    _repository = widget.repository ?? WorkspaceRepository();

    if (widget.workspace != null) {
      _isNewWorkspace = false;
      _persistedWorkspaceId = widget.workspace!.id;
      _nameController.text = widget.workspace!.name;
      _descriptionController.text = widget.workspace!.description;
      _resources.addAll(widget.workspace!.resources);

      _originalName = widget.workspace!.name;
      _originalDescription = widget.workspace!.description;
      _originalResources = List.from(widget.workspace!.resources);
    } else {
      _isNewWorkspace = true;
      _originalName = '';
      _originalDescription = '';
      _originalResources = [];
    }

    _nameController.addListener(() {
      if (_nameController.text != _originalName) _isDirty = true;
    });
    _descriptionController.addListener(() {
      if (_descriptionController.text != _originalDescription) _isDirty = true;
    });

    _appSearchController.addListener(() {
      _filterApps(_appSearchController.text);
    });

    if (widget.initialApps != null && widget.initialApps!.isNotEmpty) {
      _knownApps = List.from(widget.initialApps!);
      _filterApps('');
    } else {
      _loadDiscoveredApps();
    }
    _loadBrowsers();
  }

  @override
  void dispose() {
    _nameController.dispose();
    _descriptionController.dispose();
    _appSearchController.dispose();
    _resourceNameController.dispose();
    _manualExecController.dispose();
    _contextPathController.dispose();
    _contextUrlController.dispose();
    _contextBrowserController.dispose();
    _contextProfileController.dispose();
    _contextTabGroupController.dispose();
    _contextGroupUrlsController.dispose();
    _contextVmController.dispose();
    _contextVaultNameController.dispose();
    _contextVaultPathController.dispose();
    _contextDocumentsController.dispose();
    super.dispose();
  }

  // ---------------------------------------------------------------------------
  // Data Loading & Discovery
  // ---------------------------------------------------------------------------
  Future<void> _loadDiscoveredApps({bool showSnackBar = false}) async {
    if (_isDiscovering) return;
    setState(() {
      _isDiscovering = true;
    });
    try {
      final apps = await _repository.discoverApps();
      if (!mounted) return;
      setState(() {
        if (apps.isNotEmpty) {
          _knownApps = apps;
        } else if (_knownApps.isEmpty) {
          _knownApps = List.from(_defaultDiscoveredApps);
        }
        _filterApps(_appSearchController.text);
        _isDiscovering = false;
      });
      if (showSnackBar && apps.isNotEmpty) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Loaded ${apps.length} applications from system.')),
        );
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        if (_knownApps.isEmpty) {
          _knownApps = List.from(_defaultDiscoveredApps);
          _filterApps(_appSearchController.text);
        }
        _isDiscovering = false;
      });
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
        if (_contextBrowserController.text.isEmpty) {
          _contextBrowserController.text = data['default_browser']?.toString().isNotEmpty == true
              ? data['default_browser']
              : _availableBrowsers.first;
        }
      });
    } catch (_) {}
  }

  void _filterApps(String query) {
    setState(() {
      _filteredApps = AppSearch.search(_knownApps, query);
    });
  }

  List<String> _computeSupportedContexts(Map<String, dynamic>? app) {
    String arch = '';
    String name = '';
    String exe = '';

    if (app != null) {
      final rawContexts = app['supported_contexts'] as List?;
      if (rawContexts != null && rawContexts.isNotEmpty) {
        final blocked = {'browser_website', 'browser_profile_website', 'browser_profile_group'};
        final list = rawContexts
            .map((e) => e.toString())
            .where((e) => !blocked.contains(e))
            .toList();
        if (!list.contains('none')) list.insert(0, 'none');
        return list;
      }

      arch = (app['architecture'] as String? ?? '').toUpperCase();
      name = (app['display_name'] as String? ?? '').toLowerCase();
      exe = (app['executable_path'] as String? ?? '').toLowerCase();
    } else {
      final search = _appSearchController.text.trim().toLowerCase();
      final sel = (_selectedAppName ?? '').trim().toLowerCase();
      final manual = _manualExecController.text.trim().toLowerCase();
      name = sel.isNotEmpty ? sel : search;
      exe = manual.isNotEmpty ? manual : search;

      if (name.isEmpty && exe.isEmpty) {
        return [
          'none',
          'file_folder',
          'website',
          'virtual_machine',
          'vault',
          'documents',
        ];
      }
    }

    final list = <String>['none'];

    if (arch == 'FOLDER_FILE_IDE' ||
        arch == 'FOLDER_WORKSPACE' ||
        name.contains('visual studio code') ||
        name == 'code' ||
        name.contains('cursor') ||
        name.contains('antigravity') ||
        name.contains('windsurf') ||
        name.contains('sublime') ||
        exe.endsWith('code.exe') ||
        exe.contains('antigravity')) {
      list.add('file_folder');
      return list;
    }

    if (arch == 'FOLDER_ONLY' ||
        name.contains('file explorer') ||
        name.contains('git gui') ||
        name.contains('android studio') ||
        name.contains('intellij') ||
        name.contains('pycharm') ||
        name.contains('obsidian') ||
        exe.contains('obsidian') ||
        exe.endsWith('explorer.exe')) {
      list.add('folder_only');
      return list;
    }

    if (arch == 'FILE_ONLY' ||
        name.contains('wordcraft') ||
        name.contains('deckcraft') ||
        name.contains('notepad') ||
        name.contains('word') ||
        name.contains('excel') ||
        name.contains('powerpoint') ||
        name.contains('acrobat') ||
        name.contains('pdf')) {
      list.add('file_only');
      return list;
    }

    if (arch == 'BROWSER_PROFILE' ||
        name.contains('chrome') ||
        name.contains('edge') ||
        name.contains('firefox') ||
        name.contains('brave') ||
        name.contains('browser') ||
        exe.contains('chrome') ||
        exe.contains('msedge')) {
      list.add('website');
      return list;
    }

    // Standalone / UWP / PWA / unknown apps default to Application Only
    return list;

    if (arch == 'MANAGED_RESOURCE' ||
        name.contains('virtualbox') ||
        name.contains('vmware') ||
        exe.contains('virtualbox') ||
        exe.contains('vmware')) {
      list.add('virtual_machine');
      return list;
    }

    if (arch == 'DOCUMENT_FILE' ||
        name.contains('word') ||
        name.contains('writer') ||
        name.contains('excel') ||
        exe.contains('winword') ||
        exe.contains('excel')) {
      list.addAll(['file_folder', 'documents']);
      return list;
    }

    if (arch == 'APPLICATION_ONLY' || name.contains('calc') || exe.contains('calc')) {
      return ['none'];
    }

    return [
      'none',
      'file_folder',
      'vault',
      'virtual_machine',
      'website',
      'browser_website',
      'browser_profile_website',
      'browser_profile_group',
      'documents',
    ];
  }

  // ---------------------------------------------------------------------------
  // Inline Resource Addition Actions
  // ---------------------------------------------------------------------------
  void _openInlineResourceAddition() {
    setState(() {
      _isAddingResource = true;
      _selectedContextType = 'none';
      _selectedApp = null;
      _selectedAppPath = null;
      _selectedAppName = null;
      _isManualExec = false;
      _resourceNameController.clear();
      _manualExecController.clear();
      _contextPathController.clear();
      _contextUrlController.clear();
      _contextProfileController.clear();
      _contextTabGroupController.clear();
      _contextGroupUrlsController.clear();
      _contextVmController.clear();
      _contextVaultNameController.clear();
      _contextVaultPathController.clear();
      _contextDocumentsController.clear();
      _isFolder = true;
      _filterApps('');
    });
    if (_knownApps.isEmpty && !_isDiscovering) {
      _loadDiscoveredApps();
    }
  }

  void _closeInlineResourceAddition() {
    setState(() {
      _isAddingResource = false;
      _editingResourceIndex = null;
    });
  }

  void _onSelectApp(Map<String, dynamic> app) {
    setState(() {
      _isManualExec = false;
      _selectedApp = app;
      _selectedAppPath = app['executable_path'] as String?;
      _selectedAppName = app['display_name'] as String? ?? 'Application';
      _manualExecController.text = _selectedAppPath ?? '';

      // Supported Context filtering from existing intelligence
      final allowed = _computeSupportedContexts(app);
      if (!allowed.contains(_selectedContextType)) {
        _selectedContextType = 'none';
      }

      _updateDefaultResourceName();
    });
  }

  void _clearSelectedApp() {
    setState(() {
      _selectedApp = null;
      _selectedAppPath = null;
      _selectedAppName = null;
      _isManualExec = false;
      _manualExecController.clear();
      _selectedContextType = 'none';
      _updateDefaultResourceName();
    });
  }

  void _onSelectManualApp(String query) {
    final matches = AppSearch.search(_knownApps, query);
    if (matches.isNotEmpty) {
      _onSelectApp(matches.first);
    } else {
      final fileName = query.split(RegExp(r'[\\/]')).last.replaceAll(RegExp(r'\.[a-zA-Z0-9]+$'), '');
      setState(() {
        _isManualExec = true;
        _selectedAppPath = query;
        _selectedAppName = fileName.isNotEmpty ? fileName : query;
        _manualExecController.text = query;
        _selectedApp = {
          'display_name': _selectedAppName,
          'executable_path': query,
          'source': 'manual',
        };
        final allowed = _computeSupportedContexts(_selectedApp);
        if (!allowed.contains(_selectedContextType)) {
          _selectedContextType = 'none';
        }
        _updateDefaultResourceName();
      });
    }
  }

  void _updateDefaultResourceName() {
    final appName = _selectedAppName ?? (_isManualExec ? 'Application' : (_appSearchController.text.trim().isNotEmpty ? _appSearchController.text.trim() : ''));
    String contextDetail = '';
    switch (_selectedContextType) {
      case 'file_folder':
        if (_contextPathController.text.trim().isNotEmpty) {
          final p = _contextPathController.text.trim();
          contextDetail = ' (${p.split(RegExp(r'[\\/]')).last})';
        }
        break;
      case 'website':
      case 'browser_website':
      case 'browser_profile_website':
        if (_contextUrlController.text.trim().isNotEmpty) {
          contextDetail = ' (${_contextUrlController.text.trim()})';
        }
        break;
      case 'browser_profile_group':
        if (_contextTabGroupController.text.trim().isNotEmpty) {
          contextDetail = ' (Group: ${_contextTabGroupController.text.trim()})';
        }
        break;
      case 'virtual_machine':
        if (_contextVmController.text.trim().isNotEmpty) {
          contextDetail = ' (VM: ${_contextVmController.text.trim()})';
        }
        break;
      case 'vault':
        if (_contextVaultNameController.text.trim().isNotEmpty) {
          contextDetail = ' (Vault: ${_contextVaultNameController.text.trim()})';
        }
        break;
      case 'documents':
        contextDetail = ' (Documents)';
        break;
    }

    if (appName.isNotEmpty) {
      _resourceNameController.text = '$appName$contextDetail';
    }
  }

  Future<void> _pickContextPath({required bool folderOnly}) async {
    try {
      String? path;
      if (folderOnly) {
        path = await FilePicker.platform.getDirectoryPath(dialogTitle: 'Select Target Folder');
      } else {
        FilePickerResult? result = await FilePicker.platform.pickFiles(dialogTitle: 'Select Target File');
        if (result != null) {
          path = result.files.single.path;
        }
      }
      if (path != null) {
        setState(() {
          _contextPathController.text = path!.replaceAll('"', '');
          _isFolder = folderOnly;
          _updateDefaultResourceName();
        });
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Failed to pick path: $e')));
      }
    }
  }

  Future<void> _pickManualExecutable() async {
    try {
      FilePickerResult? result = await FilePicker.platform.pickFiles(
        dialogTitle: 'Select Application Executable',
        type: FileType.custom,
        allowedExtensions: ['exe', 'bat', 'cmd', 'ps1'],
      );
      if (result != null && result.files.single.path != null) {
        final path = result.files.single.path!.replaceAll('"', '');
        final fileName = path.split(RegExp(r'[\\/]')).last.replaceAll(RegExp(r'\.[a-zA-Z0-9]+$'), '');
        setState(() {
          _isManualExec = true;
          _selectedAppPath = path;
          _selectedAppName = fileName;
          _manualExecController.text = path;
          _selectedApp = {
            'display_name': fileName,
            'executable_path': path,
            'source': 'manual',
          };
          final allowed = _computeSupportedContexts(_selectedApp);
          if (!allowed.contains(_selectedContextType)) {
            _selectedContextType = 'none';
          }
          _updateDefaultResourceName();
        });
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Failed to pick executable: $e')));
      }
    }
  }

  void _addResourceToWorkspace() {
    if (!_inlineFormKey.currentState!.validate()) {
      return;
    }

    String execPath = _isManualExec
        ? _manualExecController.text.trim()
        : (_selectedAppPath ?? _manualExecController.text.trim());

    if (execPath.isEmpty && _appSearchController.text.trim().isNotEmpty) {
      execPath = _appSearchController.text.trim();
    }

    if (execPath.isEmpty && _selectedContextType != 'website') {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please select or specify an application executable.')),
      );
      return;
    }

    String resourceName = _resourceNameController.text.trim();
    if (resourceName.isEmpty) {
      resourceName = _selectedAppName ?? (execPath.isNotEmpty ? execPath : 'Application Resource');
    }

    // Determine resource type and configuration
    String resourceType = 'application';
    final Map<String, dynamic> config = {
      'app_path': execPath,
      'executable': execPath,
    };

    if (_selectedContextType != 'none') {
      final Map<String, dynamic> contextData = {
        'context_type': _selectedContextType,
      };

      switch (_selectedContextType) {
        case 'file_folder':
        case 'folder_only':
        case 'file_only':
          resourceType = 'application_project';
          final targetPath = _contextPathController.text.trim();
          if (targetPath.isEmpty) {
            setState(() => _errorText = 'Please choose a ${_selectedContextType == 'file_only' ? 'file' : 'folder or file'}.');
            return;
          }
          final isFolderTarget = _selectedContextType == 'folder_only'
              ? true
              : (_selectedContextType == 'file_only' ? false : _isFolder);
          contextData['path'] = targetPath;
          contextData['is_folder'] = isFolderTarget;
          config['project_path'] = targetPath;
          config['target_type'] = isFolderTarget ? 'Folder' : 'File';
          break;

        case 'website':
          resourceType = 'browser';
          final url = _contextUrlController.text.trim();
          final selectedBrowser = (_selectedAppName ?? '').trim();
          contextData['url'] = url;
          if (selectedBrowser.isNotEmpty) {
            contextData['browser'] = selectedBrowser;
            config['browser'] = selectedBrowser;
          } else {
            config['browser'] = 'default';
          }
          config['url'] = url;
          break;

        case 'browser_website':
          resourceType = 'browser_website';
          final browser = _contextBrowserController.text.trim();
          final url = _contextUrlController.text.trim();
          contextData['browser'] = browser.isNotEmpty ? browser : 'Google Chrome';
          contextData['url'] = url;
          config['browser'] = contextData['browser'];
          config['url'] = url;
          break;

        case 'browser_profile_website':
          resourceType = 'browser_website';
          final browser = _contextBrowserController.text.trim();
          final profile = _contextProfileController.text.trim();
          final url = _contextUrlController.text.trim();
          contextData['browser'] = browser.isNotEmpty ? browser : 'Google Chrome';
          contextData['profile'] = profile.isNotEmpty ? profile : 'Default';
          contextData['url'] = url;
          config['browser'] = contextData['browser'];
          config['profile'] = contextData['profile'];
          config['url'] = url;
          break;

        case 'browser_profile_group':
          resourceType = 'browser_website';
          final browser = _contextBrowserController.text.trim();
          final profile = _contextProfileController.text.trim();
          final group = _contextTabGroupController.text.trim();
          final urls = _contextGroupUrlsController.text
              .split(RegExp(r'[\n;]'))
              .map((s) => s.trim())
              .where((s) => s.isNotEmpty)
              .toList();
          contextData['browser'] = browser.isNotEmpty ? browser : 'Google Chrome';
          contextData['profile'] = profile.isNotEmpty ? profile : 'Default';
          contextData['group_name'] = group.isNotEmpty ? group : 'Workspace Tabs';
          contextData['urls'] = urls;
          config['browser'] = contextData['browser'];
          config['profile'] = contextData['profile'];
          config['group_name'] = contextData['group_name'];
          config['urls'] = urls;
          if (urls.isNotEmpty) {
            config['url'] = urls.first;
            contextData['url'] = urls.first;
          }
          break;

        case 'virtual_machine':
          resourceType = 'application';
          final vm = _contextVmController.text.trim();
          contextData['vm_name'] = vm;
          config['vm_name'] = vm;
          break;

        case 'vault':
          resourceType = 'application';
          final vaultName = _contextVaultNameController.text.trim();
          final vaultPath = _contextVaultPathController.text.trim();
          contextData['vault_name'] = vaultName;
          if (vaultPath.isNotEmpty) {
            contextData['path'] = vaultPath;
          }
          config['vault_name'] = vaultName;
          if (vaultPath.isNotEmpty) config['path'] = vaultPath;
          break;

        case 'documents':
          resourceType = 'application';
          final docs = _contextDocumentsController.text
              .split(RegExp(r'[\n;]'))
              .map((s) => s.trim())
              .where((s) => s.isNotEmpty)
              .toList();
          contextData['documents'] = docs;
          config['documents'] = docs;
          break;
      }

      config['context'] = contextData;
    }

    final existingId = (_editingResourceIndex != null && _editingResourceIndex! < _resources.length)
        ? _resources[_editingResourceIndex!].id
        : 'res-${DateTime.now().microsecondsSinceEpoch}';

    final newResource = Resource(
      id: existingId,
      name: resourceName,
      resourceType: resourceType,
      providerType: resourceType == 'browser' ? 'browser' : 'intent',
      desiredState: resourceType == 'browser' ? 'running' : 'ready',
      retryPolicy: const RetryPolicy(maxAttempts: 3, timeoutSeconds: 300.0),
      config: config,
    );

    setState(() {
      if (_editingResourceIndex != null && _editingResourceIndex! < _resources.length) {
        _resources[_editingResourceIndex!] = newResource;
      } else {
        _resources.add(newResource);
      }
      _editingResourceIndex = null;
      _isDirty = true;
      _isAddingResource = false;
    });
  }

  void _editExistingResource(int index) {
    final res = _resources[index];
    final cfg = res.config;
    final ctx = cfg['context'] is Map ? Map<String, dynamic>.from(cfg['context']) : <String, dynamic>{};
    final exe = (cfg['executable'] ?? cfg['app_path'] ?? '').toString();
    final projPath = (cfg['project_path'] ?? ctx['path'] ?? '').toString();
    final url = (cfg['url'] ?? ctx['url'] ?? '').toString();
    final browser = (cfg['browser'] ?? ctx['browser'] ?? '').toString();
    final isFolderTarget = (ctx['is_folder'] as bool?) ?? (cfg['target_type']?.toString().toLowerCase() == 'folder');

    Map<String, dynamic>? matchedApp;
    for (final a in _knownApps) {
      final aExe = (a['executable_path'] ?? '').toString().toLowerCase();
      final aName = (a['display_name'] ?? '').toString().toLowerCase();
      if ((exe.isNotEmpty && aExe == exe.toLowerCase()) ||
          (browser.isNotEmpty && aName == browser.toLowerCase())) {
        matchedApp = a;
        break;
      }
    }

    String nextCtx = 'none';
    if (url.isNotEmpty || res.resourceType == 'browser') {
      nextCtx = 'website';
    } else if (projPath.isNotEmpty) {
      final allowed = _computeSupportedContexts(matchedApp);
      if (allowed.contains('folder_only')) {
        nextCtx = 'folder_only';
      } else if (allowed.contains('file_only')) {
        nextCtx = 'file_only';
      } else {
        nextCtx = 'file_folder';
      }
    }

    setState(() {
      _editingResourceIndex = index;
      _isAddingResource = true;
      _selectedApp = matchedApp;
      _selectedAppPath = exe.isNotEmpty ? exe : matchedApp?['executable_path']?.toString();
      _selectedAppName = matchedApp?['display_name']?.toString() ?? (browser.isNotEmpty ? browser : res.name);
      _appSearchController.text = _selectedAppName ?? '';
      _manualExecController.text = _selectedAppPath ?? '';
      _selectedContextType = nextCtx;
      _isFolder = isFolderTarget;
      _contextPathController.text = projPath;
      _contextUrlController.text = url;
      _resourceNameController.text = res.name;
      _errorText = null;
    });
  }

  // ---------------------------------------------------------------------------
  // Workspace Persistence & Execution
  // ---------------------------------------------------------------------------
  Future<Workspace?> _saveWorkspace() async {
    if (!_formKey.currentState!.validate()) return null;

    setState(() {
      _isSaving = true;
      _errorText = null;
    });

    try {
      if (_persistedWorkspaceId == null) {
        final initialWs = await _repository.createWorkspace(
          _nameController.text.trim(),
          _descriptionController.text.trim(),
        );
        _persistedWorkspaceId = initialWs.id;
      }

      await _repository.updateWorkspace(
        _persistedWorkspaceId!,
        _nameController.text.trim(),
        _descriptionController.text.trim(),
        _resources,
      );

      final savedWorkspace = await _repository.getWorkspace(_persistedWorkspaceId!);

      if (mounted) {
        setState(() {
          _resources.clear();
          _resources.addAll(savedWorkspace.resources);
          _isDirty = false;
        });
      }

      return savedWorkspace;
    } catch (e) {
      setState(() {
        _errorText = 'Failed to save workspace: $e';
      });
      return null;
    } finally {
      if (mounted) {
        setState(() {
          _isSaving = false;
        });
      }
    }
  }

  Future<void> _handleSave() async {
    final ws = await _saveWorkspace();
    if (ws != null && mounted) {
      await AegisWindowService.instance.popToLauncher(context, ws);
    }
  }

  Future<void> _handleBack() async {
    if (!_isDirty) {
      await AegisWindowService.instance.popToLauncher(context);
      return;
    }

    final result = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: AegisTheme.surface,
        title: const Text('Save changes to this workspace?', style: TextStyle(color: AegisTheme.textPrimary)),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop('cancel'),
            child: const Text('Cancel', style: TextStyle(color: AegisTheme.textSecondary)),
          ),
          TextButton(
            onPressed: () => Navigator.of(context).pop('discard'),
            child: const Text('Don\'t Save', style: TextStyle(color: Colors.redAccent)),
          ),
          TextButton(
            onPressed: () => Navigator.of(context).pop('save'),
            child: const Text('Save', style: TextStyle(color: AegisTheme.aegisBlue)),
          ),
        ],
      ),
    );

    if (result == 'cancel' || result == null) return;

    if (result == 'save') {
      await _handleSave();
      return;
    }

    if (result == 'discard') {
      if (_isNewWorkspace && _persistedWorkspaceId != null) {
        try {
          await _repository.deleteWorkspace(_persistedWorkspaceId!);
        } catch (_) {}
      } else if (!_isNewWorkspace && _testLaunchHappened && _persistedWorkspaceId != null) {
        try {
          await _repository.updateWorkspace(
            _persistedWorkspaceId!,
            _originalName,
            _originalDescription,
            _originalResources,
          );
        } catch (_) {}
      }

      if (mounted) {
        await AegisWindowService.instance.popToLauncher(context);
      }
    }
  }

  Future<void> _handleLaunch() async {
    setState(() {
      _isLaunching = true;
    });

    final ws = await _saveWorkspace();
    if (ws == null) {
      setState(() {
        _isLaunching = false;
      });
      return;
    }

    _testLaunchHappened = true;

    if (!mounted) return;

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
            Text('Launching ${ws.name}...', style: const TextStyle(color: AegisTheme.textPrimary)),
          ],
        ),
      ),
    );

    try {
      final result = await _repository.executeWorkspace(ws.id);
      if (mounted) {
        Navigator.of(context).pop();
        _showExecutionResultDialog(result, ws);
      }
    } catch (e) {
      if (mounted) {
        Navigator.of(context).pop();
        setState(() {
          _errorText = 'Failed to launch: $e';
        });
      }
    } finally {
      if (mounted) {
        setState(() {
          _isLaunching = false;
        });
      }
    }
  }

  void _showExecutionResultDialog(Map<String, dynamic> result, Workspace ws) {
    final status = result['status'] as String? ?? 'ready';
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
          width: 440,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                result['workspace_name'] ?? ws.name,
                style: const TextStyle(color: AegisTheme.textSecondary, fontSize: 14),
              ),
              const SizedBox(height: 16),
              const Divider(),
              const SizedBox(height: 8),
              if (resourceResults.isEmpty)
                const Text('No resources executed.', style: TextStyle(color: AegisTheme.textSecondary)),
              ...resourceResults.values.map((res) {
                final resStatus = res['status'] as String? ?? '';
                final resSuccess = resStatus.toLowerCase() == 'success' || resStatus.toLowerCase() == 'ready';
                final resName = res['resource_name'] ?? 'Resource';
                final resMsg = res['message'] ?? '';
                return Padding(
                  padding: const EdgeInsets.only(bottom: 12.0),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Icon(
                        resSuccess
                            ? Icons.check
                            : (resStatus.toLowerCase() == 'skipped' ? Icons.skip_next : Icons.close),
                        color: resSuccess
                            ? Colors.green
                            : (resStatus.toLowerCase() == 'skipped' ? Colors.grey : Colors.redAccent),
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
    ).then((_) {
      if (mounted) {
        setState(() {
          _isLaunching = false;
        });
      }
    });
  }

  // ---------------------------------------------------------------------------
  // UI Helpers
  // ---------------------------------------------------------------------------
  String _getContextSummary(Resource res) {
    final cfg = res.config;
    final ctx = cfg['context'] as Map<String, dynamic>?;
    if (ctx != null) {
      final cType = ctx['context_type'] as String? ?? '';
      switch (cType) {
        case 'file_folder':
        case 'folder':
          final isF = ctx['is_folder'] == true || cfg['target_type'] == 'Folder';
          final p = ctx['path'] ?? cfg['project_path'] ?? '';
          return '${isF ? "Folder" : "File"}: $p';
        case 'file':
          return 'File: ${ctx['path'] ?? cfg['path'] ?? ''}';
        case 'website':
          return 'URL: ${ctx['url'] ?? cfg['url'] ?? ''}';
        case 'browser_website':
          final b = ctx['browser'] ?? cfg['browser'] ?? 'Browser';
          final u = ctx['url'] ?? cfg['url'] ?? '';
          return '$b -> $u';
        case 'browser_profile_website':
          final b = ctx['browser'] ?? cfg['browser'] ?? 'Browser';
          final p = ctx['profile'] ?? cfg['profile'] ?? 'Default';
          final u = ctx['url'] ?? cfg['url'] ?? '';
          return '$b ($p) -> $u';
        case 'browser_profile_group':
          final b = ctx['browser'] ?? cfg['browser'] ?? 'Browser';
          final p = ctx['profile'] ?? cfg['profile'] ?? 'Default';
          final g = ctx['group_name'] ?? cfg['group_name'] ?? 'Tab Group';
          return '$b ($p) -> Group: $g';
        case 'virtual_machine':
          return 'VM: ${ctx['vm_name'] ?? cfg['vm_name'] ?? ''}';
        case 'vault':
          return 'Vault: ${ctx['vault_name'] ?? cfg['vault_name'] ?? ''}';
        case 'documents':
          final docs = (ctx['documents'] as List?)?.join(', ') ?? '';
          return 'Docs: $docs';
      }
    }

    if (cfg.containsKey('project_path')) {
      final t = cfg['target_type'] ?? 'Folder';
      return '$t: ${cfg['project_path']}';
    }
    if (cfg.containsKey('url')) {
      return 'URL: ${cfg['url']}';
    }
    if (cfg.containsKey('vm_name')) {
      return 'VM: ${cfg['vm_name']}';
    }
    if (cfg.containsKey('app_path') || cfg.containsKey('executable')) {
      return 'Application Only';
    }
    return res.resourceType;
  }

  IconData _getResourceIcon(Resource res) {
    final cfg = res.config;
    final ctx = cfg['context'] as Map<String, dynamic>?;
    final cType = ctx != null ? (ctx['context_type'] as String?) : null;

    if (cType == 'file_folder' || cType == 'folder') {
      final isF = ctx?['is_folder'] == true || cfg['target_type'] == 'Folder';
      return isF ? Icons.folder_outlined : Icons.insert_drive_file_outlined;
    }
    if (cType == 'file') return Icons.insert_drive_file_outlined;
    if (cType == 'website' ||
        cType == 'browser_website' ||
        cType == 'browser_profile_website' ||
        cType == 'browser_profile_group' ||
        res.resourceType == 'website' ||
        res.resourceType == 'browser_website') {
      return Icons.public;
    }
    if (cType == 'virtual_machine') return Icons.computer;
    if (cType == 'vault') return Icons.shield_outlined;
    if (cType == 'documents') return Icons.library_books_outlined;
    return Icons.widgets_outlined;
  }

  List<String> _validateResourcePreExecution(Resource res) {
    final issues = <String>[];
    final cfg = res.config;
    final exec = (cfg['app_path'] ?? cfg['executable'] ?? '').toString().trim();
    final ctx = cfg['context'] as Map<String, dynamic>?;
    final ctxType = ctx != null ? (ctx['context_type'] as String? ?? 'none') : 'none';

    if (exec.isEmpty && ctxType != 'website') {
      issues.add('Executable path missing');
    }

    switch (ctxType) {
      case 'file_folder':
      case 'folder':
      case 'file':
        final p = (ctx?['path'] ?? cfg['project_path'] ?? cfg['path'] ?? '').toString().trim();
        if (p.isEmpty) {
          issues.add('Target file/folder path missing');
        }
        break;
      case 'website':
      case 'browser_website':
      case 'browser_profile_website':
        final u = (ctx?['url'] ?? cfg['url'] ?? '').toString().trim();
        if (u.isEmpty) {
          issues.add('Target URL missing');
        }
        break;
      case 'browser_profile_group':
        final urls = ctx?['urls'] as List?;
        if (urls == null || urls.isEmpty) {
          issues.add('Tab group URLs missing');
        }
        break;
      case 'virtual_machine':
        final vm = (ctx?['vm_name'] ?? cfg['vm_name'] ?? '').toString().trim();
        if (vm.isEmpty) {
          issues.add('Virtual machine identifier missing');
        }
        break;
      case 'vault':
        final vn = (ctx?['vault_name'] ?? cfg['vault_name'] ?? '').toString().trim();
        if (vn.isEmpty) {
          issues.add('Vault identifier missing');
        }
        break;
      case 'documents':
        final docs = ctx?['documents'] as List?;
        if (docs == null || docs.isEmpty) {
          issues.add('Document targets missing');
        }
        break;
    }

    return issues;
  }

  // ---------------------------------------------------------------------------
  // Build Method & Responsive Layout
  // ---------------------------------------------------------------------------
  @override
  Widget build(BuildContext context) {
    final titleText = _isNewWorkspace ? 'Create Workspace' : 'Edit Workspace';

    return AegisWindowFrame(
      child: PopScope(
        canPop: false,
        onPopInvokedWithResult: (didPop, result) async {
          if (didPop) return;
          await _handleBack();
        },
        child: Scaffold(
          backgroundColor: AegisTheme.background,
          body: SafeArea(
            child: Stack(
              children: [
                Column(
                  children: [
                    // Unified single-line editor header (no duplicate window title)
                    Container(
                      height: 52,
                      padding: const EdgeInsets.symmetric(horizontal: 16),
                      decoration: BoxDecoration(
                        border: Border(
                          bottom: BorderSide(color: Colors.white.withValues(alpha: 0.08)),
                        ),
                      ),
                      child: Row(
                        children: [
                          IconButton(
                            icon: const Icon(Icons.arrow_back, size: 18, color: AegisTheme.textPrimary),
                            onPressed: _handleBack,
                            tooltip: 'Back',
                            splashRadius: 18,
                          ),
                          const SizedBox(width: 6),
                          Text(
                            titleText,
                            style: const TextStyle(
                              color: AegisTheme.textPrimary,
                              fontSize: 15,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                          const Spacer(),
                          if (_isLaunching)
                            const Padding(
                              padding: EdgeInsets.symmetric(horizontal: 16),
                              child: SizedBox(
                                width: 16,
                                height: 16,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                  valueColor: AlwaysStoppedAnimation<Color>(AegisTheme.aegisBlue),
                                ),
                              ),
                            )
                          else
                            OutlinedButton.icon(
                              onPressed: _isSaving ? null : _handleLaunch,
                              icon: const Icon(Icons.play_arrow, size: 16),
                              label: const Text('Test Launch'),
                              style: OutlinedButton.styleFrom(
                                foregroundColor: AegisTheme.textPrimary,
                                side: BorderSide(color: Colors.white.withValues(alpha: 0.14)),
                                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                                minimumSize: const Size(0, 32),
                                textStyle: const TextStyle(fontSize: 12, fontWeight: FontWeight.w500),
                                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                              ),
                            ),
                          const SizedBox(width: 8),
                          ElevatedButton.icon(
                            onPressed: (_isSaving || _isLaunching) ? null : _handleSave,
                            icon: _isSaving
                                ? const SizedBox(
                                    width: 14,
                                    height: 14,
                                    child: CircularProgressIndicator(
                                      strokeWidth: 2,
                                      valueColor: AlwaysStoppedAnimation<Color>(Colors.white),
                                    ),
                                  )
                                : const Icon(Icons.check, size: 15),
                            label: Text(_isSaving ? 'Saving...' : 'Save'),
                            style: ElevatedButton.styleFrom(
                              backgroundColor: AegisTheme.aegisBlue,
                              foregroundColor: Colors.white,
                              elevation: 0,
                              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                              minimumSize: const Size(0, 32),
                              textStyle: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                            ),
                          ),
                        ],
                      ),
                    ),

                    if (_errorText != null)
                      Container(
                        width: double.infinity,
                        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 10),
                        decoration: BoxDecoration(
                          color: Colors.white.withValues(alpha: 0.04),
                          border: Border(
                            bottom: BorderSide(color: Colors.white.withValues(alpha: 0.08)),
                          ),
                        ),
                        child: Row(
                          children: [
                            const Icon(Icons.error_outline, color: AegisTheme.aegisBlue, size: 16),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Text(
                                _errorText!,
                                style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 12),
                              ),
                            ),
                            IconButton(
                              icon: const Icon(Icons.close, size: 15, color: AegisTheme.textSecondary),
                              onPressed: () => setState(() => _errorText = null),
                              padding: EdgeInsets.zero,
                              constraints: const BoxConstraints(),
                            ),
                          ],
                        ),
                      ),

                    // Full-width 2-pane split workspace
                    Expanded(
                      child: Form(
                        key: _formKey,
                        child: LayoutBuilder(
                          builder: (context, constraints) {
                            final isWide = constraints.maxWidth >= 760;
                            if (isWide) {
                              return Row(
                                crossAxisAlignment: CrossAxisAlignment.stretch,
                                children: [
                                  SizedBox(
                                    width: 320,
                                    child: _buildWorkspaceDetailsArea(),
                                  ),
                                  Container(
                                    width: 1,
                                    color: Colors.white.withValues(alpha: 0.08),
                                  ),
                                  Expanded(
                                    child: _buildRightContentPane(),
                                  ),
                                ],
                              );
                            }
                            return Column(
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              children: [
                                _buildWorkspaceDetailsArea(compact: true),
                                Container(
                                  height: 1,
                                  color: Colors.white.withValues(alpha: 0.08),
                                ),
                                Expanded(child: _buildRightContentPane()),
                              ],
                            );
                          },
                        ),
                      ),
                    ),
                  ],
                ),

                // Right-side Slide-Over Inspector Drawer for Add / Edit Resource
                if (_isAddingResource) ...[
                  Positioned.fill(
                    child: GestureDetector(
                      onTap: _closeInlineResourceAddition,
                      child: AnimatedContainer(
                        duration: const Duration(milliseconds: 180),
                        color: Colors.black.withValues(alpha: 0.45),
                      ),
                    ),
                  ),
                  Align(
                    alignment: Alignment.centerRight,
                    child: LayoutBuilder(
                      builder: (context, constraints) {
                        final drawerWidth = constraints.maxWidth > 500 ? 450.0 : constraints.maxWidth * 0.92;
                        return Container(
                          width: drawerWidth,
                          height: double.infinity,
                          decoration: BoxDecoration(
                            color: AegisTheme.surface,
                            border: Border(
                              left: BorderSide(color: Colors.white.withValues(alpha: 0.12)),
                            ),
                            boxShadow: [
                              BoxShadow(
                                color: Colors.black.withValues(alpha: 0.45),
                                blurRadius: 24,
                                offset: const Offset(-6, 0),
                              ),
                            ],
                          ),
                          child: Column(
                            children: [
                              Container(
                                height: 52,
                                padding: const EdgeInsets.symmetric(horizontal: 20),
                                decoration: BoxDecoration(
                                  border: Border(
                                    bottom: BorderSide(color: Colors.white.withValues(alpha: 0.08)),
                                  ),
                                ),
                                child: Row(
                                  children: [
                                    const Icon(Icons.tune, size: 16, color: AegisTheme.aegisBlue),
                                    const SizedBox(width: 8),
                                    Expanded(
                                      child: Text(
                                        _editingResourceIndex != null ? 'Edit resource' : 'Add resource',
                                        style: const TextStyle(
                                          fontSize: 14,
                                          fontWeight: FontWeight.w600,
                                          color: AegisTheme.textPrimary,
                                        ),
                                      ),
                                    ),
                                    IconButton(
                                      icon: const Icon(Icons.close, size: 18, color: AegisTheme.textSecondary),
                                      onPressed: _closeInlineResourceAddition,
                                      tooltip: 'Close',
                                      splashRadius: 18,
                                    ),
                                  ],
                                ),
                              ),
                              Expanded(
                                child: SingleChildScrollView(
                                  padding: const EdgeInsets.all(20),
                                  child: _buildInlineResourceAdditionForm(),
                                ),
                              ),
                            ],
                          ),
                        );
                      },
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // Left Pane: Workspace Details (Flat Inspector Style)
  // ---------------------------------------------------------------------------
  Widget _buildWorkspaceDetailsArea({bool compact = false}) {
    final issueCount = _resources.where((r) => _validateResourcePreExecution(r).isNotEmpty).length;

    return Container(
      padding: EdgeInsets.all(compact ? 16.0 : 24.0),
      color: AegisTheme.background,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Workspace details',
            style: TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.w600,
              color: AegisTheme.textPrimary,
            ),
          ),
          const SizedBox(height: 16),
          TextFormField(
            controller: _nameController,
            style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
            decoration: InputDecoration(
              labelText: 'Workspace name',
              hintText: 'e.g., Daily Engineering',
              labelStyle: const TextStyle(color: AegisTheme.textSecondary, fontSize: 12),
              hintStyle: const TextStyle(color: Colors.white24, fontSize: 12),
              filled: true,
              fillColor: AegisTheme.surface,
              contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
              enabledBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(6),
                borderSide: BorderSide(color: Colors.white.withValues(alpha: 0.10)),
              ),
              focusedBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(6),
                borderSide: const BorderSide(color: AegisTheme.aegisBlue),
              ),
              errorBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(6),
                borderSide: const BorderSide(color: AegisTheme.aegisBlue),
              ),
              focusedErrorBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(6),
                borderSide: const BorderSide(color: AegisTheme.aegisBlue),
              ),
            ),
            validator: (value) {
              if (value == null || value.trim().isEmpty) {
                return 'Workspace name is required';
              }
              return null;
            },
          ),
          const SizedBox(height: 14),
          TextFormField(
            controller: _descriptionController,
            style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
            decoration: InputDecoration(
              labelText: 'Description (optional)',
              hintText: 'Briefly describe this workspace...',
              alignLabelWithHint: true,
              labelStyle: const TextStyle(color: AegisTheme.textSecondary, fontSize: 12),
              hintStyle: const TextStyle(color: Colors.white24, fontSize: 12),
              filled: true,
              fillColor: AegisTheme.surface,
              contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
              enabledBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(6),
                borderSide: BorderSide(color: Colors.white.withValues(alpha: 0.10)),
              ),
              focusedBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(6),
                borderSide: const BorderSide(color: AegisTheme.aegisBlue),
              ),
            ),
            maxLines: compact ? 2 : 3,
          ),
          if (!compact) ...[
            const Spacer(),
            Container(
              padding: const EdgeInsets.only(top: 16),
              decoration: BoxDecoration(
                border: Border(
                  top: BorderSide(color: Colors.white.withValues(alpha: 0.08)),
                ),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text(
                        'Configured resources',
                        style: TextStyle(fontSize: 12, color: AegisTheme.textSecondary),
                      ),
                      Text(
                        '${_resources.length}',
                        style: const TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                          color: AegisTheme.textPrimary,
                          fontFeatures: [FontFeature.tabularFigures()],
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text(
                        'Validation',
                        style: TextStyle(fontSize: 12, color: AegisTheme.textSecondary),
                      ),
                      Text(
                        _resources.isEmpty
                            ? 'No resources'
                            : (issueCount > 0 ? '$issueCount warning${issueCount == 1 ? '' : 's'}' : 'Ready'),
                        style: TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w500,
                          color: issueCount > 0 ? AegisTheme.aegisBlue : AegisTheme.textPrimary,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // Right Pane: Segmented Tab Toggle (Resources | Execution Flow)
  // ---------------------------------------------------------------------------
  Widget _buildRightContentPane() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
          decoration: BoxDecoration(
            border: Border(
              bottom: BorderSide(color: Colors.white.withValues(alpha: 0.08)),
            ),
          ),
          child: Row(
            children: [
              // Apple / 21st.dev style segmented control
              Container(
                padding: const EdgeInsets.all(3),
                decoration: BoxDecoration(
                  color: AegisTheme.surface,
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: Colors.white.withValues(alpha: 0.08)),
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    _buildSegmentTab(
                      label: 'Resources (${_resources.length})',
                      selected: _rightTabIndex == 0,
                      onTap: () => setState(() => _rightTabIndex = 0),
                    ),
                    const SizedBox(width: 2),
                    _buildSegmentTab(
                      label: 'Execution flow',
                      selected: _rightTabIndex == 1,
                      onTap: () => setState(() => _rightTabIndex = 1),
                    ),
                  ],
                ),
              ),
              const Spacer(),
              ElevatedButton.icon(
                onPressed: _openInlineResourceAddition,
                icon: const Icon(Icons.add, size: 15),
                label: const Text('Add resource'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: AegisTheme.aegisBlue,
                  foregroundColor: Colors.white,
                  elevation: 0,
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  minimumSize: const Size(0, 32),
                  textStyle: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                ),
              ),
            ],
          ),
        ),
        Expanded(
          child: _rightTabIndex == 0
              ? _buildAddedResourcesArea()
              : SingleChildScrollView(
                  padding: const EdgeInsets.all(24),
                  child: _buildExecutionFlowArea(),
                ),
        ),
      ],
    );
  }

  Widget _buildSegmentTab({
    required String label,
    required bool selected,
    required VoidCallback onTap,
  }) {
    return GestureDetector(
      onTap: onTap,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 140),
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
        decoration: BoxDecoration(
          color: selected ? AegisTheme.background : Colors.transparent,
          borderRadius: BorderRadius.circular(6),
          border: Border.all(
            color: selected ? Colors.white.withValues(alpha: 0.10) : Colors.transparent,
          ),
        ),
        child: Text(
          label,
          style: TextStyle(
            fontSize: 12,
            fontWeight: selected ? FontWeight.w600 : FontWeight.w400,
            color: selected ? AegisTheme.textPrimary : AegisTheme.textSecondary,
          ),
        ),
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // Slide-Over Resource Configuration Form
  // ---------------------------------------------------------------------------
  Widget _buildInlineResourceAdditionForm() {
    return Form(
      key: _inlineFormKey,
      child: Column(
        key: const ValueKey('resource-inline-form'),
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // 1. Application Selection
          const Text(
            'Application',
            style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: AegisTheme.textSecondary),
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: TextFormField(
                  controller: _appSearchController,
                  style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
                  onFieldSubmitted: (val) {
                    if (val.trim().isNotEmpty && _selectedApp == null) {
                      _onSelectManualApp(val.trim());
                    }
                  },
                  decoration: InputDecoration(
                    hintText: 'Search applications (e.g., Code, Chrome, Terminal)...',
                    hintStyle: const TextStyle(color: Colors.white24, fontSize: 13),
                    prefixIcon: const Icon(Icons.search, size: 16, color: AegisTheme.textSecondary),
                    contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                    filled: true,
                    fillColor: AegisTheme.background,
                    border: OutlineInputBorder(borderRadius: BorderRadius.circular(6), borderSide: const BorderSide(color: Colors.white24)),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              OutlinedButton.icon(
                onPressed: _pickManualExecutable,
                icon: const Icon(Icons.folder_open, size: 14),
                label: const Text('Browse .exe', style: TextStyle(fontSize: 12)),
                style: OutlinedButton.styleFrom(
                  foregroundColor: AegisTheme.textPrimary,
                  side: const BorderSide(color: Colors.white24),
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                ),
              ),
            ],
          ),

          // Loading indicator while discovering
          if (_isDiscovering) ...[
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 6.0),
              child: Row(
                children: [
                  SizedBox(
                    width: 14,
                    height: 14,
                    child: CircularProgressIndicator(strokeWidth: 2, valueColor: AlwaysStoppedAnimation(AegisTheme.aegisBlue)),
                  ),
                  SizedBox(width: 8),
                  Text('Loading applications...', style: TextStyle(fontSize: 12, color: AegisTheme.textSecondary)),
                ],
              ),
            ),
          ],

          // Discovered Apps Chips
          if (_knownApps.isNotEmpty) ...[
            const SizedBox(height: 8),
            Builder(
              builder: (context) {
                final displayed = _appSearchController.text.trim().isEmpty ? _knownApps : _filteredApps;
                if (displayed.isEmpty && _appSearchController.text.trim().isNotEmpty) {
                  return const Padding(
                    padding: EdgeInsets.symmetric(vertical: 4.0),
                    child: Text(
                      'No matching applications found.',
                      style: TextStyle(fontSize: 12, color: AegisTheme.textSecondary, fontStyle: FontStyle.italic),
                    ),
                  );
                }
                return SizedBox(
                  height: 38,
                  child: ListView.builder(
                    scrollDirection: Axis.horizontal,
                    itemCount: displayed.length,
                    itemBuilder: (context, idx) {
                      final app = displayed[idx];
                      final isSelected = !_isManualExec && _selectedAppPath == app['executable_path'];
                      return Padding(
                        padding: const EdgeInsets.only(right: 6.0),
                        child: ChoiceChip(
                          label: Text(
                            app['display_name'] ?? 'App',
                            style: TextStyle(
                              fontSize: 12,
                              color: isSelected ? Colors.white : AegisTheme.textSecondary,
                              fontWeight: isSelected ? FontWeight.w600 : FontWeight.normal,
                            ),
                          ),
                          selected: isSelected,
                          selectedColor: AegisTheme.aegisBlue,
                          backgroundColor: AegisTheme.background,
                          side: BorderSide(color: isSelected ? AegisTheme.aegisBlue : Colors.white10),
                          onSelected: (selected) {
                            if (selected) {
                              _onSelectApp(app);
                            } else {
                              _clearSelectedApp();
                            }
                          },
                        ),
                      );
                    },
                  ),
                );
              },
            ),
          ],

          if (_hasSelectedApp) ...[
            const SizedBox(height: 8),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
              decoration: BoxDecoration(
                color: AegisTheme.background,
                borderRadius: BorderRadius.circular(6),
                border: Border.all(color: Colors.white10),
              ),
              child: Row(
                children: [
                  const Icon(Icons.check_circle, size: 14, color: Colors.greenAccent),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      'Selected: ${_selectedAppName ?? "Executable"} (${_manualExecController.text})',
                      style: const TextStyle(fontSize: 12, color: AegisTheme.textSecondary),
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                  InkWell(
                    onTap: _clearSelectedApp,
                    child: const Padding(
                      padding: EdgeInsets.all(2.0),
                      child: Icon(Icons.close, size: 14, color: AegisTheme.textSecondary),
                    ),
                  ),
                ],
              ),
            ),
          ],

          // 2. Context Model Configuration (ONLY SHOWN WHEN APPLICATION IS SELECTED)
          if (_hasSelectedApp) ...[
            const SizedBox(height: 18),
            const Text(
              '2. CONFIGURE CONTEXT',
              style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, letterSpacing: 1.0, color: AegisTheme.textSecondary),
            ),
            const SizedBox(height: 8),

            // Context Type Selector Chips (Dynamically filtered based on Application Intelligence)
            Builder(
              builder: (context) {
                final allowed = _computeSupportedContexts(_selectedApp);
                final allChips = <String, Map<String, dynamic>>{
                  'none': {'label': 'Application Only', 'icon': Icons.crop_square},
                  'file_folder': {'label': 'File / Folder', 'icon': Icons.folder_outlined},
                  'folder_only': {'label': 'Folder', 'icon': Icons.folder_outlined},
                  'file_only': {'label': 'File', 'icon': Icons.insert_drive_file_outlined},
                  'website': {'label': 'Website', 'icon': Icons.public},
                  'virtual_machine': {'label': 'Virtual Machine', 'icon': Icons.computer},
                  'vault': {'label': 'Vault', 'icon': Icons.shield_outlined},
                  'documents': {'label': 'Documents', 'icon': Icons.library_books_outlined},
                };

                return Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: allowed.map((typeKey) {
                    final meta = allChips[typeKey] ?? {'label': typeKey, 'icon': Icons.extension};
                    return _buildContextTypeChip(typeKey, meta['label'] as String, meta['icon'] as IconData);
                  }).toList(),
                );
              },
            ),
            const SizedBox(height: 14),

            // Dynamic Context Inputs
            _buildDynamicContextInputs(),

            const SizedBox(height: 16),

            // Resource Name Input
            TextFormField(
              controller: _resourceNameController,
              style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
              decoration: const InputDecoration(
                labelText: 'Resource Display Name',
                hintText: 'e.g., VS Code (Frontend) or Chrome (Docs)',
                labelStyle: TextStyle(color: AegisTheme.textSecondary, fontSize: 13),
                contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                enabledBorder: OutlineInputBorder(borderSide: BorderSide(color: Colors.white24)),
                focusedBorder: OutlineInputBorder(borderSide: BorderSide(color: AegisTheme.aegisBlue)),
              ),
              validator: (value) {
                if (value == null || value.trim().isEmpty) {
                  return 'Resource name is required';
                }
                return null;
              },
            ),
            const SizedBox(height: 16),
          ],

          // Action Buttons
          Row(
            mainAxisAlignment: MainAxisAlignment.end,
            children: [
              OutlinedButton(
                onPressed: _closeInlineResourceAddition,
                style: OutlinedButton.styleFrom(
                  foregroundColor: AegisTheme.textSecondary,
                  side: const BorderSide(color: Colors.white24),
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                ),
                child: const Text('Cancel'),
              ),
              if (_hasSelectedApp) ...[
                const SizedBox(width: 10),
                ElevatedButton.icon(
                  onPressed: _addResourceToWorkspace,
                  icon: Icon(_editingResourceIndex != null ? Icons.check : Icons.add, size: 16),
                  label: Text(_editingResourceIndex != null ? 'Update Resource' : 'Add to Workspace'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AegisTheme.aegisBlue,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                  ),
                ),
              ],
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildContextTypeChip(String typeKey, String label, IconData icon) {
    final isSelected = _selectedContextType == typeKey;
    return ChoiceChip(
      avatar: Icon(icon, size: 14, color: isSelected ? Colors.white : AegisTheme.textSecondary),
      label: Text(label, style: TextStyle(fontSize: 11, color: isSelected ? Colors.white : AegisTheme.textSecondary)),
      selected: isSelected,
      selectedColor: AegisTheme.aegisBlue,
      backgroundColor: AegisTheme.background,
      side: BorderSide(color: isSelected ? AegisTheme.aegisBlue : Colors.white10),
      onSelected: (selected) {
        if (selected) {
          setState(() {
            _selectedContextType = typeKey;
            _updateDefaultResourceName();
          });
        }
      },
    );
  }

  Widget _buildDynamicContextInputs() {
    switch (_selectedContextType) {
      case 'file_folder':
      case 'folder_only':
      case 'file_only':
        final selectedPath = _contextPathController.text.trim();
        final allowFolder = _selectedContextType != 'file_only';
        final allowFile = _selectedContextType != 'folder_only';
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                if (allowFolder)
                  ElevatedButton.icon(
                    onPressed: () {
                      setState(() => _isFolder = true);
                      _pickContextPath(folderOnly: true);
                    },
                    icon: const Icon(Icons.folder_open, size: 15),
                    label: const Text('Choose Folder', style: TextStyle(fontSize: 12)),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: _isFolder && selectedPath.isNotEmpty
                          ? AegisTheme.aegisBlue
                          : AegisTheme.surface,
                      foregroundColor: Colors.white,
                      side: const BorderSide(color: Colors.white24),
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    ),
                  ),
                if (allowFolder && allowFile) const SizedBox(width: 8),
                if (allowFile)
                  ElevatedButton.icon(
                    onPressed: () {
                      setState(() => _isFolder = false);
                      _pickContextPath(folderOnly: false);
                    },
                    icon: const Icon(Icons.insert_drive_file_outlined, size: 15),
                    label: const Text('Choose File', style: TextStyle(fontSize: 12)),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: !_isFolder && selectedPath.isNotEmpty
                          ? AegisTheme.aegisBlue
                          : AegisTheme.surface,
                      foregroundColor: Colors.white,
                      side: const BorderSide(color: Colors.white24),
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    ),
                  ),
              ],
            ),
            const SizedBox(height: 10),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
              decoration: BoxDecoration(
                color: AegisTheme.background,
                borderRadius: BorderRadius.circular(6),
                border: Border.all(
                  color: selectedPath.isEmpty ? Colors.white24 : AegisTheme.aegisBlue.withValues(alpha: 0.6),
                ),
              ),
              child: Row(
                children: [
                  Icon(
                    _isFolder ? Icons.folder : Icons.insert_drive_file,
                    size: 16,
                    color: selectedPath.isEmpty ? AegisTheme.textSecondary : AegisTheme.aegisBlue,
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      selectedPath.isEmpty
                          ? 'No folder or file selected yet'
                          : selectedPath,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        color: selectedPath.isEmpty ? AegisTheme.textSecondary : AegisTheme.textPrimary,
                        fontSize: 12,
                      ),
                    ),
                  ),
                  if (selectedPath.isNotEmpty)
                    IconButton(
                      icon: const Icon(Icons.close, size: 15, color: AegisTheme.textSecondary),
                      padding: EdgeInsets.zero,
                      constraints: const BoxConstraints(),
                      onPressed: () {
                        setState(() {
                          _contextPathController.clear();
                          _updateDefaultResourceName();
                        });
                      },
                    ),
                ],
              ),
            ),
          ],
        );

      case 'website':
        return TextFormField(
          controller: _contextUrlController,
          style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
          decoration: const InputDecoration(
            labelText: 'Website URL',
            hintText: 'https://github.com or https://localhost:3000',
            labelStyle: TextStyle(color: AegisTheme.textSecondary, fontSize: 13),
            contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10),
            enabledBorder: OutlineInputBorder(borderSide: BorderSide(color: Colors.white24)),
            focusedBorder: OutlineInputBorder(borderSide: BorderSide(color: AegisTheme.aegisBlue)),
          ),
          onChanged: (_) => _updateDefaultResourceName(),
          validator: (v) => (v == null || v.trim().isEmpty) ? 'URL is required' : null,
        );

      case 'browser_website':
        return Column(
          children: [
            DropdownButtonFormField<String>(
              value: _availableBrowsers.contains(_contextBrowserController.text)
                  ? _contextBrowserController.text
                  : (_availableBrowsers.isNotEmpty ? _availableBrowsers.first : null),
              dropdownColor: AegisTheme.surface,
              style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
              decoration: const InputDecoration(
                labelText: 'Browser',
                labelStyle: TextStyle(color: AegisTheme.textSecondary, fontSize: 13),
                contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                enabledBorder: OutlineInputBorder(borderSide: BorderSide(color: Colors.white24)),
              ),
              items: _availableBrowsers
                  .map((b) => DropdownMenuItem(value: b, child: Text(b)))
                  .toList(),
              onChanged: (val) {
                if (val != null) {
                  setState(() {
                    _contextBrowserController.text = val;
                  });
                }
              },
            ),
            const SizedBox(height: 10),
            TextFormField(
              controller: _contextUrlController,
              style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
              decoration: const InputDecoration(
                labelText: 'Target URL',
                hintText: 'https://...',
                labelStyle: TextStyle(color: AegisTheme.textSecondary, fontSize: 13),
                contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                enabledBorder: OutlineInputBorder(borderSide: BorderSide(color: Colors.white24)),
              ),
              onChanged: (_) => _updateDefaultResourceName(),
              validator: (v) => (v == null || v.trim().isEmpty) ? 'URL is required' : null,
            ),
          ],
        );

      case 'browser_profile_website':
        return Column(
          children: [
            Row(
              children: [
                Expanded(
                  flex: 3,
                  child: DropdownButtonFormField<String>(
                    value: _availableBrowsers.contains(_contextBrowserController.text)
                        ? _contextBrowserController.text
                        : (_availableBrowsers.isNotEmpty ? _availableBrowsers.first : null),
                    dropdownColor: AegisTheme.surface,
                    style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
                    decoration: const InputDecoration(
                      labelText: 'Browser',
                      labelStyle: TextStyle(color: AegisTheme.textSecondary, fontSize: 13),
                      contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                      enabledBorder: OutlineInputBorder(borderSide: BorderSide(color: Colors.white24)),
                    ),
                    items: _availableBrowsers
                        .map((b) => DropdownMenuItem(value: b, child: Text(b)))
                        .toList(),
                    onChanged: (val) {
                      if (val != null) {
                        setState(() {
                          _contextBrowserController.text = val;
                        });
                      }
                    },
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  flex: 2,
                  child: TextFormField(
                    controller: _contextProfileController,
                    style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
                    decoration: const InputDecoration(
                      labelText: 'Profile',
                      hintText: 'Default / Profile 1',
                      labelStyle: TextStyle(color: AegisTheme.textSecondary, fontSize: 13),
                      contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                      enabledBorder: OutlineInputBorder(borderSide: BorderSide(color: Colors.white24)),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            TextFormField(
              controller: _contextUrlController,
              style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
              decoration: const InputDecoration(
                labelText: 'Target URL',
                hintText: 'https://...',
                labelStyle: TextStyle(color: AegisTheme.textSecondary, fontSize: 13),
                contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                enabledBorder: OutlineInputBorder(borderSide: BorderSide(color: Colors.white24)),
              ),
              onChanged: (_) => _updateDefaultResourceName(),
              validator: (v) => (v == null || v.trim().isEmpty) ? 'URL is required' : null,
            ),
          ],
        );

      case 'browser_profile_group':
        return Column(
          children: [
            Row(
              children: [
                Expanded(
                  flex: 3,
                  child: DropdownButtonFormField<String>(
                    value: _availableBrowsers.contains(_contextBrowserController.text)
                        ? _contextBrowserController.text
                        : (_availableBrowsers.isNotEmpty ? _availableBrowsers.first : null),
                    dropdownColor: AegisTheme.surface,
                    style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
                    decoration: const InputDecoration(
                      labelText: 'Browser',
                      labelStyle: TextStyle(color: AegisTheme.textSecondary, fontSize: 13),
                      contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                      enabledBorder: OutlineInputBorder(borderSide: BorderSide(color: Colors.white24)),
                    ),
                    items: _availableBrowsers
                        .map((b) => DropdownMenuItem(value: b, child: Text(b)))
                        .toList(),
                    onChanged: (val) {
                      if (val != null) {
                        setState(() {
                          _contextBrowserController.text = val;
                        });
                      }
                    },
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  flex: 2,
                  child: TextFormField(
                    controller: _contextProfileController,
                    style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
                    decoration: const InputDecoration(
                      labelText: 'Profile',
                      hintText: 'Default',
                      labelStyle: TextStyle(color: AegisTheme.textSecondary, fontSize: 13),
                      contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                      enabledBorder: OutlineInputBorder(borderSide: BorderSide(color: Colors.white24)),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            TextFormField(
              controller: _contextTabGroupController,
              style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
              decoration: const InputDecoration(
                labelText: 'Tab Group Name',
                hintText: 'e.g., Daily Monitoring or Project Docs',
                labelStyle: TextStyle(color: AegisTheme.textSecondary, fontSize: 13),
                contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                enabledBorder: OutlineInputBorder(borderSide: BorderSide(color: Colors.white24)),
              ),
              onChanged: (_) => _updateDefaultResourceName(),
            ),
            const SizedBox(height: 10),
            TextFormField(
              controller: _contextGroupUrlsController,
              style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
              decoration: const InputDecoration(
                labelText: 'Tab URLs (One per line or semicolon separated)',
                hintText: "https://github.com\nhttps://google.com",
                labelStyle: TextStyle(color: AegisTheme.textSecondary, fontSize: 13),
                contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                enabledBorder: OutlineInputBorder(borderSide: BorderSide(color: Colors.white24)),
              ),
              maxLines: 2,
              validator: (v) => (v == null || v.trim().isEmpty) ? 'At least one URL is required' : null,
            ),
          ],
        );

      case 'virtual_machine':
        return TextFormField(
          controller: _contextVmController,
          style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
          decoration: const InputDecoration(
            labelText: 'Virtual Machine Name / Identifier',
            hintText: 'e.g., Ubuntu-Dev or Win11-Test',
            labelStyle: TextStyle(color: AegisTheme.textSecondary, fontSize: 13),
            contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10),
            enabledBorder: OutlineInputBorder(borderSide: BorderSide(color: Colors.white24)),
          ),
          onChanged: (_) => _updateDefaultResourceName(),
          validator: (v) => (v == null || v.trim().isEmpty) ? 'VM name is required' : null,
        );

      case 'vault':
        return Column(
          children: [
            TextFormField(
              controller: _contextVaultNameController,
              style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
              decoration: const InputDecoration(
                labelText: 'Vault Name',
                hintText: 'e.g., Work Vault or Personal Knowledge',
                labelStyle: TextStyle(color: AegisTheme.textSecondary, fontSize: 13),
                contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                enabledBorder: OutlineInputBorder(borderSide: BorderSide(color: Colors.white24)),
              ),
              onChanged: (_) => _updateDefaultResourceName(),
              validator: (v) => (v == null || v.trim().isEmpty) ? 'Vault name is required' : null,
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: TextFormField(
                    controller: _contextVaultPathController,
                    style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
                    decoration: const InputDecoration(
                      labelText: 'Vault Path (Optional)',
                      hintText: r'C:\vaults\work',
                      labelStyle: TextStyle(color: AegisTheme.textSecondary, fontSize: 13),
                      contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                      enabledBorder: OutlineInputBorder(borderSide: BorderSide(color: Colors.white24)),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                OutlinedButton.icon(
                  onPressed: () async {
                    final path = await FilePicker.platform.getDirectoryPath(dialogTitle: 'Select Vault Folder');
                    if (path != null) {
                      setState(() {
                        _contextVaultPathController.text = path;
                      });
                    }
                  },
                  icon: const Icon(Icons.folder_open, size: 14),
                  label: const Text('Browse', style: TextStyle(fontSize: 12)),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: AegisTheme.textPrimary,
                    side: const BorderSide(color: Colors.white24),
                  ),
                ),
              ],
            ),
          ],
        );

      case 'documents':
        return TextFormField(
          controller: _contextDocumentsController,
          style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
          decoration: const InputDecoration(
            labelText: 'Document Paths (Semicolon or newline separated)',
            hintText: r'C:\docs\spec.pdf; C:\docs\diagram.png',
            labelStyle: TextStyle(color: AegisTheme.textSecondary, fontSize: 13),
            contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10),
            enabledBorder: OutlineInputBorder(borderSide: BorderSide(color: Colors.white24)),
          ),
          maxLines: 2,
        );

      case 'none':
      default:
        return Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          decoration: BoxDecoration(
            color: AegisTheme.background,
            borderRadius: BorderRadius.circular(6),
          ),
          child: const Row(
            children: [
              Icon(Icons.info_outline, size: 14, color: AegisTheme.textSecondary),
              SizedBox(width: 8),
              Expanded(
                child: Text(
                  'Application will launch without any specific file or contextual arguments.',
                  style: TextStyle(fontSize: 12, color: AegisTheme.textSecondary),
                ),
              ),
            ],
          ),
        );
    }
  }

  // ---------------------------------------------------------------------------
  // Area 3: Added Resources (Workspace Resource Inventory & Reordering)
  // ---------------------------------------------------------------------------
  // Area 3: Resources List (Flat, Hairline-Separated Rows)
  // ---------------------------------------------------------------------------
  Widget _buildAddedResourcesArea() {
    if (_resources.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(32.0),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.layers_outlined, size: 36, color: AegisTheme.textSecondary.withValues(alpha: 0.45)),
              const SizedBox(height: 12),
              const Text(
                'No resources yet',
                style: TextStyle(
                  color: AegisTheme.textPrimary,
                  fontSize: 14,
                  fontWeight: FontWeight.w500,
                ),
              ),
              const SizedBox(height: 6),
              const Text(
                'Add applications, files, folders, or websites to launch with this workspace.',
                textAlign: TextAlign.center,
                style: TextStyle(color: AegisTheme.textSecondary, fontSize: 12),
              ),
              const SizedBox(height: 16),
              ElevatedButton.icon(
                onPressed: _openInlineResourceAddition,
                icon: const Icon(Icons.add, size: 15),
                label: const Text('Add resource'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: AegisTheme.aegisBlue,
                  foregroundColor: Colors.white,
                  elevation: 0,
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                ),
              ),
            ],
          ),
        ),
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(24, 12, 24, 8),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text(
                'Launch sequence',
                style: TextStyle(fontSize: 12, fontWeight: FontWeight.w500, color: AegisTheme.textSecondary),
              ),
              Text(
                'Drag handle to reorder',
                style: TextStyle(fontSize: 11, color: AegisTheme.textSecondary.withValues(alpha: 0.7)),
              ),
            ],
          ),
        ),
        Expanded(
          child: ReorderableListView.builder(
            padding: const EdgeInsets.symmetric(horizontal: 24),
            buildDefaultDragHandles: false,
            itemCount: _resources.length,
            onReorder: (oldIndex, newIndex) {
              setState(() {
                if (newIndex > oldIndex) newIndex -= 1;
                final item = _resources.removeAt(oldIndex);
                _resources.insert(newIndex, item);
                _isDirty = true;
              });
            },
            itemBuilder: (context, index) {
              final resource = _resources[index];
              return Container(
                key: ValueKey(resource.id),
                padding: const EdgeInsets.symmetric(vertical: 12.0),
                decoration: BoxDecoration(
                  color: AegisTheme.background,
                  border: Border(
                    bottom: BorderSide(color: Colors.white.withValues(alpha: 0.06)),
                  ),
                ),
                child: Row(
                  children: [
                    ReorderableDragStartListener(
                      index: index,
                      child: MouseRegion(
                        cursor: SystemMouseCursors.grab,
                        child: Padding(
                          padding: const EdgeInsets.only(right: 12.0),
                          child: Icon(
                            Icons.drag_indicator,
                            color: AegisTheme.textSecondary.withValues(alpha: 0.6),
                            size: 18,
                          ),
                        ),
                      ),
                    ),
                    SizedBox(
                      width: 22,
                      child: Text(
                        '${index + 1}',
                        style: const TextStyle(
                          color: AegisTheme.textSecondary,
                          fontSize: 12,
                          fontWeight: FontWeight.w500,
                          fontFeatures: [FontFeature.tabularFigures()],
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    Container(
                      width: 30,
                      height: 30,
                      decoration: BoxDecoration(
                        color: AegisTheme.surface,
                        borderRadius: BorderRadius.circular(6),
                        border: Border.all(color: Colors.white.withValues(alpha: 0.08)),
                      ),
                      child: Icon(
                        _getResourceIcon(resource),
                        color: AegisTheme.aegisBlue,
                        size: 16,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            resource.name,
                            style: const TextStyle(
                              fontSize: 13,
                              fontWeight: FontWeight.w500,
                              color: AegisTheme.textPrimary,
                            ),
                            overflow: TextOverflow.ellipsis,
                          ),
                          const SizedBox(height: 2),
                          Text(
                            _getContextSummary(resource),
                            style: GoogleFonts.ibmPlexMono(
                              fontSize: 11,
                              color: AegisTheme.textSecondary,
                            ),
                            overflow: TextOverflow.ellipsis,
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 8),
                    IconButton(
                      tooltip: 'Edit resource',
                      icon: const Icon(Icons.edit_outlined, color: AegisTheme.textSecondary, size: 17),
                      onPressed: () => _editExistingResource(index),
                      splashRadius: 16,
                    ),
                    IconButton(
                      tooltip: 'Remove resource',
                      icon: const Icon(Icons.delete_outline, color: AegisTheme.textSecondary, size: 17),
                      onPressed: () {
                        setState(() {
                          _resources.removeAt(index);
                          _isDirty = true;
                        });
                      },
                      splashRadius: 16,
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

  // ---------------------------------------------------------------------------
  // Area 4: Execution Flow (Dependency & Execution Tree Visualization)
  // ---------------------------------------------------------------------------
  Widget _buildExecutionFlowArea() {
    final hasResources = _resources.isNotEmpty;
    bool anyResourceHasIssues = false;
    for (final res in _resources) {
      if (_validateResourcePreExecution(res).isNotEmpty) {
        anyResourceHasIssues = true;
        break;
      }
    }

    return Container(
      padding: const EdgeInsets.all(20.0),
      decoration: BoxDecoration(
        color: AegisTheme.surface,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: Colors.white10),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Row(
                children: [
                  Icon(Icons.account_tree_outlined, size: 16, color: AegisTheme.aegisBlue),
                  SizedBox(width: 8),
                  Text(
                    'EXECUTION FLOW',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.bold,
                      letterSpacing: 1.2,
                      color: AegisTheme.textSecondary,
                    ),
                  ),
                ],
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                decoration: BoxDecoration(
                  color: anyResourceHasIssues
                      ? Colors.amberAccent.withValues(alpha: 0.15)
                      : (hasResources
                          ? Colors.greenAccent.withValues(alpha: 0.15)
                          : AegisTheme.background),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(
                    color: anyResourceHasIssues
                        ? Colors.amberAccent.withValues(alpha: 0.5)
                        : (hasResources ? Colors.greenAccent.withValues(alpha: 0.5) : Colors.white10),
                  ),
                ),
                child: Text(
                  anyResourceHasIssues
                      ? 'Pre-Execution Warnings'
                      : (hasResources ? 'Execution Tree Ready' : 'Empty Flow'),
                  style: TextStyle(
                    fontSize: 10,
                    fontWeight: FontWeight.bold,
                    color: anyResourceHasIssues
                        ? Colors.amberAccent
                        : (hasResources ? Colors.greenAccent : AegisTheme.textSecondary),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          const Text(
            'Structural execution tree representing stage sequencing, dependencies, and configuration validation.',
            style: TextStyle(fontSize: 11, color: AegisTheme.textSecondary),
          ),
          const SizedBox(height: 16),

          if (!hasResources)
            Container(
              width: double.infinity,
              padding: const EdgeInsets.symmetric(vertical: 28.0, horizontal: 16.0),
              decoration: BoxDecoration(
                color: AegisTheme.background.withValues(alpha: 0.3),
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: Colors.white10),
              ),
              child: const Center(
                child: Text(
                  'Execution sequence will be displayed here once resources are added.',
                  style: TextStyle(fontSize: 12, color: AegisTheme.textSecondary),
                ),
              ),
            )
          else ...[
            // Root Workspace Node in Tree
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 12.0, vertical: 10.0),
              decoration: BoxDecoration(
                color: AegisTheme.background,
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: AegisTheme.aegisBlue.withValues(alpha: 0.4)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.hub, size: 16, color: AegisTheme.aegisBlue),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      _nameController.text.trim().isNotEmpty
                          ? 'Workspace Root: ${_nameController.text.trim()}'
                          : 'Workspace Root (Execution Pipeline)',
                      style: const TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                        color: AegisTheme.textPrimary,
                      ),
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                  const SizedBox(width: 8),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                    decoration: BoxDecoration(
                      color: AegisTheme.aegisBlue.withValues(alpha: 0.15),
                      borderRadius: BorderRadius.circular(4),
                    ),
                    child: Text(
                      '${_resources.length} Stages',
                      style: const TextStyle(color: AegisTheme.aegisBlue, fontSize: 10, fontWeight: FontWeight.w500),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 8),

            // Execution Stage Nodes (Tree Hierarchy)
            ...List.generate(_resources.length, (index) {
              final res = _resources[index];
              final issues = _validateResourcePreExecution(res);
              final hasIssues = issues.isNotEmpty;
              final isLast = index == _resources.length - 1;

              return Padding(
                padding: const EdgeInsets.only(left: 8.0, bottom: 8.0),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // Visual Tree Connector Line
                    Padding(
                      padding: const EdgeInsets.only(top: 10.0, right: 8.0),
                      child: Text(
                        isLast ? '└──' : '├──',
                        style: GoogleFonts.firaCode(
                          color: AegisTheme.aegisBlue.withValues(alpha: 0.6),
                          fontSize: 13,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),

                    // Stage Node Card
                    Expanded(
                      child: Container(
                        padding: const EdgeInsets.all(12.0),
                        decoration: BoxDecoration(
                          color: AegisTheme.background,
                          borderRadius: BorderRadius.circular(8),
                          border: Border.all(
                            color: hasIssues ? Colors.amberAccent.withValues(alpha: 0.4) : Colors.white10,
                          ),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            // Node Header: Stage & Status
                            Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Row(
                                  children: [
                                    Container(
                                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                      decoration: BoxDecoration(
                                        color: AegisTheme.aegisBlue.withValues(alpha: 0.2),
                                        borderRadius: BorderRadius.circular(4),
                                      ),
                                      child: Text(
                                        'Stage ${index + 1}',
                                        style: const TextStyle(
                                          color: AegisTheme.aegisBlue,
                                          fontSize: 10,
                                          fontWeight: FontWeight.bold,
                                        ),
                                      ),
                                    ),
                                    const SizedBox(width: 8),
                                    Text(
                                      res.name,
                                      style: const TextStyle(
                                        fontSize: 12,
                                        fontWeight: FontWeight.w600,
                                        color: AegisTheme.textPrimary,
                                      ),
                                    ),
                                  ],
                                ),
                                Row(
                                  children: [
                                    Icon(
                                      hasIssues ? Icons.warning_amber_rounded : Icons.check_circle_outline,
                                      size: 13,
                                      color: hasIssues ? Colors.amberAccent : Colors.greenAccent,
                                    ),
                                    const SizedBox(width: 4),
                                    Text(
                                      hasIssues ? 'Validation Issue' : 'Ready',
                                      style: TextStyle(
                                        fontSize: 10,
                                        fontWeight: FontWeight.w500,
                                        color: hasIssues ? Colors.amberAccent : Colors.greenAccent,
                                      ),
                                    ),
                                  ],
                                ),
                              ],
                            ),
                            const SizedBox(height: 8),

                            // Tree Sub-Branches (Context, Action, Dependency)
                            Padding(
                              padding: const EdgeInsets.only(left: 4.0),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Row(
                                    children: [
                                      Text(
                                        '├─ Context: ',
                                        style: GoogleFonts.firaCode(fontSize: 11, color: AegisTheme.textSecondary),
                                      ),
                                      Expanded(
                                        child: Text(
                                          _getContextSummary(res),
                                          style: const TextStyle(fontSize: 11, color: AegisTheme.textPrimary),
                                          overflow: TextOverflow.ellipsis,
                                        ),
                                      ),
                                    ],
                                  ),
                                  const SizedBox(height: 2),
                                  Row(
                                    children: [
                                      Text(
                                        '├─ Dependency: ',
                                        style: GoogleFonts.firaCode(fontSize: 11, color: AegisTheme.textSecondary),
                                      ),
                                      Expanded(
                                        child: Text(
                                          index == 0 ? 'None (Initial Stage)' : 'Depends on Stage $index (${_resources[index - 1].name})',
                                          style: const TextStyle(fontSize: 11, color: AegisTheme.textSecondary),
                                          overflow: TextOverflow.ellipsis,
                                        ),
                                      ),
                                    ],
                                  ),
                                  const SizedBox(height: 2),
                                  Row(
                                    children: [
                                      Text(
                                        '└─ Planning: ',
                                        style: GoogleFonts.firaCode(fontSize: 11, color: AegisTheme.textSecondary),
                                      ),
                                      const Expanded(
                                        child: Text(
                                          'Context-Aware Launch & Reconciliation',
                                          style: TextStyle(fontSize: 11, color: AegisTheme.textSecondary),
                                          overflow: TextOverflow.ellipsis,
                                        ),
                                      ),
                                    ],
                                  ),
                                ],
                              ),
                            ),

                            // Pre-execution issue warnings
                            if (hasIssues) ...[
                              const SizedBox(height: 8),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                decoration: BoxDecoration(
                                  color: Colors.amberAccent.withValues(alpha: 0.1),
                                  borderRadius: BorderRadius.circular(4),
                                  border: Border.all(color: Colors.amberAccent.withValues(alpha: 0.3)),
                                ),
                                child: Row(
                                  children: [
                                    const Icon(Icons.info_outline, size: 12, color: Colors.amberAccent),
                                    const SizedBox(width: 6),
                                    Expanded(
                                      child: Text(
                                        'Notice: ${issues.join("; ")}',
                                        style: const TextStyle(color: Colors.amberAccent, fontSize: 10),
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ],
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              );
            }),
          ],
        ],
      ),
    );
  }
}
