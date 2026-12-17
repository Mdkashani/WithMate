from pathlib import Path
import sys

root = Path(sys.argv[1])
def read(rel):
    p = root / rel
    return p.read_text(encoding="utf-8")
def write(rel, value):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value, encoding="utf-8")
def replace_once(rel, old, new, label):
    s = read(rel)
    if new in s:
        return
    if old not in s:
        raise SystemExit(f"Brand patch anchor missing: {label} ({rel})")
    write(rel, s.replace(old, new, 1))

logo = r'''import 'package:flutter/material.dart';
import '../utils/constants.dart';

/// WithMate's road-shaped W mark. Kept vector-based so it stays crisp in
/// the launcher, splash, dashboard and the floating offer bubble.
class WithMateLogo extends StatelessWidget {
  final double size;
  final bool showWordmark;
  final bool compact;
  const WithMateLogo({
    super.key,
    this.size = 40,
    this.showWordmark = false,
    this.compact = false,
  });

  @override
  Widget build(BuildContext context) {
    final mark = SizedBox(
      width: size,
      height: size,
      child: CustomPaint(painter: _WithMateMarkPainter()),
    );
    if (!showWordmark) {
      return Semantics(label: 'WithMate', image: true, child: mark);
    }
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        mark,
        SizedBox(width: compact ? 6 : 10),
        Text(
          'WithMate',
          style: TextStyle(
            color: Theme.of(context).colorScheme.onSurface,
            fontSize: compact ? 13 : 20,
            fontWeight: FontWeight.w800,
            letterSpacing: -0.35,
          ),
        ),
      ],
    );
  }
}

class _WithMateMarkPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final scale = size.width / 100;
    canvas.save();
    canvas.scale(scale);
    final bg = Paint()..color = const Color(0xFF0D1B2A);
    canvas.drawCircle(const Offset(50, 50), 48, bg);

    final road = Paint()
      ..color = const Color(0xFF00BAA9)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 9
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;
    final path = Path()
      ..moveTo(18, 27)
      ..lineTo(31, 72)
      ..lineTo(43, 45)
      ..lineTo(56, 72)
      ..lineTo(69, 45)
      ..lineTo(82, 72);
    canvas.drawPath(path, road);

    final roadDash = Paint()
      ..color = const Color(0xFFEAFBF9)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.4
      ..strokeCap = StrokeCap.round;
    final center = Path()
      ..moveTo(25, 45)
      ..lineTo(31, 63)
      ..moveTo(43, 54)
      ..lineTo(49, 66)
      ..moveTo(64, 54)
      ..lineTo(70, 66);
    canvas.drawPath(center, roadDash);

    final marker = Paint()..color = const Color(0xFFFFC107);
    canvas.drawCircle(const Offset(82, 27), 8, marker);
    canvas.drawCircle(
      const Offset(82, 27),
      3,
      Paint()..color = const Color(0xFF0D1B2A),
    );
    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
'''
write("lib/widgets/withmate_logo.dart", logo)

replace_once(
    "lib/screens/splash_screen.dart",
    "import '../utils/constants.dart';",
    "import '../utils/constants.dart';\nimport '../widgets/withmate_logo.dart';",
    "splash logo import",
)
old_splash = r'''            Container(
              width: 130, height: 130,
              decoration: BoxDecoration(shape: BoxShape.circle, color: AppColors.primaryTeal.withOpacity(0.15)),
              child: Center(
                child: Text(
                  _step < 4 ? '• W •' : 'WithMate',
                  style: TextStyle(
                    color: _step >= 5 ? AppColors.primaryTeal : AppColors.accentOrange,
                    fontSize: _step >= 5 ? 20 : 26,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
            ),'''
