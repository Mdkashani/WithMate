import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:hive/hive.dart';
import 'package:withmate/services/app_settings_service.dart';
import 'package:withmate/services/location_service.dart';
import 'package:withmate/utils/constants.dart';

void main() {
  late Directory tempDir;

  setUpAll(() async {
    tempDir = await Directory.systemTemp.createTemp('withmate_location_settings_test');
    Hive.init(tempDir.path);
    await Hive.openBox(HiveBoxes.appSettings);
  });

  tearDown(() async {
    await Hive.box(HiveBoxes.appSettings).clear();
  });

  tearDownAll(() async {
    await Hive.close();
    if (await tempDir.exists()) await tempDir.delete(recursive: true);
  });

  group('location coordinate validation', () {
    test('clearing manual GPS override does not preserve placeholder 0,0', () async {
      await AppSettingsService.setManualCity('', 0, 0);
      expect(AppSettingsService.manualCityCoords(), isNull);
    });

    test('valid manually selected city coordinates remain available', () async {
      await AppSettingsService.setManualCity('تهران', 35.6892, 51.3890);
      final point = AppSettingsService.manualCityCoords();
      expect(point, isNotNull);
      expect(point!.latitude, 35.6892);
      expect(point.longitude, 51.3890);
    });

    test('invalid last-known coordinates are rejected', () async {
      await AppSettingsService.setLastKnownLocation(91, 181);
      expect(AppSettingsService.lastKnownLocation(), isNull);
    });

    test('no location does not silently fall back to Tehran', () async {
      await AppSettingsService.setManualCity('', 0, 0);
      expect(await LocationService.getBestKnownCoordinates(), isNull);
    });
  });
}
