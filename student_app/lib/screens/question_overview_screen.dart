import 'package:flutter/material.dart';
import '../ui/styles.dart';

class QuestionOverviewScreen extends StatelessWidget {
  final int total;
  final Set<int> visited;
  final Map<int, String> answers;
  final List<int> questionIds;

  const QuestionOverviewScreen({
    super.key,
    required this.total,
    required this.visited,
    required this.answers,
    required this.questionIds,
  });

  @override
  Widget build(BuildContext context) {
    final answeredCount = answers.length;
    final visitedUnanswered = visited.difference(answers.keys.toSet()).length;
    final unvisitedCount = total - visited.length;

    return Scaffold(
      appBar: AppBar(title: const Text('Question Overview')),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.lg),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  _countChip('Answered', answeredCount, AppColors.success),
                  _countChip('Visited', visitedUnanswered, AppColors.warning),
                  _countChip(
                    'Unvisited',
                    unvisitedCount,
                    AppColors.errorBorder,
                  ),
                ],
              ),
              const SizedBox(height: AppSpacing.lg),
              Expanded(
                child: GridView.builder(
                  gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                    crossAxisCount: 5,
                    mainAxisSpacing: 8,
                    crossAxisSpacing: 8,
                    childAspectRatio: 1.2,
                  ),
                  itemCount: total,
                  itemBuilder: (context, index) {
                    final qid = questionIds[index];
                    final isVisited = visited.contains(qid);
                    final isAnswered = answers.containsKey(qid);
                    Color bg;
                    Color fg;
                    if (isAnswered) {
                      bg = AppColors.success.withOpacity(0.15);
                      fg = AppColors.success;
                    } else if (isVisited) {
                      bg = AppColors.warning.withOpacity(0.15);
                      fg = AppColors.warning;
                    } else {
                      bg = AppColors.errorBg;
                      fg = AppColors.errorBorder;
                    }

                    return InkWell(
                      onTap: () => Navigator.pop(context, index),
                      child: Container(
                        decoration: BoxDecoration(
                          color: bg,
                          borderRadius: BorderRadius.circular(10),
                          border: Border.all(color: fg.withOpacity(0.6)),
                        ),
                        alignment: Alignment.center,
                        child: Text(
                          '${index + 1}',
                          style: AppTextStyles.subtitle.copyWith(color: fg),
                        ),
                      ),
                    );
                  },
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _countChip(String label, int count, Color color) {
    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpacing.md,
        vertical: AppSpacing.sm,
      ),
      decoration: BoxDecoration(
        color: color.withOpacity(0.12),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: color.withOpacity(0.5)),
      ),
      child: Row(
        children: [
          Container(
            width: 8,
            height: 8,
            decoration: BoxDecoration(color: color, shape: BoxShape.circle),
          ),
          const SizedBox(width: 8),
          Text(
            '$label: $count',
            style: AppTextStyles.body.copyWith(color: color),
          ),
        ],
      ),
    );
  }
}
