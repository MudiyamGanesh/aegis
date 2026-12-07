import 'dart:async';
import 'dart:math' as math;
import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:window_manager/window_manager.dart';

import '../../core/theme.dart';
import '../window/aegis_window_service.dart';
import 'models/workspace_models.dart';
import 'repository/workspace_repository.dart';

enum _StepStatus { pending, active, completed, skipped, failed }

class _ExecutionStep {
  final String id;
  final String name;
  _StepStatus status = _StepStatus.pending;
  String subtitle = 'Waiting...';

  _ExecutionStep({
    required this.id,
    required this.name,
  });
}

class WorkspaceExecutionScreen extends StatefulWidget {
  final Workspace workspace;

  const WorkspaceExecutionScreen({
    super.key,
    required this.workspace,
  });

  @override
  State<WorkspaceExecutionScreen> createState() => _WorkspaceExecutionScreenState();
}

class _WorkspaceExecutionScreenState extends State<WorkspaceExecutionScreen>
    with SingleTickerProviderStateMixin {
  final WorkspaceRepository _repository = WorkspaceRepository();
  final List<_ExecutionStep> _steps = [];
  late final AnimationController _spinnerController;

  bool _isComplete = false;
  bool _isSuccess = false;
  String? _failureReason;

  Map<String, dynamic>? _pendingHealthGate;
  Completer<String>? _healthGateCompleter;

  @override
  void initState() {
    super.initState();
    _spinnerController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 950),
    )..repeat();
    _initAndStart();
  }

  @override
  void dispose() {
    if (_healthGateCompleter != null && !_healthGateCompleter!.isCompleted) {
      _healthGateCompleter!.complete('stop');
    }
    _spinnerController.dispose();
    super.dispose();
  }

  Future<void> _initAndStart() async {
    setState(() {
      _isComplete = false;
      _isSuccess = false;
      _failureReason = null;
      _pendingHealthGate = null;
      _steps.clear();
      for (final res in widget.workspace.resources) {
        _steps.add(_ExecutionStep(id: res.id, name: res.name));
      }
    });

    if (!_spinnerController.isAnimating) {
      _spinnerController.repeat();
    }

    try {
      final fullWorkspace = await _repository.getWorkspace(widget.workspace.id);
      if (!mounted) return;

      setState(() {
        _steps.clear();
        for (final res in fullWorkspace.resources) {
          _steps.add(_ExecutionStep(id: res.id, name: res.name));
        }
      });

      final result = await _repository.executeWorkspace(
        fullWorkspace.id,
        onEvent: (event) {
          if (mounted) _handleEvent(event);
        },
        onHealthGate: (healthInfo) async {
          if (!mounted) return 'stop';
          final completer = Completer<String>();
          setState(() {
            _pendingHealthGate = healthInfo;
            _healthGateCompleter = completer;
          });
          final decision = await completer.future;
          if (mounted) {
            setState(() {
              _pendingHealthGate = null;
              _healthGateCompleter = null;
            });
          }
          return decision;
        },
      );
      if (!mounted) return;

      final status = (result['status'] ?? 'failed').toString().toLowerCase();
      final isOk = status == 'success' || status == 'ready';
      final resourceResults = result['resource_results'] as Map<String, dynamic>? ?? {};

      String? err;
      setState(() {
        for (final entry in resourceResults.entries) {
          final rId = entry.key;
          final rData = entry.value as Map<String, dynamic>;
          final rStatus = (rData['status'] ?? '').toString().toLowerCase();
          final rMsg = (rData['message'] ?? '').toString();
          final idx = _steps.indexWhere((s) => s.id == rId);
          if (idx >= 0) {
            if (rStatus == 'success') {
              _steps[idx].status = _StepStatus.completed;
              if (_steps[idx].subtitle.startsWith('Waiting')) {
                _steps[idx].subtitle = rMsg.isNotEmpty ? rMsg : 'Ready';
              }
            } else if (rStatus == 'skipped') {
              _steps[idx].status = _StepStatus.skipped;
              _steps[idx].subtitle = rMsg.isNotEmpty ? rMsg : 'Skipped';
            } else {
              _steps[idx].status = _StepStatus.failed;
              _steps[idx].subtitle = rMsg.isNotEmpty ? rMsg : 'Failed';
              err ??= rMsg;
            }
          }
        }
        _isComplete = true;
        _isSuccess = isOk;
        _failureReason = isOk ? null : (err ?? 'One or more resources failed or stopped.');
      });
      _spinnerController.stop();
    } catch (e) {
      if (!mounted) return;
      _spinnerController.stop();
      setState(() {
        _isComplete = true;
        _isSuccess = false;
        _failureReason = e.toString().replaceFirst('Exception: ', '');
      });
    }
  }

  void _handleEvent(Map<String, dynamic> event) {
    final type = (event['type'] ?? '').toString();
    final data = event['data'] as Map<String, dynamic>? ?? {};
    final resId = (data['resource_id'] ?? '').toString();
    if (resId.isEmpty) return;

    final idx = _steps.indexWhere((s) => s.id == resId);
    if (idx < 0) return;

    setState(() {
      final step = _steps[idx];
      switch (type) {
        case 'RESOURCE_STARTING':
          step.status = _StepStatus.active;
          step.subtitle = 'Checking PC health...';
          break;
        case 'RESOURCE_HEALTH_CHECK':
          step.status = _StepStatus.active;
          final freeMb = (data['free_ram_mb'] as num?)?.toInt() ?? 0;
          final cpu = (data['cpu_percent'] as num?)?.toInt() ?? 0;
          final reason = (data['reason'] ?? '').toString();
          final health = freeMb > 0
              ? '${(freeMb / 1024).toStringAsFixed(1)} GB free · $cpu% CPU'
              : 'Telemetry unavailable';
          step.subtitle = reason.isNotEmpty ? '$reason · $health' : health;
          break;
        case 'RESOURCE_EXECUTING':
          step.status = _StepStatus.active;
          break;
        case 'RESOURCE_SKIPPED_EXECUTION':
          step.status = _StepStatus.active;
          step.subtitle = 'Already open — focused window';
          break;
        case 'RESOURCE_READY':
          step.status = _StepStatus.completed;
          break;
        case 'RESOURCE_SKIPPED':
          step.status = _StepStatus.skipped;
          step.subtitle = (data['reason'] ?? 'Skipped').toString();
          break;
        case 'RESOURCE_FAILED':
          step.status = _StepStatus.failed;
          step.subtitle = (data['reason'] ?? 'Execution failed').toString();
          _failureReason = step.subtitle;
          break;
      }
    });
  }

  void _resolveHealthGate(String decision) {
    if (_healthGateCompleter != null && !_healthGateCompleter!.isCompleted) {
      _healthGateCompleter!.complete(decision);
    }
  }

  @override
  Widget build(BuildContext context) {
    // Pure transparent window: no AegisWindowFrame, no top bar, no logo, no borders.
    return Material(
      color: Colors.transparent,
      child: Center(
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: _buildContent(),
        ),
      ),
    );
  }

  Widget _buildContent() {
    if (_pendingHealthGate != null) {
      return _buildBackdrop(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'PC Health Warning · ${_pendingHealthGate!['resource_name'] ?? ''}',
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                fontSize: 13.5,
                fontWeight: FontWeight.w600,
                color: Color(0xFFF1F5F9),
              ),
            ),
            const SizedBox(height: 6),
            Text(
              (_pendingHealthGate!['warning_reason'] ?? 'System resources are low.').toString(),
              style: const TextStyle(fontSize: 12, color: AegisTheme.aegisBlue),
            ),
            const SizedBox(height: 4),
            Text(
              (_pendingHealthGate!['effect'] ?? '').toString(),
              style: GoogleFonts.ibmPlexMono(fontSize: 11, color: Colors.white60),
            ),
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                TextButton(
                  onPressed: () => _resolveHealthGate('stop'),
                  style: TextButton.styleFrom(foregroundColor: Colors.white60),
                  child: const Text('Stop', style: TextStyle(fontSize: 12)),
                ),
                const SizedBox(width: 6),
                TextButton(
                  onPressed: () => _resolveHealthGate('skip'),
                  style: TextButton.styleFrom(foregroundColor: const Color(0xFFF1F5F9)),
                  child: const Text('Skip', style: TextStyle(fontSize: 12)),
                ),
                const SizedBox(width: 8),
                ElevatedButton(
                  onPressed: () => _resolveHealthGate('proceed'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFFF1F5F9),
                    foregroundColor: const Color(0xFF111317),
                    elevation: 0,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  ),
                  child: const Text('Run anyway', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                ),
              ],
            ),
          ],
        ),
      );
    }

    // Failure / Stopped: reveal Workspace Title + Relaunch
    if (_isComplete && !_isSuccess) {
      return _buildBackdrop(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              widget.workspace.name,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                fontSize: 14,
                fontWeight: FontWeight.w600,
                color: Color(0xFFF1F5F9),
              ),
            ),
            const SizedBox(height: 6),
            Text(
              _failureReason ?? 'Execution stopped or failed.',
              maxLines: 3,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontSize: 12, color: Colors.white60),
            ),
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                TextButton(
                  onPressed: () => AegisWindowService.instance.popToLauncher(context),
                  style: TextButton.styleFrom(foregroundColor: Colors.white70),
                  child: const Text('Home', style: TextStyle(fontSize: 12)),
                ),
                const SizedBox(width: 8),
                ElevatedButton.icon(
                  onPressed: _initAndStart,
                  icon: const Icon(Icons.refresh, size: 15),
                  label: const Text('Relaunch', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFFF1F5F9),
                    foregroundColor: const Color(0xFF111317),
                    elevation: 0,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  ),
                ),
              ],
            ),
          ],
        ),
      );
    }

    // Post-execution pop-up after all steps complete
    if (_isComplete && _isSuccess) {
      return _buildBackdrop(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Flexible(child: _buildTimeline()),
            const SizedBox(height: 14),
            const Text(
              'Do you still want Aegis to open/edit workspace?',
              style: TextStyle(
                fontSize: 12.5,
                color: Color(0xFFE2E8F0),
                fontWeight: FontWeight.w500,
              ),
            ),
            const SizedBox(height: 10),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                TextButton(
                  onPressed: () => windowManager.close(),
                  style: TextButton.styleFrom(
                    foregroundColor: Colors.white60,
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  ),
                  child: const Text('No, close', style: TextStyle(fontSize: 12)),
                ),
                const SizedBox(width: 8),
                ElevatedButton(
                  onPressed: () => AegisWindowService.instance.popToLauncher(context),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFFF1F5F9),
                    foregroundColor: const Color(0xFF111317),
                    elevation: 0,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                  ),
                  child: const Text('Yes', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                ),
              ],
            ),
          ],
        ),
      );
    }

    // Active Execution: exact vertical step-timeline (no boxes, no header)
    return _buildBackdrop(
      child: _buildTimeline(),
    );
  }

  Widget _buildTimeline() {
    return ScrollConfiguration(
      behavior: ScrollConfiguration.of(context).copyWith(scrollbars: false),
      child: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: List.generate(_steps.length, (index) {
            final step = _steps[index];
            final isLast = index == _steps.length - 1;
            final isCompleted = step.status == _StepStatus.completed || step.status == _StepStatus.skipped;
            final isActive = step.status == _StepStatus.active;
            final isFailed = step.status == _StepStatus.failed;

            return IntrinsicHeight(
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  SizedBox(
                    width: 24,
                    child: Column(
                      children: [
                        _buildStepCircle(step.status),
                        if (!isLast)
                          Expanded(
                            child: Container(
                              width: 1.5,
                              margin: const EdgeInsets.symmetric(vertical: 3),
                              color: isCompleted
                                  ? const Color(0xFFF1F5F9)
                                  : Colors.white.withValues(alpha: 0.14),
                            ),
                          ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Padding(
                      padding: EdgeInsets.only(bottom: isLast ? 0 : 14),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            step.name,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(
                              fontSize: 13.5,
                              fontWeight: FontWeight.w600,
                              color: (isCompleted || isActive || isFailed)
                                  ? const Color(0xFFF8FAFC)
                                  : Colors.white.withValues(alpha: 0.38),
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            step.subtitle,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(
                              fontSize: 11.5,
                              color: isActive
                                  ? Colors.white.withValues(alpha: 0.72)
                                  : Colors.white.withValues(alpha: 0.45),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ],
              ),
            );
          }),
        ),
      ),
    );
  }

  Widget _buildStepCircle(_StepStatus status) {
    switch (status) {
      case _StepStatus.completed:
      case _StepStatus.skipped:
        return Container(
          width: 20,
          height: 20,
          decoration: const BoxDecoration(
            color: Color(0xFFF1F5F9),
            shape: BoxShape.circle,
          ),
          child: const Icon(
            Icons.check_rounded,
            size: 13,
            color: Color(0xFF111317),
          ),
        );
      case _StepStatus.active:
        return AnimatedBuilder(
          animation: _spinnerController,
          builder: (context, _) {
            return CustomPaint(
              size: const Size.square(20),
              painter: _SpinningArcPainter(progress: _spinnerController.value),
            );
          },
        );
      case _StepStatus.failed:
        return Container(
          width: 20,
          height: 20,
          decoration: BoxDecoration(
            color: Colors.redAccent.withValues(alpha: 0.9),
            shape: BoxShape.circle,
          ),
          child: const Icon(
            Icons.close_rounded,
            size: 13,
            color: Colors.white,
          ),
        );
      case _StepStatus.pending:
        return Container(
          width: 20,
          height: 20,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            border: Border.all(
              color: Colors.white.withValues(alpha: 0.18),
              width: 1.5,
            ),
          ),
        );
    }
  }

  Widget _buildBackdrop({required Widget child}) {
    // Borderless soft dark scrim so text stays legible over light apps with zero window border line
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 16),
      decoration: BoxDecoration(
        color: const Color(0xFF111317).withValues(alpha: 0.90),
        borderRadius: BorderRadius.circular(12),
      ),
      child: child,
    );
  }
}

class _SpinningArcPainter extends CustomPainter {
  final double progress;
  const _SpinningArcPainter({required this.progress});

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final radius = (size.width - 2) / 2;

    final trackPaint = Paint()
      ..color = Colors.white.withValues(alpha: 0.16)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.6;
    canvas.drawCircle(center, radius, trackPaint);

    final arcPaint = Paint()
      ..color = const Color(0xFFF1F5F9)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.0
      ..strokeCap = StrokeCap.round;

    final startAngle = progress * 2 * math.pi;
    canvas.drawArc(
      Rect.fromCircle(center: center, radius: radius),
      startAngle,
      math.pi * 0.65,
      false,
      arcPaint,
    );
  }

  @override
  bool shouldRepaint(covariant _SpinningArcPainter oldDelegate) =>
      oldDelegate.progress != progress;
}
