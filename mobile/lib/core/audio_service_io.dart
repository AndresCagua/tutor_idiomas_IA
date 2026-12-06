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
  Future<List<int>> stopRecording() async {
    final path = await _recorder.stop();
    final recordingPath = path ?? _path;
    _path = null;
    if (recordingPath == null) {
      throw StateError('No hay una grabación activa.');
    }
    final file = File(recordingPath);
    try {
      return await file.readAsBytes();
    } finally {
      if (await file.exists()) await file.delete();
    }
  }

  @override
  Future<void> play({required List<int> audio, required String contentType}) =>
      _player.play(BytesSource(Uint8List.fromList(audio)));

  @override
  Future<void> dispose() async {
    await _recorder.dispose();
    await _player.dispose();
  }
}
