import unittest

from patch_overlay_window_blur import patch_source


class OverlayBlurPatchTest(unittest.TestCase):
    def setUp(self):
        self.source = """
    private void resizeOverlay(int width, int height, boolean enableDrag, MethodChannel.Result result) {
        if (windowManager != null) {
            WindowManager.LayoutParams params = (WindowManager.LayoutParams) flutterView.getLayoutParams();
            params.width = width;
            params.height = height;
            windowManager.updateViewLayout(flutterView, params);
            result.success(true);
        }
    }

    private void nextMethod() {}
"""

    def test_blur_is_enabled_for_full_cover_and_disabled_for_bubble(self):
        patched = patch_source(self.source)
        self.assertIn("if (height == -1999)", patched)
        self.assertIn("params.setBlurBehindRadius(dpToPx(18));", patched)
        self.assertIn("params.setBlurBehindRadius(0);", patched)

    def test_patch_is_idempotent(self):
        once = patch_source(self.source)
        self.assertEqual(patch_source(once), once)

    def test_fails_closed_when_plugin_api_changes(self):
        with self.assertRaises(RuntimeError):
            patch_source("class OverlayService {}")


if __name__ == "__main__":
    unittest.main()
