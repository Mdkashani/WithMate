import 'package:flutter/material.dart';

/// Stable Hive box names and model type IDs.
class HiveBoxes {
  HiveBoxes._();

  static const userProfile = 'userProfile';
  static const shifts = 'shifts';
  static const energyState = 'energyState';
  static const tripFieldTemplates = 'tripFieldTemplates';
  static const trips = 'trips';
  static const challenges = 'challenges';
  static const userGoals = 'userGoals';
  static const dailySummaries = 'dailySummaries';
  static const checkIns = 'checkInsBox';
  static const calendarEvents = 'calendarEvents';
  static const aiInsights = 'aiInsights';
  static const rejectedTrips = 'rejectedTrips';
  static const qualitativePatterns = 'qualitativePatterns';

  static const appSettings = 'appSettings';
  static const weatherCache = 'weatherCacheBox';
  static const calendarCache = 'calendarCacheBox';
}

class HiveTypeIds {
  HiveTypeIds._();

  static const userProfile = 1;
  static const shift = 2;
  static const energyState = 3;
  static const tripFieldTemplate = 4;
  static const trip = 5;
  static const challenge = 6;
  static const userGoal = 7;
  static const dailySummary = 8;
  static const checkIn = 9;
  static const calendarEvent = 10;
  static const aiInsights = 11;
  static const rejectedTrip = 12;
  static const userQualitativePattern = 13;
}

class AppColors {
  AppColors._();

  static const primaryTeal = Color(0xFF00BAA9);
  static const darkNavy = Color(0xFF0D1B2A);
  static const accentOrange = Color(0xFFFFC107);
  static const errorRed = Color(0xFFEF5350);
  static const successGreen = Color(0xFF22C55E);
  static const backgroundLight = Color(0xFFF2F4F7);
  static const surfaceCard = Color(0xFF112233);
  static const originalDarkBackground = Color(0xFF081220);
}

class AppSpacing {
  AppSpacing._();

  static const double xs = 4;
  static const double sm = 8;
  static const double md = 16;
  static const double lg = 24;
  static const double xl = 32;
}
