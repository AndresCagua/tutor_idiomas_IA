import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';

import 'core/api_client.dart';
import 'core/audio_service.dart';
import 'core/config.dart';
import 'core/models.dart';

void main() {
  final config = AppConfig.fromEnvironment();
  runApp(AppBootstrap(config: config));
}

class AppBootstrap extends StatefulWidget {
  const AppBootstrap({super.key, required this.config});
  final AppConfig config;
  @override
  State<AppBootstrap> createState() => _AppBootstrapState();
}

class _AppBootstrapState extends State<AppBootstrap> {
  late String token = widget.config.token;

  ApiClient get _api => ApiClient(
      baseUrl: widget.config.baseUrl,
      token: token,
      allowInsecureLanHttp: widget.config.allowInsecureLanHttp);

  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'Tutor de inglés',
        theme: ThemeData(colorSchemeSeed: Colors.indigo, useMaterial3: true),
        home: token.isEmpty
            ? TokenPage(
                config: widget.config,
                onAuthenticated: (value) => setState(() => token = value))
            : HomePage(api: _api),
      );
}

class TokenPage extends StatefulWidget {
  const TokenPage(
      {super.key, required this.config, required this.onAuthenticated});
  final AppConfig config;
  final ValueChanged<String> onAuthenticated;
  @override
  State<TokenPage> createState() => _TokenPageState();
}

class _TokenPageState extends State<TokenPage> {
  final token = TextEditingController();
  String? error;
  @override
  Widget build(BuildContext context) => Scaffold(
      appBar: AppBar(title: const Text('Tutor de inglés')),
      body: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
            const Text(
                'Introduce tu token de acceso. Se mantendrá solo en memoria.'),
            TextField(
                controller: token,
                obscureText: true,
                decoration:
                    InputDecoration(labelText: 'Token', errorText: error)),
            const SizedBox(height: 12),
            FilledButton(
                onPressed: () {
                  if (token.text.trim().isEmpty) {
                    setState(() => error = 'El token es obligatorio.');
                    return;
                  }
                  try {
                    ApiClient(
                        baseUrl: widget.config.baseUrl,
                        token: token.text.trim(),
                        allowInsecureLanHttp:
                            widget.config.allowInsecureLanHttp);
                    widget.onAuthenticated(token.text.trim());
                  } catch (e) {
                    setState(() => error = e.toString());
                  }
                },
                child: const Text('Continuar')),
          ])));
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
  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  late Future<List<SessionSummary>> _sessions;
  @override
  void initState() {
    super.initState();
    _reload();
  }

  void _reload() {
    _sessions = widget.api.listSessions();
  }

  Future<void> _openSession(SessionSummary item) async {
    try {
      final session = await widget.api.getSession(item.id);
      if (mounted) {
        await Navigator.push<void>(
            context,
            MaterialPageRoute<void>(
                builder: (_) =>
                    ConversationPage(api: widget.api, session: session)));
      }
    } catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text(error.toString()),
            action: SnackBarAction(
                label: 'Retry', onPressed: () => _openSession(item))));
      }
    }
  }

  Future<void> _create() async {
    final session = await showDialog<Session>(
      context: context,
      builder: (_) => CreateSessionDialog(api: widget.api),
    );
    if (session != null && mounted) {
      await Navigator.push<void>(
          context,
          MaterialPageRoute<void>(
              builder: (_) =>
                  ConversationPage(api: widget.api, session: session)));
      if (mounted) setState(_reload);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('English practice'), actions: [
          IconButton(
              onPressed: () => setState(_reload),
              icon: const Icon(Icons.refresh))
        ]),
        floatingActionButton: FloatingActionButton.extended(
            onPressed: _create,
            label: const Text('New session'),
            icon: const Icon(Icons.add)),
        body: FutureBuilder<List<SessionSummary>>(
          future: _sessions,
          builder: (context, snapshot) {
            if (snapshot.connectionState == ConnectionState.waiting) {
              return const Center(child: CircularProgressIndicator());
            }
            if (snapshot.hasError) {
              return ErrorMessage(
                  message: snapshot.error.toString(),
                  onRetry: () => setState(_reload));
            }
            final data = snapshot.data ?? <SessionSummary>[];
            if (data.isEmpty) {
              return const Center(
                  child: Text('No sessions yet. Start a practice session.'));
            }
            return ListView(
                children: data
                    .map((item) => ListTile(
                        title: Text(goalLabel(item.goal)),
                        subtitle: Text(
                            'Level ${item.level} · ${formatSessionDate(item.createdAt)}'),
                        trailing: const Icon(Icons.chevron_right),
                        onTap: () => _openSession(item)))
                    .toList());
          },
        ),
      );
}

