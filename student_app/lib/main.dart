import 'package:flutter/material.dart';
import 'services/api_client.dart';
import 'services/connectivity_service.dart';
import 'screens/login_screen.dart';
import 'screens/exam_list_screen.dart';
import 'screens/rules_screen.dart';
import 'screens/question_screen.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await ApiClient().init();
  ConnectivityService().start();
  runApp(const StudentApp());
}

class StudentApp extends StatelessWidget {
  const StudentApp({super.key});

  @override
  Widget build(BuildContext context) {
    final baseTheme = ThemeData(
      colorScheme: ColorScheme.fromSeed(seedColor: Colors.indigo),
      useMaterial3: true,
    );
    return MaterialApp(
      title: 'Exam App',
      theme: baseTheme.copyWith(
        scaffoldBackgroundColor: const Color(0xFFF7F7F9),
        appBarTheme: const AppBarTheme(centerTitle: true, elevation: 0),
      ),
      initialRoute: '/',
      routes: {
        '/': (context) => const LoginScreen(),
        '/exams': (context) => const ExamListScreen(),
        '/rules': (context) => const RulesScreen(),
      },
      onGenerateRoute: (settings) {
        if (settings.name == '/question') {
          final args = settings.arguments as Map<String, dynamic>?;
          final exam = args?['exam'];
          final preloaded = args?['questions'];
          return MaterialPageRoute(
            builder: (_) =>
                QuestionScreen(exam: exam, preloadedQuestions: preloaded),
          );
        }
        return null;
      },
    );
  }
}
