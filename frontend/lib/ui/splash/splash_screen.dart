import 'package:flutter/material.dart';
import '../shell/app_shell.dart';
import '../window/aegis_window_frame.dart';

class SplashScreen extends StatefulWidget {
  const SplashScreen({super.key});

  @override
  State<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends State<SplashScreen> {
  @override
  void initState() {
    super.initState();
    // Simulate backend initialization wait
    Future.delayed(const Duration(seconds: 2), () {
      if (mounted) {
        Navigator.of(context).pushReplacement(
          MaterialPageRoute(builder: (_) => const AppShell()),
        );
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return const AegisWindowFrame(
      child: Scaffold(
        body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            // Aegis Branding Placeholder
            Icon(
              Icons.shield,
              size: 100,
              color: Colors.blueGrey,
            ),
            SizedBox(height: 32),
            Text(
              'AEGIS',
              style: TextStyle(
                fontSize: 32,
                fontWeight: FontWeight.bold,
                letterSpacing: 8,
              ),
            ),
            SizedBox(height: 32),
            CircularProgressIndicator(
              color: Colors.blueGrey,
            ),
            SizedBox(height: 16),
            Text(
              'Initializing foundation...',
              style: TextStyle(
                color: Colors.grey,
              ),
            ),
          ],
        ),
      ),
    ));
  }
}
