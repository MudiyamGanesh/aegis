import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:window_manager/window_manager.dart';

import 'core/aegis_settings_service.dart';
import 'core/theme.dart';
import 'ui/workspace/workspace_home_screen.dart';

void main(List<String> args) async {
  WidgetsFlutterBinding.ensureInitialized();
  final isWakePrompt = args.contains('--wake-prompt');

  // Initialize window manager
  await windowManager.ensureInitialized();
  await AegisSettingsService.instance.init(startInWakePrompt: isWakePrompt);

  final initialSize = isWakePrompt ? const Size(320, 150) : const Size(380, 360);

  WindowOptions windowOptions = WindowOptions(
    size: initialSize,
    minimumSize: isWakePrompt ? const Size(300, 140) : const Size(360, 320),
    center: true,
    backgroundColor: Colors.transparent,
    skipTaskbar: isWakePrompt,
    alwaysOnTop: true,
    titleBarStyle: TitleBarStyle.hidden,
    title: 'Aegis',
  );

  await windowManager.waitUntilReadyToShow(windowOptions, () async {
    await windowManager.setAsFrameless();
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
