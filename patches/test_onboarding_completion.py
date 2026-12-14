import unittest
from withmate_onboarding_completion import patch_source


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


if __name__ == '__main__':
    unittest.main()
