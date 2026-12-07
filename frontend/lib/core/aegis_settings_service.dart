import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:tray_manager/tray_manager.dart';
import 'package:window_manager/window_manager.dart';

class AegisSettingsService extends ChangeNotifier with TrayListener {
  static final AegisSettingsService instance = AegisSettingsService._internal();
  AegisSettingsService._internal();

  static const _channel = MethodChannel('aegis/system_events');
  static const _runRegKey = r'HKCU\Software\Microsoft\Windows\CurrentVersion\Run';
  static const _runValueName = 'Aegis';

  String _startupPromptState = 'unasked'; // 'unasked', 'accepted', 'later', 'never_ask'
  bool _wakeOnStartup = false;
  bool _keepInTray = true;
  bool _isTrayInitialized = false;
  bool _isWakePromptActive = false;
  bool _dismissedThisSession = false;
  DateTime? _lastWakeAt;

  VoidCallback? onOpenLauncher;
  VoidCallback? onOpenSettings;
  VoidCallback? onWakePromptRequested;

  String get startupPromptState => _startupPromptState;
  bool get wakeOnStartup => _wakeOnStartup;
  bool get keepInTray => _keepInTray;
  bool get isWakePromptActive => _isWakePromptActive;

  bool get shouldShowPermissionPrompt =>
      !_dismissedThisSession &&
      (_startupPromptState == 'unasked' || _startupPromptState == 'later');

  File get _settingsFile {
    final appData = Platform.environment['APPDATA'] ??
        Platform.environment['USERPROFILE'] ??
        Directory.current.path;
    final dir = Directory('$appData\\Aegis');
    if (!dir.existsSync()) dir.createSync(recursive: true);
    return File('${dir.path}\\settings.json');
  }

  Future<void> init({bool startInWakePrompt = false}) async {
    _isWakePromptActive = startInWakePrompt;
    await _loadSettings();
    await _initTray();
    _channel.setMethodCallHandler((call) async {
      if (call.method == 'onSessionUnlock' && _wakeOnStartup) {
        triggerWakePrompt();
      } else if (call.method == 'onShowLauncher') {
        onOpenLauncher?.call();
      }
    });
    if (_wakeOnStartup) {
      await _syncWindowsStartupEntry(true);
    }
  }

  Future<void> _loadSettings() async {
    try {
      final f = _settingsFile;
      if (f.existsSync()) {
        final raw = jsonDecode(f.readAsStringSync());
        if (raw is Map) {
          _startupPromptState = (raw['startup_prompt_state'] ?? 'unasked').toString();
          _wakeOnStartup = raw['wake_on_startup'] == true;
          _keepInTray = raw['keep_in_tray'] != false;
        }
      }
    } catch (_) {}
    notifyListeners();
  }

  Future<void> _saveSettings() async {
    try {
      _settingsFile.writeAsStringSync(
        const JsonEncoder.withIndent('  ').convert({
          'startup_prompt_state': _startupPromptState,
          'wake_on_startup': _wakeOnStartup,
          'keep_in_tray': _keepInTray,
        }),
      );
    } catch (_) {}
  }

  Future<void> respondToPermissionPrompt(String choice) async {
    // choice: 'accept', 'later', 'never_ask'
    if (choice == 'accept') {
      _startupPromptState = 'accepted';
      _wakeOnStartup = true;
      await _syncWindowsStartupEntry(true);
    } else if (choice == 'never_ask') {
      _startupPromptState = 'never_ask';
    } else {
      _startupPromptState = 'later';
      _dismissedThisSession = true;
    }
    await _saveSettings();
    notifyListeners();
  }

  Future<void> setWakeOnStartup(bool enabled) async {
    _wakeOnStartup = enabled;
    _startupPromptState = enabled ? 'accepted' : 'never_ask';
    await _syncWindowsStartupEntry(enabled);
    await _saveSettings();
    notifyListeners();
  }

  Future<void> setKeepInTray(bool enabled) async {
    _keepInTray = enabled;
    await _saveSettings();
    notifyListeners();
  }

  void setWakePromptActive(bool active) {
    _isWakePromptActive = active;
    notifyListeners();
  }

  void triggerWakePrompt() {
    final now = DateTime.now();
    if (_lastWakeAt != null && now.difference(_lastWakeAt!) < const Duration(seconds: 3)) {
      return;
    }
    _lastWakeAt = now;
    _isWakePromptActive = true;
    notifyListeners();
    onWakePromptRequested?.call();
  }

  Future<void> _syncWindowsStartupEntry(bool enabled) async {
    if (!Platform.isWindows) return;
    try {
      if (enabled) {
        final exe = Platform.resolvedExecutable;
        await Process.run('reg', [
          'add',
          _runRegKey,
          '/v',
          _runValueName,
          '/t',
          'REG_SZ',
          '/d',
          '"$exe" --wake-prompt',
          '/f',
        ]);
      } else {
        await Process.run('reg', [
          'delete',
          _runRegKey,
          '/v',
          _runValueName,
          '/f',
        ]);
      }
    } catch (_) {}
  }

  Future<void> _initTray() async {
    if (_isTrayInitialized || !Platform.isWindows) return;
    try {
      trayManager.addListener(this);
      await trayManager.setIcon('windows/runner/resources/app_icon.ico');
      await trayManager.setToolTip('Aegis');
      await trayManager.setContextMenu(
        Menu(
          items: [
            MenuItem(key: 'open_aegis', label: 'Open Aegis'),
            MenuItem(key: 'settings', label: 'Settings'),
            MenuItem.separator(),
            MenuItem(key: 'exit', label: 'Exit'),
          ],
        ),
      );
      _isTrayInitialized = true;
    } catch (e) {
      debugPrint('[AegisSettingsService] tray init error: $e');
    }
  }

  @override
  void onTrayIconMouseDown() {
    onOpenLauncher?.call();
  }

  @override
  void onTrayIconRightMouseDown() {
    trayManager.popUpContextMenu();
  }

  @override
  void onTrayMenuItemClick(MenuItem menuItem) {
    switch (menuItem.key) {
      case 'open_aegis':
        onOpenLauncher?.call();
        break;
      case 'settings':
        onOpenSettings?.call();
        break;
      case 'exit':
        exitApp();
        break;
    }
  }

  Future<void> hideToTray() async {
    _isWakePromptActive = false;
    notifyListeners();
    await windowManager.hide();
  }

  Future<void> showFromTray() async {
    await windowManager.show();
    await windowManager.focus();
  }

  Future<void> exitApp() async {
    try {
      await trayManager.destroy();
    } catch (_) {}
    await windowManager.destroy();
    exit(0);
  }
}
