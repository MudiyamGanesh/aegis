import 'dart:async';
import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:window_manager/window_manager.dart';

import '../../core/theme.dart';
import '../window/aegis_window_frame.dart';
import '../window/aegis_window_service.dart';
import 'models/workspace_models.dart';
import 'repository/workspace_repository.dart';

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
  late final AnimationController _transferAnim;

  bool _isRunning = true;
  bool _isComplete = false;
  bool _isSuccess = false;

  int _totalResources = 0;
  int _currentIndex = 0;
  String _currentResourceName = 'Initializing';
  String _currentReason = 'Preparing workspace resources...';
  String _currentEffect = 'Checking PC memory & CPU...';
  String _freeRamText = '--';
  String _cpuText = '--';
  String? _failureReason;

  // Health gate pause state
  Map<String, dynamic>? _pendingHealthGate;
  Completer<String>? _healthGateCompleter;

  @override
  void initState() {
    super.initState();
    _transferAnim = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1100),
    )..repeat();
    _initAndStart();
  }

  @override
  void dispose() {
    if (_healthGateCompleter != null && !_healthGateCompleter!.isCompleted) {
      _healthGateCompleter!.complete('stop');
    }
    _transferAnim.dispose();
    super.dispose();
  }

  Future<void> _initAndStart() async {
    setState(() {
      _isRunning = true;
      _isComplete = false;
      _isSuccess = false;
      _failureReason = null;
      _pendingHealthGate = null;
      _currentIndex = 0;
      _totalResources = widget.workspace.resources.length;
      _currentResourceName = 'Initializing';
      _currentReason = 'Loading workspace configuration...';
      _currentEffect = 'Checking PC memory & CPU...';
    });

    if (!_transferAnim.isAnimating) {
      _transferAnim.repeat();
    }

    try {
      final fullWorkspace = await _repository.getWorkspace(widget.workspace.id);
      if (!mounted) return;

      final idToIndex = <String, int>{};
      for (var i = 0; i < fullWorkspace.resources.length; i++) {
        idToIndex[fullWorkspace.resources[i].id] = i + 1;
      }

      setState(() {
        _totalResources = fullWorkspace.resources.length;
      });

      final result = await _repository.executeWorkspace(
        fullWorkspace.id,
        onEvent: (event) {
          if (mounted) _handleEvent(event, idToIndex);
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
      String? err;
      if (!isOk) {
        final resResults = result['resource_results'] as Map<String, dynamic>? ?? {};
        for (final entry in resResults.values) {
          if (entry is Map && entry['status'] == 'failed') {
            err = entry['message']?.toString();
            break;
          }
        }
        err ??= 'One or more resources failed or stopped.';
      }

      _transferAnim.stop();
      setState(() {
        _isRunning = false;
        _isComplete = true;
        _isSuccess = isOk;
        _failureReason = err;
      });
    } catch (e) {
      if (!mounted) return;
      _transferAnim.stop();
      setState(() {
        _isRunning = false;
        _isComplete = true;
        _isSuccess = false;
        _failureReason = e.toString().replaceFirst('Exception: ', '');
      });
    }
  }

  void _handleEvent(Map<String, dynamic> event, Map<String, int> idToIndex) {
    final type = (event['type'] ?? '').toString();
    final data = event['data'] as Map<String, dynamic>? ?? {};
    final resId = (data['resource_id'] ?? '').toString();
    final resName = (data['resource_name'] ?? '').toString();

    setState(() {
      if (resId.isNotEmpty && idToIndex.containsKey(resId)) {
        _currentIndex = idToIndex[resId]!;
      }
      if (resName.isNotEmpty) {
        _currentResourceName = resName;
      }

      switch (type) {
        case 'RESOURCE_HEALTH_CHECK':
          final freeMb = (data['free_ram_mb'] as num?)?.toInt() ?? 0;
          final cpu = (data['cpu_percent'] as num?)?.toInt() ?? 0;
          _freeRamText = freeMb > 0 ? '${(freeMb / 1024).toStringAsFixed(1)} GB free' : 'RAM ok';
          _cpuText = '$cpu% CPU';
          _currentReason = (data['reason'] ?? 'Starting $resName').toString();
          _currentEffect = (data['effect'] ?? '').toString();
          break;
        case 'RESOURCE_EXECUTING':
          _currentReason = 'Launching $resName...';
          break;
        case 'RESOURCE_SKIPPED_EXECUTION':
          _currentReason = 'Already open — focused window';
          break;
        case 'RESOURCE_VERIFYING':
          _currentReason = 'Verifying $resName...';
          break;
        case 'RESOURCE_READY':
          _currentReason = '$resName ready';
          break;
        case 'RESOURCE_FAILED':
          _failureReason = (data['reason'] ?? 'Execution failed').toString();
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
    return AegisWindowFrame(
      child: Scaffold(
        backgroundColor: Colors.transparent,
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: AnimatedSwitcher(
              duration: const Duration(milliseconds: 220),
              child: _buildCardBody(),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildCardBody() {
    // 1. Health Gate Warning Pause
    if (_pendingHealthGate != null) {
      return _buildGlassCard(
        key: const ValueKey('health-gate'),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Container(
                  width: 8,
                  height: 8,
                  decoration: const BoxDecoration(
                    color: AegisTheme.aegisBlue,
                    shape: BoxShape.circle,
                  ),
                ),
                const SizedBox(width: 8),
                const Expanded(
                  child: Text(
                    'PC Health Warning',
                    style: TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                      color: AegisTheme.textPrimary,
                    ),
                  ),
                ),
                Text(
                  '$_currentIndex / $_totalResources',
                  style: const TextStyle(
                    fontSize: 11.5,
                    color: AegisTheme.textSecondary,
                    fontFeatures: [FontFeature.tabularFigures()],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Text(
              'Before starting $_currentResourceName:',
              style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w500, color: AegisTheme.textPrimary),
            ),
            const SizedBox(height: 4),
            Text(
              (_pendingHealthGate!['warning_reason'] ?? 'System resources are low.').toString(),
              style: const TextStyle(fontSize: 12, color: AegisTheme.aegisBlue),
            ),
            const SizedBox(height: 4),
            Text(
              (_pendingHealthGate!['effect'] ?? '').toString(),
              style: GoogleFonts.ibmPlexMono(fontSize: 11, color: AegisTheme.textSecondary),
            ),
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                TextButton(
                  onPressed: () => _resolveHealthGate('stop'),
                  style: TextButton.styleFrom(foregroundColor: AegisTheme.textSecondary),
                  child: const Text('Stop', style: TextStyle(fontSize: 12)),
                ),
                const SizedBox(width: 6),
                OutlinedButton(
                  onPressed: () => _resolveHealthGate('skip'),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: AegisTheme.textPrimary,
                    side: BorderSide(color: Colors.white.withValues(alpha: 0.14)),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  ),
                  child: const Text('Skip', style: TextStyle(fontSize: 12)),
                ),
                const SizedBox(width: 8),
                ElevatedButton(
                  onPressed: () => _resolveHealthGate('proceed'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AegisTheme.aegisBlue,
                    foregroundColor: Colors.white,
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

    // 2. Failure / Stopped State (Title & Relaunch only appear here)
    if (_isComplete && !_isSuccess) {
      return _buildGlassCard(
        key: const ValueKey('failed-card'),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                const Icon(Icons.error_outline, size: 17, color: AegisTheme.aegisBlue),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    widget.workspace.name,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w600,
                      color: AegisTheme.textPrimary,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              _failureReason ?? 'Execution stopped or failed.',
              maxLines: 3,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontSize: 12, color: AegisTheme.textSecondary),
            ),
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                OutlinedButton(
                  onPressed: () => AegisWindowService.instance.popToLauncher(context),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: AegisTheme.textPrimary,
                    side: BorderSide(color: Colors.white.withValues(alpha: 0.14)),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  ),
                  child: const Text('Home', style: TextStyle(fontSize: 12)),
                ),
                const SizedBox(width: 8),
                ElevatedButton.icon(
                  onPressed: _initAndStart,
                  icon: const Icon(Icons.refresh, size: 15),
                  label: const Text('Relaunch', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AegisTheme.aegisBlue,
                    foregroundColor: Colors.white,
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

    // 3. Post-Execution Confirmation Pop-up
    if (_isComplete && _isSuccess) {
      return _buildGlassCard(
        key: const ValueKey('complete-popup'),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Container(
                  width: 24,
                  height: 24,
                  decoration: BoxDecoration(
                    color: AegisTheme.aegisBlue.withValues(alpha: 0.16),
                    shape: BoxShape.circle,
                  ),
                  child: const Icon(Icons.check, size: 14, color: AegisTheme.aegisBlue),
                ),
                const SizedBox(width: 10),
                const Expanded(
                  child: Text(
                    'All resources ready',
                    style: TextStyle(
                      fontSize: 13.5,
                      fontWeight: FontWeight.w600,
                      color: AegisTheme.textPrimary,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            const Text(
              'Do you still want Aegis to open/edit workspace?',
              style: TextStyle(
                fontSize: 13,
                color: AegisTheme.textSecondary,
                height: 1.4,
              ),
            ),
            const SizedBox(height: 18),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                OutlinedButton(
                  onPressed: () => windowManager.close(),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: AegisTheme.textSecondary,
                    side: BorderSide(color: Colors.white.withValues(alpha: 0.12)),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
                  ),
                  child: const Text('No, close', style: TextStyle(fontSize: 12)),
                ),
                const SizedBox(width: 8),
                ElevatedButton(
                  onPressed: () => AegisWindowService.instance.popToLauncher(context),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AegisTheme.aegisBlue,
                    foregroundColor: Colors.white,
                    elevation: 0,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                    padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 9),
                  ),
                  child: const Text('Yes', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                ),
              ],
            ),
          ],
        ),
      );
    }

    // 4. Active Execution: Kokonut UI "Currency Transfer" Animated Card (Flutter Port)
    return _buildGlassCard(
      key: const ValueKey('transfer-progress'),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // Top status pill + step counter
          Row(
            children: [
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: AegisTheme.aegisBlue.withValues(alpha: 0.14),
                  borderRadius: BorderRadius.circular(4),
                ),
                child: Text(
                  _isRunning ? 'Executing' : 'Done',
                  style: const TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w600,
                    color: AegisTheme.aegisBlue,
                  ),
                ),
              ),
              const Spacer(),
              Text(
                '$_currentIndex / ${_totalResources > 0 ? _totalResources : 1}',
                style: GoogleFonts.ibmPlexMono(
                  fontSize: 11.5,
                  color: AegisTheme.textSecondary,
                  fontFeatures: const [FontFeature.tabularFigures()],
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),

          // From Node: Active Resource & Reason
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: Colors.white.withValues(alpha: 0.03),
              borderRadius: BorderRadius.circular(8),
              border: Border.all(color: Colors.white.withValues(alpha: 0.07)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  _currentResourceName,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontSize: 13.5,
                    fontWeight: FontWeight.w600,
                    color: AegisTheme.textPrimary,
                  ),
                ),
                const SizedBox(height: 3),
                Text(
                  _currentReason,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontSize: 11.5, color: AegisTheme.textSecondary),
                ),
              ],
            ),
          ),

          // Animated Transfer Connector
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 8),
            child: Row(
              children: [
                Expanded(
                  child: Container(height: 1, color: Colors.white.withValues(alpha: 0.08)),
                ),
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 10),
                  child: AnimatedBuilder(
                    animation: _transferAnim,
                    builder: (context, _) {
                      final offset = (_transferAnim.value * 4) - 2;
                      return Transform.translate(
                        offset: Offset(0, offset),
                        child: const Icon(
                          Icons.arrow_downward_rounded,
                          size: 16,
                          color: AegisTheme.aegisBlue,
                        ),
                      );
                    },
                  ),
                ),
                Expanded(
                  child: Container(height: 1, color: Colors.white.withValues(alpha: 0.08)),
                ),
              ],
            ),
          ),

          // To Node: Live PC Health, RAM & Calculated Effect
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: Colors.white.withValues(alpha: 0.03),
              borderRadius: BorderRadius.circular(8),
              border: Border.all(color: Colors.white.withValues(alpha: 0.07)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Text(
                      'PC Health',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                        color: AegisTheme.textPrimary,
                      ),
                    ),
                    const Spacer(),
                    Text(
                      '$_freeRamText · $_cpuText',
                      style: GoogleFonts.ibmPlexMono(
                        fontSize: 11,
                        color: AegisTheme.aegisBlue,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 3),
                Text(
                  _currentEffect,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: GoogleFonts.ibmPlexMono(
                    fontSize: 11,
                    color: AegisTheme.textSecondary,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildGlassCard({required Key key, required Widget child}) {
    return Container(
      key: key,
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFF0B1220).withValues(alpha: 0.92),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: Colors.white.withValues(alpha: 0.10), width: 1),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.45),
            blurRadius: 18,
            offset: const Offset(0, 6),
          ),
        ],
      ),
      child: child,
    );
  }
}
