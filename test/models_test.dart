import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:hive/hive.dart';
import 'package:withmate/models/ai_insights.dart';
import 'package:withmate/models/calendar_event.dart';
import 'package:withmate/models/challenge.dart';
import 'package:withmate/models/check_in.dart';
import 'package:withmate/models/daily_summary.dart';
import 'package:withmate/models/energy_state.dart';
import 'package:withmate/models/model_adapters.dart';
import 'package:withmate/models/rejected_trip.dart';
import 'package:withmate/models/shift.dart';
import 'package:withmate/models/trip.dart';
import 'package:withmate/models/trip_field_template.dart';
import 'package:withmate/models/user_goal.dart';
import 'package:withmate/models/user_profile.dart';
import 'package:withmate/models/user_qualitative_pattern.dart';

void main() {
  late Directory tempDirectory;
  late Box<dynamic> box;

  setUpAll(() async {
    tempDirectory = await Directory.systemTemp.createTemp('withmate_hive_');
    Hive.init(tempDirectory.path);
    registerWithMateAdapters();
    box = await Hive.openBox<dynamic>('models_test');
  });

  tearDownAll(() async {
    await Hive.close();
    if (await tempDirectory.exists()) {
      await tempDirectory.delete(recursive: true);
    }
  });

  test('all 13 registered model adapters round-trip through Hive', () async {
    final now = DateTime.utc(2026, 12, 12);

    final profile = UserProfile(
      name: 'Test Rider',
      country: 'Iran',
      city: 'Tehran',
      incomeGoalType: 'daily',
      incomeGoalAmount: 1000000,
      debtAmount: 0,
      dailyRepayment: 0,
      workArea: 'Tehran',
      workStartHour: 8,
      workEndHour: 17,
      onboardingCompleted: true,
    );
    final shift = Shift(
      id: '2026-12-12',
      date: '2026-12-12',
      currentIncome: 250000,
      completedTrips: 3,
    );
    final energy = EnergyState(level: 80, lastUpdated: now);
    final template = TripFieldTemplate(
      appPackage: 'com.snappbox.bikerapp',
      originXRatio: 0.1,
      originYRatio: 0.2,
      destinationXRatio: 0.3,
      destinationYRatio: 0.4,
      fareXRatio: 0.5,
      fareYRatio: 0.6,
      confirmedCount: 3,
    );
    final trip = Trip(
      id: 'trip-1',
      fare: 90000,
      timestamp: now,
      isChallenge: false,
      area: 'Tehran',
      rank: 'gold',
      hourlyEarnings: 180000,
    );
    final challenge = Challenge(
      id: 'challenge-1',
      requiredTrips: 5,
      reward: 100000,
      deadline: now,
      isActive: true,
    );
    final goal = UserGoal(
      id: 'goal-1',
      title: 'Daily target',
      targetAmount: 1000000,
      currentAmount: 250000,
      deadline: now,
    );
    final summary = DailySummary(
      date: '2026-12-12',
      totalTrips: 3,
      totalEarnings: 250000,
      totalReward: 0,
      deductions: 10000,
      netIncome: 240000,
      averageFare: 83333.33,
      hourlyRanksJson: '{}',
    );
    final checkIn = CheckIn(
      timestamp: now,
      trips: 1,
      earnings: 90000,
      energyLevel: 80,
    );
    final calendarEvent = CalendarEvent(
      date: now,
      type: 'city_closure',
      impact: 'closure',
      source: 'test authority',
      scope: 'city',
      status: 'confirmed-official',
      sourceUrl: 'https://example.invalid/notice',
      verifiedAt: now,
      region: 'Tehran',
      sourceType: 'official',
      changeHistory: [
        {'previousStatus': 'reported-unverified', 'newStatus': 'confirmed-official', 'changedAt': now},
      ],
    );
    final insights = AiInsights(
      lastQualitativeNotes: const ['busy roads'],
      topQualitativeKeywords: const ['traffic'],
      lowFareRejectionCount: 1,
      farDistanceRejectionCount: 2,
      farOriginRejectionCount: 3,
      otherRejectionCount: 4,
      shortTripCount: 5,
      longTripCount: 6,
      totalTrackedDays: 7,
      totalTrackedTrips: 20,
      totalRejections: 10,
      totalQualitativeNotes: 5,
      hasEnoughDays: true,
      hasEnoughTrips: true,
      hasEnoughRejections: true,
      hasEnoughQualitativeNotes: true,
    );
    final rejectedTrip = RejectedTrip(
      timestamp: now,
      origin: 'Tehran',
      fare: 20000,
      reason: 'lowFare',
      myDistanceToOrigin: 4.5,
    );
    final qualitativePattern = UserQualitativePattern(
      timestamp: now,
      text: 'traffic was heavy',
    );

    final records = <String, Object>{
      'profile': profile,
      'shift': shift,
      'energy': energy,
      'template': template,
      'trip': trip,
      'challenge': challenge,
      'goal': goal,
      'summary': summary,
      'checkIn': checkIn,
      'calendarEvent': calendarEvent,
      'insights': insights,
      'rejectedTrip': rejectedTrip,
      'qualitativePattern': qualitativePattern,
    };

    for (final entry in records.entries) {
      await box.put(entry.key, entry.value);
    }

    expect(box.get('profile'), isA<UserProfile>());
    expect((box.get('profile') as UserProfile).name, profile.name);
    expect((box.get('shift') as Shift).completedTrips, 3);
    expect((box.get('energy') as EnergyState).level, 80);
    expect((box.get('template') as TripFieldTemplate).confirmedCount, 3);
    expect((box.get('trip') as Trip).totalTimeMinutes, 0);
    expect((box.get('trip') as Trip).totalDistanceKm, 0.0);
    expect((box.get('challenge') as Challenge).completedTrips, 0);
    expect((box.get('goal') as UserGoal).progressRatio, 0.25);
    expect((box.get('goal') as UserGoal).isComplete, isFalse);
    expect((box.get('summary') as DailySummary).netIncome, 240000);
    expect((box.get('checkIn') as CheckIn).trips, 1);
    final savedCalendarEvent = box.get('calendarEvent') as CalendarEvent;
    expect(savedCalendarEvent.type, 'city_closure');
    expect(savedCalendarEvent.region, 'Tehran');
    expect(savedCalendarEvent.status, 'confirmed-official');
    expect(savedCalendarEvent.changeHistory, hasLength(1));
    expect((box.get('insights') as AiInsights).hasEnoughTrips, isTrue);
    expect((box.get('rejectedTrip') as RejectedTrip).reason, 'lowFare');
    expect(
      (box.get('qualitativePattern') as UserQualitativePattern).text,
      'traffic was heavy',
    );
  });
}
