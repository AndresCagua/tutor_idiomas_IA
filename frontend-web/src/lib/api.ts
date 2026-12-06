export type PracticeGoal = 'conversation' | 'technical_interview' | 'grammar' | 'vocabulary';
export type MessageRole = 'student' | 'tutor';

export interface Message {
  id: string;
  role: MessageRole;
  content: string;
  created_at: string;
}

export interface SessionSummary {
  id: string;
  goal: PracticeGoal;
  level: string;
  created_at: string;
}

export interface Session extends SessionSummary {
  messages: Message[];
}

export interface ApiConfig {
  baseUrl: string;
  token: string;
}

export class ApiError extends Error {
  constructor(public readonly status: number, message: string) {
    super(message);
    this.name = 'ApiError';
  }
}

export function createApi(config: ApiConfig) {
  let backendInstanceId: string | undefined;

  const verifyBackendInstance = async (): Promise<void> => {
    const response = await fetch(`${config.baseUrl.replace(/\/$/, '')}/health`, {
      headers: { Accept: 'application/json' },
    });
    const currentInstanceId = response.headers.get('X-Backend-Instance');
    if (!response.ok || !currentInstanceId) {
      throw new ApiError(response.status || 503, 'No se pudo verificar la instancia del backend.');
    }
    if (backendInstanceId && backendInstanceId !== currentInstanceId) {
      throw new ApiError(503, 'La instancia del backend cambió; se rechazó la solicitud por seguridad.');
    }
    backendInstanceId = currentInstanceId;
  };

  const request = async <T>(path: string, init: RequestInit = {}): Promise<T> => {
    await verifyBackendInstance();
    const response = await fetch(`${config.baseUrl.replace(/\/$/, '')}${path}`, {
      ...init,
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
        Authorization: `Bearer ${config.token}`,
        ...init.headers,
      },
    });
    if (!response.ok) {
      let message = `No se pudo completar la solicitud (${response.status}).`;
      try {
        const body = (await response.json()) as {
          error?: { message?: string };
          detail?: string | { message?: string };
        };
        if (body.error?.message) message = body.error.message;
        else if (typeof body.detail === 'string') message = body.detail;
        else if (body.detail?.message) message = body.detail.message;
      } catch {
        // Las respuestas no JSON conservan el mensaje seguro por defecto.
      }
      throw new ApiError(response.status, message);
    }
    return (await response.json()) as T;
  };

  return {
    listSessions: () => request<SessionSummary[]>('/api/v1/sessions'),
    getSession: (id: string) => request<Session>(`/api/v1/sessions/${id}`),
    createSession: (goal: PracticeGoal, level: string) =>
      request<Session>('/api/v1/sessions', {
        method: 'POST',
        body: JSON.stringify({ goal, level }),
      }),
    sendMessage: (id: string, content: string) =>
      request<Session>(`/api/v1/sessions/${id}/messages`, {
        method: 'POST',
        body: JSON.stringify({ content }),
      }),
  };
}
