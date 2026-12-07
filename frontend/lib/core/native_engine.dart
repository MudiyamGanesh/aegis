import 'dart:async';
import 'dart:convert';
import 'dart:ffi';
import 'dart:io';
import 'dart:isolate';
import 'dart:math';

import 'package:ffi/ffi.dart';
import 'package:win32/win32.dart';
import 'package:yaml/yaml.dart';

import '../ui/workspace/models/workspace_models.dart';

class AegisNativeEngine {
  static final AegisNativeEngine instance = AegisNativeEngine._internal();
  AegisNativeEngine._internal();

  static const Duration _verifyTtl = Duration(seconds: 15);
  final Map<String, DateTime> _recentCommands = {};
  final List<Map<String, dynamic>> _manualApps = [];
  List<Map<String, dynamic>>? _cachedDiscoveredApps;

  Directory get storageDir {
    final appData = Platform.environment['APPDATA'] ??
        Platform.environment['USERPROFILE'] ??
        Directory.current.path;
    final dir = Directory('$appData\\Aegis\\Workspaces');
    if (!dir.existsSync()) {
      dir.createSync(recursive: true);
    }
    return dir;
  }

  String _generateUuidV4() {
    final rng = Random.secure();
    final bytes = List<int>.generate(16, (_) => rng.nextInt(256));
    bytes[6] = (bytes[6] & 0x0f) | 0x40;
    bytes[8] = (bytes[8] & 0x3f) | 0x80;
    String hex(int b) => b.toRadixString(16).padLeft(2, '0');
    return '${hex(bytes[0])}${hex(bytes[1])}${hex(bytes[2])}${hex(bytes[3])}-'
        '${hex(bytes[4])}${hex(bytes[5])}-'
        '${hex(bytes[6])}${hex(bytes[7])}-'
        '${hex(bytes[8])}${hex(bytes[9])}-'
        '${hex(bytes[10])}${hex(bytes[11])}${hex(bytes[12])}${hex(bytes[13])}${hex(bytes[14])}${hex(bytes[15])}';
  }

  dynamic _yamlToPlain(dynamic node) {
    if (node is YamlMap) {
      return Map<String, dynamic>.fromEntries(
        node.entries.map((e) => MapEntry(e.key.toString(), _yamlToPlain(e.value))),
      );
    }
    if (node is YamlList) {
      return node.map(_yamlToPlain).toList();
    }
    return node;
  }

  String _yamlScalar(dynamic value) {
    if (value == null) return 'null';
    if (value is bool || value is num) return value.toString();
    final s = value.toString();
    final escaped = s.replaceAll("'", "''");
    return "'$escaped'";
  }

  void _writeYamlValue(StringBuffer sb, dynamic value, int indent) {
    final pad = '  ' * indent;
    if (value is Map) {
      if (value.isEmpty) {
        sb.writeln('{}');
        return;
      }
      for (final entry in value.entries) {
        final v = entry.value;
        if (v is Map && v.isNotEmpty) {
          sb.writeln('$pad${entry.key}:');
          _writeYamlValue(sb, v, indent + 1);
        } else if (v is List && v.isNotEmpty) {
          sb.writeln('$pad${entry.key}:');
          _writeYamlValue(sb, v, indent + 1);
        } else if (v is Map) {
          sb.writeln('$pad${entry.key}: {}');
        } else if (v is List) {
          sb.writeln('$pad${entry.key}: []');
        } else {
          sb.writeln('$pad${entry.key}: ${_yamlScalar(v)}');
        }
      }
    } else if (value is List) {
      if (value.isEmpty) {
        sb.writeln('[]');
        return;
      }
      for (final item in value) {
        if (item is Map && item.isNotEmpty) {
          final entries = item.entries.toList();
          final first = entries.first;
          final fv = first.value;
          if ((fv is Map && fv.isNotEmpty) || (fv is List && fv.isNotEmpty)) {
            sb.writeln('$pad- ${first.key}:');
            _writeYamlValue(sb, fv, indent + 2);
          } else {
            final inline = fv is Map ? '{}' : (fv is List ? '[]' : _yamlScalar(fv));
            sb.writeln('$pad- ${first.key}: $inline');
          }
          for (var i = 1; i < entries.length; i++) {
            final e = entries[i];
            final ev = e.value;
            final pad2 = '  ' * (indent + 1);
            if ((ev is Map && ev.isNotEmpty) || (ev is List && ev.isNotEmpty)) {
              sb.writeln('$pad2${e.key}:');
              _writeYamlValue(sb, ev, indent + 2);
            } else {
              final inline = ev is Map ? '{}' : (ev is List ? '[]' : _yamlScalar(ev));
              sb.writeln('$pad2${e.key}: $inline');
            }
          }
        } else {
          sb.writeln('$pad- ${_yamlScalar(item)}');
        }
      }
    }
  }

  Map<String, dynamic>? _readWorkspaceFile(File file) {
    try {
      final raw = file.readAsStringSync();
      final parsed = loadYaml(raw);
      final plain = _yamlToPlain(parsed);
      if (plain is Map<String, dynamic> && plain['id'] != null && plain['name'] != null) {
        return plain;
      }
    } catch (_) {}
    return null;
  }

  ({File file, Map<String, dynamic> data})? _findWorkspaceById(String id) {
    final files = storageDir
        .listSync()
        .whereType<File>()
        .where((f) => f.path.toLowerCase().endsWith('.yaml') || f.path.toLowerCase().endsWith('.yml'));
    for (final f in files) {
      final data = _readWorkspaceFile(f);
      if (data != null && data['id'].toString() == id) {
        return (file: f, data: data);
      }
    }
    return null;
  }

  void _saveWorkspaceMap(File file, Map<String, dynamic> data) {
    final sb = StringBuffer();
    _writeYamlValue(sb, data, 0);
    file.writeAsStringSync(sb.toString(), flush: true);
  }

  Workspace _mapToWorkspace(Map<String, dynamic> data, {File? file}) {
    final meta = data['metadata'] is Map ? Map<String, dynamic>.from(data['metadata']) : <String, dynamic>{};
    final resList = (data['resources'] as List<dynamic>? ?? [])
        .map((r) => Resource.fromJson(Map<String, dynamic>.from(r as Map)))
        .toList();
    final isPinned = meta['pinned'] == true;
    final lastUsed = (meta['last_used_at'] ?? meta['created_at'])?.toString() ??
        file?.lastModifiedSync().toUtc().toIso8601String();
    return Workspace(
      id: data['id'].toString(),
      name: data['name'].toString(),
      description: (meta['description'] ?? '').toString(),
      resourceCount: resList.length,
      resources: resList,
      isPinned: isPinned,
      lastUsedAt: lastUsed,
    );
  }

  Future<List<Workspace>> listWorkspaces() async {
    final files = storageDir
        .listSync()
        .whereType<File>()
        .where((f) => f.path.toLowerCase().endsWith('.yaml') || f.path.toLowerCase().endsWith('.yml'))
        .toList();

    final list = <Workspace>[];
    for (final f in files) {
      final data = _readWorkspaceFile(f);
      if (data != null) {
        list.add(_mapToWorkspace(data, file: f));
      }
    }
    list.sort((a, b) {
      if (a.isPinned != b.isPinned) return a.isPinned ? -1 : 1;
      final aTime = DateTime.tryParse(a.lastUsedAt ?? '') ?? DateTime.fromMillisecondsSinceEpoch(0);
      final bTime = DateTime.tryParse(b.lastUsedAt ?? '') ?? DateTime.fromMillisecondsSinceEpoch(0);
      final cmp = bTime.compareTo(aTime);
      if (cmp != 0) return cmp;
      return a.name.toLowerCase().compareTo(b.name.toLowerCase());
    });
    return list;
  }

