import { describe, expect, it, vi } from 'vitest';
import { createApi } from '../src/lib/api';

describe('cliente HTTP tipado', () => {
  it('verifica la instancia antes de enviar token, normaliza la URL y decodifica sesiones', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(new Response(JSON.stringify({ status: 'ok' }), {
        status: 200,
        headers: { 'X-Backend-Instance': 'run-1' },
      }))
      .mockResolvedValueOnce(new Response(JSON.stringify([]), { status: 200 }));
    const api = createApi({ baseUrl: 'http://api.test/', token: 'local-token' });

    await api.listSessions();

    expect(fetchMock).toHaveBeenNthCalledWith(1, 'http://api.test/health', expect.objectContaining({
      headers: { Accept: 'application/json' },
    }));
    expect(fetchMock).toHaveBeenNthCalledWith(2, 'http://api.test/api/v1/sessions', expect.objectContaining({
      headers: expect.objectContaining({ Authorization: 'Bearer local-token' }),
    }));
    fetchMock.mockRestore();
  });

  it('rechaza una instancia cambiada sin enviar el bearer token', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(new Response(JSON.stringify({ status: 'ok' }), {
        status: 200,
        headers: { 'X-Backend-Instance': 'run-1' },
      }))
      .mockResolvedValueOnce(new Response(JSON.stringify([]), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ status: 'ok' }), {
        status: 200,
        headers: { 'X-Backend-Instance': 'run-2' },
      }));
    const api = createApi({ baseUrl: 'http://api.test', token: 'local-token' });

    await api.listSessions();
    await expect(api.listSessions()).rejects.toEqual(expect.objectContaining({
      status: 503,
      message: 'La instancia del backend cambió; se rechazó la solicitud por seguridad.',
    }));

    expect(fetchMock).toHaveBeenCalledTimes(3);
    expect(fetchMock.mock.calls[2][1]).toEqual(expect.objectContaining({
      headers: { Accept: 'application/json' },
    }));
    vi.restoreAllMocks();
  });

  it('envía turnos de voz como multipart con el bearer y conserva la respuesta de audio', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(new Response(JSON.stringify({ status: 'ok' }), {
        status: 200,
        headers: { 'X-Backend-Instance': 'run-1' },
      }))
      .mockResolvedValueOnce(new Response(JSON.stringify({
        transcript: 'I enjoy speaking.',
        fluency_feedback: 'Buen ritmo.',
        tutor_text: 'Great job.',
        audio: 'YXVkaW8=',
        audio_content_type: 'audio/mpeg',
      }), { status: 200 }));
    const api = createApi({ baseUrl: 'http://api.test', token: 'local-token' });
    const result = await api.sendVoiceTurn('session-1', new Blob(['audio'], { type: 'audio/webm' }), 'en');

    expect(result.audio_content_type).toBe('audio/mpeg');
    const request = fetchMock.mock.calls[1][1] as RequestInit;
    expect(request.headers).toEqual({ Accept: 'application/json', Authorization: 'Bearer local-token' });
    expect(request.body).toBeInstanceOf(FormData);
    expect(fetchMock.mock.calls[1][0]).toBe('http://api.test/api/v1/sessions/session-1/voice-turns?language=en');
    expect((request.body as FormData).get('audio')).toBeInstanceOf(File);
    vi.restoreAllMocks();
  });

  it('expone el detalle seguro del backend en errores HTTP', async () => {
    vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(new Response(JSON.stringify({ status: 'ok' }), {
        status: 200,
        headers: { 'X-Backend-Instance': 'run-1' },
      }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ error: { message: 'Token inválido.' } }), { status: 401 }));
    const api = createApi({ baseUrl: 'http://api.test', token: 'bad' });

    await expect(api.listSessions()).rejects.toEqual(expect.objectContaining({ status: 401, name: 'ApiError', message: 'Token inválido.' }));
    vi.restoreAllMocks();
  });
});
