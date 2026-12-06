abstract interface class VoiceAudioService {
  Future<void> requestPermission();
  Future<void> startRecording();
  Future<List<int>> stopRecording();
  Future<void> play({required List<int> audio, required String contentType});
  Future<void> dispose();
}
