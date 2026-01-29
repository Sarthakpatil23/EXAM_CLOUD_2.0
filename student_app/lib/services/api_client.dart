import 'package:dio/dio.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:flutter/foundation.dart' show kIsWeb;

class ApiClient {
  static final ApiClient _instance = ApiClient._internal();
  factory ApiClient() => _instance;
  ApiClient._internal() {
    _initDio();
  }

  late final Dio _dio;

  void _initDio() {
    _dio = Dio(
      BaseOptions(
        baseUrl: 'http://localhost:8000/api/v1',
        connectTimeout: const Duration(seconds: 10),
        receiveTimeout: const Duration(seconds: 15),
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
      ),
    );
  }

  final FlutterSecureStorage _secure = const FlutterSecureStorage();
  SharedPreferences? _prefs; // web fallback

  Future<void> init() async {
    if (kIsWeb) {
      _prefs = await SharedPreferences.getInstance();
      final access = _prefs!.getString('access');
      if (access != null) {
        _dio.options.headers['Authorization'] = 'Bearer $access';
      }
    } else {
      final access = await _secure.read(key: 'access');
      if (access != null) {
        _dio.options.headers['Authorization'] = 'Bearer $access';
      }
    }
    _dio.interceptors.add(
      InterceptorsWrapper(
        onError: (e, handler) async {
          if (e.response?.statusCode == 401) {
            final refreshed = await _refreshToken();
            if (refreshed) {
              return handler.resolve(await _retry(e.requestOptions));
            }
          }
          return handler.next(e);
        },
      ),
    );
  }

  Future<Response> _retry(RequestOptions r) async {
    return _dio.request(
      r.path,
      data: r.data,
      queryParameters: r.queryParameters,
      options: Options(method: r.method, headers: r.headers),
    );
  }

  Future<bool> _refreshToken() async {
    final refresh = kIsWeb
        ? _prefs?.getString('refresh')
        : await _secure.read(key: 'refresh');
    if (refresh == null) return false;
    try {
      final resp = await _dio.post(
        '/auth/refresh/',
        data: {'refresh': refresh},
      );
      final newAccess = resp.data['access'];
      if (newAccess != null) {
        if (kIsWeb) {
          await _prefs?.setString('access', newAccess);
        } else {
          await _secure.write(key: 'access', value: newAccess);
        }
        _dio.options.headers['Authorization'] = 'Bearer $newAccess';
        return true;
      }
    } catch (_) {}
    return false;
  }

  Future<bool> login(String username, String password) async {
    try {
      final resp = await _dio.post(
        '/auth/login/',
        data: {'username': username, 'password': password},
      );
      final access = resp.data['access'];
      final refresh = resp.data['refresh'];
      if (access != null && refresh != null) {
        if (kIsWeb) {
          await _prefs?.setString('access', access);
          await _prefs?.setString('refresh', refresh);
        } else {
          await _secure.write(key: 'access', value: access);
          await _secure.write(key: 'refresh', value: refresh);
        }
        _dio.options.headers['Authorization'] = 'Bearer $access';
        return true;
      }
      return false;
    } on DioException catch (e) {
      // Differentiate unreachable server vs auth failure
      if (e.response == null) {
        throw Exception(
          'Server unreachable at ${_dio.options.baseUrl}. Check that Django is running and CORS enabled. Details: ${e.message}',
        );
      }
      final status = e.response?.statusCode;
      final body = e.response?.data;
      if (status == 401) {
        throw Exception('Invalid credentials (401).');
      }
      throw Exception('Login error status=$status body=$body');
    } catch (e) {
      throw Exception('Login unexpected error: $e');
    }
  }

  Future<List<dynamic>> fetchExams() async {
    final resp = await _dio.get('/exams/');
    return resp.data as List<dynamic>;
  }

  Future<List<dynamic>> fetchQuestions(int examId) async {
    final resp = await _dio.get('/exams/$examId/questions/');
    return resp.data as List<dynamic>;
  }

  Future<Map<String, dynamic>> submitAnswers(
    int examId,
    Map<int, String> answers,
    List<int> review,
  ) async {
    final answersPayload = {
      for (final e in answers.entries) e.key.toString(): e.value,
    };
    final resp = await _dio.post(
      '/exams/$examId/submit/',
      data: {
        'answers': answersPayload,
        'review': review.map((e) => e.toString()).toList(),
      },
    );
    return resp.data as Map<String, dynamic>;
  }

  Future<bool> ping({Duration timeout = const Duration(seconds: 2)}) async {
    try {
      final resp = await _dio.get(
        '/ping/',
        options: Options(receiveTimeout: timeout, sendTimeout: timeout),
      );
      return resp.statusCode == 200;
    } catch (_) {
      return false;
    }
  }
}
