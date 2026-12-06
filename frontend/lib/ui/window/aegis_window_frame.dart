import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:window_manager/window_manager.dart';

import '../../core/theme.dart';
import 'aegis_window_service.dart';

class AegisWindowFrame extends StatefulWidget {
  final Widget child;
  final String? title;
  final bool isLauncher;

  const AegisWindowFrame({
    super.key,
    required this.child,
    this.title,
    this.isLauncher = false,
  });

  @override
  State<AegisWindowFrame> createState() => _AegisWindowFrameState();
}

class _AegisWindowFrameState extends State<AegisWindowFrame> {
  final AegisWindowService _windowService = AegisWindowService.instance;

  @override
  void initState() {
    super.initState();
    _windowService.addListener(_handleWindowStateChanged);
    _windowService.syncState();
  }

  @override
  void dispose() {
    _windowService.removeListener(_handleWindowStateChanged);
    super.dispose();
  }

  void _handleWindowStateChanged() {
    if (mounted) {
      setState(() {});
    }
  }

  bool get _isMaximized => widget.isLauncher ? false : _windowService.isMaximized;

  @override
  Widget build(BuildContext context) {
    final bool isExecution = _windowService.isExecutionMode;
    final Color frameColor = isExecution
        ? AegisTheme.background.withValues(alpha: 0.78)
        : AegisTheme.background;

    return Material(
      color: Colors.transparent,
      child: Container(
        decoration: BoxDecoration(
          color: frameColor,
          borderRadius: _isMaximized ? null : BorderRadius.circular(12),
          border: _isMaximized ? null : Border.all(color: Colors.white24, width: 1),
        ),
        child: ClipRRect(
          borderRadius: _isMaximized ? BorderRadius.zero : BorderRadius.circular(11),
          child: Column(
            children: [
              _buildTitleBar(),
              Expanded(child: widget.child),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildTitleBar() {
    final bool isLauncher = widget.isLauncher;
    return Container(
      height: 40,
      color: Colors.transparent,
      child: Row(
        children: [
          Expanded(
            child: GestureDetector(
              behavior: HitTestBehavior.translucent,
              onDoubleTap: () {
                // Consume double-tap to prevent native maximize behavior
              },
              onPanStart: (details) {
                windowManager.startDragging();
              },
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 16),
                alignment: Alignment.centerLeft,
                child: Row(
                  children: [
                    Text(
                      '◈ Aegis',
                      style: GoogleFonts.comfortaa(
                        fontSize: 14,
                        fontWeight: FontWeight.bold,
                        color: AegisTheme.textPrimary,
                      ),
                    ),
                    if (!isLauncher && widget.title != null) ...[
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          widget.title!,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 13,
                            color: AegisTheme.textSecondary,
                          ),
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ),
          ),
          const AegisWindowControls(),
        ],
      ),
    );
  }
}

/// Unified, reusable window controls for all Aegis application windows.
/// Renders medium-sized circular Minimize (blue) and Close (red) buttons
/// with minimal vector UI icons (soft white/light gray) and restrained hover transitions.
class AegisWindowControls extends StatelessWidget {
  const AegisWindowControls({super.key});

  static const Color _softWhite = Color(0xFFF1F5F9);

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(right: 16),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          _AegisCircleButton(
            color: const Color(0xFF4A90E2),
            icon: Icons.remove,
            iconColor: _softWhite,
            onPressed: () => windowManager.minimize(),
          ),
          const SizedBox(width: 9),
          _AegisCircleButton(
            color: const Color(0xFFE05252),
            icon: Icons.close,
            iconColor: _softWhite,
            onPressed: () => windowManager.close(),
          ),
        ],
      ),
    );
  }
}

class _AegisCircleButton extends StatefulWidget {
  final Color color;
  final IconData icon;
  final Color iconColor;
  final VoidCallback onPressed;

  const _AegisCircleButton({
    required this.color,
    required this.icon,
    required this.iconColor,
    required this.onPressed,
  });

  @override
  State<_AegisCircleButton> createState() => _AegisCircleButtonState();
}

class _AegisCircleButtonState extends State<_AegisCircleButton> {
  bool _isHovered = false;

  @override
  Widget build(BuildContext context) {
    final Color circleColor = _isHovered
        ? Color.lerp(widget.color, Colors.white, 0.08)!
        : widget.color;

    return MouseRegion(
      cursor: SystemMouseCursors.click,
      onEnter: (_) => setState(() => _isHovered = true),
      onExit: (_) => setState(() => _isHovered = false),
      child: GestureDetector(
        onTap: widget.onPressed,
        behavior: HitTestBehavior.opaque,
        child: SizedBox(
          width: 26,
          height: 26,
          child: Center(
            child: AnimatedContainer(
              duration: const Duration(milliseconds: 140),
              curve: Curves.easeOutCubic,
              width: 15,
              height: 15,
              decoration: BoxDecoration(
                color: circleColor,
                shape: BoxShape.circle,
              ),
              child: Center(
                child: AnimatedScale(
                  scale: _isHovered ? 1.0 : 0.85,
                  duration: const Duration(milliseconds: 140),
                  curve: Curves.easeOutCubic,
                  child: AnimatedOpacity(
                    opacity: _isHovered ? 1.0 : 0.0,
                    duration: const Duration(milliseconds: 140),
                    curve: Curves.easeOutCubic,
                    child: Icon(
                      widget.icon,
                      size: 10,
                      color: widget.iconColor,
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