class CreateSessionDialog extends StatefulWidget {
  const CreateSessionDialog({super.key, required this.api});
  final ApiClient api;
  @override
  State<CreateSessionDialog> createState() => _CreateSessionDialogState();
}

class _CreateSessionDialogState extends State<CreateSessionDialog> {
  PracticeGoal goal = PracticeGoal.conversation;
  final level = TextEditingController(text: 'B1');
  bool loading = false;
  @override
  Widget build(BuildContext context) => AlertDialog(
        title: const Text('New English session'),
        content: Column(mainAxisSize: MainAxisSize.min, children: [
          DropdownButtonFormField<PracticeGoal>(
              initialValue: goal,
              items: PracticeGoal.values
                  .map((g) =>
                      DropdownMenuItem(value: g, child: Text(goalLabel(g))))
                  .toList(),
              onChanged: (value) {
                if (value != null) setState(() => goal = value);
              },
              decoration: const InputDecoration(labelText: 'Goal')),
          TextField(
              controller: level,
              decoration: const InputDecoration(labelText: 'Level')),
        ]),
        actions: [
          TextButton(
              onPressed: loading ? null : () => Navigator.pop(context),
              child: const Text('Cancel')),
          FilledButton(
              onPressed: loading
                  ? null
                  : () async {
                      setState(() => loading = true);
                      try {
                        final session =
                            await widget.api.createSession(goal, level.text);
                        if (context.mounted) Navigator.pop(context, session);
                      } catch (error) {
                        if (context.mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                              SnackBar(content: Text(error.toString())));
                          setState(() => loading = false);
                        }
                      }
                    },
              child: const Text('Create')),
        ],
      );
}

class ConversationPage extends StatefulWidget {
  const ConversationPage({super.key, required this.api, required this.session});
  final ApiClient api;
  final Session session;
  @override
  State<ConversationPage> createState() => _ConversationPageState();
}

class _ConversationPageState extends State<ConversationPage> {
  late Session session;
  final input = TextEditingController();
  bool sending = false;
  int _sessionGeneration = 0;
  late final VoiceAudioService audioService;
  @override
  void initState() {
    super.initState();
    session = widget.session;
    audioService = createVoiceAudioService();
  }

  @override
  void dispose() {
    audioService.dispose();
    input.dispose();
    super.dispose();
  }

