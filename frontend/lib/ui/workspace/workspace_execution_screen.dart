import 'dart:async';
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

import '../../core/theme.dart';
import '../window/aegis_window_frame.dart';
import '../window/aegis_window_service.dart';
import 'models/workspace_models.dart';
import 'repository/workspace_repository.dart';

enum _ResourcePhase {
  pending,
  starting,
  detecting,
  executing,
  verifying,
  ready,
  skipped,
  failed,
}

class _ResourceLiveState {
  final String id;
  final String name;
  _ResourcePhase phase;
  String message;

  _ResourceLiveState({
    required this.id,
    required this.name,
    this.phase = _ResourcePhase.pending,
    this.message = 'Waiting...',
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

class _WorkspaceExecutionScreenState extends State<WorkspaceExecutionScreen> {
  final WorkspaceRepository _repository = WorkspaceRepository();
  final List<_ResourceLiveState> _resources = [];
  final List<String> _eventLogs = [];

  WebSocketChannel? _channel;
  StreamSubscription? _wsSubscription;
  bool _isRunning = true;
  bool _isComplete = false;
  bool _isSuccess = false;
  bool _showEventLogs = false;
  String _overallStatus = 'Initializing execution...';
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _initAndStart();
  }

  @override
  void dispose() {
    _wsSubscription?.cancel();
    _channel?.sink.close();
    super.dispose();
  }

  Future<void> _initAndStart() async {
    setState(() {
      _isRunning = true;
      _isComplete = false;
      _isSuccess = false;
      _errorMessage = null;
      _overallStatus = 'Loading workspace resources...';
      _resources.clear();
      _eventLogs.clear();
    });

    try {
      final fullWorkspace = await _repository.getWorkspace(widget.workspace.id);
      if (!mounted) return;

      setState(() {
        for (final res in fullWorkspace.resources) {
          _resources.add(_ResourceLiveState(id: res.id, name: res.name));
        }
        _overallStatus = 'Connecting to event stream...';
      });

      _connectWebSocket(fullWorkspace.id);
      // Small delay so WebSocket subscription is active before POST /execute starts
      await Future.delayed(const Duration(milliseconds: 200));

      if (!mounted) return;
      setState(() => _overallStatus = 'Workspace starting...');

      final result = await _repository.executeWorkspace(fullWorkspace.id);
      if (!mounted) return;

      final status = (result['status'] ?? 'failed').toString().toLowerCase();
      final isOk = status == 'success' || status == 'ready';
      final resourceResults = result['resource_results'] as Map<String, dynamic>? ?? {};

      setState(() {
        _isRunning = false;
        _isComplete = true;
        _isSuccess = isOk;
        _overallStatus = isOk ? 'Workspace READY' : 'Workspace FAILED';

        for (final entry in resourceResults.entries) {
          final rId = entry.key;
          final rData = entry.value as Map<String, dynamic>;
          final rStatus = (rData['status'] ?? '').toString().toLowerCase();
          final rMsg = (rData['message'] ?? '').toString();
          final rName = (rData['resource_name'] ?? rId).toString();

          final idx = _resources.indexWhere((r) => r.id == rId);
          final phase = rStatus == 'success'
              ? _ResourcePhase.ready
              : rStatus == 'skipped'
                  ? _ResourcePhase.skipped
                  : _ResourcePhase.failed;
          if (idx >= 0) {
            _resources[idx].phase = phase;
            if (rMsg.isNotEmpty) _resources[idx].message = rMsg;
          } else {
            _resources.add(_ResourceLiveState(
              id: rId,
              name: rName,
              phase: phase,
              message: rMsg,
            ));
          }
        }
      });

      _repository.recordRecentWorkspace(fullWorkspace.id);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isRunning = false;
        _isComplete = true;
        _isSuccess = false;
        _errorMessage = e.toString();
        _overallStatus = 'Execution failed';
      });
    } finally {
      _wsSubscription?.cancel();
      _channel?.sink.close();
    }
  }

