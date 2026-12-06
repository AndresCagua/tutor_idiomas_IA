enum PracticeGoal { conversation, technicalInterview, grammar, vocabulary }

enum ExerciseType { vocabulary, grammar }

PracticeGoal goalFromJson(String value) => PracticeGoal.values.firstWhere(
      (item) =>
          item.name == value ||
          (item == PracticeGoal.technicalInterview &&
              value == 'technical_interview'),
      orElse: () => PracticeGoal.conversation,
    );

String goalToJson(PracticeGoal goal) =>
    goal == PracticeGoal.technicalInterview ? 'technical_interview' : goal.name;

class Message {
  const Message(
      {required this.id,
      required this.role,
      required this.content,
      required this.createdAt});
  factory Message.fromJson(Map<String, dynamic> json) => Message(
        id: json['id'] as String,
        role: json['role'] as String,
        content: json['content'] as String,
        createdAt: DateTime.parse(json['created_at'] as String),
      );
  final String id;
  final String role;
  final String content;
  final DateTime createdAt;
}

class SessionSummary {
  const SessionSummary(
      {required this.id,
      required this.goal,
      required this.level,
      required this.createdAt});
  factory SessionSummary.fromJson(Map<String, dynamic> json) => SessionSummary(
        id: json['id'] as String,
        goal: goalFromJson(json['goal'] as String),
        level: json['level'] as String,
        createdAt: DateTime.parse(json['created_at'] as String),
      );
  final String id;
  final PracticeGoal goal;
  final String level;
  final DateTime createdAt;
}

class Session extends SessionSummary {
  const Session(
      {required super.id,
      required super.goal,
      required super.level,
      required super.createdAt,
      required this.messages});
  factory Session.fromJson(Map<String, dynamic> json) => Session(
        id: json['id'] as String,
        goal: goalFromJson(json['goal'] as String),
        level: json['level'] as String,
        createdAt: DateTime.parse(json['created_at'] as String),
        messages: (json['messages'] as List<dynamic>)
            .map((item) => Message.fromJson(item as Map<String, dynamic>))
            .toList(),
      );
  final List<Message> messages;
}

class Correction {
  const Correction(
      {required this.original,
      required this.corrected,
      required this.explanation});
  factory Correction.fromJson(Map<String, dynamic> json) => Correction(
      original: json['original'] as String,
      corrected: json['corrected'] as String,
      explanation: json['explanation'] as String);
  final String original;
  final String corrected;
  final String explanation;
}

class Exercise {
  const Exercise(
      {required this.id,
      required this.type,
      required this.level,
      required this.question,
      required this.explanation});
  factory Exercise.fromJson(Map<String, dynamic> json) => Exercise(
      id: json['id'] as String,
      type: json['type'] as String,
      level: json['level'] as String,
      question: json['question'] as String,
      explanation: json['explanation'] as String);
  final String id;
  final String type;
  final String level;
  final String question;
  final String explanation;
}

class VoiceTurn {
  const VoiceTurn(
      {required this.transcript,
      required this.fluencyFeedback,
      required this.tutorText,
      this.audioBase64,
      this.audioContentType});
  factory VoiceTurn.fromJson(Map<String, dynamic> json) => VoiceTurn(
      transcript: json['transcript'] as String,
      fluencyFeedback: json['fluency_feedback'] as String,
      tutorText: json['tutor_text'] as String,
      audioBase64: json['audio'] as String?,
      audioContentType: json['content_type'] as String?);
  final String transcript;
  final String fluencyFeedback;
  final String tutorText;
  final String? audioBase64;
  final String? audioContentType;
}

class Evaluation {
  const Evaluation(
      {required this.isCorrect, required this.feedback, this.correctedAnswer});
  factory Evaluation.fromJson(Map<String, dynamic> json) => Evaluation(
      isCorrect: json['is_correct'] as bool,
      feedback: json['feedback'] as String,
      correctedAnswer: json['corrected_answer'] as String?);
  final bool isCorrect;
  final String feedback;
  final String? correctedAnswer;
}
