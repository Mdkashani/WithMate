import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name('withmate_ux_hardening.py')


class WithMateUxHardeningTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / 'lib/screens').mkdir(parents=True)
        (self.root / 'lib/widgets').mkdir(parents=True)
        (self.root / 'test').mkdir(parents=True)
        (self.root / 'lib/screens/dashboard_screen.dart').write_text(
            """class DashboardScreen {
  Widget build() {
    return Scaffold(
      body: Padding(
        padding: const EdgeInsets.all(AppSpacing.lg),
        child: Column(
          children: [
            Text('dashboard'),
          ],
        ),
      ),
    );
  }
}
""",
            encoding='utf-8',
        )
        (self.root / 'lib/screens/splash_screen.dart').write_text(
            """import '../widgets/withmate_logo.dart';
class SplashScreen {
  void _runLogoMotion() async {
    for (int i = 1; i <= 7; i++) {
      await Future.delayed(const Duration(milliseconds: 550));
    }
  }
  Widget build() => const WithMateLogo(size: 104);
}
""",
            encoding='utf-8',
        )
        (self.root / 'lib/widgets/withmate_logo.dart').write_text(
            """class WithMateLogo extends StatelessWidget {
  void paintLogo() {
    final road = Paint()
      ..color = const Color(0xFF00BAA9)
      ..style = PaintingStyle.stroke;
  }
}
""", encoding='utf-8'
        )

    def tearDown(self):
        self.tmp.cleanup()

    def _run(self):
        subprocess.run([sys.executable, str(SCRIPT), str(self.root)], check=True)

    def test_dashboard_becomes_scrollable(self):
        self._run()
        source = (self.root / 'lib/screens/dashboard_screen.dart').read_text()
        self.assertIn('SingleChildScrollView', source)
        self.assertIn('BouncingScrollPhysics', source)
        self.assertIn('SafeArea', source)
        logo = (self.root / 'lib/widgets/withmate_logo.dart').read_text()
        self.assertIn('LinearGradient', logo)
        self.assertIn('Color(0xFF00BAA9)', logo)
        self.assertIn('Color(0xFFFFC107)', logo)
        self.assertIn('createShader', logo)

    def test_splash_uses_animated_brand_mark_and_shorter_wait(self):
        self._run()
        source = (self.root / 'lib/screens/splash_screen.dart').read_text()
        self.assertIn("withmate_animated_logo.dart", source)
        self.assertIn('WithMateAnimatedLogo(size: 104)', source)
        self.assertIn('milliseconds: 220', source)
        self.assertNotIn('milliseconds: 550', source)
        logo = self.root / 'lib/widgets/withmate_animated_logo.dart'
        self.assertTrue(logo.exists())
        logo_source = logo.read_text()
        self.assertIn('ScaleTransition', logo_source)
        self.assertIn('RotationTransition', logo_source)
        self.assertIn('FadeTransition', logo_source)
        self.assertTrue((self.root / 'test/withmate_animated_logo_test.dart').exists())

    def test_patch_is_idempotent(self):
        self._run()
        first = {
            p.relative_to(self.root).as_posix(): p.read_bytes()
            for p in (self.root / 'lib').rglob('*.dart')
        }
        self._run()
        second = {
            p.relative_to(self.root).as_posix(): p.read_bytes()
            for p in (self.root / 'lib').rglob('*.dart')
        }
        self.assertEqual(first, second)


if __name__ == '__main__':
    unittest.main()