  Future<void> _send() async {
    if (sending) return;
    final draft = input.text.trim();
    if (draft.isEmpty) return;
    final requestGeneration = ++_sessionGeneration;
    setState(() => sending = true);
    try {
      final next = await widget.api.sendMessage(session.id, draft);
      if (mounted) {
        if (input.text.trim() == draft) input.clear();
        if (requestGeneration == _sessionGeneration) {
          setState(() => session = next);
        }
      }
    } catch (error) {
      if (mounted) {
        // El backend puede haber persistido el mensaje antes de perder la respuesta.
        // Reconciliar evita que Retry envíe el mismo borrador dos veces.
        try {
          final reconciled = await widget.api.getSession(session.id);
          final persisted = reconciled.messages.any((message) =>
              message.role == 'student' && message.content == draft);
          if (persisted && requestGeneration == _sessionGeneration) {
            if (input.text.trim() == draft) input.clear();
            setState(() => session = reconciled);
            return;
          }
        } catch (_) {
          // Conservamos el error original y dejamos disponible el reintento.
        }
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text(error.toString()),
            action: SnackBarAction(label: 'Retry', onPressed: _send)));
      }
    } finally {
      if (mounted) setState(() => sending = false);
    }
  }

  Future<void> _correct() async {
    try {
      final result = await widget.api.correctLastMessage(session.id);
      if (mounted) {
        showDialog<void>(
            context: context,
            builder: (_) =>
                AlertDialog(
                    title: const Text('Correction'),
                    content:
                        Text('${result.corrected}\n\n${result.explanation}'),
                    actions: [
                      TextButton(
                          onPressed: () => Navigator.pop(context),
                          child: const Text('Close'))
                    ]));
      }
    } catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(error.toString())));
      }
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(
            title: Text('${goalLabel(session.goal)} · ${session.level}'),
            actions: [
              IconButton(
                  onPressed: _correct,
                  icon: const Icon(Icons.spellcheck),
                  tooltip: 'Correct last message'),
              IconButton(
                  onPressed: () => Navigator.push<void>(
                      context,
                      MaterialPageRoute<void>(
                          builder: (_) => ExercisePage(
                              api: widget.api, level: session.level))),
                  icon: const Icon(Icons.school),
                  tooltip: 'Practice exercises')
            ]),
        body: Column(children: [
          Expanded(
              child: ListView(
                  padding: const EdgeInsets.all(12),
                  children: session.messages
                      .map((message) => Align(
                          alignment: message.role == 'student'
                              ? Alignment.centerRight
                              : Alignment.centerLeft,
                          child: Card(
                              color: message.role == 'student'
                                  ? Theme.of(context)
                                      .colorScheme
                                      .primaryContainer
                                  : null,
                              child: Padding(
                                  padding: const EdgeInsets.all(12),
                                  child: Text(message.content)))))
                      .toList())),
          VoiceTurnPanel(
              api: widget.api,
              sessionId: session.id,
              audioService: audioService,
              getSessionGeneration: () => _sessionGeneration,
              onSessionUpdated: (updated, requestGeneration) {
                if (mounted && requestGeneration == _sessionGeneration) {
                  setState(() {
                    session = updated;
                    _sessionGeneration += 1;
                  });
                }
              }),
          Padding(
              padding: const EdgeInsets.all(8),
              child: Row(children: [
                Expanded(
                    child: TextField(
                        controller: input,
                        textInputAction: TextInputAction.send,
                        onSubmitted: (_) => _send(),
                        decoration: const InputDecoration(
                            hintText: 'Write in English...'))),
                IconButton(
                    onPressed: sending ? null : _send,
                    icon: sending
                        ? const CircularProgressIndicator()
                        : const Icon(Icons.send))
              ]))
        ]),
      );
}

class VoiceTurnPanel extends StatefulWidget {
  const VoiceTurnPanel(
      {super.key,
      required this.api,
      required this.sessionId,
      required this.audioService,
      required this.getSessionGeneration,
      required this.onSessionUpdated});
  final ApiClient api;
  final String sessionId;
  final VoiceAudioService audioService;
  final int Function() getSessionGeneration;
  final void Function(Session, int) onSessionUpdated;
  @override
  State<VoiceTurnPanel> createState() => _VoiceTurnPanelState();
}

class _VoiceTurnPanelState extends State<VoiceTurnPanel> {
  bool recording = false;
  bool sending = false;
  bool _starting = false;
  bool _stopRequested = false;
  bool _disposed = false;
  Timer? _recordingDeadline;
  VoiceTurn? result;

  Future<void> _start() async {
    if (recording || sending || _starting) return;
    _starting = true;
    _stopRequested = false;
    try {
      await widget.audioService.requestPermission();
      await widget.audioService.startRecording();
      if (!mounted || _disposed) {
        _starting = false;
        try {
          await widget.audioService.stopRecording();
        } catch (_) {}
        return;
      }
      setState(() => recording = true);
      _recordingDeadline?.cancel();
      _recordingDeadline = Timer(const Duration(seconds: 60), _stop);
      final shouldStop = _stopRequested;
      _starting = false;
      if (shouldStop) {
        await _stop();
      }
    } catch (error) {
      _starting = false;
      if (mounted) _showError(error);
    }
  }

