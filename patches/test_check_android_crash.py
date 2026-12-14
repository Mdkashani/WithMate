import unittest
from check_android_crash import has_app_crash


class AndroidCrashFilterTest(unittest.TestCase):
    def test_detects_fatal_exception_for_withmate(self):
        log = """E AndroidRuntime: FATAL EXCEPTION: main
E AndroidRuntime: Process: com.withmate.app, PID: 1234
E AndroidRuntime: java.lang.IllegalStateException: startup failed
"""
        self.assertTrue(has_app_crash(log, "com.withmate.app"))

    def test_detects_native_signal_for_withmate(self):
        log = "12-14 21:00:00.000 1234 1234 F libc : Fatal signal 6 (SIGABRT) in tid 1234 (main), pid 1234 (com.withmate.app)\n"
        self.assertTrue(has_app_crash(log, "com.withmate.app"))

    def test_ignores_emulator_bluetooth_crash(self):
        log = "12-14 21:00:00.000 3485 3651 F libc : Fatal signal 6 (SIGABRT) in tid 3651 (bt_stack_manage), pid 3485 (droid.bluetooth)\n"
        self.assertFalse(has_app_crash(log, "com.withmate.app"))

    def test_ignores_other_app_java_exception(self):
        log = """E AndroidRuntime: FATAL EXCEPTION: main
E AndroidRuntime: Process: com.android.settings, PID: 999
E AndroidRuntime: java.lang.IllegalStateException: unrelated
"""
        self.assertFalse(has_app_crash(log, "com.withmate.app"))


if __name__ == "__main__":
    unittest.main()
