import 'package:flutter_local_notifications/flutter_local_notifications.dart';

/// Uses exact alarms only when Android confirms the special access is granted.
/// Otherwise, preserve the reminder with an inexact alarm rather than failing
/// registration, app startup, or shift actions.
AndroidScheduleMode notificationScheduleModeFor(bool? exactAllowed) =>
    exactAllowed == true
        ? AndroidScheduleMode.exactAllowWhileIdle
        : AndroidScheduleMode.inexactAllowWhileIdle;