  Future<void> _stop() async {
    if (_starting) {
      _stopRequested = true;
      return;
    }
    if (!recording) return;
    _recordingDeadline?.cancel();
    _recordingDeadline = null;
    final requestGeneration = widget.getSessionGeneration();
    setState(() {
      recording = false;
      sending = true;
    });
    try {
      final audio = await widget.audioService.stopRecording();
      final voice = await widget.api.uploadVoiceTurn(widget.sessionId,
          audio: audio, filename: 'voice-turn.m4a', contentType: 'audio/m4a');
      if (!mounted) return;
      setState(() {
        result = voice;
        sending = false;
      });
      try {
        final refreshed = await widget.api.getSession(widget.sessionId);
        if (mounted) widget.onSessionUpdated(refreshed, requestGeneration);
      } catch (_) {
        // The voice result remains useful even if refreshing the transcript fails.
      }
      if (voice.audioBase64 != null && voice.audioContentType != null) {
        try {
          await widget.audioService.play(
              audio: base64Decode(voice.audioBase64!),
              contentType: voice.audioContentType!);
        } catch (error) {
          if (mounted) _showError(error);
        }
      }
    } catch (error) {
      if (mounted) {
        setState(() => sending = false);
        _showError(error);
      }
    }
  }

  void _showError(Object error) => ScaffoldMessenger.of(context)
      .showSnackBar(SnackBar(content: Text(error.toString())));

  @override
  void dispose() {
    _disposed = true;
    _recordingDeadline?.cancel();
    _recordingDeadline = null;
    if (recording || _starting) {
      unawaited(widget.audioService.cancelRecording().catchError((_) {}));
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Card(
      margin: const EdgeInsets.fromLTRB(8, 4, 8, 0),
      child: Padding(
          padding: const EdgeInsets.all(8),
          child:
              Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            GestureDetector(
                onLongPressStart: sending ? null : (_) => _start(),
                onLongPressEnd: sending ? null : (_) => _stop(),
                child: Semantics(
                    button: true,
                    label: 'Mantén pulsado para hablar y suelta para enviar',
                    child: Container(
                        padding: const EdgeInsets.symmetric(vertical: 14),
                        decoration: BoxDecoration(
                            color: sending
                                ? Theme.of(context).disabledColor
                                : Theme.of(context).colorScheme.primary,
                            borderRadius: BorderRadius.circular(24)),
                        child: Row(
                            mainAxisAlignment: MainAxisAlignment.center,
                            children: [
                              Icon(recording ? Icons.mic : Icons.mic_none,
                                  color: Colors.white),
                              const SizedBox(width: 8),
                              Text(
                                  recording
                                      ? 'Suelta para enviar'
                                      : sending
                                          ? 'Analizando tu voz…'
                                          : 'Mantén para hablar',
                                  style: const TextStyle(color: Colors.white)),
                            ])))),
            if (result != null)
              ConstrainedBox(
                  constraints: const BoxConstraints(maxHeight: 220),
                  child: SingleChildScrollView(
                      child: Column(children: [
                    if (result!.exercise != null) ...[
                      const SizedBox(height: 8),
                      Text('Ejercicio: ${result!.exercise!.objective}'),
                      Text(result!.exercise!.expectedText),
                      Text('Siguiente paso: ${result!.exercise!.nextStep}'),
                    ],
                    const SizedBox(height: 8),
                    Text('Transcripción: ${result!.transcript}'),
                    Text('Feedback: ${result!.fluencyFeedback}'),
                    Text('Tutor: ${result!.tutorText}'),
                    if (result!.audioBase64 != null &&
                        result!.audioContentType != null)
                      OutlinedButton.icon(
                          onPressed: () => widget.audioService.play(
                              audio: base64Decode(result!.audioBase64!),
                              contentType: result!.audioContentType!),
                          icon: const Icon(Icons.volume_up),
                          label: const Text('Escuchar feedback hablado')),
                  ]))),
          ])));
}