  void _connectWebSocket(String workspaceId) {
    try {
      final wsUrl = _repository.webSocketEventsUrl(workspaceId);
      _channel = WebSocketChannel.connect(Uri.parse(wsUrl));
      _wsSubscription = _channel!.stream.listen(
        (raw) {
          if (!mounted) return;
          try {
            final Map<String, dynamic> event = json.decode(raw.toString());
            _handleEvent(event);
          } catch (_) {}
        },
        onError: (_) {},
      );
    } catch (_) {}
  }

  void _handleEvent(Map<String, dynamic> event) {
    final type = (event['type'] ?? '').toString();
    final data = event['data'] as Map<String, dynamic>? ?? {};
    final resourceId = (data['resource_id'] ?? '').toString();
    final resourceName = (data['resource_name'] ?? '').toString();
    final reason = (data['reason'] ?? '').toString();

    setState(() {
      _eventLogs.add(
        '[$type] ${resourceName.isNotEmpty ? "$resourceName: " : ""}${reason.isNotEmpty ? reason : (data['status'] ?? '')}',
      );

      if (type == 'WORKSPACE_STARTING') {
        _overallStatus = 'Workspace starting...';
      } else if (type == 'WORKSPACE_READY') {
        _overallStatus = 'Workspace READY';
      } else if (type == 'WORKSPACE_FAILED') {
        _overallStatus = 'Workspace FAILED';
      }

      if (resourceId.isNotEmpty) {
        final idx = _resources.indexWhere((r) => r.id == resourceId);
        if (idx >= 0) {
          final target = _resources[idx];
          switch (type) {
            case 'RESOURCE_STARTING':
              target.phase = _ResourcePhase.starting;
              target.message = 'Starting...';
              break;
            case 'RESOURCE_DETECTING':
              target.phase = _ResourcePhase.detecting;
              target.message = 'Detecting current state...';
              break;
            case 'RESOURCE_EXECUTING':
              target.phase = _ResourcePhase.executing;
              target.message = 'Launching resource...';
              break;
            case 'RESOURCE_SKIPPED_EXECUTION':
              target.phase = _ResourcePhase.verifying;
              target.message = reason.isNotEmpty ? reason : 'Already running; verifying...';
              break;
            case 'RESOURCE_VERIFYING':
              target.phase = _ResourcePhase.verifying;
              target.message = 'Verifying readiness...';
              break;
            case 'RESOURCE_READY':
              target.phase = _ResourcePhase.ready;
              target.message = 'Ready';
              break;
            case 'RESOURCE_SKIPPED':
              target.phase = _ResourcePhase.skipped;
              target.message = reason.isNotEmpty ? reason : 'Skipped';
              break;
            case 'RESOURCE_EXECUTION_BLOCKED':
            case 'RESOURCE_FAILED':
              target.phase = _ResourcePhase.failed;
              target.message = reason.isNotEmpty ? reason : 'Failed';
              break;
          }
        }
      }
    });
  }

  Widget _buildStatusIcon(_ResourcePhase phase) {
    switch (phase) {
      case _ResourcePhase.pending:
        return const Icon(Icons.schedule, size: 18, color: AegisTheme.textSecondary);
      case _ResourcePhase.starting:
      case _ResourcePhase.detecting:
      case _ResourcePhase.executing:
      case _ResourcePhase.verifying:
        return const SizedBox(
          width: 18,
          height: 18,
          child: CircularProgressIndicator(
            strokeWidth: 2,
            valueColor: AlwaysStoppedAnimation<Color>(AegisTheme.aegisBlue),
          ),
        );
      case _ResourcePhase.ready:
        return const Icon(Icons.check_circle, size: 18, color: Colors.green);
      case _ResourcePhase.skipped:
        return const Icon(Icons.skip_next, size: 18, color: Colors.orangeAccent);
      case _ResourcePhase.failed:
        return const Icon(Icons.error, size: 18, color: Colors.redAccent);
    }
  }

