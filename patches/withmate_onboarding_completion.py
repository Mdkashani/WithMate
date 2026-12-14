from pathlib import Path
import sys


def patch_source(source: str) -> str:
    old = "    await NotificationService.instance.scheduleDailyMorningAlarm(userName: profile.name);"
    new = """    // Reminder scheduling is best-effort: exact-alarm permission or OEM policy
    // must never prevent a rider from completing registration after the profile
    // has already been saved successfully.
    try {
      await NotificationService.instance.scheduleDailyMorningAlarm(userName: profile.name);
    } catch (error, stackTrace) {
      debugPrint('WithMate: could not schedule the morning reminder: $error');
      debugPrintStack(stackTrace: stackTrace);
    }"""
    if new in source:
        return source
    if old not in source:
        raise SystemExit('Onboarding reminder scheduling anchor not found')
    return source.replace(old, new, 1)


def apply(root: Path) -> None:
    path = root / 'lib/screens/onboarding_screen.dart'
    source = path.read_text(encoding='utf-8')
    patched = patch_source(source)
    if patched != source:
        path.write_text(patched, encoding='utf-8')
        print('Patched onboarding: reminder failure no longer blocks registration completion.')
    else:
        print('Onboarding completion patch already applied.')


if __name__ == '__main__':
    apply(Path(sys.argv[1] if len(sys.argv) > 1 else '.'))
