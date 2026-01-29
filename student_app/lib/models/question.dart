class Question {
  final int id;
  final String section;
  final String text;
  final List<String> options;

  Question({
    required this.id,
    required this.section,
    required this.text,
    required this.options,
  });

  factory Question.fromJson(Map<String, dynamic> json) => Question(
        id: json['id'],
        section: json['section'],
        text: json['question_text'],
        options: (json['options'] as List<dynamic>)
            .map((e) => e.toString())
            .toList(),
      );
}
