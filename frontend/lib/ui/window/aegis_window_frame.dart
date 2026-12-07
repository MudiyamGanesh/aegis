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
          borderRadius: _isMaximized ? null : BorderRadius.circular(8),
          border: _isMaximized
              ? null
              : Border.all(color: Colors.white.withValues(alpha: 0.12), width: 1),
        ),
        child: ClipRRect(
          borderRadius: _isMaximized ? BorderRadius.zero : BorderRadius.circular(7),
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
      height: 38,
      decoration: BoxDecoration(
        color: Colors.transparent,
        border: Border(
          bottom: BorderSide(color: Colors.white.withValues(alpha: 0.06)),
        ),
      ),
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
                padding: const EdgeInsets.symmetric(horizontal: 14),
                alignment: Alignment.centerLeft,
                child: Row(
                  children: [
                    const _AegisDiamondLogo(size: 16),
                    const SizedBox(width: 8),
                    Text(
                      'Aegis',
                      style: GoogleFonts.comfortaa(
                        fontSize: 13.5,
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

class _AegisDiamondLogo extends StatelessWidget {
  final double size;
  const _AegisDiamondLogo({this.size = 16});

  @override
  Widget build(BuildContext context) {
    return CustomPaint(
      size: Size.square(size),
      painter: _AegisDiamondPainter(),
    );
  }
}

class _AegisDiamondPainter extends CustomPainter {
  static const Color _electricBlue = Color(0xFF4F7CFE);

  @override
  void paint(Canvas canvas, Size size) {
    final cx = size.width / 2;
    final cy = size.height / 2;
    final outerR = size.width * 0.44;
    final innerR = size.width * 0.22;

    final outerPath = Path()
      ..moveTo(cx, cy - outerR)
      ..lineTo(cx + outerR, cy)
      ..lineTo(cx, cy + outerR)
      ..lineTo(cx - outerR, cy)
      ..close();

    final outerPaint = Paint()
      ..color = _electricBlue
      ..style = PaintingStyle.stroke
      ..strokeWidth = size.width * 0.11
      ..strokeJoin = StrokeJoin.round;

    final innerPath = Path()
      ..moveTo(cx, cy - innerR)
      ..lineTo(cx + innerR, cy)
      ..lineTo(cx, cy + innerR)
      ..lineTo(cx - innerR, cy)
      ..close();

    final innerPaint = Paint()
      ..color = _electricBlue
      ..style = PaintingStyle.fill;

    canvas.drawPath(outerPath, outerPaint);
    canvas.drawPath(innerPath, innerPaint);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// Unified, reusable macOS-style window controls for all Aegis windows.
/// Renders 14px traffic-light Minimize (amber) and Close (red) dots on the top-right;
/// hovering an individual dot reveals its light-colored glyph (- or x).
class AegisWindowControls extends StatelessWidget {
  const AegisWindowControls({super.key});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(right: 14),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          _AegisTrafficDot(
            color: const Color(0xFFFFBD2E),
            icon: Icons.remove_rounded,
            tooltip: 'Minimize',
            onPressed: () => windowManager.minimize(),
          ),
          const SizedBox(width: 8),
          _AegisTrafficDot(
            color: const Color(0xFFFF5F57),
            icon: Icons.close_rounded,
            tooltip: 'Close',
            onPressed: () => windowManager.close(),
          ),
        ],
      ),
    );
  }
}

class _AegisTrafficDot extends StatefulWidget {
  final Color color;
  final IconData icon;
  final String tooltip;
  final VoidCallback onPressed;

  const _AegisTrafficDot({
    required this.color,
    required this.icon,
    required this.tooltip,
    required this.onPressed,
  });

  @override
  State<_AegisTrafficDot> createState() => _AegisTrafficDotState();
}

class _AegisTrafficDotState extends State<_AegisTrafficDot> {
  bool _isHovered = false;

  @override
  Widget build(BuildContext context) {
    return Tooltip(
      message: widget.tooltip,
      waitDuration: const Duration(milliseconds: 500),
      child: MouseRegion(
        cursor: SystemMouseCursors.click,
        onEnter: (_) => setState(() => _isHovered = true),
        onExit: (_) => setState(() => _isHovered = false),
        child: GestureDetector(
          onTap: widget.onPressed,
          behavior: HitTestBehavior.opaque,
          child: SizedBox(
            width: 22,
            height: 24,
            child: Center(
              child: Container(
                width: 14,
                height: 14,
                decoration: BoxDecoration(
                  color: _isHovered
                      ? Color.lerp(widget.color, Colors.white, 0.10)
                      : widget.color,
                  shape: BoxShape.circle,
                  border: Border.all(
                    color: Colors.black.withValues(alpha: 0.22),
                    width: 0.5,
                  ),
                ),
                child: Center(
                  child: AnimatedOpacity(
                    opacity: _isHovered ? 1.0 : 0.0,
                    duration: const Duration(milliseconds: 120),
                    curve: Curves.easeOutCubic,
                    child: Icon(
                      widget.icon,
                      size: 10.5,
                      color: const Color(0xFFF8FAFC),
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
