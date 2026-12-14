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
    if new not in source:
        if old not in source:
            raise SystemExit('Onboarding reminder scheduling anchor not found')
        source = source.replace(old, new, 1)
    return source


def patch_main_source(source: str) -> str:
    # Patch small, stable anchors independently because earlier lifecycle
    # patches add overlay initialization between profile lookup and scheduling.
    init_old = "  await NotificationService.instance.init();"
    init_new = """  var notificationsReady = false;
  try {
    await NotificationService.instance.init();
    notificationsReady = true;
  } catch (error, stackTrace) {
    // Notification permission/plugin failures must never prevent app startup.
    debugPrint('WithMate: notification initialization failed: $error');
    debugPrintStack(stackTrace: stackTrace);
  }"""
    if init_new not in source:
        if init_old not in source:
            raise SystemExit('Main notification initialization anchor not found')
        source = source.replace(init_old, init_new, 1)

    condition_old = "  if (profile != null) {"
    condition_new = "  if (profile != null && notificationsReady) {"
    if condition_new not in source:
        if condition_old not in source:
            raise SystemExit('Main profile notification condition anchor not found')
        source = source.replace(condition_old, condition_new, 1)

    schedule_old = "    await NotificationService.instance.scheduleDailyMorningAlarm(userName: profile.name);"
    schedule_new = """    try {
      await NotificationService.instance.scheduleDailyMorningAlarm(userName: profile.name);
    } catch (error, stackTrace) {
      // Exact-alarm access is optional on some Android versions/OEM builds.
      debugPrint('WithMate: morning reminder scheduling failed: $error');
      debugPrintStack(stackTrace: stackTrace);
    }"""
    if schedule_new not in source:
        if schedule_old not in source:
            raise SystemExit('Main morning reminder scheduling anchor not found')
        source = source.replace(schedule_old, schedule_new, 1)
    return source


def apply(root: Path) -> None:
    onboarding_path = root / 'lib/screens/onboarding_screen.dart'
    onboarding_source = onboarding_path.read_text(encoding='utf-8')
    patched_onboarding = patch_source(onboarding_source)
    if patched_onboarding != onboarding_source:
        onboarding_path.write_text(patched_onboarding, encoding='utf-8')
        print('Patched onboarding: reminder failure no longer blocks registration completion.')
    else:
        print('Onboarding completion patch already applied.')

    main_path = root / 'lib/main.dart'
    main_source = main_path.read_text(encoding='utf-8')
    patched_main = patch_main_source(main_source)
    if patched_main != main_source:
        main_path.write_text(patched_main, encoding='utf-8')
        print('Patched startup: notification failures no longer block app launch.')
    else:
        print('Notification startup guard already applied.')


if __name__ == '__main__':
    apply(Path(sys.argv[1] if len(sys.argv) > 1 else '.'))
