import 'dart:async';
import 'package:flutter/material.dart';
import '../models/exam.dart';
import '../models/question.dart';
import '../services/api_client.dart';
import '../services/connectivity_service.dart';
import '../ui/styles.dart';
import 'question_overview_screen.dart';

class QuestionScreen extends StatefulWidget {
  final Exam exam;
  final List<Question>? preloadedQuestions;
  const QuestionScreen({
    super.key,
    required this.exam,
    this.preloadedQuestions,
  });
  @override
  State<QuestionScreen> createState() => _QuestionScreenState();
}

class _QuestionScreenState extends State<QuestionScreen> {
  List<Question> _questions = [];
  int _currentIndex = 0;
  final Map<int, String> _answers = {};
  final Set<int> _visited = {};
  final Set<int> _review = {};
  bool _loading = true;
  bool _submitting = false;
  String? _error;
  Map<String, dynamic>? _result;

  late final ConnectivityService _conn;
  late final StreamSubscription<bool> _connSub;
  bool _online = false;

  @override
  void initState() {
    super.initState();
    _conn = ConnectivityService();
    _conn.start();
    _connSub = _conn.online$.listen((online) {
      if (mounted) setState(() => _online = online);
    });
    _conn.isOnlineNow().then((v) {
      if (mounted) setState(() => _online = v);
    });

    if (widget.preloadedQuestions != null &&
        widget.preloadedQuestions!.isNotEmpty) {
      _questions = widget.preloadedQuestions!;
      _loading = false;
    } else {
      _fetch();
    }
  }

