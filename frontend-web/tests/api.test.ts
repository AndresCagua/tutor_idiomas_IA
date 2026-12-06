import { describe, expect, it, vi } from 'vitest';
import { ApiError, createApi } from '../src/lib/api';

describe('cliente HTTP tipado', () => {
  it('envía token, normaliza la URL y decodifica sesiones', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify([]), { status: 200 }));
    const api = createApi({ baseUrl: 'http://api.test/', token: 'local-token' });

    await api.listSessions();

    expect(fetchMock).toHaveBeenCalledWith('http://api.test/api/v1/sessions', expect.objectContaining({
      headers: expect.objectContaining({ Authorization: 'Bearer local-token' }),
    }));
    fetchMock.mockRestore();
  });

  it('expone el detalle seguro del backend en errores HTTP', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ error: { message: 'Token inválido.' } }), { status: 401 }));
    const api = createApi({ baseUrl: 'http://api.test', token: 'bad' });

    await expect(api.listSessions()).rejects.toEqual(expect.objectContaining({ status: 401, name: 'ApiError', message: 'Token inválido.' }));
    vi.restoreAllMocks();
  });
});
