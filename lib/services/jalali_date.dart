class JalaliDateParts {
  final int year;
  final int month;
  final int day;
  const JalaliDateParts(this.year, this.month, this.day);

  @override
  bool operator ==(Object other) => other is JalaliDateParts &&
      year == other.year && month == other.month && day == other.day;
  @override
  int get hashCode => Object.hash(year, month, day);
}

/// Offline Jalali conversion constrained to the product's initial 1400–1410
/// calendar window. The break-year calculation follows the Borkowski method.
class JalaliDate {
  JalaliDate._();

  static int get currentJalaliYear {
    final now = DateTime.now();
    var year = now.year - 621;
    final today = DateTime(now.year, now.month, now.day);
    if (today.isBefore(_newYear(year))) year--;
    return year;
  }
  static int get supportedStartYear => currentJalaliYear - 5;
  static int get supportedEndYear => currentJalaliYear + 5;
  static const List<int> _breaks = [
    -61, 9, 38, 199, 426, 686, 756, 818, 1111, 1181,
    1210, 1635, 2060, 2097, 2192, 2262, 2324, 2394,
    2456, 3178,
  ];

  static int _div(int a, int b) => a ~/ b;
  static int _mod(int a, int b) => a - (a ~/ b) * b;

  static int _marchDay(int jy) {
    if (jy < _breaks.first || jy >= _breaks.last) {
      throw RangeError('Jalali year $jy is outside the supported algorithm range.');
    }
    final gy = jy + 621;
    var leapJ = -14;
    var jp = _breaks.first;
    var jump = 0;
    for (var i = 1; i < _breaks.length; i++) {
      final jm = _breaks[i];
      jump = jm - jp;
      if (jy < jm) break;
      leapJ += _div(jump, 33) * 8 + _div(_mod(jump, 33), 4);
      jp = jm;
    }
    var n = jy - jp;
    leapJ += _div(n, 33) * 8 + _div(_mod(n, 33) + 3, 4);
    if (_mod(jump, 33) == 4 && jump - n == 4) leapJ++;
    final leapG = _div(gy, 4) - _div((_div(gy, 100) + 1) * 3, 4) - 150;
    return 20 + leapJ - leapG;
  }

  static DateTime _newYear(int year) => DateTime(year + 621, 3, _marchDay(year));

  static int daysInMonth(int year, int month) {
    _validateYear(year);
    if (month < 1 || month > 12) throw RangeError('Month must be 1..12.');
    if (month <= 6) return 31;
    if (month <= 11) return 30;
    return isLeapYear(year) ? 30 : 29;
  }

  static bool isLeapYear(int year) {
    _validateYear(year);
    return _newYear(year + 1).difference(_newYear(year)).inDays == 366;
  }

  static DateTime toGregorian(int year, int month, int day) {
    _validateYear(year);
    final maxDay = daysInMonth(year, month);
    if (day < 1 || day > maxDay) throw RangeError('Invalid Jalali day.');
    final offset = month <= 6 ? (month - 1) * 31 + day - 1
        : 186 + (month - 7) * 30 + day - 1;
    return _newYear(year).add(Duration(days: offset));
  }

  static JalaliDateParts fromGregorian(DateTime date) {
    final day = DateTime(date.year, date.month, date.day);
    for (var year = supportedStartYear; year <= supportedEndYear; year++) {
      final start = _newYear(year);
      final end = _newYear(year + 1);
      if (!day.isBefore(start) && day.isBefore(end)) {
        final offset = day.difference(start).inDays;
        if (offset < 186) return JalaliDateParts(year, offset ~/ 31 + 1, offset % 31 + 1);
        final remaining = offset - 186;
        return JalaliDateParts(year, 7 + remaining ~/ 30, remaining % 30 + 1);
      }
    }
    throw RangeError('Date is outside the supported Jalali window.');
  }

  static int weekday(int year, int month, int day) =>
      toGregorian(year, month, day).weekday;

  static void _validateYear(int year) {
    if (year < supportedStartYear || year > supportedEndYear) {
      throw RangeError('Supported Jalali years: $supportedStartYear–$supportedEndYear.');
    }
  }
}
