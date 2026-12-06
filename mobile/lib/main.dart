import 'package:flutter/material.dart';

import 'core/api_client.dart';
import 'core/config.dart';
import 'core/models.dart';

void main() {
  final config = AppConfig.fromEnvironment();
  runApp(TutorApp(api: ApiClient(baseUrl: config.baseUrl, token: config.token)));
}

class TutorApp extends StatelessWidget {
  const TutorApp({super.key, required this.api});
  final ApiClient api;
  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'Tutor de inglés',
        theme: ThemeData(colorSchemeSeed: Colors.indigo, useMaterial3: true),
        home: HomePage(api: api),
      );
}

class HomePage extends StatefulWidget {
  const HomePage({super.key, required this.api});
  final ApiClient api;
  @override State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  late Future<List<SessionSummary>> _sessions;
  @override void initState() { super.initState(); _reload(); }
  void _reload() { _sessions = widget.api.listSessions(); }

  Future<void> _create() async {
    final session = await showDialog<Session>(
      context: context,
      builder: (_) => CreateSessionDialog(api: widget.api),
    );
    if (session != null && mounted) {
      await Navigator.push<void>(context, MaterialPageRoute<void>(builder: (_) => ConversationPage(api: widget.api, session: session)));
      if (mounted) setState(_reload);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('English practice'), actions: [IconButton(onPressed: () => setState(_reload), icon: const Icon(Icons.refresh))]),
        floatingActionButton: FloatingActionButton.extended(onPressed: _create, label: const Text('New session'), icon: const Icon(Icons.add)),
        body: FutureBuilder<List<SessionSummary>>(
          future: _sessions,
          builder: (context, snapshot) {
            if (snapshot.connectionState == ConnectionState.waiting) return const Center(child: CircularProgressIndicator());
            if (snapshot.hasError) return ErrorMessage(message: snapshot.error.toString(), onRetry: () => setState(_reload));
            final data = snapshot.data ?? <SessionSummary>[];
            if (data.isEmpty) return const Center(child: Text('No sessions yet. Start a practice session.'));
            return ListView(children: data.map((item) => ListTile(title: Text(goalLabel(item.goal)), subtitle: Text('Level ${item.level}'), trailing: const Icon(Icons.chevron_right), onTap: () async {
              final session = await widget.api.getSession(item.id);
              if (context.mounted) await Navigator.push<void>(context, MaterialPageRoute<void>(builder: (_) => ConversationPage(api: widget.api, session: session)));
            })).toList());
          },
        ),
      );
}

class CreateSessionDialog extends StatefulWidget {
  const CreateSessionDialog({super.key, required this.api});
  final ApiClient api;
  @override State<CreateSessionDialog> createState() => _CreateSessionDialogState();
}
class _CreateSessionDialogState extends State<CreateSessionDialog> {
  PracticeGoal goal = PracticeGoal.conversation;
  final level = TextEditingController(text: 'B1');
  bool loading = false;
  @override
  Widget build(BuildContext context) => AlertDialog(
        title: const Text('New English session'),
        content: Column(mainAxisSize: MainAxisSize.min, children: [
          DropdownButtonFormField<PracticeGoal>(initialValue: goal, items: PracticeGoal.values.map((g) => DropdownMenuItem(value: g, child: Text(goalLabel(g)))).toList(), onChanged: (value) { if (value != null) setState(() => goal = value); }, decoration: const InputDecoration(labelText: 'Goal')),
          TextField(controller: level, decoration: const InputDecoration(labelText: 'Level')),
        ]),
        actions: [
          TextButton(onPressed: loading ? null : () => Navigator.pop(context), child: const Text('Cancel')),
          FilledButton(onPressed: loading ? null : () async {
            setState(() => loading = true);
            try { final session = await widget.api.createSession(goal, level.text); if (context.mounted) Navigator.pop(context, session); }
            catch (error) { if (context.mounted) { ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.toString()))); setState(() => loading = false); } }
          }, child: const Text('Create')),
        ],
      );
}

