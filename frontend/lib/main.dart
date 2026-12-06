import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:window_manager/window_manager.dart';

import 'core/theme.dart';
import 'ui/window/aegis_window_service.dart';
import 'ui/workspace/workspace_home_screen.dart';

Process? _embeddedBackendProcess;

Future<void> _ensureBundledBackendRunning() async {
  if (!Platform.isWindows) return;
  try {
    final exeDir = File(Platform.resolvedExecutable).parent.path;
    final backendExe = File('$exeDir\\aegis-backend.exe');
    if (!await backendExe.exists()) return;

    try {
      final socket = await Socket.connect(
        '127.0.0.1',
        8000,
        timeout: const Duration(milliseconds: 250),
      );
      socket.destroy();
      return; // Already running
    } catch (_) {
      // Not listening yet; start bundled backend
    }

    _embeddedBackendProcess = await Process.start(
      backendExe.path,
      [],
      workingDirectory: exeDir,
    );
  } catch (e) {
    debugPrint('[Aegis] Bundled backend startup skipped: $e');
  }
}

Future<void> _stopBundledBackend() async {
  final proc = _embeddedBackendProcess;
  if (proc == null) return;
  _embeddedBackendProcess = null;
  try {
    if (Platform.isWindows) {
      // Kill the full PyInstaller process tree so child Uvicorn also exits
      await Process.run('taskkill', ['/F', '/T', '/PID', '${proc.pid}']);
    } else {
      proc.kill();
    }
  } catch (e) {
    debugPrint('[Aegis] Failed to stop bundled backend: $e');
  }
}

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await _ensureBundledBackendRunning();

  // Initialize window manager
  await windowManager.ensureInitialized();
  await windowManager.setPreventClose(true);
  AegisWindowService.instance.onBeforeClose = _stopBundledBackend;
  
  WindowOptions windowOptions = const WindowOptions(
    size: Size(450, 360),
    minimumSize: Size(400, 320),
    center: true,
    backgroundColor: Colors.transparent,
    skipTaskbar: false,
    alwaysOnTop: true,
    titleBarStyle: TitleBarStyle.hidden,
    title: 'Aegis',
  );
  
  await windowManager.waitUntilReadyToShow(windowOptions, () async {
    await windowManager.setResizable(false);
    await windowManager.show();
    await windowManager.focus();
  });

  runApp(
    const ProviderScope(
      child: AegisApp(),
    ),
  );
}

class AegisApp extends StatelessWidget {
  const AegisApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Aegis',
      debugShowCheckedModeBanner: false,
      theme: AegisTheme.darkTheme,
      home: const WorkspaceHomeScreen(),
    );
  }
}
