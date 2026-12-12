class PersianNumberParser {
  PersianNumberParser._();

  static const Map<String, int> _small = {
    'صفر': 0, 'یک': 1, 'يک': 1, 'دو': 2, 'سه': 3, 'چهار': 4,
    'پنج': 5, 'شش': 6, 'هفت': 7, 'هشت': 8, 'نه': 9, 'ده': 10,
    'یازده': 11, 'يازده': 11, 'دوازده': 12, 'سیزده': 13,
    'چهارده': 14, 'پانزده': 15, 'شانزده': 16, 'هفده': 17,
    'هجده': 18, 'نوزده': 19, 'بیست': 20, 'بيست': 20,
    'سی': 30, 'سي': 30, 'چهل': 40, 'پنجاه': 50, 'شصت': 60,
    'هفتاد': 70, 'هشتاد': 80, 'نود': 90, 'صد': 100,
    'یکصد': 100, 'دویست': 200, 'سیصد': 300, 'چهارصد': 400,
    'پانصد': 500, 'ششصد': 600, 'هفتصد': 700, 'هشتصد': 800,
    'نهصد': 900, 'هزار': 1000,
  };

  static String normalizeDigits(String input) {
    const persian = '۰۱۲۳۴۵۶۷۸۹';
    const arabic = '٠١٢٣٤٥٦٧٨٩';
    final out = StringBuffer();
    for (final rune in input.runes) {
      final char = String.fromCharCode(rune);
      final p = persian.indexOf(char);
      final a = arabic.indexOf(char);
      if (p >= 0) {
        out.write(p);
      } else if (a >= 0) {
        out.write(a);
      } else {
        out.write(char);
      }
    }
    return out.toString();
  }

  static int? lastNumber(String input) {
    final normalized = normalizeDigits(input).replaceAll('تا', ' ');
    final matches = RegExp(r'\d+(?:[.,]\d+)?').allMatches(normalized).toList();
    if (matches.isNotEmpty) return int.tryParse(matches.last.group(0)!);
    final tokens = _wordTokens(normalized);
    if (tokens.isEmpty) return null;
    return _parseWordGroup(tokens);
  }

  static double sum(String input) {
    final normalized = normalizeDigits(input).replaceAll('،', ' ');
    final numericPattern = RegExp(r'(\d+(?:[.,]\d+)?)\s*(هزار)?');
    final matches = numericPattern.allMatches(normalized).where((m) => m.group(1) != null).toList();
    if (matches.isNotEmpty) {
      return matches.fold<double>(0, (total, match) {
        final value = double.tryParse(match.group(1)!.replaceAll(',', '.')) ?? 0;
        return total + value * (match.group(2) == 'هزار' ? 1000 : 1);
      });
    }
    final tokens = _wordTokens(normalized);
    return tokens.isEmpty ? 0 : _parseWordGroup(tokens).toDouble();
  }

  static List<String> _wordTokens(String input) => input
      .replaceAll(RegExp(r'[^آ-یء\s]'), ' ')
      .split(RegExp(r'\s+'))
      .where((word) => word.isNotEmpty && word != 'و')
      .toList();

  static int _parseWordGroup(List<String> tokens) {
    var total = 0;
    var current = 0;
    for (final token in tokens) {
      final value = _small[token];
      if (value == null) continue;
      if (value == 1000) {
        total += (current == 0 ? 1 : current) * 1000;
        current = 0;
      } else if (value == 100) {
        current = (current == 0 ? 1 : current) * 100;
      } else {
        current += value;
      }
    }
    return total + current;
  }
}
