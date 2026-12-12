import 'package:hive/hive.dart';

import '../models/calendar_event.dart';

class ClosureStatus {
  ClosureStatus._();
  static const confirmedOfficial = 'confirmed-official';
  static const reportedUnverified = 'reported-unverified';
  static const changed = 'changed';
  static const cancelled = 'cancelled';
  static const expired = 'expired';
  static const userCreated = 'user-created';
}

class ClosureScope {
  ClosureScope._();
  static const nationwide = 'nationwide';
  static const province = 'province';
  static const city = 'city';
  static const institution = 'institution';
  static const personal = 'personal';
}

/// Stores closures separately from presentation. Media reports are retained as
/// unverified leads until an authoritative notice confirms the closure.
class CalendarClosureService {
  CalendarClosureService(this._box);
  final Box<dynamic> _box;

  Future<void> save(CalendarEvent event) async {
    if (event.status == ClosureStatus.confirmedOfficial &&
        (event.sourceType != 'official' || event.source.trim().isEmpty || event.verifiedAt == null)) {
      throw ArgumentError('A confirmed closure requires a source and verification timestamp.');
    }
    await _box.put(_keyFor(event), event);
  }

  Future<void> saveNewsLead(CalendarEvent event) async {
    _appendHistory(event, ClosureStatus.reportedUnverified);
    event.status = ClosureStatus.reportedUnverified;
    event.sourceType = 'news';
    await _box.put(_keyFor(event), event);
  }

  Future<void> updateStatus(CalendarEvent event, String status,
      {DateTime? verifiedAt}) async {
    const allowed = {
      ClosureStatus.confirmedOfficial,
      ClosureStatus.changed,
      ClosureStatus.cancelled,
      ClosureStatus.expired,
      ClosureStatus.reportedUnverified,
    };
    if (!allowed.contains(status)) throw ArgumentError.value(status, 'status');
    if (status == ClosureStatus.confirmedOfficial &&
        (event.sourceType != 'official' || event.source.trim().isEmpty || verifiedAt == null)) {
      throw ArgumentError('Official confirmation requires source and verification time.');
    }
    _appendHistory(event, status, verifiedAt: verifiedAt);
    event.status = status;
    event.verifiedAt = verifiedAt ?? event.verifiedAt;
    await _box.put(_keyFor(event), event);
  }

  List<CalendarEvent> closuresOn(DateTime date, {
    String? province,
    String? city,
    String? institution,
  }) {
    final day = DateTime(date.year, date.month, date.day);
    return _box.values.whereType<CalendarEvent>().where((event) {
      if (event.status != ClosureStatus.confirmedOfficial) return false;
      final eventDay = DateTime(event.date.year, event.date.month, event.date.day);
      if (day.isBefore(eventDay)) { return false; }
      if (event.effectiveUntil != null && day.isAfter(DateTime(
          event.effectiveUntil!.year, event.effectiveUntil!.month,
          event.effectiveUntil!.day))) {
        return false;
      }
      if (event.effectiveUntil == null && eventDay != day) { return false; }
      switch (event.scope) {
        case ClosureScope.nationwide:
          return true;
        case ClosureScope.province:
          return province != null && event.region == province;
        case ClosureScope.city:
          return city != null && event.region == city;
        case ClosureScope.institution:
          return institution != null && event.affectedInstitutions.contains(institution);
        default:
          return false;
      }
    }).toList(growable: false);
  }

  void _appendHistory(CalendarEvent event, String nextStatus, {DateTime? verifiedAt}) {
    event.changeHistory = [
      ...event.changeHistory,
      {
        'previousStatus': event.status,
        'newStatus': nextStatus,
        'changedAt': DateTime.now(),
        'source': event.source,
        'sourceType': event.sourceType,
        if (verifiedAt != null) 'verifiedAt': verifiedAt,
      },
    ];
  }

  String _keyFor(CalendarEvent event) =>
      '${event.date.toIso8601String()}|${event.scope}|${event.type}|${event.region}';
}
