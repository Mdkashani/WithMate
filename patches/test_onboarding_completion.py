import unittest
from withmate_onboarding_completion import patch_main_source, patch_source


class OnboardingCompletionPatchTest(unittest.TestCase):
    def test_reminder_failure_does_not_block_navigation(self):
        source = """    await box.put('profile', profile);
    await NotificationService.instance.scheduleDailyMorningAlarm(userName: profile.name);

    if (!mounted) return;
    Navigator.pushReplacement(context, MaterialPageRoute(builder: (_) => const DashboardScreen()));
"""
        result = patch_source(source)
        self.assertIn('catch (error, stackTrace)', result)
        self.assertIn('Navigator.pushReplacement', result)
        self.assertLess(result.index('catch (error, stackTrace)'), result.index('Navigator.pushReplacement'))

    def test_patch_is_idempotent(self):
        source = """    await box.put('profile', profile);
    await NotificationService.instance.scheduleDailyMorningAlarm(userName: profile.name);
"""
        once = patch_source(source)
        self.assertEqual(once, patch_source(once))

    def test_notification_startup_failures_do_not_block_run_app_after_lifecycle_patch(self):
        source = """  await NotificationService.instance.init();
  final profile = Hive.box<UserProfile>(HiveBoxes.userProfile).get('profile');
  final overrideHourlyGoal = AppSettingsService.todayOverrideHourlyGoal();
  final workHoursForOverlay = profile == null ? 0 : (profile.workEndHour - profile.workStartHour).abs();
  OverlayService.setHourlyGoal(overrideHourlyGoal ?? 0.0);
  if (profile != null) {
    await NotificationService.instance.scheduleDailyMorningAlarm(userName: profile.name);
  }

  runApp(const WithMateApp());
"""
        result = patch_main_source(source)
        self.assertIn('notificationsReady = true', result)
        self.assertIn('notification initialization failed', result)
        self.assertIn('morning reminder scheduling failed', result)
        self.assertIn('profile != null && notificationsReady', result)
        self.assertLess(result.index('catch (error, stackTrace)'), result.index('runApp'))

    def test_main_patch_is_idempotent(self):
        source = """  await NotificationService.instance.init();
  final profile = Hive.box<UserProfile>(HiveBoxes.userProfile).get('profile');
  if (profile != null) {
    await NotificationService.instance.scheduleDailyMorningAlarm(userName: profile.name);
  }
"""
        once = patch_main_source(source)
        self.assertEqual(once, patch_main_source(once))


if __name__ == '__main__':
    unittest.main()
