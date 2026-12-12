import 'package:flutter/material.dart';

import 'services/weather_morning_scheduler.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  try {
    await WeatherMorningScheduler.initializeAndSchedule();
  } catch (_) {
    // Permission and device-specific alarm failures must not block app launch.
  }
  runApp(const WithMateBootstrapApp());
}

/// Temporary application bootstrap.
///
/// The production entry points (foreground, overlay and background isolate)
/// are added after the Hive adapters and isolate bootstrap are implemented.
class WithMateBootstrapApp extends StatelessWidget {
  const WithMateBootstrapApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'WithMate',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: true,
        brightness: Brightness.dark,
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF00BAA9),
          brightness: Brightness.dark,
        ),
        scaffoldBackgroundColor: const Color(0xFF081220),
      ),
      home: const _BootstrapScreen(),
    );
  }
}

class _BootstrapScreen extends StatelessWidget {
  const _BootstrapScreen();

  @override
  Widget build(BuildContext context) {
    return const Scaffold(
      body: Center(
        child: Text(
          'WithMate',
          style: TextStyle(
            fontSize: 28,
            fontWeight: FontWeight.w700,
          ),
        ),
      ),
    );
  }
}
