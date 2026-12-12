import 'package:hive/hive.dart';

import '../models/energy_state.dart';
import '../utils/constants.dart';

class EnergyService {
  EnergyService(this._box);
  final Box<dynamic> _box;
  static const String _key = 'single';

  Future<EnergyState> current({DateTime? now}) async {
    final currentTime = now ?? DateTime.now();
    final existing = _box.get(_key);
    final state = existing is EnergyState
        ? existing
        : EnergyState(level: 80, lastUpdated: currentTime);
    final elapsedHours = currentTime.difference(state.lastUpdated).inMinutes / 60;
    if (elapsedHours > 0) {
      state.level = (state.level - elapsedHours * 2.5).round().clamp(0, 100);
      state.lastUpdated = currentTime;
    }
    if (existing is! EnergyState || elapsedHours > 0) {
      await _box.put(_key, state);
    }
    return state;
  }

  Future<EnergyState> adjust(int amount, {DateTime? now}) async {
    final currentTime = now ?? DateTime.now();
    final state = await current(now: currentTime);
    state.level = (state.level + amount).clamp(0, 100);
    state.lastUpdated = currentTime;
    await _box.put(_key, state);
    return state;
  }

  Future<EnergyState> addWater({DateTime? now}) => adjust(5, now: now);
  Future<EnergyState> addFood({DateTime? now}) => adjust(15, now: now);
  Future<EnergyState> completeRest({DateTime? now}) => adjust(20, now: now);

  String statusFor(int level) {
    if (level >= 70) return 'great';
    if (level >= 40) return 'ok';
    return 'low';
  }
}
