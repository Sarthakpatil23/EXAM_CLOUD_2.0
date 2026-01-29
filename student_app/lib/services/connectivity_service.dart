import 'dart:async';
import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter/foundation.dart' show kIsWeb;
import 'api_client.dart';

class ConnectivityService {
  static final ConnectivityService _instance = ConnectivityService._internal();
  factory ConnectivityService() => _instance;
  ConnectivityService._internal();

  final _controller = StreamController<bool>.broadcast();
  // Use untyped StreamSubscription to support both legacy (ConnectivityResult)
  // and newer (List<ConnectivityResult>) stream signatures across versions.
  StreamSubscription? _connSub;
  Timer? _timer;
  bool _online = false; // last known
  bool _started = false;

  Stream<bool> get online$ => _controller.stream;
  bool get lastKnownOnline => _online;

  void start({Duration interval = const Duration(seconds: 3)}) {
    if (_started) return;
    _started = true;

    // React immediately to connectivity changes
    _connSub = Connectivity().onConnectivityChanged.listen((_) {
      _checkOnce();
    });

    // Periodic server reachability check
    _timer = Timer.periodic(interval, (_) => _checkOnce());

    // Initial check
    _checkOnce();
  }

  Future<bool> _checkOnce() async {
    // Determine presence of any active network interface.
    final raw = await Connectivity().checkConnectivity();
    bool hasInterface = false;
    // connectivity_plus returns either a single ConnectivityResult or a list depending on version/platform
    hasInterface = raw.any((r) => r != ConnectivityResult.none);

    // Treat server ping as reachability indicator only if an interface exists.
    bool serverReachable = false;
    if (hasInterface) {
      serverReachable = await ApiClient().ping();
    }

    // INTERNET heuristic: require network interface + server reachable.
    // (If you run server locally, disconnecting external internet still leaves server reachable; adjust if needed.)
    final internet = hasInterface && serverReachable;

    if (internet != _online) {
      _online = internet;
      _controller.add(_online);
    } else if (!_controller.hasListener) {
      // Emit initial state for first subscriber
      _controller.add(_online);
    }
    return _online;
  }

  Future<bool> isOnlineNow() async => await _checkOnce();

  void dispose() {
    _timer?.cancel();
    _connSub?.cancel();
    _controller.close();
    _started = false;
  }
}