new_splash = r'''            AnimatedScale(
              scale: _step >= 5 ? 1.04 : 1,
              duration: const Duration(milliseconds: 350),
              curve: Curves.easeOutCubic,
              child: Container(
                width: 142,
                height: 142,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: AppColors.primaryTeal.withOpacity(0.10),
                  border: Border.all(color: AppColors.primaryTeal.withOpacity(0.28)),
                  boxShadow: [
                    BoxShadow(
                      color: AppColors.primaryTeal.withOpacity(_step >= 5 ? 0.22 : 0.08),
                      blurRadius: _step >= 5 ? 34 : 18,
                      spreadRadius: 2,
                    ),
                  ],
                ),
                child: const Center(child: WithMateLogo(size: 104)),
              ),
            ),
            const SizedBox(height: 14),
            const Text(
              'WithMate',
              style: TextStyle(
                color: AppColors.textPrimaryDark,
                fontSize: 24,
                fontWeight: FontWeight.w800,
                letterSpacing: 0.2,
              ),
            ),'''
replace_once("lib/screens/splash_screen.dart", old_splash, new_splash, "replace temporary W text with brand mark")

replace_once(
    "lib/overlay/profitability_overlay.dart",
    "import '../utils/constants.dart';",
    "import '../utils/constants.dart';\nimport '../widgets/withmate_logo.dart';",
    "overlay logo import",
)
overlay_path = root / "lib/overlay/profitability_overlay.dart"
overlay_source = overlay_path.read_text(encoding="utf-8")
if "const WithMateLogo(size: 22)" not in overlay_source:
    bubble_start = overlay_source.index("class _ProfitabilityBubble")
    children_at = overlay_source.index("children: [", bubble_start) + len("children: [")
    overlay_source = overlay_source[:children_at] + "\n              const WithMateLogo(size: 22)," + overlay_source[children_at:]
overlay_path.write_text(overlay_source, encoding="utf-8")
replace_once(
    "lib/overlay/profitability_overlay.dart",
    "border: Border.all(color: isGood ? AppColors.successGreen : AppColors.errorRed, width: 2),",
    "border: Border.all(\n        color: !hasData ? AppColors.primaryTeal : (isGood ? AppColors.successGreen : AppColors.errorRed),\n        width: 1.5,\n      ),\n      boxShadow: [\n        BoxShadow(color: AppColors.primaryTeal.withOpacity(0.16), blurRadius: 14, spreadRadius: 1),\n      ],",
    "neutral idle bubble and soft elevation",
)
replace_once(
    "lib/overlay/profitability_overlay.dart",
    "              if (rank != null)\n                MedalWidget(rank: rank!, size: 20)\n              else\n                Icon(isGood ? Icons.thumb_up : Icons.thumb_down,\n                    color: isGood ? AppColors.successGreen : AppColors.errorRed, size: 16),",
    "              if (rank != null)\n                MedalWidget(rank: rank!, size: 20)\n              else if (hasData)\n                Icon(isGood ? Icons.thumb_up : Icons.thumb_down,\n                    color: isGood ? AppColors.successGreen : AppColors.errorRed, size: 16)\n              else\n                const Icon(Icons.more_horiz, color: AppColors.primaryTeal, size: 18),",
    "idle bubble must not imply a rejected offer",
)

replace_once(
    "lib/screens/dashboard_screen.dart",
    "import '../widgets/shift_action_button.dart';",
    "import '../widgets/shift_action_button.dart';\nimport '../widgets/withmate_logo.dart';",
    "dashboard logo import",
)
replace_once(
    "lib/screens/dashboard_screen.dart",
    "appBar: AppBar(title: Text(strings.dashboardTitle)),",
    "appBar: AppBar(\n        title: Row(\n          mainAxisSize: MainAxisSize.min,\n          children: [\n            const WithMateLogo(size: 30),\n            const SizedBox(width: 10),\n            Text(strings.dashboardTitle),\n          ],\n        ),\n      ),",
    "dashboard branded app bar",
)

