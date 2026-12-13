import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

void main() {
  group('Android host project baseline', () {
    test('Gradle settings load the Flutter plugin and Android plugins', () {
      final file = File('android/settings.gradle');
      expect(file.existsSync(), isTrue);
      final source = file.readAsStringSync();
      expect(source, contains('dev.flutter.flutter-plugin-loader'));
      expect(source, contains('com.android.application'));
      expect(source, contains('org.jetbrains.kotlin.android'));
    });

    test('application module declares the stable WithMate application ID', () {
      final file = File('android/app/build.gradle');
      expect(file.existsSync(), isTrue);
      expect(file.readAsStringSync(), contains("applicationId 'com.withmate.app'"));
    });

    test('manifest declares required foreground permissions and Flutter activity', () {
      final file = File('android/app/src/main/AndroidManifest.xml');
      expect(file.existsSync(), isTrue);
      final source = file.readAsStringSync();
      expect(source, contains('android.permission.INTERNET'));
      expect(source, contains('android.permission.ACCESS_FINE_LOCATION'));
      expect(source, contains('android.permission.POST_NOTIFICATIONS'));
      expect(source, contains('android:name=".MainActivity"'));
      expect(source, contains('android:exported="true"'));
    });

    test('native entry point uses FlutterActivity under the app namespace', () {
      final file = File(
        'android/app/src/main/kotlin/com/withmate/app/MainActivity.kt',
      );
      expect(file.existsSync(), isTrue);
      final source = file.readAsStringSync();
      expect(source, contains('package com.withmate.app'));
      expect(source, contains('class MainActivity : FlutterActivity()'));
    });
  });
}
