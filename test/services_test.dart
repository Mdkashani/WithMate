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
    test('converts Nowruz 1405 to Gregorian date', () {
      expect(JalaliDate.toGregorian(1405, 1, 1), DateTime(2026, 3, 21));
    });
    test('supports the configured calendar window', () {
      expect(JalaliDate.supportedStartYear, 1400);
      expect(JalaliDate.supportedEndYear, 1410);
      expect(() => JalaliDate.toGregorian(1399, 12, 30), throwsRangeError);
    });
    test('round trips the first day of every supported year', () {
      for (var year = 1400; year <= 1410; year++) {
        final date = JalaliDate.toGregorian(year, 1, 1);
        final result = JalaliDate.fromGregorian(date);
        expect(result.year, year);
        expect(result.month, 1);
        expect(result.day, 1);
      }
    });
  });
}
