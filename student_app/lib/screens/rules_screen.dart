import 'dart:async';
import 'package:flutter/material.dart';
import '../models/exam.dart';
import '../models/question.dart';
import '../services/api_client.dart';
import '../services/connectivity_service.dart';
import '../ui/styles.dart';
import 'question_screen.dart';

class RulesScreen extends StatefulWidget {
  const RulesScreen({super.key});
  @override
  State<RulesScreen> createState() => _RulesScreenState();
}

class _RulesScreenState extends State<RulesScreen> {
  late Exam exam;
  bool _loading = true;
  bool _offlineReady = false;
  List<Question> _questions = [];
  String? _error;
  bool _checking = false;
  late final ConnectivityService _conn;
  StreamSubscription<bool>? _connSub;

  @override
  void initState() {
    super.initState();
    _conn = ConnectivityService();
    _conn.start();
    _connSub = _conn.online$.listen((online) {
      if (!mounted) return;
      setState(() {
        _offlineReady = !online && _questions.isNotEmpty;
      });
    });
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    exam = ModalRoute.of(context)!.settings.arguments as Exam;
    _prefetchQuestions();
  }

  @override
  void dispose() {
    _connSub?.cancel();
    super.dispose();
  }

  Future<void> _prefetchQuestions() async {
    setState(() => _loading = true);
    try {
      final raw = await ApiClient().fetchQuestions(exam.id);
      _questions = raw
          .map((e) => Question.fromJson(e as Map<String, dynamic>))
          .toList();
    } catch (e) {
      _error = 'Failed to fetch questions: $e';
    } finally {
      setState(() => _loading = false);
    }
  }

  Future<void> _checkAirplaneMode() async {
    setState(() {
      _checking = true;
      _error = null;
    });
    final online = await _conn.isOnlineNow();
    if (online) {
      setState(() {
        _offlineReady = false;
        _error =
            'Internet still active. Please enable airplane mode (disconnect).';
      });
    } else {
      setState(() {
        _offlineReady = _questions.isNotEmpty;
      });
    }
    setState(() {
      _checking = false;
    });
  }

  void _startExam() {
    if (!_offlineReady) return;
    Navigator.of(context).pushReplacement(
      MaterialPageRoute(
        builder: (_) =>
            QuestionScreen(exam: exam, preloadedQuestions: _questions),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('Exam Rules')),
      body: SafeArea(
        child: _loading
            ? const Center(child: CircularProgressIndicator())
            : SingleChildScrollView(
                padding: const EdgeInsets.all(AppSpacing.lg),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      exam.name,
                      style: AppTextStyles.title.copyWith(
                        color: AppColors.primaryDark,
                      ),
                    ),
                    const SizedBox(height: AppSpacing.md),
                    const SectionTitle(
                      'Read before starting',
                      icon: Icons.rule,
                    ),
                    const SizedBox(height: AppSpacing.sm),
                    _ruleBullet('Do not navigate away from the exam screen.'),
                    _ruleBullet('Each correct answer +4, incorrect -1.'),
                    _ruleBullet('Ensure sufficient battery.'),
                    _ruleBullet('Answers auto-saved locally until submission.'),
                    const SizedBox(height: AppSpacing.lg),
                    const SectionTitle(
                      'Airplane Mode Requirement',
                      icon: Icons.airplanemode_active,
                    ),
                    const SizedBox(height: AppSpacing.sm),
                    _infoBox(
                      'Go fully OFFLINE before starting. Keep internet OFF while answering. Turn it ON only to submit.',
                    ),
                    const SizedBox(height: AppSpacing.md),
                    _statRow(
                      'Prefetched questions',
                      _questions.length.toString(),
                    ),
                    const SizedBox(height: AppSpacing.md),
                    if (_error != null) ErrorBanner(_error!),
                    const SizedBox(height: AppSpacing.md),
                    Row(
                      children: [
                        Expanded(
                          child: OutlinedButton.icon(
                            onPressed: _checking ? null : _checkAirplaneMode,
                            icon: const Icon(Icons.wifi_off),
                            label: _checking
                                ? const SizedBox(
                                    width: 18,
                                    height: 18,
                                    child: CircularProgressIndicator(
                                      strokeWidth: 2,
                                    ),
                                  )
                                : const Text('Check Offline'),
                            style: secondaryButtonStyle(context),
                          ),
                        ),
                        const SizedBox(width: AppSpacing.md),
                        Expanded(
                          child: ElevatedButton(
                            onPressed: _offlineReady ? _startExam : null,
                            style: primaryButtonStyle(context),
                            child: const Text('Start Exam'),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: AppSpacing.sm),
                    _statusIndicator(_offlineReady),
                  ],
                ),
              ),
      ),
    );
  }

  Widget _ruleBullet(String text) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: AppSpacing.xs),
      child: Row(
        children: [
          const Icon(Icons.check_circle, size: 16, color: AppColors.primary),
          const SizedBox(width: AppSpacing.sm),
          Expanded(child: Text(text, style: AppTextStyles.body)),
        ],
      ),
    );
  }
}

Widget _infoBox(String text) => Container(
  width: double.infinity,
  padding: const EdgeInsets.all(AppSpacing.md),
  decoration: BoxDecoration(
    color: AppColors.primary.withOpacity(0.05),
    border: Border.all(color: AppColors.primary.withOpacity(0.2)),
    borderRadius: BorderRadius.circular(12),
  ),
  child: Text(text, style: AppTextStyles.body),
);

Widget _statRow(String label, String value) => Row(
  children: [
    Expanded(
      child: Text(
        label,
        style: AppTextStyles.body.copyWith(fontWeight: FontWeight.w600),
      ),
    ),
    Text(value, style: AppTextStyles.body),
  ],
);

Widget _statusIndicator(bool ready) => Row(
  children: [
    Icon(
      ready ? Icons.check_circle : Icons.error,
      size: 18,
      color: ready ? AppColors.success : AppColors.warning,
    ),
    const SizedBox(width: AppSpacing.sm),
    Text(
      ready
          ? 'Offline confirmed. You can start.'
          : 'Not offline yet. Disable internet to proceed.',
      style: AppTextStyles.body.copyWith(
        color: ready ? AppColors.success : AppColors.warning,
      ),
    ),
  ],
);

// End