class ExercisePage extends StatefulWidget {
  const ExercisePage({super.key, required this.api, required this.level});
  final ApiClient api;
  final String level;
  @override
  State<ExercisePage> createState() => _ExercisePageState();
}

class _ExercisePageState extends State<ExercisePage> {
  Exercise? exercise;
  Evaluation? result;
  final answer = TextEditingController();
  bool loading = false;
  bool evaluating = false;
  int _requestGeneration = 0;
  Future<void> _newExercise(ExerciseType type) async {
    final generation = ++_requestGeneration;
    setState(() {
      loading = true;
      result = null;
      exercise = null;
      answer.clear();
    });
    try {
      final value = await widget.api.generateExercise(type, widget.level);
      if (mounted && generation == _requestGeneration) {
        setState(() => exercise = value);
      }
    } catch (error) {
      if (mounted && generation == _requestGeneration) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text(error.toString()),
            action: SnackBarAction(
                label: 'Retry', onPressed: () => _newExercise(type))));
      }
    } finally {
      if (mounted && generation == _requestGeneration) {
        setState(() => loading = false);
      }
    }
  }

  Future<void> _evaluate() async {
    if (evaluating || exercise == null) return;
    if (answer.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
          content: Text('Escribe una respuesta antes de evaluarla.')));
      return;
    }
    final current = exercise!;
    setState(() => evaluating = true);
    try {
      final value =
          await widget.api.evaluateExercise(current.id, answer.text.trim());
      if (mounted && exercise?.id == current.id) setState(() => result = value);
    } catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text(error.toString()),
            action: SnackBarAction(label: 'Retry', onPressed: _evaluate)));
      }
    } finally {
      if (mounted) setState(() => evaluating = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
      appBar: AppBar(title: const Text('Practice exercises')),
      body: Padding(
          padding: const EdgeInsets.all(16),
          child:
              Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Wrap(spacing: 8, children: [
              FilledButton(
                  onPressed: loading
                      ? null
                      : () => _newExercise(ExerciseType.vocabulary),
                  child: const Text('Vocabulary')),
              OutlinedButton(
                  onPressed:
                      loading ? null : () => _newExercise(ExerciseType.grammar),
                  child: const Text('Grammar'))
            ]),
            const SizedBox(height: 24),
            if (loading) const Center(child: CircularProgressIndicator()),
            if (exercise != null) ...[
              Text(exercise!.question,
                  style: Theme.of(context).textTheme.titleLarge),
              TextField(
                  controller: answer,
                  enabled: !evaluating,
                  onChanged: (_) {
                    if (result != null) setState(() => result = null);
                  },
                  decoration: const InputDecoration(labelText: 'Your answer')),
              const SizedBox(height: 12),
              FilledButton(
                  onPressed: evaluating ? null : _evaluate,
                  child: evaluating
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator())
                      : const Text('Check answer')),
            ],
            if (result != null)
              Card(
                  child: Padding(
                      padding: const EdgeInsets.all(12),
                      child: Text(
                          '${result!.isCorrect ? 'Correct!' : 'Keep practicing.'}\n${result!.feedback}'))),
          ])));
}

String formatSessionDate(DateTime value) =>
    '${value.day.toString().padLeft(2, '0')}/${value.month.toString().padLeft(2, '0')}/${value.year}';

String goalLabel(PracticeGoal goal) => switch (goal) {
      PracticeGoal.conversation => 'Conversation',
      PracticeGoal.technicalInterview => 'Technical interview',
      PracticeGoal.grammar => 'Grammar',
      PracticeGoal.vocabulary => 'Vocabulary'
    };

class ErrorMessage extends StatelessWidget {
  const ErrorMessage({super.key, required this.message, required this.onRetry});
  final String message;
  final VoidCallback onRetry;
  @override
  Widget build(BuildContext context) => Center(
          child: Column(mainAxisSize: MainAxisSize.min, children: [
        const Text('Could not load sessions.'),
        Text(message),
        const SizedBox(height: 8),
        OutlinedButton(onPressed: onRetry, child: const Text('Retry'))
      ]));
}
