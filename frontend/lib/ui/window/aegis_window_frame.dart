import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:window_manager/window_manager.dart';

import '../../core/aegis_settings_service.dart';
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

    if (isExecution) {
      return Material(
        color: Colors.transparent,
        child: widget.child,
      );
    }

    return Material(
      color: Colors.transparent,
      child: Container(
        decoration: BoxDecoration(
          color: AegisTheme.background,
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
/// Renders 14px traffic-light Minimize (amber) and Close (red) dots on the top-right
/// with subtle gradient/rim texture, per-button hover, and centered vector glyphs.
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
            topColor: const Color(0xFFFFD04F),
            bottomColor: const Color(0xFFFEBC2E),
            glyphColor: const Color(0xFF7A4B00),
            isClose: false,
            onPressed: () => windowManager.minimize(),
          ),
          const SizedBox(width: 8),
          _AegisTrafficDot(
            topColor: const Color(0xFFFF736B),
            bottomColor: const Color(0xFFFF5F57),
            glyphColor: const Color(0xFF6E0B06),
            isClose: true,
            onPressed: () {
              final settings = AegisSettingsService.instance;
              if (settings.keepInTray) {
                settings.hideToTray();
              } else {
                settings.exitApp();
              }
            },
          ),
        ],
      ),
    );
  }
}

class _AegisTrafficDot extends StatefulWidget {
  final Color topColor;
  final Color bottomColor;
  final Color glyphColor;
  final bool isClose;
  final VoidCallback onPressed;

  const _AegisTrafficDot({
    required this.topColor,
    required this.bottomColor,
    required this.glyphColor,
    required this.isClose,
    required this.onPressed,
  });

  @override
  State<_AegisTrafficDot> createState() => _AegisTrafficDotState();
}

class _AegisTrafficDotState extends State<_AegisTrafficDot> {
  bool _isHovered = false;

  @override
  Widget build(BuildContext context) {
    final top = _isHovered
        ? Color.lerp(widget.topColor, Colors.white, 0.08)!
        : widget.topColor;
    final bottom = _isHovered
        ? Color.lerp(widget.bottomColor, Colors.black, 0.06)!
        : widget.bottomColor;

    return MouseRegion(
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
                shape: BoxShape.circle,
                gradient: LinearGradient(
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                  colors: [top, bottom],
                ),
                border: Border.all(
                  color: Colors.black.withValues(alpha: 0.28),
                  width: 0.5,
                ),
                boxShadow: [
                  BoxShadow(
                    color: Colors.black.withValues(alpha: 0.28),
                    blurRadius: 2,
                    offset: const Offset(0, 1),
                  ),
                ],
              ),
              child: Stack(
                alignment: Alignment.center,
                children: [
                  // Subtle top inner specular highlight for tactile glass feel
                  Positioned(
                    top: 1,
                    left: 2.5,
                    right: 2.5,
                    child: Container(
                      height: 2,
                      decoration: BoxDecoration(
                        borderRadius: BorderRadius.circular(2),
                        color: Colors.white.withValues(alpha: 0.22),
                      ),
                    ),
                  ),
                  AnimatedOpacity(
                    opacity: _isHovered ? 1.0 : 0.0,
                    duration: const Duration(milliseconds: 110),
                    curve: Curves.easeOutCubic,
                    child: CustomPaint(
                      size: const Size.square(14),
                      painter: _TrafficGlyphPainter(
                        color: widget.glyphColor,
                        isClose: widget.isClose,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _TrafficGlyphPainter extends CustomPainter {
  final Color color;
  final bool isClose;

  const _TrafficGlyphPainter({
    required this.color,
    required this.isClose,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.5
      ..strokeCap = StrokeCap.round;

    final cx = size.width / 2;
    final cy = size.height / 2;

    if (isClose) {
      const r = 2.6;
      canvas.drawLine(Offset(cx - r, cy - r), Offset(cx + r, cy + r), paint);
      canvas.drawLine(Offset(cx + r, cy - r), Offset(cx - r, cy + r), paint);
    } else {
      const r = 3.2;
      canvas.drawLine(Offset(cx - r, cy), Offset(cx + r, cy), paint);
    }
  }

  @override
  bool shouldRepaint(covariant _TrafficGlyphPainter oldDelegate) =>
      oldDelegate.color != color || oldDelegate.isClose != isClose;
}
