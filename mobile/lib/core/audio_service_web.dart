import 'audio_service_contract.dart';

class NativeVoiceAudioService implements VoiceAudioService {
  const NativeVoiceAudioService();
  @override
  Future<void> requestPermission() => _unsupported();
  @override
  Future<void> startRecording() => _unsupported();
  @override
  Future<List<int>> stopRecording() => _unsupported();
  @override
  Future<void> cancelRecording() => _unsupported();
  @override
  Future<void> play({required List<int> audio, required String contentType}) =>
      _unsupported();
  @override
  Future<void> dispose() async {}

  Future<T> _unsupported<T>() => Future<T>.error(StateError(
      'La grabación de voz nativa no está disponible en esta plataforma.'));
}
