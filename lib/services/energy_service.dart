import 'package:hive/hive.dart';

import '../models/energy_state.dart';
import '../utils/constants.dart';

class EnergyService {
  EnergyService(this._box);
  final Box<EnergyState> _box;
  static const String _key = 'single';

  Future<EnergyState> current({DateTime? now}) async {
    final state = _box.get(_key) ?? EnergyState(level: 80, lastUpdated: now ?? DateTime.now());
    final currentTime = now ?? DateTime.now();
    final elapsedHours = currentTime.difference(state.lastUpdated).inMinutes / 60;
    if (elapsedHours > 0) {
      state.level = (state.level - elapsedHours * 2.5).round().clamp(0, 100);
      state.lastUpdated = currentTime;
      await state.save();
      if (!_box.containsKey(_key)) await _box.put(_key, state);
    }
    return state;
  }

  Future<EnergyState> adjust(int amount, {DateTime? now}) async {
    final state = await current(now: now);
    state.level = (state.level + amount).clamp(0, 100);
    state.lastUpdated = now ?? DateTime.now();
    await state.save();
    if (!_box.containsKey(_key)) await _box.put(_key, state);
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
