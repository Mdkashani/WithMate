import 'package:flutter_test/flutter_test.dart';
import 'package:withmate/services/jalali_date.dart';
import 'package:withmate/services/persian_number_parser.dart';

void main() {
  group('PersianNumberParser', () {
    test('normalizes Persian and Arabic-Indic digits', () {
      expect(PersianNumberParser.normalizeDigits('۱۲۳٤۵'), '12345');
    });
    test('parses trip count and sums amounts with explicit thousand units', () {
      expect(PersianNumberParser.lastNumber('۳ تا سفر'), 3);
      expect(PersianNumberParser.sum('۵۰ هزار و ۷۵ هزار'), 125000);
    });
    test('does not infer thousands for bare numbers', () {
      expect(PersianNumberParser.sum('۹۰'), 90);
    });
  });

  group('JalaliDate', () {
    test('converts and round trips the current Jalali new year', () {
      final year = JalaliDate.currentJalaliYear;
      final gregorian = JalaliDate.toGregorian(year, 1, 1);
      final result = JalaliDate.fromGregorian(gregorian);
      expect(result.year, year);
      expect(result.month, 1);
      expect(result.day, 1);
    });
    test('keeps a rolling five-year window on either side', () {
      final current = JalaliDate.currentJalaliYear;
      expect(JalaliDate.supportedStartYear, current - 5);
      expect(JalaliDate.supportedEndYear, current + 5);
      expect(() => JalaliDate.toGregorian(current - 6, 12, 29), throwsRangeError);
    });
    test('round trips the first day of every supported year', () {
      for (var year = JalaliDate.supportedStartYear;
          year <= JalaliDate.supportedEndYear; year++) {
        final date = JalaliDate.toGregorian(year, 1, 1);
        final result = JalaliDate.fromGregorian(date);
        expect(result.year, year);
        expect(result.month, 1);
        expect(result.day, 1);
      }
    });
  });
}