class ConversationPage extends StatefulWidget {
  const ConversationPage({super.key, required this.api, required this.session});
  final ApiClient api;
  final Session session;
  @override State<ConversationPage> createState() => _ConversationPageState();
}
class _ConversationPageState extends State<ConversationPage> {
  late Session session;
  final input = TextEditingController();
  bool sending = false;
  @override void initState() { super.initState(); session = widget.session; }
  Future<void> _send() async {
    if (input.text.trim().isEmpty) return;
    setState(() => sending = true);
    try { final next = await widget.api.sendMessage(session.id, input.text.trim()); input.clear(); if (mounted) setState(() => session = next); }
    catch (error) { if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.toString()))); }
    finally { if (mounted) setState(() => sending = false); }
  }
  Future<void> _correct() async {
    try { final result = await widget.api.correctLastMessage(session.id); if (mounted) showDialog<void>(context: context, builder: (_) => AlertDialog(title: const Text('Correction'), content: Text('${result.corrected}\n\n${result.explanation}'), actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('Close'))])); }
    catch (error) { if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.toString()))); }
  }
  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: Text('${goalLabel(session.goal)} · ${session.level}'), actions: [IconButton(onPressed: _correct, icon: const Icon(Icons.spellcheck), tooltip: 'Correct last message'), IconButton(onPressed: () => Navigator.push<void>(context, MaterialPageRoute<void>(builder: (_) => ExercisePage(api: widget.api, level: session.level))), icon: const Icon(Icons.school), tooltip: 'Practice exercises')]),
        body: Column(children: [
          Expanded(child: ListView(padding: const EdgeInsets.all(12), children: session.messages.map((message) => Align(alignment: message.role == 'student' ? Alignment.centerRight : Alignment.centerLeft, child: Card(color: message.role == 'student' ? Theme.of(context).colorScheme.primaryContainer : null, child: Padding(padding: const EdgeInsets.all(12), child: Text(message.content))))).toList())),
          Padding(padding: const EdgeInsets.all(8), child: Row(children: [Expanded(child: TextField(controller: input, textInputAction: TextInputAction.send, onSubmitted: (_) => _send(), decoration: const InputDecoration(hintText: 'Write in English...'))), IconButton(onPressed: sending ? null : _send, icon: sending ? const CircularProgressIndicator() : const Icon(Icons.send))]))
        ]),
      );
}

class ExercisePage extends StatefulWidget {
  const ExercisePage({super.key, required this.api, required this.level});
  final ApiClient api;
  final String level;
  @override State<ExercisePage> createState() => _ExercisePageState();
}
class _ExercisePageState extends State<ExercisePage> {
  Exercise? exercise;
  Evaluation? result;
  final answer = TextEditingController();
  bool loading = false;
  Future<void> _newExercise(ExerciseType type) async {
    setState(() { loading = true; result = null; });
    try { final value = await widget.api.generateExercise(type, widget.level); if (mounted) setState(() => exercise = value); }
    catch (error) { if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.toString()))); }
    finally { if (mounted) setState(() => loading = false); }
  }
  @override
  Widget build(BuildContext context) => Scaffold(appBar: AppBar(title: const Text('Practice exercises')), body: Padding(padding: const EdgeInsets.all(16), child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
    Wrap(spacing: 8, children: [FilledButton(onPressed: loading ? null : () => _newExercise(ExerciseType.vocabulary), child: const Text('Vocabulary')), OutlinedButton(onPressed: loading ? null : () => _newExercise(ExerciseType.grammar), child: const Text('Grammar'))]),
    const SizedBox(height: 24), if (loading) const Center(child: CircularProgressIndicator()), if (exercise != null) ...[
      Text(exercise!.question, style: Theme.of(context).textTheme.titleLarge), TextField(controller: answer, decoration: const InputDecoration(labelText: 'Your answer')), const SizedBox(height: 12), FilledButton(onPressed: () async { final value = await widget.api.evaluateExercise(exercise!.id, answer.text); if (mounted) setState(() => result = value); }, child: const Text('Check answer')),
    ], if (result != null) Card(child: Padding(padding: const EdgeInsets.all(12), child: Text('${result!.isCorrect ? 'Correct!' : 'Keep practicing.'}\n${result!.feedback}'))),
  ])));
}

String goalLabel(PracticeGoal goal) => switch (goal) { PracticeGoal.conversation => 'Conversation', PracticeGoal.technicalInterview => 'Technical interview', PracticeGoal.grammar => 'Grammar', PracticeGoal.vocabulary => 'Vocabulary' };
class ErrorMessage extends StatelessWidget { const ErrorMessage({super.key, required this.message, required this.onRetry}); final String message; final VoidCallback onRetry; @override Widget build(BuildContext context) => Center(child: Column(mainAxisSize: MainAxisSize.min, children: [const Text('Could not load sessions.'), Text(message), const SizedBox(height: 8), OutlinedButton(onPressed: onRetry, child: const Text('Retry'))])); }
