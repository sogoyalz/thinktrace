/** A fake microphone and MediaRecorder: jsdom has neither. A test hands over the sound itself. */
import { vi } from 'vitest';
import type { Handler } from './api.ts';

export class FakeMediaRecorder extends EventTarget {
  static last: FakeMediaRecorder | null = null;
  static supported: readonly string[] = ['audio/webm;codecs=opus'];
  static isTypeSupported(type: string): boolean {
    return FakeMediaRecorder.supported.includes(type);
  }

  state: 'inactive' | 'recording' = 'inactive';
  timeslice = 0;
  /** What is handed over when the recording stops or the page is hidden. */
  rest = 'rest';
  readonly options: MediaRecorderOptions;

  constructor(_stream: MediaStream, options: MediaRecorderOptions) {
    super();
    this.options = options;

    FakeMediaRecorder.last = this;
  }

  start(timeslice: number) {
    this.state = 'recording';
    this.timeslice = timeslice;
  }

  /** The browser hands over some sound. */
  give(sound: string | Blob) {
    const data = typeof sound === 'string' ? new Blob([sound]) : sound;
    this.dispatchEvent(Object.assign(new Event('dataavailable'), { data }));
  }

  requestData() {
    queueMicrotask(() => {
      this.give(this.rest);
      this.rest = '';
    });
  }

  stop() {
    this.state = 'inactive';
    queueMicrotask(() => {
      this.give(this.rest);
      this.dispatchEvent(new Event('stop'));
    });
  }
}

export interface FakeMic {
  /** Refuse the microphone with this DOMException name. */
  refuse: string | null;
  /** How far the sound swings, from 0 (muted) to 1. */
  loudness: number;
  /** How many microphones are open now. */
  open: number;
  recorder(): FakeMediaRecorder;
}

export function fakeMicrophone(): FakeMic {
  const mic: FakeMic = {
    refuse: null,
    loudness: 0.1,
    open: 0,
    recorder() {
      if (FakeMediaRecorder.last === null) throw new Error('Nothing is being recorded.');
      return FakeMediaRecorder.last;
    },
  };
  FakeMediaRecorder.last = null;
  FakeMediaRecorder.supported = ['audio/webm;codecs=opus'];
  class FakeAudioContext {
    createAnalyser() {
      return {
        fftSize: 0,
        getFloatTimeDomainData: (samples: Float32Array) => samples.fill(mic.loudness),
      };
    }
    createMediaStreamSource() {
      return { connect: () => undefined };
    }
    close() {
      return Promise.resolve();
    }
  }
  vi.stubGlobal('AudioContext', FakeAudioContext);
  vi.stubGlobal('MediaRecorder', FakeMediaRecorder);
  Object.defineProperty(navigator, 'mediaDevices', {
    configurable: true,
    value: {
      getUserMedia: () => {
        if (mic.refuse !== null) return Promise.reject(new DOMException('No', mic.refuse));
        mic.open += 1;
        let stopped = false;
        const stop = () => {
          if (!stopped) mic.open -= 1;
          stopped = true;
        };
        return Promise.resolve({ getTracks: () => [{ stop }] });
      },
    },
  });
  return mic;
}

export function removeMicrophone(): void {
  vi.unstubAllGlobals();
  Reflect.deleteProperty(navigator, 'mediaDevices');
}

/** The server side of recordings: what it was sent, kept in memory. */
export class FakeRecordings {
  readonly started: Record<string, unknown>[] = [];
  readonly chunks: { id: string; idx: number; text: string; sha256: string | null }[] = [];
  readonly finalized: { id: string; chunks: number }[] = [];
  agreed = true;
  /** Answer every request to start a recording with this instead. */
  refuse: (() => Response) | null = null;

  /** Recording ids are made up on the page, so these match any path of the kind. */
  readonly handle = async (request: Request): Promise<Response | null> => {
    const { pathname } = new URL(request.url);
    const [, id = '', rest = ''] =
      /^\/api\/v1\/recordings(?:\/([^/]+)(?:\/(.+))?)?$/.exec(pathname) ?? [];
    if (pathname === '/api/v1/recordings') {
      if (this.refuse !== null) return this.refuse();
      this.started.push((await request.json()) as Record<string, unknown>);
      return Response.json({}, { status: 201 });
    }
    if (rest === 'finalize') {
      const { chunks } = (await request.json()) as { chunks: number };
      this.finalized.push({ id, chunks });
      return Response.json({}, { status: 202 });
    }
    if (rest.startsWith('chunks/')) {
      const idx = Number(rest.slice('chunks/'.length));
      this.chunks.push({
        id,
        idx,
        text: await request.text(),
        sha256: request.headers.get('X-Chunk-SHA256'),
      });
      return Response.json({ idx, stored: true });
    }
    return null;
  };

  handlers(): Record<string, Handler> {
    const consents = () =>
      Response.json(
        this.agreed
          ? [{ kind: 'recording', version: '1', granted_at: '2026-12-01T10:00:00Z' }]
          : [],
      );
    return {
      'GET /api/v1/me/consents': consents,
      'POST /api/v1/me/consents': () => {
        this.agreed = true;
        return consents();
      },
    };
  }
}