  @override
  Widget build(BuildContext context) {
    return AegisWindowFrame(
      title: 'Execution',
      child: Scaffold(
        backgroundColor: Colors.transparent,
        body: SafeArea(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(14, 8, 14, 12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  children: [
                    IconButton(
                      icon: const Icon(Icons.arrow_back, size: 18, color: AegisTheme.textSecondary),
                      padding: EdgeInsets.zero,
                      constraints: const BoxConstraints(),
                      onPressed: _isRunning
                          ? null
                          : () => AegisWindowService.instance.popToLauncher(context),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            widget.workspace.name,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: GoogleFonts.lexend(
                              color: AegisTheme.textPrimary,
                              fontSize: 15,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                          Text(
                            _overallStatus,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(
                              color: _isComplete
                                  ? (_isSuccess ? Colors.greenAccent : Colors.redAccent)
                                  : AegisTheme.aegisBlue,
                              fontSize: 12,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
                        ],
                      ),
                    ),
                    if (_isComplete)
                      IconButton(
                        tooltip: 'Launch Again',
                        padding: EdgeInsets.zero,
                        constraints: const BoxConstraints(minWidth: 32, minHeight: 32),
                        icon: const Icon(Icons.refresh, size: 18, color: AegisTheme.aegisBlue),
                        onPressed: _initAndStart,
                      ),
                    IconButton(
                      tooltip: _showEventLogs ? 'Hide Events' : 'Show Events',
                      padding: EdgeInsets.zero,
                      constraints: const BoxConstraints(minWidth: 32, minHeight: 32),
                      icon: Icon(
                        _showEventLogs ? Icons.terminal : Icons.terminal_outlined,
                        size: 18,
                        color: _showEventLogs ? AegisTheme.aegisBlue : AegisTheme.textSecondary,
                      ),
                      onPressed: () => setState(() => _showEventLogs = !_showEventLogs),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                if (_errorMessage != null)
                  Container(
                    padding: const EdgeInsets.all(8),
                    margin: const EdgeInsets.only(bottom: 8),
                    decoration: BoxDecoration(
                      color: Colors.redAccent.withValues(alpha: 0.14),
                      borderRadius: BorderRadius.circular(6),
                      border: Border.all(color: Colors.redAccent.withValues(alpha: 0.4)),
                    ),
                    child: Text(
                      _errorMessage!,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(color: Colors.redAccent, fontSize: 11),
                    ),
                  ),
                Expanded(
                  flex: 3,
                  child: Container(
                    decoration: BoxDecoration(
                      color: AegisTheme.surface.withValues(alpha: 0.72),
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: Colors.white12),
                    ),
                    child: _resources.isEmpty
                        ? const Center(
                            child: Text(
                              'No resources in this workspace.',
                              style: TextStyle(color: AegisTheme.textSecondary, fontSize: 12),
                            ),
                          )
                        : ListView.separated(
                            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
                            itemCount: _resources.length,
                            separatorBuilder: (_, _) => const Divider(color: Colors.white10, height: 1),
                            itemBuilder: (context, index) {
                              final item = _resources[index];
                              return ListTile(
                                dense: true,
                                visualDensity: VisualDensity.compact,
                                contentPadding: const EdgeInsets.symmetric(horizontal: 6, vertical: 0),
                                leading: _buildStatusIcon(item.phase),
                                title: Text(
                                  item.name,
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: const TextStyle(
                                    color: AegisTheme.textPrimary,
                                    fontSize: 13,
                                    fontWeight: FontWeight.w500,
                                  ),
                                ),
                                subtitle: Text(
                                  item.message,
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: const TextStyle(
                                    color: AegisTheme.textSecondary,
                                    fontSize: 11,
                                  ),
                                ),
                              );
                            },
                          ),
                  ),
                ),
                if (_showEventLogs) ...[
                  const SizedBox(height: 8),
                  Expanded(
                    flex: 2,
                    child: Container(
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(
                        color: Colors.black38,
                        borderRadius: BorderRadius.circular(6),
                        border: Border.all(color: Colors.white10),
                      ),
                      child: _eventLogs.isEmpty
                          ? const Text(
                              'Waiting for backend events...',
                              style: TextStyle(color: AegisTheme.textSecondary, fontSize: 11),
                            )
                          : ListView.builder(
                              itemCount: _eventLogs.length,
                              itemBuilder: (context, idx) => Text(
                                _eventLogs[idx],
                                style: GoogleFonts.jetBrainsMono(
                                  color: AegisTheme.textSecondary,
                                  fontSize: 10,
                                ),
                              ),
                            ),
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}
