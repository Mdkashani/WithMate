from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
constants_path = root / "lib/utils/constants.dart"
source = constants_path.read_text(encoding="utf-8")
start = source.find("class AppColors {")
end = source.find("class HiveBoxes {")
if start < 0 or end < 0 or end <= start:
    raise SystemExit("AppColors/AppThemes/AppSpacing boundaries not found")

replacement = r'''class AppColors {
  static const primaryTeal = Color(0xFF00BAA9);
  static const darkBackground = Color(0xFF081220);
  static const darkNavy = Color(0xFF0D1B2A);
  static const surfaceCard = Color(0xFF122333);
  static const surfaceElevated = Color(0xFF162B3E);
  static const accentOrange = Color(0xFFFFC107);
  static const successGreen = Color(0xFF22C55E);
  static const warningOrange = Color(0xFFFF8A00);
  static const errorRed = Color(0xFFFF4D4F);
  static const backgroundLight = Color(0xFFF2F4F7);
  static const surfaceLight = Color(0xFFFFFFFF);
  static const textPrimaryDark = Color(0xFFF2F4F7);
  static const textSecondaryDark = Color(0xFFAFBBC7);
  static const textPrimaryLight = Color(0xFF0D1B2A);
  static const textSecondaryLight = Color(0xFF526170);
  static const outlineDark = Color(0xFF31475B);
  static const outlineLight = Color(0xFFD8E0E8);
}

class AppThemes {
  static ThemeData get dark {
    final scheme = ColorScheme.fromSeed(
      seedColor: AppColors.primaryTeal,
      brightness: Brightness.dark,
    ).copyWith(
      primary: AppColors.primaryTeal,
      onPrimary: Colors.white,
      secondary: AppColors.accentOrange,
      onSecondary: AppColors.darkBackground,
      surface: AppColors.darkNavy,
      onSurface: AppColors.textPrimaryDark,
      surfaceContainerLowest: AppColors.darkBackground,
      surfaceContainerLow: AppColors.darkNavy,
      surfaceContainer: AppColors.surfaceCard,
      surfaceContainerHigh: AppColors.surfaceElevated,
      surfaceContainerHighest: AppColors.surfaceElevated,
      error: AppColors.errorRed,
      onError: Colors.white,
      outline: AppColors.outlineDark,
    );
    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      fontFamily: 'Vazirmatn',
      primaryColor: AppColors.primaryTeal,
      scaffoldBackgroundColor: AppColors.darkBackground,
      canvasColor: AppColors.darkBackground,
      cardColor: AppColors.surfaceCard,
      colorScheme: scheme,
      appBarTheme: const AppBarTheme(
        backgroundColor: AppColors.darkNavy,
        foregroundColor: AppColors.textPrimaryDark,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: AppColors.surfaceCard,
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: AppColors.outlineDark),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: AppColors.outlineDark),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: AppColors.primaryTeal, width: 1.5),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: AppColors.errorRed),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: AppColors.primaryTeal,
          foregroundColor: Colors.white,
          minimumSize: const Size(0, 48),
          padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 12),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: AppColors.primaryTeal,
          side: const BorderSide(color: AppColors.primaryTeal),
          minimumSize: const Size(0, 44),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(foregroundColor: AppColors.primaryTeal),
      ),
      bottomNavigationBarTheme: const BottomNavigationBarThemeData(
        backgroundColor: AppColors.darkNavy,
        selectedItemColor: AppColors.primaryTeal,
        unselectedItemColor: AppColors.textSecondaryDark,
        type: BottomNavigationBarType.fixed,
        elevation: 0,
      ),
      floatingActionButtonTheme: FloatingActionButtonThemeData(
        backgroundColor: AppColors.primaryTeal,
        foregroundColor: Colors.white,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      ),
      dividerTheme: const DividerThemeData(color: AppColors.outlineDark, thickness: 1),
      progressIndicatorTheme: const ProgressIndicatorThemeData(
        color: AppColors.primaryTeal,
        linearTrackColor: AppColors.surfaceElevated,
      ),
      snackBarTheme: SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        backgroundColor: AppColors.surfaceCard,
        contentTextStyle: const TextStyle(color: AppColors.textPrimaryDark),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
    );
  }

  static ThemeData get light {
    final scheme = ColorScheme.fromSeed(
      seedColor: AppColors.primaryTeal,
      brightness: Brightness.light,
    ).copyWith(
      primary: AppColors.primaryTeal,
      onPrimary: Colors.white,
      secondary: AppColors.accentOrange,
      onSecondary: AppColors.textPrimaryLight,
      surface: AppColors.surfaceLight,
      onSurface: AppColors.textPrimaryLight,
      surfaceContainerLowest: AppColors.surfaceLight,
      surfaceContainerLow: AppColors.backgroundLight,
      surfaceContainer: AppColors.backgroundLight,
      surfaceContainerHigh: AppColors.surfaceLight,
      surfaceContainerHighest: AppColors.surfaceLight,
      error: AppColors.errorRed,
      onError: Colors.white,
      outline: AppColors.outlineLight,
    );
    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.light,
      fontFamily: 'Vazirmatn',
      primaryColor: AppColors.primaryTeal,
      scaffoldBackgroundColor: AppColors.backgroundLight,
      canvasColor: AppColors.backgroundLight,
      cardColor: AppColors.surfaceLight,
      colorScheme: scheme,
      appBarTheme: const AppBarTheme(
        backgroundColor: AppColors.surfaceLight,
        foregroundColor: AppColors.textPrimaryLight,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: AppColors.surfaceLight,
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: AppColors.outlineLight),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: AppColors.outlineLight),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: AppColors.primaryTeal, width: 1.5),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: AppColors.errorRed),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: AppColors.primaryTeal,
          foregroundColor: Colors.white,
          minimumSize: const Size(0, 48),
          padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 12),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: AppColors.primaryTeal,
          side: const BorderSide(color: AppColors.primaryTeal),
          minimumSize: const Size(0, 44),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(foregroundColor: AppColors.primaryTeal),
      ),
      bottomNavigationBarTheme: const BottomNavigationBarThemeData(
        backgroundColor: AppColors.surfaceLight,
        selectedItemColor: AppColors.primaryTeal,
        unselectedItemColor: AppColors.textSecondaryLight,
        type: BottomNavigationBarType.fixed,
        elevation: 0,
      ),
      floatingActionButtonTheme: FloatingActionButtonThemeData(
        backgroundColor: AppColors.primaryTeal,
        foregroundColor: Colors.white,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      ),
      dividerTheme: const DividerThemeData(color: AppColors.outlineLight, thickness: 1),
      progressIndicatorTheme: const ProgressIndicatorThemeData(
        color: AppColors.primaryTeal,
        linearTrackColor: AppColors.outlineLight,
      ),
      snackBarTheme: SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        backgroundColor: AppColors.darkNavy,
        contentTextStyle: const TextStyle(color: Colors.white),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
    );
  }
}

class AppSpacing {
  static const xs = 4.0;
  static const sm = 8.0;
  static const md = 16.0;
  static const lg = 24.0;
  static const xl = 32.0;
}

class AppRadius {
  static const sm = 8.0;
  static const md = 12.0;
  static const lg = 16.0;
  static const xl = 24.0;
}

'''
constants_path.write_text(source[:start] + replacement + source[end:], encoding="utf-8")

