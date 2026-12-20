from pathlib import Path
import sys

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')

WIDGET = """import 'package:flutter/material.dart';

/// Shared premium visual shell. Decorative layers never intercept gestures.
class WithMatePageShell extends StatelessWidget {
  final Widget child;
  const WithMatePageShell({super.key, required this.child});

  @override
  Widget build(BuildContext context) {
    final dark = Theme.of(context).brightness == Brightness.dark;
    final teal = const Color(0xFF00BAA9).withOpacity(dark ? .14 : .08);
    final gold = const Color(0xFFFFC107).withOpacity(dark ? .08 : .07);
    return DecoratedBox(
      decoration: BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topRight, end: Alignment.bottomLeft,
          colors: dark
              ? const [Color(0xFF0D1B2A), Color(0xFF071321), Color(0xFF091827)]
              : const [Color(0xFFF9FCFD), Color(0xFFF0F6F8), Color(0xFFEAF2F5)],
        ),
      ),
      child: Stack(fit: StackFit.expand, children: [
        Positioned(top: -105, right: -85, child: _GlowOrb(size: 250, color: teal)),
        Positioned(bottom: -135, left: -100, child: _GlowOrb(size: 280, color: gold)),
        child,
      ]),
    );
  }
}

class _GlowOrb extends StatelessWidget {
  final double size;
  final Color color;
  const _GlowOrb({required this.size, required this.color});
  @override
  Widget build(BuildContext context) => IgnorePointer(
    child: ExcludeSemantics(child: Container(
      width: size, height: size,
      decoration: BoxDecoration(shape: BoxShape.circle,
        gradient: RadialGradient(colors: [color, color.withOpacity(0)])),
    )),
  );
}
"""

THEME = """class AppThemes {
  static const _teal = Color(0xFF00BAA9);
  static const _gold = Color(0xFFFFC107);
  static ThemeData get dark => _build(Brightness.dark);
  static ThemeData get light => _build(Brightness.light);

  static ThemeData _build(Brightness brightness) {
    final dark = brightness == Brightness.dark;
    final scheme = ColorScheme.fromSeed(
      seedColor: _teal, brightness: brightness, primary: _teal,
      secondary: _gold, tertiary: const Color(0xFF22C55E),
      surface: dark ? const Color(0xFF112338) : Colors.white,
      background: dark ? const Color(0xFF071321) : const Color(0xFFF3F7FA),
    );
    final line = dark ? Colors.white.withOpacity(.10) : const Color(0xFF173047).withOpacity(.10);
    final muted = dark ? const Color(0xFF9FB2C4) : const Color(0xFF607487);
    final base = ThemeData(
      useMaterial3: true, brightness: brightness, fontFamily: 'Vazirmatn',
      primaryColor: _teal, scaffoldBackgroundColor: Colors.transparent,
      colorScheme: scheme, splashFactory: InkSparkle.splashFactory,
      appBarTheme: AppBarTheme(
        backgroundColor: Colors.transparent, foregroundColor: scheme.onSurface,
        surfaceTintColor: Colors.transparent, elevation: 0, scrolledUnderElevation: 0,
        titleTextStyle: TextStyle(fontFamily: 'Vazirmatn', fontSize: 19,
          fontWeight: FontWeight.w800, color: scheme.onSurface),
      ),
      cardTheme: CardThemeData(
        color: scheme.surface, surfaceTintColor: Colors.transparent,
        elevation: dark ? 5 : 2, shadowColor: Colors.black.withOpacity(dark ? .28 : .07),
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(22),
          side: BorderSide(color: line)),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(style: ElevatedButton.styleFrom(
        backgroundColor: _teal, foregroundColor: Colors.white, elevation: 3,
        shadowColor: _teal.withOpacity(.25),
        padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 15),
        textStyle: const TextStyle(fontFamily: 'Vazirmatn', fontWeight: FontWeight.w800),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(17)))),
      filledButtonTheme: FilledButtonThemeData(style: FilledButton.styleFrom(
        backgroundColor: _teal, foregroundColor: Colors.white,
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
        textStyle: const TextStyle(fontFamily: 'Vazirmatn', fontWeight: FontWeight.w800),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)))),
      outlinedButtonTheme: OutlinedButtonThemeData(style: OutlinedButton.styleFrom(
        foregroundColor: _teal, side: BorderSide(color: _teal.withOpacity(.65)),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)))),
      inputDecorationTheme: InputDecorationTheme(
        filled: true, fillColor: dark ? const Color(0xFF0B1A2A) : const Color(0xFFF6F9FB),
        contentPadding: const EdgeInsets.symmetric(horizontal: 17, vertical: 16),
        hintStyle: TextStyle(color: muted), labelStyle: TextStyle(color: muted),
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(17), borderSide: BorderSide(color: line)),
        enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(17), borderSide: BorderSide(color: line)),
        focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(17), borderSide: const BorderSide(color: _teal, width: 1.6))),
      bottomSheetTheme: BottomSheetThemeData(
        backgroundColor: scheme.surface, surfaceTintColor: Colors.transparent,
        showDragHandle: true,
        shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(28)))),
      dialogTheme: DialogThemeData(
        backgroundColor: scheme.surface, surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(25), side: BorderSide(color: line))),
      dividerTheme: DividerThemeData(color: line),
      snackBarTheme: SnackBarThemeData(behavior: SnackBarBehavior.floating,
        backgroundColor: dark ? const Color(0xFF20364A) : const Color(0xFF173047),
        contentTextStyle: const TextStyle(fontFamily: 'Vazirmatn', color: Colors.white),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16))),
      progressIndicatorTheme: const ProgressIndicatorThemeData(color: _teal),
    );
    return base.copyWith(textTheme: base.textTheme.apply(
      fontFamily: 'Vazirmatn', bodyColor: scheme.onSurface, displayColor: scheme.onSurface,
    ).copyWith(
      headlineMedium: base.textTheme.headlineMedium?.copyWith(fontWeight: FontWeight.w900, letterSpacing: -.5),
      titleLarge: base.textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
      titleMedium: base.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
    ));
  }
}
"""

