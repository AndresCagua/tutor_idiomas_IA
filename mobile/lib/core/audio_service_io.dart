import 'dart:io';
import 'dart:typed_data';

import 'package:audioplayers/audioplayers.dart';
import 'package:path_provider/path_provider.dart';
import 'package:record/record.dart';

import 'audio_service_contract.dart';

class NativeVoiceAudioService implements VoiceAudioService {
  NativeVoiceAudioService();
  final AudioRecorder _recorder = AudioRecorder();
  final AudioPlayer _player = AudioPlayer();
  String? _path;

  @override
  Future<void> requestPermission() async {
    if (!await _recorder.hasPermission()) {
      throw StateError('No se concedió permiso para usar el micrófono.');
    }
  }

  @override
  Future<void> startRecording() async {
    await requestPermission();
    final directory = await getTemporaryDirectory();
    _path =
        '${directory.path}/tutor-voice-${DateTime.now().microsecondsSinceEpoch}.m4a';
    await _recorder.start(
      const RecordConfig(
        encoder: AudioEncoder.aacLc,
        numChannels: 1,
        sampleRate: 44100,
      ),
      path: _path!,
    );
  }

  @override
  Future<void> cancelRecording() async {
    final path = _path;
    await _recorder.cancel();
    _path = null;
    if (path != null) {
      final file = File(path);
      if (await file.exists()) await file.delete();
    }
  }

  @override
  Future<List<int>> stopRecording() async {
    final path = await _recorder.stop();
    final originalPath = _path;
    final candidatePaths = <String>[
      if (path != null) path,
      if (originalPath != null && originalPath != path) originalPath,
    ];
    _path = null;
    if (candidatePaths.isEmpty) {
      throw StateError('No hay una grabación activa.');
    }
    File? file;
    try {
      // Android puede devolver desde stop() una ruta distinta de la entregada
      // al iniciar, o terminar de materializar el M4A unos milisegundos tarde.
      for (var attempt = 0; attempt < 20 && file == null; attempt++) {
        for (final candidate in candidatePaths) {
          final candidateFile = File(candidate);
          if (await candidateFile.exists() &&
              await candidateFile.length() > 0) {
            file = candidateFile;
            break;
          }
        }
        if (file == null) {
          await Future<void>.delayed(const Duration(milliseconds: 100));
        }
      }
      if (file == null) {
        throw StateError('No se encontró el archivo temporal de grabación.');
      }
      return await file.readAsBytes();
    } finally {
      for (final candidate in candidatePaths) {
        final candidateFile = File(candidate);
        if (await candidateFile.exists()) await candidateFile.delete();
      }
    }
  }

  @override
  Future<void> play({required List<int> audio, required String contentType}) =>
      _player.play(BytesSource(Uint8List.fromList(audio)));

  @override
  Future<void> dispose() async {
    if (await _recorder.isRecording()) await cancelRecording();
    if (_path != null) {
      final file = File(_path!);
      if (await file.exists()) await file.delete();
      _path = null;
    }
    await _recorder.dispose();
    await _player.dispose();
  }
}