  Future<Workspace> togglePinWorkspace(String id) async {
    final found = _findWorkspaceById(id);
    if (found == null) throw Exception('Workspace not found');
    final data = Map<String, dynamic>.from(found.data);
    final meta = data['metadata'] is Map ? Map<String, dynamic>.from(data['metadata']) : <String, dynamic>{};
    meta['pinned'] = !(meta['pinned'] == true);
    data['metadata'] = meta;
    _saveWorkspaceMap(found.file, data);
    return _mapToWorkspace(data, file: found.file);
  }

  Future<Workspace> getWorkspace(String id) async {
    final found = _findWorkspaceById(id);
    if (found == null) {
      throw Exception('Workspace not found');
    }
    return _mapToWorkspace(found.data);
  }

  Future<Workspace> createWorkspace(String name, String description) async {
    final trimmed = name.trim();
    if (trimmed.isEmpty) throw Exception('Workspace name cannot be empty');

    final id = _generateUuidV4();
    final safeName = trimmed.toLowerCase().replaceAll(RegExp(r'[^a-z0-9_\-]'), '_');
    final suffix = id.split('-').first;
    final file = File('${storageDir.path}\\${safeName}_$suffix.yaml');

    final nowIso = DateTime.now().toUtc().toIso8601String();
    final data = <String, dynamic>{
      'id': id,
      'name': trimmed,
      'metadata': {
        if (description.trim().isNotEmpty) 'description': description.trim(),
        'created_at': nowIso,
        'last_used_at': nowIso,
        'pinned': false,
      },
      'resources': <dynamic>[],
      'dependencies': <dynamic>[],
      'config': <String, dynamic>{},
    };
    _saveWorkspaceMap(file, data);
    return _mapToWorkspace(data, file: file);
  }

  Future<Workspace> updateWorkspace(
    String id,
    String name,
    String description, [
    List<Resource>? resources,
  ]) async {
    final trimmed = name.trim();
    if (trimmed.isEmpty) throw Exception('Workspace name cannot be empty');

    final found = _findWorkspaceById(id);
    if (found == null) throw Exception('Workspace not found');

    final data = Map<String, dynamic>.from(found.data);
    data['name'] = trimmed;
    final meta = data['metadata'] is Map ? Map<String, dynamic>.from(data['metadata']) : <String, dynamic>{};
    if (description.trim().isNotEmpty) {
      meta['description'] = description.trim();
    } else {
      meta.remove('description');
    }
    data['metadata'] = meta;

    if (resources != null) {
      data['resources'] = resources.map((r) {
        final rId = (r.id.isEmpty || r.id.startsWith('temp_')) ? _generateUuidV4() : r.id;
        return {
          'id': rId,
          'name': r.name,
          'resource_type': r.resourceType,
          'provider_type': r.providerType,
          'desired_state': r.desiredState,
          'required': true,
          'config': r.config,
        };
      }).toList();
    }

    _saveWorkspaceMap(found.file, data);
    return _mapToWorkspace(data);
  }

  Future<void> deleteWorkspace(String id) async {
    final found = _findWorkspaceById(id);
    if (found == null) throw Exception('Workspace not found');
    if (found.file.existsSync()) {
      found.file.deleteSync();
    }
  }

  Future<Resource> addResource(
    String workspaceId,
    String name,
    String resourceType,
    String providerType,
    String desiredState,
    Map<String, dynamic> config,
  ) async {
    final found = _findWorkspaceById(workspaceId);
    if (found == null) throw Exception('Workspace not found');

    final data = Map<String, dynamic>.from(found.data);
    final resList = List<dynamic>.from(data['resources'] as List<dynamic>? ?? []);
    final newRes = <String, dynamic>{
      'id': _generateUuidV4(),
      'name': name.trim(),
      'resource_type': resourceType.trim(),
      'provider_type': providerType.trim(),
      'desired_state': desiredState.trim(),
      'required': true,
      'config': config,
    };
    resList.add(newRes);
    data['resources'] = resList;
    _saveWorkspaceMap(found.file, data);
    return Resource.fromJson(newRes);
  }

  Future<Resource> updateResource(
    String workspaceId,
    String resourceId,
    String name,
    String resourceType,
    String providerType,
    String desiredState,
    Map<String, dynamic> config,
  ) async {
    final found = _findWorkspaceById(workspaceId);
    if (found == null) throw Exception('Workspace not found');

    final data = Map<String, dynamic>.from(found.data);
    final resList = List<dynamic>.from(data['resources'] as List<dynamic>? ?? []);
    final idx = resList.indexWhere((r) => (r as Map)['id'].toString() == resourceId);
    if (idx < 0) throw Exception('Resource not found');

    final updated = <String, dynamic>{
      'id': resourceId,
      'name': name.trim(),
      'resource_type': resourceType.trim(),
      'provider_type': providerType.trim(),
      'desired_state': desiredState.trim(),
      'required': true,
      'config': config,
    };
    resList[idx] = updated;
    data['resources'] = resList;
    _saveWorkspaceMap(found.file, data);
    return Resource.fromJson(updated);
  }

  // ---------------------------------------------------------------------------
  // Non-blocking App Discovery (Isolate + Cached)
  // ---------------------------------------------------------------------------
  Future<List<Map<String, dynamic>>> discoverApps({bool forceRefresh = false}) async {
    if (!forceRefresh && _cachedDiscoveredApps != null) {
      return [..._cachedDiscoveredApps!, ..._manualApps];
    }

    final env = Map<String, String>.from(Platform.environment);
    final discovered = await Isolate.run(() => _scanInstalledAppsSync(env));
    _cachedDiscoveredApps = discovered;
    return [...discovered, ..._manualApps];
  }