splash = root / "lib/screens/splash_screen.dart"
if splash.exists():
    content = splash.read_text(encoding="utf-8")
    content = content.replace("backgroundColor: AppColors.darkNavy,", "backgroundColor: AppColors.darkBackground,", 1)
    splash.write_text(content, encoding="utf-8")

test_source = r'''import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/utils/constants.dart';

void main() {
  group('WithMate design system', () {
    test('dark theme uses the brand dark cinematic surfaces', () {
      expect(AppThemes.dark.brightness, Brightness.dark);
      expect(AppThemes.dark.scaffoldBackgroundColor, AppColors.darkBackground);
      expect(AppThemes.dark.colorScheme.surface, AppColors.darkNavy);
      expect(AppThemes.dark.colorScheme.primary, AppColors.primaryTeal);
      expect(AppThemes.dark.colorScheme.secondary, AppColors.accentOrange);
    });

    test('light theme uses the clean light surface and same brand accents', () {
      expect(AppThemes.light.brightness, Brightness.light);
      expect(AppThemes.light.scaffoldBackgroundColor, AppColors.backgroundLight);
      expect(AppThemes.light.colorScheme.surface, AppColors.surfaceLight);
      expect(AppThemes.light.colorScheme.primary, AppColors.primaryTeal);
      expect(AppThemes.light.colorScheme.secondary, AppColors.accentOrange);
    });

    test('spacing and radius tokens follow the shared grid', () {
      expect(AppSpacing.sm, 8.0);
      expect(AppSpacing.md, 16.0);
      expect(AppRadius.lg, 16.0);
    });
  });
}
'''
(root / "test/app_theme_test.dart").write_text(test_source, encoding="utf-8")
print("Applied WithMate Material 3 dark/light design system and generated theme tests.")
