from pathlib import Path
import sys

root = Path(sys.argv[1])


def patch_file(relative_path, transform):
    path = root / relative_path
    if not path.exists():
        raise SystemExit(f"UX patch target missing: {relative_path}")
    source = path.read_text(encoding="utf-8")
    updated = transform(source)
    if updated != source:
        path.write_text(updated, encoding="utf-8")


def dashboard(source):
    if "body: SafeArea(\n        child: SingleChildScrollView(" in source:
        return source
    opening = """body: Padding(
        padding: const EdgeInsets.all(AppSpacing.lg),
        child: Column("""
    replacement = """body: SafeArea(
        child: SingleChildScrollView(
          physics: const BouncingScrollPhysics(),
          child: Padding(
            padding: const EdgeInsets.all(AppSpacing.lg),
            child: Column("""
    if opening not in source:
        raise SystemExit("Dashboard scroll opening anchor not found")
    source = source.replace(opening, replacement, 1)
    closing = """          ],
        ),
      ),
    );
  }
}"""
    replacement_closing = """          ],
            ),
          ),
        ),
      ),
    );
  }
}"""
    if closing not in source:
        raise SystemExit("Dashboard scroll closing anchor not found")
    return source.replace(closing, replacement_closing, 1)


ANIMATED_LOGO = r'''import 'package:flutter/material.dart';
import 'withmate_logo.dart';

/// Short, restrained brand reveal used only during app startup.
/// The same vector mark is reused; this widget animates its entrance.
class WithMateAnimatedLogo extends StatefulWidget {
  final double size;

  const WithMateAnimatedLogo({super.key, this.size = 104});

  @override
  State<WithMateAnimatedLogo> createState() => _WithMateAnimatedLogoState();
}

class _WithMateAnimatedLogoState extends State<WithMateAnimatedLogo>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1350),
  )..forward();

  late final Animation<double> _fade = CurvedAnimation(
    parent: _controller,
    curve: const Interval(0, 0.72, curve: Curves.easeOut),
  );

  late final Animation<double> _scale = Tween<double>(begin: 0.72, end: 1)
      .animate(CurvedAnimation(parent: _controller, curve: Curves.easeOutBack));

  late final Animation<double> _turns = Tween<double>(begin: -0.025, end: 0)
      .animate(CurvedAnimation(parent: _controller, curve: Curves.easeOutCubic));

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return FadeTransition(
      opacity: _fade,
      child: ScaleTransition(
        scale: _scale,
        child: RotationTransition(
          turns: _turns,
          child: WithMateLogo(size: widget.size),
        ),
      ),
    );
  }
}
'''

def splash(source):
    import_line = "import '../widgets/withmate_logo.dart';"
    animated_import = "import '../widgets/withmate_animated_logo.dart';"
    if animated_import not in source:
        if import_line not in source:
            raise SystemExit("Splash logo import anchor not found")
        source = source.replace(import_line, import_line + "\n" + animated_import, 1)
    source = source.replace("WithMateLogo(size: 104)", "WithMateAnimatedLogo(size: 104)", 1)
    source = source.replace(
        "await Future.delayed(const Duration(milliseconds: 550));",
        "await Future.delayed(const Duration(milliseconds: 220));",
        1,
    )
    return source


def brand_logo(source):
    old = """final road = Paint()
      ..color = const Color(0xFF00BAA9)
      ..style = PaintingStyle.stroke"""
    new = """final road = Paint()
      ..shader = const LinearGradient(
        colors: [Color(0xFF00BAA9), Color(0xFFFFC107)],
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
      ).createShader(const Rect.fromLTWH(14, 24, 72, 52))
      ..style = PaintingStyle.stroke"""
    if new in source:
        return source
    if old not in source:
        raise SystemExit("WithMate vector logo gradient anchor not found")
    return source.replace(old, new, 1)


patch_file("lib/widgets/withmate_logo.dart", brand_logo)
patch_file("lib/screens/dashboard_screen.dart", dashboard)
patch_file("lib/screens/splash_screen.dart", splash)
(root / "lib/widgets/withmate_animated_logo.dart").write_text(ANIMATED_LOGO, encoding="utf-8")

flutter_test = r'''import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/widgets/withmate_animated_logo.dart';
import 'package:withmate/widgets/withmate_logo.dart';

void main() {
  testWidgets('startup logo renders fade, scale and rotation motion', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(home: Scaffold(body: WithMateAnimatedLogo(size: 104))),
    );
    expect(find.byType(WithMateAnimatedLogo), findsOneWidget);
    expect(find.descendant(of: find.byType(WithMateAnimatedLogo), matching: find.byType(FadeTransition)), findsOneWidget);
    expect(find.descendant(of: find.byType(WithMateAnimatedLogo), matching: find.byType(ScaleTransition)), findsOneWidget);
    expect(find.descendant(of: find.byType(WithMateAnimatedLogo), matching: find.byType(RotationTransition)), findsOneWidget);
    expect(find.descendant(of: find.byType(WithMateAnimatedLogo), matching: find.byType(WithMateLogo)), findsOneWidget);
    await tester.pump(const Duration(milliseconds: 1400));
    expect(tester.takeException(), isNull);
  });
}
'''
(root / "test/withmate_animated_logo_test.dart").write_text(flutter_test, encoding="utf-8")
print("Applied scroll-safe dashboard and animated startup brand reveal.")
