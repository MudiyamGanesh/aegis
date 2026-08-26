import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:web_socket_channel/web_socket_channel.dart';

class DemoScreen extends StatefulWidget {
  const DemoScreen({super.key});

  @override
  State<DemoScreen> createState() => _DemoScreenState();
}

class _DemoScreenState extends State<DemoScreen> {
  bool _isLoadingWorkspace = true;
  bool _isExecuting = false;
  String _workspaceName = "";
  List<String> _events = [];
  WebSocketChannel? _channel;

  @override
  void initState() {
    super.initState();
    _loadWorkspace();
  }

  Future<void> _loadWorkspace() async {
    try {
      final response = await http.get(Uri.parse('http://127.0.0.1:8000/workspaces/demo'));
      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        setState(() {
          _workspaceName = data['name'];
          _isLoadingWorkspace = false;
        });
      } else {
        setState(() {
          _workspaceName = "Error loading workspace";
          _isLoadingWorkspace = false;
        });
      }
    } catch (e) {
      setState(() {
        _workspaceName = "Connection error";
        _isLoadingWorkspace = false;
      });
    }
  }

  void _launchExecution() {
    setState(() {
      _isExecuting = true;
      _events.clear();
      _events.add("✓ Workspace loaded");
    });

    _channel = WebSocketChannel.connect(Uri.parse('ws://127.0.0.1:8000/workspaces/demo/events'));
    _channel!.stream.listen((message) {
      final data = json.decode(message);
      _handleEvent(data);
    }, onError: (error) {
      setState(() {
        _events.add("✗ WebSocket Error: $error");
      });
    }, onDone: () {
      // Done
    });

    http.post(Uri.parse('http://127.0.0.1:8000/workspaces/demo/execute')).catchError((error) {
      setState(() {
        _events.add("✗ HTTP Error: $error");
      });
      return http.Response('', 500);
    });
  }

  void _handleEvent(Map<String, dynamic> event) {
    final type = event['type'];
    final data = event['data'];
    
    setState(() {
      switch (type) {
        case "WORKSPACE_STARTING":
          _events.add("⟳ Workspace starting...");
          break;
        case "RESOURCE_STARTING":
          _events.add("⟳ Validating resource ${data['resource_name']}...");
          break;
        case "RESOURCE_DETECTING":
          _events.add("⟳ Detecting state of ${data['resource_name']}...");
          break;
        case "RESOURCE_EXECUTING":
          _events.add("⟳ Starting resource ${data['resource_name']}...");
          break;
        case "RESOURCE_VERIFYING":
          _events.add("⟳ Verifying ${data['resource_name']}...");
          break;
        case "RESOURCE_READY":
          _events.add("✓ Resource ${data['resource_name']} ready");
          break;
        case "WORKSPACE_READY":
          _events.add("✓ WORKSPACE READY");
          _isExecuting = false;
          _channel?.sink.close();
          break;
        case "WORKSPACE_FAILED":
        case "RESOURCE_FAILED":
        case "ORCHESTRATION_ERROR":
          _events.add("✗ EXECUTION FAILED: ${data['reason'] ?? data['error']}");
          _isExecuting = false;
          _channel?.sink.close();
          break;
      }
    });
  }

  @override
  void dispose() {
    _channel?.sink.close();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,
      appBar: AppBar(
        title: const Text('Aegis'),
        backgroundColor: Colors.black87,
        elevation: 0,
      ),
      body: Center(
        child: Container(
          width: 500,
          padding: const EdgeInsets.all(24.0),
          decoration: BoxDecoration(
            color: Colors.grey[900],
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: Colors.grey[800]!),
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                'Demo Workspace',
                textAlign: TextAlign.center,
                style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                  color: Colors.white,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 16),
              if (_isLoadingWorkspace)
                const Center(child: CircularProgressIndicator())
              else ...[
                Text(
                  _workspaceName,
                  textAlign: TextAlign.center,
                  style: const TextStyle(color: Colors.grey, fontSize: 16),
                ),
                const SizedBox(height: 32),
                if (!_isExecuting && _events.isEmpty)
                  ElevatedButton(
                    onPressed: _launchExecution,
                    style: ElevatedButton.styleFrom(
                      padding: const EdgeInsets.symmetric(vertical: 16),
                      backgroundColor: Colors.blueAccent,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(8),
                      ),
                    ),
                    child: const Text('Launch', style: TextStyle(fontSize: 18, color: Colors.white)),
                  ),
                if (_events.isNotEmpty)
                  Container(
                    margin: const EdgeInsets.only(top: 16),
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: Colors.black54,
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: _events.map((e) => Padding(
                        padding: const EdgeInsets.only(bottom: 8.0),
                        child: Text(
                          e,
                          style: TextStyle(
                            color: e.startsWith('✓') ? Colors.greenAccent
                                 : e.startsWith('✗') ? Colors.redAccent
                                 : Colors.white70,
                            fontFamily: 'monospace',
                            fontSize: 14,
                          ),
                        ),
                      )).toList(),
                    ),
                  ),
                if (!_isExecuting && _events.isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(top: 24.0),
                    child: ElevatedButton(
                      onPressed: _launchExecution,
                      style: ElevatedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(vertical: 12),
                        backgroundColor: Colors.grey[800],
                      ),
                      child: const Text('Relaunch', style: TextStyle(color: Colors.white)),
                    ),
                  ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
