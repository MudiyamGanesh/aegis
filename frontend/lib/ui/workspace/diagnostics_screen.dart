import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../../core/theme.dart';
import '../window/aegis_window_frame.dart';
import '../window/aegis_window_service.dart';
import 'repository/workspace_repository.dart';

class DiagnosticsScreen extends StatefulWidget {
  const DiagnosticsScreen({super.key});

  @override
  State<DiagnosticsScreen> createState() => _DiagnosticsScreenState();
}

class _DiagnosticsScreenState extends State<DiagnosticsScreen> {
  final WorkspaceRepository _repository = WorkspaceRepository();
  late final TextEditingController _urlController;

  bool _isLoading = true;
  bool _isConnected = false;
  String? _error;
  Map<String, dynamic>? _diagnostics;

  @override
  void initState() {
    super.initState();
    _urlController = TextEditingController(text: WorkspaceRepository.backendBaseUrl);
    _loadDiagnostics();
  }

  @override
  void dispose() {
    _urlController.dispose();
    super.dispose();
  }

  Future<void> _loadDiagnostics() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });
    try {
      final data = await _repository.getDiagnostics();
      if (!mounted) return;
      setState(() {
        _diagnostics = data;
        _isConnected = true;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isConnected = false;
        _isLoading = false;
        _error = e.toString();
      });
    }
  }

  void _saveBackendUrl() {
    final trimmed = _urlController.text.trim().replaceAll(RegExp(r'/$'), '');
    if (trimmed.isEmpty) return;
    WorkspaceRepository.backendBaseUrl = trimmed;
    _loadDiagnostics();
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Backend URL updated to $trimmed')),
    );
  }

  @override
  Widget build(BuildContext context) {
    final recentLogs = (_diagnostics?['recent_logs'] as List<dynamic>? ?? [])
        .map((e) => e.toString())
        .toList();

    return AegisWindowFrame(
      title: 'Settings & Diagnostics',
      child: Scaffold(
        backgroundColor: Colors.transparent,
        body: SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(24.0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  children: [
                    IconButton(
                      icon: const Icon(Icons.arrow_back, color: AegisTheme.textSecondary),
                      onPressed: () => AegisWindowService.instance.popToLauncher(context),
                    ),
                    const SizedBox(width: 8),
                    Text(
                      'Settings & Diagnostics',
                      style: GoogleFonts.lexend(
                        color: AegisTheme.textPrimary,
                        fontSize: 20,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    const Spacer(),
                    IconButton(
                      tooltip: 'Refresh Diagnostics',
                      icon: const Icon(Icons.refresh, color: AegisTheme.aegisBlue),
                      onPressed: _loadDiagnostics,
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: AegisTheme.surface,
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(color: Colors.white10),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Icon(
                            _isConnected ? Icons.check_circle : Icons.cloud_off,
                            size: 18,
                            color: _isConnected ? Colors.green : Colors.redAccent,
                          ),
                          const SizedBox(width: 8),
                          Text(
                            _isConnected ? 'Backend Connected' : 'Backend Disconnected',
                            style: TextStyle(
                              color: _isConnected ? Colors.green : Colors.redAccent,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                          const Spacer(),
                          if (_diagnostics != null)
                            Text(
                              'v${_diagnostics!['app_version'] ?? '1.0'}',
                              style: const TextStyle(color: AegisTheme.textSecondary, fontSize: 12),
                            ),
                        ],
                      ),
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          Expanded(
                            child: TextField(
                              controller: _urlController,
                              style: const TextStyle(color: AegisTheme.textPrimary, fontSize: 13),
                              decoration: InputDecoration(
                                labelText: 'Backend API URL',
                                labelStyle: const TextStyle(color: AegisTheme.textSecondary),
                                isDense: true,
                                border: OutlineInputBorder(borderRadius: BorderRadius.circular(6)),
                              ),
                            ),
                          ),
                          const SizedBox(width: 8),
                          ElevatedButton(
                            onPressed: _saveBackendUrl,
                            style: ElevatedButton.styleFrom(
                              backgroundColor: AegisTheme.aegisBlue,
                              foregroundColor: Colors.white,
                            ),
                            child: const Text('Apply'),
                          ),
                        ],
                      ),
                      if (_diagnostics != null) ...[
                        const SizedBox(height: 12),
                        Text(
                          'Workspaces Saved: ${_diagnostics!['workspace_count'] ?? 0}',
                          style: const TextStyle(color: AegisTheme.textSecondary, fontSize: 12),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'Storage Directory: ${_diagnostics!['workspace_storage_dir'] ?? ''}',
                          style: const TextStyle(color: AegisTheme.textSecondary, fontSize: 12),
                        ),
                      ],
                      if (_error != null) ...[
                        const SizedBox(height: 8),
                        Text(
                          _error!,
                          style: const TextStyle(color: Colors.redAccent, fontSize: 12),
                        ),
                      ],
                    ],
                  ),
                ),
                const SizedBox(height: 16),
                Text(
                  'Recent Backend Logs',
                  style: GoogleFonts.lexend(
                    color: AegisTheme.textSecondary,
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 6),
                Expanded(
                  child: Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: Colors.black26,
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: Colors.white10),
                    ),
                    child: _isLoading
                        ? const Center(child: CircularProgressIndicator())
                        : recentLogs.isEmpty
                            ? const Text(
                                'No diagnostic logs available.',
                                style: TextStyle(color: AegisTheme.textSecondary, fontSize: 12),
                              )
                            : ListView.builder(
                                itemCount: recentLogs.length,
                                itemBuilder: (context, idx) => Text(
                                  recentLogs[idx],
                                  style: GoogleFonts.jetBrainsMono(
                                    color: AegisTheme.textSecondary,
                                    fontSize: 11,
                                  ),
                                ),
                              ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
