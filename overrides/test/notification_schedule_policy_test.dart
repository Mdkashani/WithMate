import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/services/notification_schedule_policy.dart';

void main() {
  group('notificationScheduleModeFor', () {
    test('uses exact alarms only when access is explicitly granted', () {
      expect(
        notificationScheduleModeFor(true),
        AndroidScheduleMode.exactAllowWhileIdle,
      );
    });

    test('falls back to inexact alarms when access is denied', () {
      expect(
        notificationScheduleModeFor(false),
        AndroidScheduleMode.inexactAllowWhileIdle,
      );
    });

    test('fails safely to inexact alarms when permission status is unknown', () {
      expect(
        notificationScheduleModeFor(null),
        AndroidScheduleMode.inexactAllowWhileIdle,
      );
    });
  });
}