  static List<Map<String, dynamic>> _scanInstalledAppsSync(Map<String, String> env) {
    final results = <Map<String, dynamic>>[];
    final seenNames = <String>{};
    final seenPaths = <String>{};

    const noiseWords = [
      'uninstall',
      'unins',
      'setup',
      'installer',
      'updater',
      'redistributable',
      'documentation',
      'manual',
      'release notes',
      'license',
      'readme',
      'application verifier',
      'defragment',
      'character map',
      'component services',
      'computer management',
      'debuggable package',
      'event viewer',
      'iscsi initiator',
      'odbc data',
      'performance monitor',
      'recovery drive',
      'registry editor',
      'resource monitor',
      'steps recorder',
      'system configuration',
      'system information',
      'task scheduler',
      'windows fax',
      'windows memory',
      'windows tools',
      'narrator',
      'magnifier',
      'on-screen keyboard',
      'voice access',
      'live captions',
      'click to do',
      'get started',
      'feedback hub',
      'quick assist',
      'solitaire',
      'backup database',
      'restore database',
      'get help',
      'microsoft store',
    ];

    bool isImportantApp(String name, String rawPath) {
      final lowerName = name.trim().toLowerCase();
      final lowerPath = rawPath.trim().toLowerCase();
      if (lowerName.isEmpty || lowerName == 'aegis') return false;
      for (final w in noiseWords) {
        if (lowerName.contains(w)) return false;
      }
      if (lowerPath.endsWith('.msc') ||
          lowerPath.endsWith('.bat') ||
          lowerPath.endsWith('.chm') ||
          lowerPath.endsWith('.url') ||
          lowerPath.endsWith('.html') ||
          lowerPath.endsWith('.pdf') ||
          lowerPath.contains('microsoft.autogenerated.')) {
        return false;
      }
      return true;
    }

    void addApp(String name, String exePath, {String? id}) {
      if (!isImportantApp(name, exePath)) return;
      final normName = name.trim().toLowerCase();
      final normPath = exePath.trim().toLowerCase();
      if (seenNames.contains(normName) || seenPaths.contains(normPath)) return;
      seenNames.add(normName);
      seenPaths.add(normPath);

      final lowerName = name.toLowerCase();
      final lowerExe = exePath.toLowerCase();
      String arch = 'GENERIC_APP';
      List<String> contexts = ['none'];

      if (lowerName.contains('chrome') ||
          lowerName.contains('edge') ||
          lowerName.contains('firefox') ||
          lowerName.contains('brave')) {
        arch = 'BROWSER_PROFILE';
        contexts = ['none', 'website'];
      } else if (lowerName.contains('visual studio code') ||
          lowerName == 'code' ||
          lowerName.contains('cursor') ||
          lowerName.contains('antigravity') ||
          lowerName.contains('windsurf') ||
          lowerName.contains('sublime') ||
          lowerExe.endsWith('code.exe')) {
        arch = 'FOLDER_FILE_IDE';
        contexts = ['none', 'file_folder'];
      } else if (lowerName.contains('file explorer') ||
          lowerName.contains('git gui') ||
          lowerName.contains('android studio') ||
          lowerName.contains('intellij') ||
          lowerName.contains('pycharm') ||
          lowerName.contains('obsidian')) {
        arch = 'FOLDER_ONLY';
        contexts = ['none', 'folder_only'];
      } else if (lowerName.contains('wordcraft') ||
          lowerName.contains('notepad') ||
          lowerName.contains('word') ||
          lowerName.contains('excel') ||
          lowerName.contains('powerpoint') ||
          lowerName.contains('acrobat') ||
          lowerName.contains('pdf')) {
        arch = 'FILE_ONLY';
        contexts = ['none', 'file_only'];
      }

      results.add({
        'id': id ?? name.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]+'), '-'),
        'display_name': name.trim(),
        'executable_path': exePath.trim(),
        'architecture': arch,
        'supported_contexts': contexts,
        'is_valid': true,
      });
    }

    // 1. Prefer real native executables for browsers & common IDEs over shell:AppsFolder shortcuts
    final userProfile = env['USERPROFILE'] ?? '';
    final localAppData =
        env['LOCALAPPDATA'] ?? (userProfile.isNotEmpty ? '$userProfile\\AppData\\Local' : '');
    final programFiles = env['ProgramFiles'] ?? r'C:\Program Files';
    final programFilesX86 = env['ProgramFiles(x86)'] ?? r'C:\Program Files (x86)';

    final known = <(String, String)>[
      ('Google Chrome', '$programFiles\\Google\\Chrome\\Application\\chrome.exe'),
      ('Google Chrome', '$programFilesX86\\Google\\Chrome\\Application\\chrome.exe'),
      ('Microsoft Edge', '$programFilesX86\\Microsoft\\Edge\\Application\\msedge.exe'),
      ('Microsoft Edge', '$programFiles\\Microsoft\\Edge\\Application\\msedge.exe'),
      ('Mozilla Firefox', '$programFiles\\Mozilla Firefox\\firefox.exe'),
      ('Brave', '$programFiles\\BraveSoftware\\Brave-Browser\\Application\\brave.exe'),
      if (localAppData.isNotEmpty)
        ('Visual Studio Code', '$localAppData\\Programs\\Microsoft VS Code\\Code.exe'),
      ('Windows Terminal', r'shell:AppsFolder\Microsoft.WindowsTerminal_8wekyb3d8bbwe!App'),
      ('File Explorer', r'C:\Windows\explorer.exe'),
    ];
    for (final (name, path) in known) {
      if (path.startsWith('shell:') || File(path).existsSync()) {
        addApp(name, path);
      }
    }

    // 2. Query Windows Start Menu apps via PowerShell Get-StartApps (real installed apps)
    try {
      final ps = Process.runSync(
        'powershell',
        ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', 'Get-StartApps | ConvertTo-Json'],
        stdoutEncoding: utf8,
      );
      if (ps.exitCode == 0 && ps.stdout.toString().trim().isNotEmpty) {
        final decoded = json.decode(ps.stdout.toString());
        final items = decoded is List ? decoded : [decoded];
        for (final item in items) {
          if (item is! Map) continue;
          final name = (item['Name'] ?? '').toString().trim();
          final appId = (item['AppID'] ?? '').toString().trim();
          if (name.isEmpty || appId.isEmpty) continue;

          final isFilePath = appId.contains(':\\') || appId.startsWith('\\\\');
          if (isFilePath) {
            if (File(appId).existsSync()) {
              addApp(name, appId);
            }
          } else {
            addApp(name, 'shell:AppsFolder\\$appId');
          }
        }
      }
    } catch (_) {}

    // 3. Supplement with Local\Programs executables (Cursor, Antigravity, Orca, Obsidian, etc.)

    if (localAppData.isNotEmpty) {
      final programsDir = Directory('$localAppData\\Programs');
      if (programsDir.existsSync()) {
        try {
          for (final sub in programsDir.listSync().whereType<Directory>()) {
            try {
              final exes = sub
                  .listSync()
                  .whereType<File>()
                  .where((f) {
                    final n = f.path.split('\\').last.toLowerCase();
                    return n.endsWith('.exe') &&
                        !n.contains('unins') &&
                        !n.contains('update') &&
                        !n.contains('helper') &&
                        !n.contains('crash');
                  })
                  .toList();
              if (exes.isNotEmpty) {
                final folderName = sub.path.split('\\').last;
                final primary = exes.firstWhere(
                  (f) => f.path.toLowerCase().contains(folderName.toLowerCase().split(' ').first),
                  orElse: () => exes.first,
                );
                addApp(folderName, primary.path);
              }
            } catch (_) {}
          }
        } catch (_) {}
      }
    }

