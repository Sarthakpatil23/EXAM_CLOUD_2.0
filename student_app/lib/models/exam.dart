class Exam {
  final int id;
  final String name;
  final String setName;
  final int numberOfQuestions;
  final String? examDate; // ISO date
  final int? duration; // minutes
  final bool isVerified;

  Exam({
    required this.id,
    required this.name,
    required this.setName,
    required this.numberOfQuestions,
    required this.examDate,
    required this.duration,
    required this.isVerified,
  });

  factory Exam.fromJson(Map<String, dynamic> json) => Exam(
        id: json['id'],
        name: json['exam_name'],
        setName: json['set_name'],
        numberOfQuestions: json['number_of_questions'],
        examDate: json['exam_date'],
        duration: json['duration'],
        isVerified: json['is_verified'] ?? false,
      );
}