def scaffold_end(src, start):
    depth, i, quote, triple = 0, start, None, False
    line_comment = block_comment = False
    while i < len(src):
        ch, pair = src[i], src[i:i+2]
        if line_comment:
            if ch == '\n': line_comment = False
            i += 1; continue
        if block_comment:
            if pair == '*/': block_comment = False; i += 2; continue
            i += 1; continue
        if quote:
            if ch == '\\': i += 2; continue
            if triple and src[i:i+3] == quote*3: quote = None; triple = False; i += 3; continue
            if not triple and ch == quote: quote = None
            i += 1; continue
        if pair == '//': line_comment = True; i += 2; continue
        if pair == '/*': block_comment = True; i += 2; continue
        if ch in "'\"":
            quote, triple = ch, src[i:i+3] == ch*3
            i += 3 if triple else 1; continue
        if ch == '(': depth += 1
        elif ch == ')':
            depth -= 1
            if depth == 0: return i
        i += 1
    raise ValueError('Unbalanced Scaffold expression')

def main():
    constants = ROOT / 'lib/utils/constants.dart'
    src = constants.read_text(encoding='utf-8')
    a, b = src.index('class AppThemes {'), src.index('\nclass AppSpacing', src.index('class AppThemes {'))
    constants.write_text(src[:a] + THEME + src[b:], encoding='utf-8')
    widget = ROOT / 'lib/widgets/withmate_page_shell.dart'
    widget.parent.mkdir(parents=True, exist_ok=True)
    widget.write_text(WIDGET, encoding='utf-8')
    wrapped = 0
    for path in sorted((ROOT / 'lib/screens').glob('*.dart')):
        src = path.read_text(encoding='utf-8')
        token = 'return Scaffold('
        if 'WithMatePageShell(child: Scaffold(' in src:
            wrapped += src.count('WithMatePageShell(child: Scaffold(')
            continue
        positions, pos = [], 0
        while True:
            pos = src.find(token, pos)
            if pos < 0: break
            positions.append(pos); pos += len(token)
        for pos in reversed(positions):
            opening = pos + len('return Scaffold')
            end = scaffold_end(src, opening)
            src = src[:pos] + 'return WithMatePageShell(child: Scaffold(' + src[opening+1:end] + '));' + src[end+2:]
        if positions:
            lines = src.splitlines()
            if "import '../widgets/withmate_page_shell.dart';" not in src:
                last = max(i for i, line in enumerate(lines) if line.startswith('import '))
                lines.insert(last+1, "import '../widgets/withmate_page_shell.dart';")
                src = '\n'.join(lines) + ('\n' if src.endswith('\n') else '')
            path.write_text(src, encoding='utf-8')
            wrapped += len(positions)
    if wrapped < 10: raise SystemExit(f'Expected >=10 screens; got {wrapped}')
    print(f'Applied shared premium Material 3 visual system to {wrapped} page scaffold(s).')

if __name__ == '__main__': main()
