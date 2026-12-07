import 'package:flutter/material.dart';
import 'package:window_manager/window_manager.dart';

enum AegisWindowMode {
  launcher,
  management,
  execution,
}

/// Central owner and coordinator of Aegis window state and mode transitions.
///
/// Ensures atomic, deterministic transitions between compact Launcher mode
/// (450x360, non-resizable, always-on-top) and Management mode (maximized, resizable).
/// Prevents layout constraint mismatches, race conditions, and visual glitches.
class AegisWindowService extends ChangeNotifier with WindowListener {
  static final AegisWindowService instance = AegisWindowService._internal();

  AegisWindowService._internal() {
    try {
      windowManager.addListener(this);
    } catch (_) {
      // Platform channels may not be available in headless test environments.
    }
  }

  static const Size launcherSize = Size(380, 360);
  static const Size launcherMinSize = Size(360, 320);
  static const Size managementSize = Size(820, 640);
  static const Size managementMinSize = Size(680, 520);
  static const Size executionSize = Size(380, 340);

  AegisWindowMode _currentMode = AegisWindowMode.launcher;
  bool _isMaximized = false;
  bool _isTransitioning = false;

  AegisWindowMode get currentMode => _currentMode;
  bool get isLauncherMode => _currentMode == AegisWindowMode.launcher;
  bool get isManagementMode => _currentMode == AegisWindowMode.management;
  bool get isExecutionMode => _currentMode == AegisWindowMode.execution;
  bool get isMaximized => _isMaximized;
  bool get isTransitioning => _isTransitioning;

  /// Synchronize initial window state from OS window manager.
  Future<void> syncState() async {
    if (_isTransitioning || _currentMode == AegisWindowMode.execution) return;
    try {
      _isMaximized = await windowManager.isMaximized();
      if (_currentMode == AegisWindowMode.execution) return;
      if (_isMaximized) {
        _currentMode = AegisWindowMode.management;
      } else {
        _currentMode = AegisWindowMode.launcher;
      }
      notifyListeners();
    } catch (_) {
      // Graceful fallback for non-desktop / test run
    }
  }

  @override
  void onWindowMaximize() {
    _isMaximized = true;
    _currentMode = AegisWindowMode.management;
    notifyListeners();
  }

  @override
  void onWindowUnmaximize() {
    _isMaximized = false;
    _currentMode = AegisWindowMode.launcher;
    notifyListeners();
  }

  /// Transition OS window to Management Mode (compact 820x640 centered floating window).
  Future<void> toManagementMode() async {
    if (_isTransitioning) return;
    _isTransitioning = true;
    notifyListeners();

    try {
      await windowManager.unmaximize();
      await windowManager.setOpacity(1.0);
      await windowManager.setAlwaysOnTop(false);
      await windowManager.setMinimumSize(managementMinSize);
      await windowManager.setResizable(true);
      await windowManager.setSize(managementSize);
      await windowManager.center();
      _isMaximized = false;
      _currentMode = AegisWindowMode.management;
    } catch (e) {
      debugPrint('[AegisWindowService] toManagementMode error: $e');
    } finally {
      _isTransitioning = false;
      notifyListeners();
    }
  }

  /// Transition OS window to Launcher Mode (380x360, non-resizable, always-on-top).
  Future<void> toLauncherMode() async {
    if (_isTransitioning) return;
    _isTransitioning = true;
    notifyListeners();

    try {
      await windowManager.unmaximize();
      await windowManager.setOpacity(1.0);
      await windowManager.setMinimumSize(launcherMinSize);
      await windowManager.setSize(launcherSize);
      await windowManager.center();
      await windowManager.setResizable(false);
      await windowManager.setAlwaysOnTop(true);
      _isMaximized = false;
      _currentMode = AegisWindowMode.launcher;
    } catch (e) {
      debugPrint('[AegisWindowService] toLauncherMode error: $e');
    } finally {
      _isTransitioning = false;
      notifyListeners();
    }
  }

  /// Transition OS window to compact, semi-transparent Execution Overlay Mode
  /// so users can watch launched applications appear behind/around Aegis.
  Future<void> toExecutionMode() async {
    if (_isTransitioning) return;
    _isTransitioning = true;
    notifyListeners();

    try {
      await windowManager.unmaximize();
      await windowManager.setOpacity(1.0);
      await windowManager.setMinimumSize(const Size(360, 260));
      await windowManager.setSize(executionSize);
      await windowManager.setAlignment(Alignment.bottomRight);
      await windowManager.setResizable(false);
      await windowManager.setAlwaysOnTop(true);
      _isMaximized = false;
      _currentMode = AegisWindowMode.execution;
    } catch (e) {
      debugPrint('[AegisWindowService] toExecutionMode error: $e');
    } finally {
      _isTransitioning = false;
      notifyListeners();
    }
  }

  /// Centrally coordinates navigating from Launcher to the compact Execution Overlay.
  Future<T?> openExecutionRoute<T>(BuildContext context, Widget screen) async {
    if (_isTransitioning) return null;

    await toExecutionMode();

    if (!context.mounted) return null;

    return await Navigator.of(context).push<T>(
      PageRouteBuilder<T>(
        opaque: false,
        barrierColor: Colors.transparent,
        pageBuilder: (context, animation, secondaryAnimation) => screen,
        transitionsBuilder: (context, animation, secondaryAnimation, child) {
          return FadeTransition(opacity: animation, child: child);
        },
        transitionDuration: const Duration(milliseconds: 140),
        reverseTransitionDuration: const Duration(milliseconds: 120),
      ),
    );
  }

  /// Centrally coordinates navigating from Launcher to a Management route.
  ///
  /// Guarantees that:
  /// 1. Window transition to Management mode completes FIRST.
  /// 2. Destination management screen is built ONLY with large management constraints.
  /// 3. Window chrome remains rock-solid via smooth fade transition.
  Future<T?> openManagementRoute<T>(BuildContext context, Widget screen) async {
    if (_isTransitioning) return null;

    // 1. Establish Management window state
    await toManagementMode();

    if (!context.mounted) return null;

    // 2. Navigate with smooth fade (avoids sliding/jumping of static window chrome)
    return await Navigator.of(context).push<T>(
      PageRouteBuilder<T>(
        opaque: false,
        barrierColor: Colors.transparent,
        pageBuilder: (context, animation, secondaryAnimation) => screen,
        transitionsBuilder: (context, animation, secondaryAnimation, child) {
          return FadeTransition(opacity: animation, child: child);
        },
        transitionDuration: const Duration(milliseconds: 140),
        reverseTransitionDuration: const Duration(milliseconds: 120),
      ),
    );
  }

  /// Centrally coordinates returning from Management Mode back to Launcher Mode.
  ///
  /// Guarantees that:
  /// 1. Route pop occurs cleanly.
  /// 2. Window is restored to exact compact Launcher dimensions (450x360).
  /// 3. Launcher UI is never exposed in a giant maximized window.
  Future<void> popToLauncher(BuildContext context, [dynamic result]) async {
    if (!context.mounted) return;

    // Pop the route first so management screen is unmounted
    Navigator.of(context).pop(result);

    // Restore Launcher window state
    await toLauncherMode();
  }
}