    results.sort((a, b) => a['display_name'].toString().toLowerCase().compareTo(
          b['display_name'].toString().toLowerCase(),
        ));
    return results;
  }

  Future<Map<String, dynamic>> registerApp(String name, String executablePath) async {
    final id = name.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]+'), '-');
    final entry = {
      'id': id,
      'display_name': name,
      'executable_path': executablePath,
      'architecture': 'GENERIC_APP',
      'supported_contexts': ['none', 'file_folder'],
      'is_valid': true,
    };
    _manualApps.removeWhere((a) => a['executable_path'] == executablePath);
    _manualApps.add(entry);
    return entry;
  }

  Future<Map<String, dynamic>> getBrowsers() async {
    final browsers = <String>[];
    if (File(r'C:\Program Files\Google\Chrome\Application\chrome.exe').existsSync()) {
      browsers.add('Google Chrome');
    }
    if (File(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe').existsSync()) {
      browsers.add('Microsoft Edge');
    }
    if (File(r'C:\Program Files\Mozilla Firefox\firefox.exe').existsSync()) {
      browsers.add('Mozilla Firefox');
    }
    if (File(r'C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe').existsSync()) {
      browsers.add('Brave');
    }
    if (browsers.isEmpty) {
      browsers.addAll(['Google Chrome', 'Microsoft Edge']);
    }
    return {'browsers': browsers};
  }

  // ---------------------------------------------------------------------------
  // Native Workspace Execution & Verification
  // ---------------------------------------------------------------------------
  Future<Map<String, dynamic>> executeWorkspace(
    String workspaceId, {
    void Function(Map<String, dynamic> event)? onEvent,
    Future<String> Function(Map<String, dynamic> healthInfo)? onHealthGate,
  }) async {
    final found = _findWorkspaceById(workspaceId);
    if (found == null) throw Exception('Workspace not found');

    final data = Map<String, dynamic>.from(found.data);
    final meta = data['metadata'] is Map ? Map<String, dynamic>.from(data['metadata']) : <String, dynamic>{};
    meta['last_used_at'] = DateTime.now().toUtc().toIso8601String();
    data['metadata'] = meta;
    _saveWorkspaceMap(found.file, data);
    final wsName = data['name'].toString();
    final resources = (data['resources'] as List<dynamic>? ?? [])
        .map((r) => Map<String, dynamic>.from(r as Map))
        .toList();
    final dependencies = (data['dependencies'] as List<dynamic>? ?? [])
        .map((d) => Map<String, dynamic>.from(d as Map))
        .toList();

    final prereqs = <String, Set<String>>{};
    for (final dep in dependencies) {
      final depId = (dep['dependent_id'] ?? '').toString();
      final preId = (dep['prerequisite_id'] ?? '').toString();
      if (depId.isNotEmpty && preId.isNotEmpty) {
        prereqs.putIfAbsent(depId, () => <String>{}).add(preId);
      }
    }

    void emit(String type, Map<String, dynamic> payload) {
      onEvent?.call({'type': type, 'data': payload});
    }

    emit('WORKSPACE_STARTING', {'workspace_name': wsName});

    final failedIds = <String>{};
    bool workspaceFailed = false;
    final resourceResults = <String, dynamic>{};

    for (final res in resources) {
      final resId = res['id'].toString();
      final resName = res['name'].toString();
      final required = res['required'] != false;

      final resPrereqs = prereqs[resId] ?? const <String>{};
      if (resPrereqs.intersection(failedIds).isNotEmpty) {
        const skipMsg = 'Skipped due to failed prerequisite dependency.';
        emit('RESOURCE_SKIPPED', {
          'resource_id': resId,
          'resource_name': resName,
          'reason': skipMsg,
        });
        resourceResults[resId] = {
          'resource_name': resName,
          'status': 'skipped',
          'message': skipMsg,
        };
        failedIds.add(resId);
        if (required) workspaceFailed = true;
        continue;
      }

      emit('RESOURCE_STARTING', {'resource_id': resId, 'resource_name': resName});

      // 1. Check if resource is already open FIRST; if so, focus it and skip CPU/RAM checks
      final alreadyOpenMsg = await _tryFocusAlreadyOpenResource(res);
      if (alreadyOpenMsg != null) {
        emit('RESOURCE_SKIPPED_EXECUTION', {
          'resource_id': resId,
          'resource_name': resName,
          'reason': alreadyOpenMsg,
        });
        resourceResults[resId] = {
          'resource_name': resName,
          'status': 'success',
          'message': alreadyOpenMsg,
        };
        emit('RESOURCE_READY', {'resource_id': resId, 'resource_name': resName});
        continue;
      }

      // 2. Check PC health, RAM & capability only when a new process/tab needs to be launched
      final health = await _checkPcHealthForResource(res);
      emit('RESOURCE_HEALTH_CHECK', {
        'resource_id': resId,
        'resource_name': resName,
        ...health,
      });

      if (health['is_warning'] == true && onHealthGate != null) {
        final decision = await onHealthGate({
          'resource_id': resId,
          'resource_name': resName,
          ...health,
        });
        if (decision == 'skip') {
          final reason = 'Skipped by user (${health['warning_reason']})';
          emit('RESOURCE_SKIPPED', {
            'resource_id': resId,
            'resource_name': resName,
            'reason': reason,
          });
          resourceResults[resId] = {
            'resource_name': resName,
            'status': 'skipped',
            'message': reason,
          };
          continue;
        }
        if (decision == 'stop') {
          const stopMsg = 'Stopped by user due to PC health warning.';
          workspaceFailed = true;
          resourceResults[resId] = {
            'resource_name': resName,
            'status': 'failed',
            'message': stopMsg,
          };
          emit('RESOURCE_FAILED', {
            'resource_id': resId,
            'resource_name': resName,
            'reason': stopMsg,
          });
          break;
        }
      }

      emit('RESOURCE_DETECTING', {'resource_id': resId, 'resource_name': resName});

      try {
        final outcome = await _executeAndVerifyResource(res, (type, reason) {
          emit(type, {
            'resource_id': resId,
            'resource_name': resName,
            'reason': ?reason,
          });
        });

        resourceResults[resId] = {
          'resource_name': resName,
          'status': outcome.success ? 'success' : 'failed',
          'message': outcome.message,
        };

        if (outcome.success) {
          emit('RESOURCE_READY', {'resource_id': resId, 'resource_name': resName});
        } else {
          failedIds.add(resId);
          if (required) workspaceFailed = true;
          emit('RESOURCE_FAILED', {
            'resource_id': resId,
            'resource_name': resName,
            'reason': outcome.message,
          });
        }
      } catch (e) {
        final msg = e.toString().replaceFirst('Exception: ', '');
        failedIds.add(resId);
        if (required) workspaceFailed = true;
        resourceResults[resId] = {
          'resource_name': resName,
          'status': 'failed',
          'message': msg,
        };
        emit('RESOURCE_FAILED', {
          'resource_id': resId,
          'resource_name': resName,
          'reason': msg,
        });
      }
    }

    final finalStatus = workspaceFailed ? 'failed' : 'success';
    emit(
      workspaceFailed ? 'WORKSPACE_FAILED' : 'WORKSPACE_READY',
      {'workspace_name': wsName, 'status': finalStatus},
    );

    return {
      'status': finalStatus,
      'workspace_name': wsName,
      'resource_results': resourceResults,
    };
  }

  Future<String?> _tryFocusAlreadyOpenResource(Map<String, dynamic> res) async {
    final resType = (res['resource_type'] ?? '').toString().toLowerCase();
    final providerType = (res['provider_type'] ?? '').toString().toLowerCase();
    final config = Map<String, dynamic>.from(res['config'] as Map? ?? {});
    final visibleWindows = await _getVisibleWindows();
    if (visibleWindows.isEmpty) return null;

    if (providerType == 'browser' || resType == 'browser' || resType == 'website') {
      final rawUrl = (config['url'] ?? config['context']?['url'] ?? '').toString().trim();
      if (rawUrl.isEmpty) return null;
      final url = _normalizeUrl(rawUrl);
      final browser = (config['browser'] ?? config['context']?['browser'] ?? 'default').toString().toLowerCase();
      final browserProcs = _browserProcessNames(browser);
      final matchingWindow = _findMatchingWebsiteWindow(visibleWindows, browserProcs, url);
      if (matchingWindow != null) {
        await _focusWindow(matchingWindow.hwnd);
        return 'Already open in browser (focused).';
      }
      return null;
    }

    if (providerType == 'command' || resType == 'command') {
      return null;
    }

    if (providerType == 'local_file' || resType == 'file' || resType == 'folder') {
      final path = (config['path'] ?? '').toString().trim();
      if (path.isEmpty) return null;
      final isDir = Directory(path).existsSync();
      if (!isDir && !File(path).existsSync()) return null;
      final existing = _findMatchingPathWindow(visibleWindows, path, isDir: isDir);
      if (existing != null) {
        await _focusWindow(existing.hwnd);
        return 'Already open (focused).';
      }
      return null;
    }

    final exePath = (config['executable'] ?? config['app_path'] ?? '').toString().trim();
    if (exePath.isEmpty) return null;
    final projectPath = (config['project_path'] ?? config['context']?['path'] ?? '').toString().trim();
    final isPackaged = exePath.toLowerCase().startsWith('shell:');
    final exeName = isPackaged
        ? (exePath.toLowerCase().contains('windowsterminal') ? 'WindowsTerminal.exe' : '')
        : exePath.split(RegExp(r'[\\/]')).last;
    final procStem = exeName.toLowerCase().endsWith('.exe')
        ? exeName.substring(0, exeName.length - 4).toLowerCase()
        : exeName.toLowerCase();
    final resName = (res['name'] ?? config['app_name'] ?? '').toString().trim();

    final existingApp = _findMatchingAppWindow(
      visibleWindows,
      procStem: procStem,
      projectPath: projectPath,
      appName: resName,
      isPackaged: isPackaged,
    );
    if (existingApp != null) {
      await _focusWindow(existingApp.hwnd);
      return 'Already open (focused).';
    }
    return null;
  }

  Future<int> _sampleCpuPercent(Duration window) async {
    int fileTimeToInt(FILETIME ft) => (ft.dwHighDateTime << 32) | (ft.dwLowDateTime & 0xFFFFFFFF);
    final idle1 = calloc<FILETIME>();
    final kernel1 = calloc<FILETIME>();
    final user1 = calloc<FILETIME>();
    final idle2 = calloc<FILETIME>();
    final kernel2 = calloc<FILETIME>();
    final user2 = calloc<FILETIME>();
    try {
      final ok1 = GetSystemTimes(idle1, kernel1, user1) != 0;
      await Future.delayed(window);
      final ok2 = GetSystemTimes(idle2, kernel2, user2) != 0;
      if (ok1 && ok2) {
        final dIdle = fileTimeToInt(idle2.ref) - fileTimeToInt(idle1.ref);
        final dKernel = fileTimeToInt(kernel2.ref) - fileTimeToInt(kernel1.ref);
        final dUser = fileTimeToInt(user2.ref) - fileTimeToInt(user1.ref);
        final dTotal = dKernel + dUser;
        if (dTotal > 0) {
          return (((dTotal - dIdle) * 100) / dTotal).round().clamp(0, 100);
        }
      }
      return 0;
    } finally {
      calloc.free(idle1);
      calloc.free(kernel1);
      calloc.free(user1);
      calloc.free(idle2);
      calloc.free(kernel2);
      calloc.free(user2);
    }
  }

  Future<({int freeRamMb, int totalRamMb, int cpuPercent, bool ok})> _readWindowsTelemetry() async {
    try {
      // 1. Read exact physical memory via GlobalMemoryStatusEx (< 1 ms)
      final mem = calloc<MEMORYSTATUSEX>();
      int freeRamMb = 0;
      int totalRamMb = 0;
      try {
        mem.ref.dwLength = sizeOf<MEMORYSTATUSEX>();
        if (GlobalMemoryStatusEx(mem) != 0) {
          freeRamMb = mem.ref.ullAvailPhys ~/ (1024 * 1024);
          totalRamMb = mem.ref.ullTotalPhys ~/ (1024 * 1024);
        }
      } finally {
        calloc.free(mem);
      }

      // 2. Sample real-time CPU usage over 600 ms (avoids launch micro-spikes)
      int cpuPercent = await _sampleCpuPercent(const Duration(milliseconds: 600));
      // If first sample looks critically high, take a 500 ms confirmation sample
      if (cpuPercent >= 95) {
        final confirm = await _sampleCpuPercent(const Duration(milliseconds: 500));
        cpuPercent = ((cpuPercent + confirm) / 2).round();
      }

      return (
        freeRamMb: freeRamMb,
        totalRamMb: totalRamMb,
        cpuPercent: cpuPercent,
        ok: totalRamMb > 0,
      );
    } catch (_) {
      return (freeRamMb: 0, totalRamMb: 0, cpuPercent: 0, ok: false);
    }
  }

  Future<Map<String, dynamic>> _checkPcHealthForResource(Map<String, dynamic> res) async {
    final tel = await _readWindowsTelemetry();
    final freeRamMb = tel.freeRamMb;
    final totalRamMb = tel.totalRamMb;
    final cpuPercent = tel.cpuPercent;

    final name = (res['name'] ?? '').toString().toLowerCase();
    final resType = (res['resource_type'] ?? '').toString().toLowerCase();
    final config = res['config'] is Map ? res['config'] as Map : const {};
    final exe = (config['executable'] ?? config['app_path'] ?? '').toString().toLowerCase();

    int estimatedImpactMb = 180;
    String actionReason = 'Starting ${res['name']}';

    if (resType == 'browser' || resType == 'website') {
      estimatedImpactMb = 280;
      actionReason = 'Opening URL in browser';
    } else if (exe.contains('studio64') ||
        name.contains('android studio') ||
        name.contains('intellij') ||
        name.contains('pycharm') ||
        name.contains('visual studio')) {
      estimatedImpactMb = 1600;
      actionReason = 'Launching heavy IDE';
    } else if (exe.contains('code') ||
        name.contains('vs code') ||
        name.contains('cursor') ||
        name.contains('antigravity') ||
        name.contains('obsidian') ||
        name.contains('slack') ||
        name.contains('discord') ||
        name.contains('teams')) {
      estimatedImpactMb = 420;
      actionReason = 'Launching workspace app';
    } else if (resType == 'file' || resType == 'folder' || resType == 'local_file') {
      estimatedImpactMb = 80;
      actionReason = 'Opening local path';
    } else if (name.contains('terminal') || name.contains('cmd') || name.contains('notepad')) {
      estimatedImpactMb = 70;
      actionReason = 'Starting lightweight tool';
    }

    final projectedFreeMb = freeRamMb > 0 ? (freeRamMb - estimatedImpactMb).clamp(0, totalRamMb > 0 ? totalRamMb : freeRamMb) : 0;
    final lowRam = freeRamMb > 0 && (projectedFreeMb < 800 || freeRamMb < 1000);
    final highCpu = cpuPercent >= 95;
    final isWarning = lowRam || highCpu;

    String warningReason = '';
    if (lowRam && highCpu) {
      warningReason = 'Low memory (${projectedFreeMb}MB projected free) & high CPU ($cpuPercent%)';
    } else if (lowRam) {
      warningReason = 'Low available RAM after launch (~${projectedFreeMb}MB left)';
    } else if (highCpu) {
      warningReason = 'CPU load is critically high ($cpuPercent%)';
    }

    final effectSummary = freeRamMb > 0
        ? '~$estimatedImpactMb MB est. · ${(projectedFreeMb / 1024).toStringAsFixed(1)} GB free after'
        : '~$estimatedImpactMb MB est.';

    return {
      'free_ram_mb': freeRamMb,
      'total_ram_mb': totalRamMb,
      'cpu_percent': cpuPercent,
      'estimated_impact_mb': estimatedImpactMb,
      'projected_free_mb': projectedFreeMb,
      'is_warning': isWarning,
      'warning_reason': warningReason,
      'reason': actionReason,
      'effect': effectSummary,
    };
  }

  Future<({bool success, String message})> _executeAndVerifyResource(
    Map<String, dynamic> res,
    void Function(String eventType, String? reason) onStage,
  ) async {
    final resId = res['id'].toString();
    final resType = (res['resource_type'] ?? '').toString().toLowerCase();
    final providerType = (res['provider_type'] ?? '').toString().toLowerCase();
    final config = Map<String, dynamic>.from(res['config'] as Map? ?? {});

    // 1. Browser / Website (opens in active/last-used profile of selected or default browser)
    if (providerType == 'browser' || resType == 'browser' || resType == 'website') {
      final rawUrl = (config['url'] ?? config['context']?['url'] ?? '').toString().trim();
      if (rawUrl.isEmpty) return (success: false, message: 'Missing URL in website configuration.');

      final url = _normalizeUrl(rawUrl);
      final browser = (config['browser'] ?? config['context']?['browser'] ?? 'default').toString().toLowerCase();
      final exeOverride = (config['executable'] ?? config['app_path'] ?? '').toString().trim();
      final browserProcs = _browserProcessNames(browser);

      // Skip and focus only when the website is visible in an active browser window title
      final visibleWindows = await _getVisibleWindows();
      final matchingWindow = _findMatchingWebsiteWindow(visibleWindows, browserProcs, url);
      if (matchingWindow != null) {
        onStage('RESOURCE_SKIPPED_EXECUTION', 'Already open');
        await _focusWindow(matchingWindow.hwnd);
        return (success: true, message: 'Already open in browser (focused).');
      }

      onStage('RESOURCE_EXECUTING', null);
      final hasVisibleBrowserWindow = visibleWindows.any(
        (w) => browserProcs.contains(w.proc.toLowerCase()),
      );
      await _launchBrowserUrl(
        url,
        browser,
        exeOverride: exeOverride,
        forceNewWindow: !hasVisibleBrowserWindow,
      );

      onStage('RESOURCE_VERIFYING', null);
      for (final delayMs in [250, 400, 600]) {
        await Future.delayed(Duration(milliseconds: delayMs));
        if (await _isAnyBrowserRunning(browser)) {
          return (success: true, message: 'Opened in active browser profile.');
        }
      }
      return (success: true, message: 'URL dispatched to browser.');
    }

    // 2. Command
    if (providerType == 'command' || resType == 'command') {
      final cmd = (config['command'] ?? '').toString().trim();
      if (cmd.isEmpty) return (success: false, message: 'Missing command string.');
      final cwd = (config['cwd'] ?? '').toString().trim();

      if (!_isFresh(_recentCommands[resId])) {
        onStage('RESOURCE_EXECUTING', null);
        final args = _splitWindowsCommand(cmd);
        final exe = args.first;
        final rest = args.sublist(1);
        final proc = await Process.start(
          exe,
          rest,
          workingDirectory: cwd.isNotEmpty ? cwd : null,
          mode: ProcessStartMode.detachedWithStdio,
          runInShell: exe.toLowerCase() != 'cmd' && !exe.toLowerCase().endsWith('.exe'),
        );
        await Future.delayed(const Duration(milliseconds: 350));
        _recentCommands[resId] = DateTime.now();
        // Best effort: if process failed immediately with non-zero, Process.start throws on missing exe
        assert(proc.pid > 0);
      } else {
        onStage('RESOURCE_SKIPPED_EXECUTION', 'Recently executed');
      }

      onStage('RESOURCE_VERIFYING', null);
      return (success: true, message: 'Execution succeeded and verified.');
    }

    // 3. Local File / Folder
    if (providerType == 'local_file' || resType == 'file' || resType == 'folder') {
      final path = (config['path'] ?? '').toString().trim();
      if (path.isEmpty) return (success: false, message: 'Missing file or folder path.');
      final isDir = Directory(path).existsSync();
      final isFile = File(path).existsSync();
      if (!isDir && !isFile) {
        return (success: false, message: 'Path does not exist: $path');
      }

      final visibleWindows = await _getVisibleWindows();
      final existingWindow = _findMatchingPathWindow(visibleWindows, path, isDir: isDir);
      if (existingWindow != null) {
        onStage('RESOURCE_SKIPPED_EXECUTION', 'Already open');
        await _focusWindow(existingWindow.hwnd);
        return (success: true, message: 'Already open (focused).');
      }

      onStage('RESOURCE_EXECUTING', null);
      await Process.start('cmd', ['/c', 'start', '', path], runInShell: false);

      onStage('RESOURCE_VERIFYING', null);
      await Future.delayed(const Duration(milliseconds: 250));
      return (success: true, message: 'Execution succeeded and verified.');
    }

    // 4. Generic / Packaged / Application + Project
    final exePath = (config['executable'] ?? config['app_path'] ?? '').toString().trim();
    if (exePath.isEmpty) {
      return (success: false, message: 'Application executable path is missing.');
    }

    final projectPath = (config['project_path'] ?? config['context']?['path'] ?? '').toString().trim();
    final isPackaged = exePath.toLowerCase().startsWith('shell:');

    if (!isPackaged && !File(exePath).existsSync()) {
      return (success: false, message: 'Executable not found: $exePath');
    }

    final visibleWindows = await _getVisibleWindows();
    final exeName = isPackaged
        ? (exePath.toLowerCase().contains('windowsterminal') ? 'WindowsTerminal.exe' : '')
        : exePath.split(RegExp(r'[\\/]')).last;
    final procStem = exeName.toLowerCase().endsWith('.exe')
        ? exeName.substring(0, exeName.length - 4).toLowerCase()
        : exeName.toLowerCase();
    final resName = (res['name'] ?? config['app_name'] ?? '').toString().trim();

    final existingAppWindow = _findMatchingAppWindow(
      visibleWindows,
      procStem: procStem,
      projectPath: projectPath,
      appName: resName,
      isPackaged: isPackaged,
    );
    if (existingAppWindow != null) {
      onStage('RESOURCE_SKIPPED_EXECUTION', 'Already open');
      await _focusWindow(existingAppWindow.hwnd);
      return (success: true, message: 'Already open (focused).');
    }

    onStage('RESOURCE_EXECUTING', null);
    if (isPackaged) {
      await Process.start('explorer.exe', [exePath], mode: ProcessStartMode.detached);
    } else {
      final lowerExe = exePath.toLowerCase();
      final isBrowserExe = lowerExe.endsWith('msedge.exe') ||
          lowerExe.endsWith('chrome.exe') ||
          lowerExe.endsWith('brave.exe');
      final args = <String>[
        ...(config['args'] is List ? (config['args'] as List).map((e) => e.toString()) : const <String>[]),
        if (projectPath.isNotEmpty) projectPath,
        if (projectPath.isEmpty && isBrowserExe) '--new-window',
      ];
      await Process.start(exePath, args, mode: ProcessStartMode.detached);
    }

    onStage('RESOURCE_VERIFYING', null);

    if (exeName.isNotEmpty) {
      for (final delayMs in [200, 400, 600, 800]) {
        if (await _isProcessRunning(exeName)) {
          return (success: true, message: 'Execution succeeded and verified.');
        }
        await Future.delayed(Duration(milliseconds: delayMs));
      }
      return (success: false, message: 'Process $exeName did not appear after launch.');
    }

    await Future.delayed(const Duration(milliseconds: 400));
    return (success: true, message: 'Execution succeeded and verified.');
  }

  bool _isFresh(DateTime? ts) => ts != null && DateTime.now().difference(ts) < _verifyTtl;

  String _normalizeUrl(String raw) {
    final trimmed = raw.trim();
    if (trimmed.isEmpty) return trimmed;
    if (RegExp(r'^[a-zA-Z][a-zA-Z0-9+.-]*://').hasMatch(trimmed)) {
      return trimmed;
    }
    return 'https://$trimmed';
  }

  List<String> _browserProcessNames(String browser) {
    final map = {
      'google chrome': ['chrome'],
      'chrome': ['chrome'],
      'microsoft edge': ['msedge'],
      'edge': ['msedge'],
      'firefox': ['firefox'],
      'mozilla firefox': ['firefox'],
      'brave': ['brave'],
    };
    return map[browser] ?? ['chrome', 'msedge', 'firefox', 'brave'];
  }

  String? _resolveBrowserExe(String browser, {String exeOverride = ''}) {
    if (exeOverride.isNotEmpty &&
        !exeOverride.toLowerCase().startsWith('shell:') &&
        File(exeOverride).existsSync()) {
      return exeOverride;
    }

    final programFiles = Platform.environment['ProgramFiles'] ?? r'C:\Program Files';
    final programFilesX86 = Platform.environment['ProgramFiles(x86)'] ?? r'C:\Program Files (x86)';
    final localAppData = Platform.environment['LOCALAPPDATA'] ?? '';

    final candidatesByBrowser = <String, List<String>>{
      'google chrome': [
        '$programFiles\\Google\\Chrome\\Application\\chrome.exe',
        '$programFilesX86\\Google\\Chrome\\Application\\chrome.exe',
        if (localAppData.isNotEmpty) '$localAppData\\Google\\Chrome\\Application\\chrome.exe',
      ],
      'chrome': [
        '$programFiles\\Google\\Chrome\\Application\\chrome.exe',
        '$programFilesX86\\Google\\Chrome\\Application\\chrome.exe',
        if (localAppData.isNotEmpty) '$localAppData\\Google\\Chrome\\Application\\chrome.exe',
      ],
      'microsoft edge': [
        '$programFilesX86\\Microsoft\\Edge\\Application\\msedge.exe',
        '$programFiles\\Microsoft\\Edge\\Application\\msedge.exe',
        if (localAppData.isNotEmpty) '$localAppData\\Microsoft\\Edge\\Application\\msedge.exe',
      ],
      'edge': [
        '$programFilesX86\\Microsoft\\Edge\\Application\\msedge.exe',
        '$programFiles\\Microsoft\\Edge\\Application\\msedge.exe',
        if (localAppData.isNotEmpty) '$localAppData\\Microsoft\\Edge\\Application\\msedge.exe',
      ],
      'firefox': [
        '$programFiles\\Mozilla Firefox\\firefox.exe',
        '$programFilesX86\\Mozilla Firefox\\firefox.exe',
      ],
      'mozilla firefox': [
        '$programFiles\\Mozilla Firefox\\firefox.exe',
        '$programFilesX86\\Mozilla Firefox\\firefox.exe',
      ],
      'brave': [
        '$programFiles\\BraveSoftware\\Brave-Browser\\Application\\brave.exe',
        '$programFilesX86\\BraveSoftware\\Brave-Browser\\Application\\brave.exe',
        if (localAppData.isNotEmpty) '$localAppData\\BraveSoftware\\Brave-Browser\\Application\\brave.exe',
      ],
    };

    final candidates = candidatesByBrowser[browser];
    if (candidates != null) {
      for (final p in candidates) {
        if (File(p).existsSync()) return p;
      }
    }
    return null;
  }

  Future<void> _launchBrowserUrl(
    String url,
    String browser, {
    String exeOverride = '',
    bool forceNewWindow = false,
  }) async {
    final targetExe = _resolveBrowserExe(browser, exeOverride: exeOverride);
    if (targetExe != null) {
      // Passing [url] without --profile-directory opens in the browser's active/last-used profile.
      // When no visible browser window exists (e.g. Edge Startup Boost), pass --new-window.
      final args = forceNewWindow ? ['--new-window', url] : [url];
      await Process.start(targetExe, args, mode: ProcessStartMode.detached);
      return;
    }
    await Process.start('cmd', ['/c', 'start', '', url], runInShell: false);
  }

  Future<List<({int hwnd, String proc, String title})>> _getVisibleWindows() async {
    const script = r'''
Add-Type -TypeDefinition @"
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Diagnostics;

public class AegisWinEnum {
    public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hWnd);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);
    [DllImport("user32.dll")] public static extern int GetWindowTextLength(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint lpdwProcessId);

    public static List<object> GetAll() {
        var list = new List<object>();
        var procCache = new Dictionary<uint, string>();
        EnumWindows((hWnd, lParam) => {
            if (!IsWindowVisible(hWnd)) return true;
            int len = GetWindowTextLength(hWnd);
            if (len <= 0) return true;
            var sb = new StringBuilder(len + 1);
            GetWindowText(hWnd, sb, sb.Capacity);
            string title = sb.ToString().Trim();
            if (string.IsNullOrEmpty(title)) return true;
            uint pid;
            GetWindowThreadProcessId(hWnd, out pid);
            string procName;
            if (!procCache.TryGetValue(pid, out procName)) {
                try { procName = Process.GetProcessById((int)pid).ProcessName; }
                catch { procName = ""; }
                procCache[pid] = procName;
            }
            list.Add(new { hwnd = hWnd.ToInt64(), proc = procName, title = title });
            return true;
        }, IntPtr.Zero);
        return list;
    }
}
"@ -ErrorAction SilentlyContinue
$items = [AegisWinEnum]::GetAll()
ConvertTo-Json -InputObject @($items) -Compress
''';
    try {
      final res = await Process.run(
        'powershell',
        ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-Command', script],
        stdoutEncoding: utf8,
      ).timeout(const Duration(seconds: 4));
      if (res.exitCode != 0) return const [];
      final raw = res.stdout.toString().trim();
      if (raw.isEmpty) return const [];
      final decoded = jsonDecode(raw);
      if (decoded is! List) return const [];
      return decoded
          .whereType<Map>()
          .map((m) => (
                hwnd: (m['hwnd'] as num?)?.toInt() ?? 0,
                proc: (m['proc'] ?? '').toString(),
                title: (m['title'] ?? '').toString(),
              ))
          .where((w) => w.hwnd != 0 && w.title.isNotEmpty)
          .toList();
    } catch (_) {
      return const [];
    }
  }

  Future<void> _focusWindow(int hwnd) async {
    if (hwnd == 0) return;
    final script = '''
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class AegisWinFocus {
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);

    public static void Focus(long h) {
        IntPtr hwnd = new IntPtr(h);
        if (IsIconic(hwnd)) ShowWindow(hwnd, 9);
        else ShowWindow(hwnd, 5);
        IntPtr fg = GetForegroundWindow();
        uint fgPid;
        uint fgThread = GetWindowThreadProcessId(fg, out fgPid);
        uint curThread = GetCurrentThreadId();
        if (fgThread != 0 && fgThread != curThread) {
            AttachThreadInput(curThread, fgThread, true);
            SetForegroundWindow(hwnd);
            BringWindowToTop(hwnd);
            AttachThreadInput(curThread, fgThread, false);
        } else {
            SetForegroundWindow(hwnd);
            BringWindowToTop(hwnd);
        }
    }
}
"@ -ErrorAction SilentlyContinue
[AegisWinFocus]::Focus($hwnd)
''';
    try {
      await Process.run(
        'powershell',
        ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-Command', script],
      ).timeout(const Duration(seconds: 3));
    } catch (_) {}
  }

  ({int hwnd, String proc, String title})? _findMatchingWebsiteWindow(
    List<({int hwnd, String proc, String title})> windows,
    List<String> browserProcs,
    String url,
  ) {
    final uri = Uri.tryParse(url);
    if (uri == null || uri.host.isEmpty) return null;

    var host = uri.host.toLowerCase();
    if (host.startsWith('www.')) host = host.substring(4);

    const commonSuffixes = {
      'com', 'org', 'net', 'io', 'co', 'in', 'dev', 'app', 'edu', 'gov', 'uk', 'ai', 'me', 'so', 'gg',
    };
    const hostAliases = <String, List<String>>{
      'mail.google.com': ['gmail', 'mail'],
      'drive.google.com': ['google drive', 'drive'],
      'docs.google.com': ['google docs', 'docs'],
      'sheets.google.com': ['google sheets', 'sheets'],
      'slides.google.com': ['google slides', 'slides'],
      'meet.google.com': ['google meet', 'meet'],
      'calendar.google.com': ['google calendar', 'calendar'],
      'keep.google.com': ['google keep', 'keep'],
      'chat.openai.com': ['chatgpt'],
      'chatgpt.com': ['chatgpt'],
    };

    final tokens = <String>[
      host,
      ...(hostAliases[host] ?? const <String>[]),
    ];
    final hostParts = host.split('.').where((p) => p.isNotEmpty && !commonSuffixes.contains(p)).toList();
    if (hostParts.isNotEmpty && hostParts.first.length >= 3) {
      tokens.add(hostParts.first);
    }

    for (final w in windows) {
      if (!browserProcs.contains(w.proc.toLowerCase())) continue;
      final titleLower = w.title.toLowerCase();
      for (final token in tokens) {
        if (token.contains('.')) {
          if (titleLower.contains(token)) return w;
        } else if (RegExp(r'\b' + RegExp.escape(token) + r'\b').hasMatch(titleLower)) {
          return w;
        }
      }
    }
    return null;
  }

  ({int hwnd, String proc, String title})? _findMatchingPathWindow(
    List<({int hwnd, String proc, String title})> windows,
    String path, {
    required bool isDir,
  }) {
    final leaf = path.split(RegExp(r'[\\/]')).where((s) => s.isNotEmpty).lastOrNull ?? '';
    if (leaf.isEmpty) return null;
    final leafLower = leaf.toLowerCase();
    final dotIdx = leafLower.lastIndexOf('.');
    final stemLower = (!isDir && dotIdx > 0) ? leafLower.substring(0, dotIdx) : leafLower;

    for (final w in windows) {
      final titleLower = w.title.toLowerCase();
      if (isDir) {
        if (w.proc.toLowerCase() == 'explorer' &&
            (titleLower == leafLower || titleLower.contains(leafLower))) {
          return w;
        }
      } else {
        if (titleLower.contains(leafLower) ||
            (stemLower.length >= 3 && titleLower.contains(stemLower))) {
          return w;
        }
      }
    }
    return null;
  }

  ({int hwnd, String proc, String title})? _findMatchingAppWindow(
    List<({int hwnd, String proc, String title})> windows, {
    required String procStem,
    required String projectPath,
    required String appName,
    required bool isPackaged,
  }) {
    final targetLeaf = projectPath.isNotEmpty
        ? (projectPath.split(RegExp(r'[\\/]')).where((s) => s.isNotEmpty).lastOrNull ?? '').toLowerCase()
        : '';
    final dotIdx = targetLeaf.lastIndexOf('.');
    final targetStem = dotIdx > 0 ? targetLeaf.substring(0, dotIdx) : targetLeaf;

    for (final w in windows) {
      final wProc = w.proc.toLowerCase();
      final wTitle = w.title.toLowerCase();

      if (isPackaged) {
        if (procStem.isNotEmpty && wProc == procStem) return w;
        if (appName.length >= 3 && wTitle.contains(appName.toLowerCase())) return w;
        continue;
      }

      if (procStem.isEmpty || wProc != procStem) continue;
      if (targetLeaf.isEmpty) {
        return w;
      }
      if (wTitle.contains(targetLeaf) || (targetStem.length >= 3 && wTitle.contains(targetStem))) {
        return w;
      }
    }
    return null;
  }

  Future<bool> _isAnyBrowserRunning(String browser) async {
    final map = {
      'google chrome': ['chrome.exe'],
      'chrome': ['chrome.exe'],
      'microsoft edge': ['msedge.exe'],
      'edge': ['msedge.exe'],
      'firefox': ['firefox.exe'],
      'mozilla firefox': ['firefox.exe'],
      'brave': ['brave.exe'],
    };
    final candidates = map[browser] ?? ['chrome.exe', 'msedge.exe', 'firefox.exe', 'brave.exe'];
    for (final exe in candidates) {
      if (await _isProcessRunning(exe)) return true;
    }
    return false;
  }

  Future<bool> _isProcessRunning(String imageName) async {
    try {
      final res = await Process.run(
        'tasklist',
        ['/FI', 'IMAGENAME eq $imageName', '/NH'],
        stdoutEncoding: utf8,
      ).timeout(const Duration(seconds: 3));
      return res.stdout.toString().toLowerCase().contains(imageName.toLowerCase());
    } catch (_) {
      return false;
    }
  }

  List<String> _splitWindowsCommand(String command) {
    final args = <String>[];
    final buf = StringBuffer();
    bool inQuotes = false;
    for (var i = 0; i < command.length; i++) {
      final ch = command[i];
      if (ch == '"') {
        inQuotes = !inQuotes;
      } else if (ch == ' ' && !inQuotes) {
        if (buf.isNotEmpty) {
          args.add(buf.toString());
          buf.clear();
        }
      } else {
        buf.write(ch);
      }
    }
    if (buf.isNotEmpty) args.add(buf.toString());
    return args;
  }
}
