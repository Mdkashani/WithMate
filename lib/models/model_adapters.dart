import 'package:hive/hive.dart';

import 'ai_insights.dart';
import 'calendar_event.dart';
import 'challenge.dart';
import 'check_in.dart';
import 'daily_summary.dart';
import 'energy_state.dart';
import 'rejected_trip.dart';
import 'shift.dart';
import 'trip.dart';
import 'trip_field_template.dart';
import 'user_goal.dart';
import 'user_profile.dart';
import 'user_qualitative_pattern.dart';

/// Registers the handwritten adapters used by the foreground and background
/// engines. Call once per isolate before opening any typed Hive box.
void registerWithMateAdapters() {
  if (!Hive.isAdapterRegistered(1)) Hive.registerAdapter(UserProfileAdapter());
  if (!Hive.isAdapterRegistered(2)) Hive.registerAdapter(ShiftAdapter());
  if (!Hive.isAdapterRegistered(3)) Hive.registerAdapter(EnergyStateAdapter());
  if (!Hive.isAdapterRegistered(4)) {
    Hive.registerAdapter(TripFieldTemplateAdapter());
  }
  if (!Hive.isAdapterRegistered(5)) Hive.registerAdapter(TripAdapter());
  if (!Hive.isAdapterRegistered(6)) Hive.registerAdapter(ChallengeAdapter());
  if (!Hive.isAdapterRegistered(7)) Hive.registerAdapter(UserGoalAdapter());
  if (!Hive.isAdapterRegistered(8)) Hive.registerAdapter(DailySummaryAdapter());
  if (!Hive.isAdapterRegistered(9)) Hive.registerAdapter(CheckInAdapter());
  if (!Hive.isAdapterRegistered(10)) {
    Hive.registerAdapter(CalendarEventAdapter());
  }
  if (!Hive.isAdapterRegistered(11)) Hive.registerAdapter(AiInsightsAdapter());
  if (!Hive.isAdapterRegistered(12)) Hive.registerAdapter(RejectedTripAdapter());
  if (!Hive.isAdapterRegistered(13)) {
    Hive.registerAdapter(UserQualitativePatternAdapter());
  }
}
