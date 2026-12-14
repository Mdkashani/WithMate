import unittest
from withmate_notification_schedule import patch_service


class NotificationSchedulePatchTest(unittest.TestCase):
    def test_daily_and_hourly_schedules_use_permission_aware_mode(self):
        source = """import 'app_settings_service.dart';

class NotificationService {
  final _plugin = FlutterLocalNotificationsPlugin();

  /// Schedules (or reschedules) the 8:00 AM Iran-time daily reminder.
  Future<void> scheduleDailyMorningAlarm() async {
    await _plugin.zonedSchedule(
      androidScheduleMode: AndroidScheduleMode.exactAllowWhileIdle,
    );
  }

  Future<void> startHourlyCheckInReminders() async {
    await _plugin.periodicallyShow(
      androidScheduleMode: AndroidScheduleMode.exactAllowWhileIdle,
    );
  }
}
"""
        result = patch_service(source)
        self.assertIn('canScheduleExactNotifications()', result)
        self.assertEqual(result.count('androidScheduleMode: await _resolveAndroidScheduleMode(),'), 2)
        self.assertNotIn('AndroidScheduleMode.exactAllowWhileIdle,', result)

    def test_patch_is_idempotent(self):
        source = """import 'app_settings_service.dart';

class NotificationService {
  /// Schedules (or reschedules) the 8:00 AM Iran-time daily reminder.
  Future<void> scheduleDailyMorningAlarm() async {
    androidScheduleMode: AndroidScheduleMode.exactAllowWhileIdle,
  }
  Future<void> startHourlyCheckInReminders() async {
    androidScheduleMode: AndroidScheduleMode.exactAllowWhileIdle,
  }
}
"""
        once = patch_service(source)
        self.assertEqual(once, patch_service(once))


if __name__ == '__main__':
    unittest.main()
