import 'audio_service_contract.dart';
import 'audio_service_io.dart' if (dart.library.html) 'audio_service_web.dart'
    as platform;

export 'audio_service_contract.dart';

VoiceAudioService createVoiceAudioService() =>
    platform.NativeVoiceAudioService();

class UnavailableVoiceAudioService implements VoiceAudioService {
  const UnavailableVoiceAudioService();
  static const message =
      'La grabación de voz requiere configurar un plugin de audio y las plataformas nativas Android/iOS.';

  @override
  Future<void> requestPermission() => _unavailable();
  @override
  Future<void> startRecording() => _unavailable();
  @override
  Future<List<int>> stopRecording() => _unavailable();
  @override
  Future<void> cancelRecording() => _unavailable();
  @override
  Future<void> play({required List<int> audio, required String contentType}) =>
      _unavailable();
  @override
  Future<void> dispose() async {}

  Future<T> _unavailable<T>() => Future<T>.error(StateError(message));
}
