import 'package:flutter/material.dart';
import '../services/api_client.dart';
import '../models/exam.dart';
import '../ui/styles.dart';

class ExamListScreen extends StatefulWidget {
  const ExamListScreen({super.key});
  @override
  State<ExamListScreen> createState() => _ExamListScreenState();
}

class _ExamListScreenState extends State<ExamListScreen> {
  late Future<List<Exam>> _future;

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  Future<List<Exam>> _load() async {
    final raw = await ApiClient().fetchExams();
    return raw.map((e) => Exam.fromJson(e as Map<String, dynamic>)).toList();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Available Exams')),
      body: SafeArea(
        child: FutureBuilder<List<Exam>>(
          future: _future,
          builder: (context, snap) {
            if (snap.connectionState != ConnectionState.done) {
              return const Center(child: CircularProgressIndicator());
            }
            if (snap.hasError) {
              return Padding(
                padding: const EdgeInsets.all(AppSpacing.md),
                child: ErrorBanner('Error: ${snap.error}'),
              );
            }
            final exams = snap.data ?? [];
            if (exams.isEmpty) {
              return const Center(child: Text('No exams available'));
            }
            return ListView.builder(
              padding: const EdgeInsets.symmetric(vertical: AppSpacing.sm),
              itemCount: exams.length,
              itemBuilder: (c, i) {
                final exam = exams[i];
                return Card(
                  child: InkWell(
                    borderRadius: BorderRadius.circular(10),
                    onTap: () => Navigator.of(context)
                        .pushNamed('/rules', arguments: exam),
                    child: Padding(
                      padding: const EdgeInsets.all(AppSpacing.md),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(exam.name, style: AppTextStyles.subtitle),
                          const SizedBox(height: AppSpacing.xs),
                          Wrap(
                            spacing: AppSpacing.sm,
                            runSpacing: AppSpacing.xs,
                            children: [
                              _chip(Icons.help_outline,
                                  '${exam.numberOfQuestions} Qs'),
                              _chip(Icons.layers, exam.setName),
                              if (exam.isVerified)
                                _chip(Icons.verified, 'Verified',
                                    color: Colors.green.shade600),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ),
                );
              },
            );
          },
        ),
      ),
    );
  }

  Widget _chip(IconData icon, String label, {Color? color}) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: (color ?? AppColors.primary).withOpacity(0.08),
        borderRadius: BorderRadius.circular(20),
        border:
            Border.all(color: (color ?? AppColors.primary).withOpacity(0.3)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 14, color: color ?? AppColors.primaryDark),
          const SizedBox(width: 4),
          Text(label, style: const TextStyle(fontSize: 12)),
        ],
      ),
    );
  }
}