  Future<void> _fetch() async {
    try {
      final raw = await ApiClient().fetchQuestions(widget.exam.id);
      _questions = raw
          .map((e) => Question.fromJson(e as Map<String, dynamic>))
          .toList();
      if (_questions.isNotEmpty) {
        _visited.add(_questions[_currentIndex].id);
      }
    } catch (e) {
      _error = 'Failed to load questions: $e';
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _selectOption(int questionId, int optionIndex) {
    final letter = String.fromCharCode('A'.codeUnitAt(0) + optionIndex);
    setState(() => _answers[questionId] = letter);
  }

  Future<void> _submit() async {
    final online = await _conn.isOnlineNow();
    if (!online) {
      if (!mounted) return;
      showDialog(
        context: context,
        builder: (_) => AlertDialog(
          title: const Text('Internet Required'),
          content: const Text(
            'Please turn OFF airplane mode / enable internet to submit.',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: const Text('OK'),
            ),
          ],
        ),
      );
      return;
    }
    setState(() => _submitting = true);
    try {
      final resp = await ApiClient().submitAnswers(
        widget.exam.id,
        _answers,
        _review.toList(),
      );
      if (mounted) setState(() => _result = resp);
    } catch (e) {
      if (mounted) setState(() => _error = 'Submission failed: $e');
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  void dispose() {
    _connSub.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    if (_error != null) {
      return Scaffold(
        appBar: AppBar(title: Text(widget.exam.name)),
        body: Center(child: Text(_error!)),
      );
    }
    if (_result != null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Exam Submitted')),
        body: Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.check_circle, color: Colors.green, size: 64),
              const SizedBox(height: 12),
              const Text(
                'Exam submitted successfully',
                style: TextStyle(fontSize: 18, fontWeight: FontWeight.w600),
              ),
              const SizedBox(height: 16),
              ElevatedButton(
                onPressed: () =>
                    Navigator.of(context).popUntil((r) => r.isFirst),
                child: const Text('Back to Exams'),
              ),
            ],
          ),
        ),
      );
    }

    final q = _questions[_currentIndex];
    _visited.add(q.id);
    final selected = _answers[q.id];

    return Scaffold(
      appBar: AppBar(
        title: Text('Question ${_currentIndex + 1}/${_questions.length}'),
        actions: [
          IconButton(
            tooltip: 'Overview',
            icon: const Icon(Icons.grid_view),
            onPressed: () async {
              final jumpTo = await Navigator.push<int>(
                context,
                MaterialPageRoute(
                  builder: (_) => QuestionOverviewScreen(
                    total: _questions.length,
                    visited: _visited,
                    answers: _answers,
                    questionIds: _questions.map((e) => e.id).toList(),
                  ),
                ),
              );
              if (jumpTo != null && mounted) {
                setState(() => _currentIndex = jumpTo);
              }
            },
          ),
          IconButton(
            tooltip: _review.contains(q.id) ? 'Unflag' : 'Flag for review',
            icon: Icon(
              _review.contains(q.id) ? Icons.flag : Icons.flag_outlined,
              color: _review.contains(q.id) ? Colors.orange : Colors.white,
            ),
            onPressed: () {
              setState(() {
                if (_review.contains(q.id)) {
                  _review.remove(q.id);
                } else {
                  _review.add(q.id);
                }
              });
            },
          ),
        ],
      ),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.lg),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (_online)
                _banner(
                  '⚠️ Internet detected! You can only SUBMIT now. To continue answering, please turn OFF internet/enable airplane mode.',
                ),
              _progressBar(_currentIndex + 1, _questions.length),
              const SizedBox(height: AppSpacing.md),
              Text(
                q.text,
                style: AppTextStyles.subtitle.copyWith(
                  fontWeight: FontWeight.w600,
                ),
              ),
              const SizedBox(height: AppSpacing.md),
              Expanded(
                child: ListView.builder(
                  itemCount: q.options.length,
                  itemBuilder: (c, i) {
                    final letter = String.fromCharCode('A'.codeUnitAt(0) + i);
                    final isSelected = selected == letter;
                    return _optionTile(
                      letter,
                      q.options[i],
                      isSelected,
                      () => _selectOption(q.id, i),
                      disabled: _online,
                    );
                  },
                ),
              ),
              const SizedBox(height: AppSpacing.md),
              _bottomBar(q.id),
            ],
          ),
        ),
      ),
    );
  }

  Widget _banner(String text) => Container(
    width: double.infinity,
    padding: const EdgeInsets.all(AppSpacing.md),
    margin: const EdgeInsets.only(bottom: AppSpacing.md),
    decoration: BoxDecoration(
      color: AppColors.warning.withOpacity(0.15),
      border: Border.all(color: AppColors.warning.withOpacity(0.4)),
      borderRadius: BorderRadius.circular(12),
    ),
    child: Text(
      text,
      style: AppTextStyles.body.copyWith(color: AppColors.warning),
    ),
  );

  Widget _progressBar(int current, int total) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      LinearProgressIndicator(
        value: current / total,
        backgroundColor: AppColors.primary.withOpacity(0.15),
        color: AppColors.primary,
        minHeight: 6,
        borderRadius: const BorderRadius.all(Radius.circular(4)),
      ),
      const SizedBox(height: AppSpacing.xs),
      Text('Question $current of $total', style: AppTextStyles.caption),
    ],
  );

  Widget _optionTile(
    String letter,
    String text,
    bool selected,
    VoidCallback onTap, {
    bool disabled = false,
  }) {
    return AnimatedOpacity(
      duration: const Duration(milliseconds: 200),
      opacity: disabled ? 0.55 : 1,
      child: Card(
        elevation: selected ? 3 : 1,
        color: selected ? AppColors.primary.withOpacity(0.08) : null,
        child: ListTile(
          onTap: disabled ? null : onTap,
          leading: CircleAvatar(
            backgroundColor: selected
                ? AppColors.primary
                : AppColors.primary.withOpacity(0.15),
            foregroundColor: selected ? Colors.white : AppColors.primaryDark,
            child: Text(letter),
          ),
          title: Text(text),
        ),
      ),
    );
  }

  Widget _bottomBar(int qid) => Row(
    children: [
      Expanded(
        child: OutlinedButton(
          onPressed: !_online && _currentIndex > 0
              ? () => setState(() {
                  _currentIndex--;
                  _visited.add(_questions[_currentIndex].id);
                })
              : null,
          style: secondaryButtonStyle(context),
          child: const Text('Prev'),
        ),
      ),
      const SizedBox(width: AppSpacing.md),
      Expanded(
        child: OutlinedButton(
          onPressed: !_online && _currentIndex < _questions.length - 1
              ? () => setState(() {
                  _currentIndex++;
                  _visited.add(_questions[_currentIndex].id);
                })
              : null,
          style: secondaryButtonStyle(context),
          child: const Text('Next'),
        ),
      ),
      const SizedBox(width: AppSpacing.md),
      Expanded(
        child: ElevatedButton(
          onPressed: _submitting ? null : _submit,
          style: primaryButtonStyle(context),
          child: _submitting
              ? const SizedBox(
                  height: 22,
                  width: 22,
                  child: CircularProgressIndicator(
                    strokeWidth: 2,
                    color: Colors.white,
                  ),
                )
              : const Text('Submit'),
        ),
      ),
    ],
  );
}