replace_once(
    "lib/screens/onboarding_screen.dart",
    "import '../utils/constants.dart';",
    "import '../utils/constants.dart';\nimport '../widgets/withmate_logo.dart';",
    "onboarding logo import",
)
# Put the same compact brand mark in every standard page AppBar so the
# visual identity does not disappear after leaving the splash/dashboard.
import re
for screen in (root / "lib/screens").glob("*_screen.dart"):
    source = screen.read_text(encoding="utf-8")
    if "AppBar(title: Text(" not in source:
        continue
    if "../widgets/withmate_logo.dart" not in source:
        source = source.replace(
            "import '../utils/constants.dart';",
            "import '../utils/constants.dart';\nimport '../widgets/withmate_logo.dart';",
            1,
        )
    source, count = re.subn(
        r"AppBar\(title: Text\(([^()]+)\)\)",
        "AppBar(title: Row(mainAxisSize: MainAxisSize.min, children: ["
        "const WithMateLogo(size: 26), const SizedBox(width: 8), Text(\\1)]))",
        source,
    )
    if count:
        screen.write_text(source, encoding="utf-8")

replace_once(
    "lib/screens/onboarding_screen.dart",
    "          children: [\n            _buildProgressBar(),",
    "          children: [\n            Padding(\n              padding: const EdgeInsets.fromLTRB(AppSpacing.lg, AppSpacing.md, AppSpacing.lg, 0),\n              child: Row(\n                children: const [WithMateLogo(size: 34, showWordmark: true, compact: true)],\n              ),\n            ),\n            _buildProgressBar(),",
    "onboarding brand header",
)

# Native Android launcher vector; works without an external image dependency.
write("android/app/src/main/res/drawable/ic_withmate_launcher.xml", r'''<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="100"
    android:viewportHeight="100">
    <path android:fillColor="#0D1B2A" android:pathData="M50,0A50,50 0,1 0,50 100A50,50 0,1 0,50 0Z" />
    <path
        android:fillColor="@android:color/transparent"
        android:pathData="M18,27 L31,72 L43,45 L56,72 L69,45 L82,72"
        android:strokeColor="#00BAA9"
        android:strokeWidth="9"
        android:strokeLineCap="round"
        android:strokeLineJoin="round" />
    <path
        android:fillColor="@android:color/transparent"
        android:pathData="M25,45 L31,63 M43,54 L49,66 M64,54 L70,66"
        android:strokeColor="#EAFBF9"
        android:strokeWidth="2.4"
        android:strokeLineCap="round" />
    <path android:fillColor="#FFC107" android:pathData="M82,19A8,8 0,1 0,82 35A8,8 0,1 0,82 19Z" />
    <path android:fillColor="#0D1B2A" android:pathData="M82,24A3,3 0,1 0,82 30A3,3 0,1 0,82 24Z" />
</vector>
''')

manifest = root / "android/app/src/main/AndroidManifest.xml"
if manifest.exists():
    s = manifest.read_text(encoding="utf-8")
    if 'android:icon="@drawable/ic_withmate_launcher"' not in s:
        import re
        if re.search(r'android:icon="[^"]+"', s):
            s = re.sub(
                r'android:icon="[^"]+"',
                'android:icon="@drawable/ic_withmate_launcher"',
                s,
                count=1,
            )
        elif '<application ' in s:
            s = s.replace('<application ', '<application android:icon="@drawable/ic_withmate_launcher" ', 1)
        elif '<application>' in s:
            s = s.replace('<application>', '<application android:icon="@drawable/ic_withmate_launcher">', 1)
        else:
            raise SystemExit("Android application tag not found for launcher icon")
        manifest.write_text(s, encoding="utf-8")

test = r'''import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/widgets/withmate_logo.dart';

void main() {
  testWidgets('WithMate logo exposes accessible brand semantics', (tester) async {
    final semantics = tester.ensureSemantics();
    addTearDown(semantics.dispose);
    await tester.pumpWidget(
      const MaterialApp(home: Scaffold(body: WithMateLogo(size: 48))),
    );
    expect(find.bySemanticsLabel('WithMate'), findsOneWidget);
    expect(find.byType(WithMateLogo), findsOneWidget);
  });

  testWidgets('WithMate wordmark can render in compact onboarding header', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(body: WithMateLogo(size: 34, showWordmark: true, compact: true)),
      ),
    );
    expect(find.text('WithMate'), findsOneWidget);
    expect(find.byType(CustomPaint), findsOneWidget);
  });
}
'''
write("test/withmate_logo_test.dart", test)
print("WithMate brand polish applied: vector logo, splash, dashboard, onboarding, overlay and Android launcher icon.")
