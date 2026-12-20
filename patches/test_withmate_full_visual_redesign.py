from pathlib import Path
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
widget = root / 'lib/widgets/withmate_page_shell.dart'
theme = (root / 'lib/utils/constants.dart').read_text(encoding='utf-8')
assert widget.is_file(), 'shared page shell missing'
assert 'CardThemeData(' in theme and 'DialogThemeData(' in theme
assert 'secondary: _gold' in theme and 'primary: _teal' in theme
assert 'bottomSheetTheme:' in theme and 'inputDecorationTheme:' in theme
assert 'RadialGradient' in widget.read_text(encoding='utf-8')
count = 0
for path in (root / 'lib/screens').glob('*.dart'):
    src = path.read_text(encoding='utf-8')
    raw = src.count('return Scaffold(')
    wrapped = src.count('WithMatePageShell(child: Scaffold(')
    assert raw == 0, f'{path.name}: unwrapped Scaffold remains'
    if wrapped:
        assert "import '../widgets/withmate_page_shell.dart';" in src
        count += wrapped
assert count >= 10, f'only {count} screens use the visual shell'
print(f'PASS: premium theme and {count} page scaffold(s) verified.')

# CI regression gate: shared page shell coverage.
