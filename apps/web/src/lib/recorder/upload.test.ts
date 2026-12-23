import { ApiError } from '../api/errors.ts';
import { markLive } from './locks.ts';
import { openRecordings, type RecordingStore, type StoredRecording } from './store.ts';
import { DRAFT_LIFE_MS, RecordingUploader } from './upload.ts';

const USER = 'learner';

function problem(code: string, kind: ApiError['kind'], retryable = false): ApiError {
  return new ApiError({ kind, code, message: `Problem: ${code}`, retryable, status: 400 });
}

class FakeServer {
  readonly log: string[] = [];
  readonly stored = new Map<string, string>();
  /** Errors to answer with first, in order. */
  errors: Error[] = [];
  refuseId = '';
  /** The server fails on the parts of this one, every time. */
  brokenId = '';

  #answer(line: string) {
    const error = this.errors.shift();
    if (error) return Promise.reject(error);
    this.log.push(line);
    return Promise.resolve({});
  }
  start = (recording: { id: string }) =>
    recording.id === this.refuseId
      ? Promise.reject(problem('recording_quota_reached', 'invalid'))
      : this.#answer(`start ${recording.id}`);
  putChunk = async (id: string, idx: number, data: ArrayBuffer) => {
    if (id === this.brokenId) throw problem('internal_error', 'server');
    await this.#answer(`chunk ${id} ${String(idx)}`);
    this.stored.set(`${id}/${String(idx)}`, new TextDecoder().decode(data));
  };
  finalize = (id: string, chunks: number) => this.#answer(`finalize ${id} ${String(chunks)}`);
}

let store: RecordingStore;
let server: FakeServer;
let uploader: RecordingUploader;

beforeEach(async () => {
  store = await openRecordings(`upload-${crypto.randomUUID()}`);
  server = new FakeServer();
  uploader = new RecordingUploader({
    store: () => Promise.resolve(store),
    api: server,
    baseBackoffMs: 1,
    random: () => 0,
  });
});

afterEach(() => {
  uploader.setUser(null);
});

async function keep(id: string, parts: string[], changes: Partial<StoredRecording> = {}) {
  await store.add({
    id,
    user_id: USER,
    mime: 'audio/webm',
    segment_no: 1,
    session_id: 'session',
    attempt_id: null,
    draft_key: '',
    chunks: 0,
    closed: true,
    started: false,
    duration_ms: 0,
    created_ms: Date.now(),
    ...changes,
  });
  for (const [idx, part] of parts.entries()) {
    const data = new TextEncoder().encode(part).buffer;
    await store.addChunk({ recording_id: id, idx, data, sha256: `sha-${part}` }, 1000);
  }
}

const gone = (id: string) =>
  vi.waitFor(async () => {
    expect(await store.get(id)).toBeUndefined();
  });

describe('RecordingUploader', () => {
  it('starts the recording, sends its parts in order, finishes it and forgets it', async () => {
    await keep('a', ['one', 'two']);
    const chunks: unknown[] = [];
    const done: string[] = [];
    uploader.onChunk((recording, chunk) => chunks.push([recording.id, chunk]));
    uploader.onDone((recording) => done.push(recording.id));
    uploader.setUser(USER);
    await gone('a');
    expect(server.log).toEqual(['start a', 'chunk a 0', 'chunk a 1', 'finalize a 2']);
    expect(server.stored.get('a/1')).toBe('two');
    expect(chunks).toEqual([
      ['a', { idx: 0, sha256: 'sha-one', bytes: 3 }],
      ['a', { idx: 1, sha256: 'sha-two', bytes: 3 }],
    ]);
    await vi.waitFor(() => {
      expect(done).toEqual(['a']);
      expect(uploader.snapshot()).toEqual({ pending: [], waiting: false });
    });
  });

  it('sends the parts of a recording still being made, and finishes it once it is closed', async () => {
    const release = await markLive('a');
    await keep('a', ['one'], { closed: false });
    uploader.setUser(USER);
    await vi.waitFor(() => {
      expect(server.log).toEqual(['start a', 'chunk a 0']);
    });
    expect(uploader.snapshot().pending).toMatchObject([{ id: 'a', live: true }]);
    await store.update('a', { closed: true });
    release();
    uploader.wake();
    await gone('a');
    expect(server.log.at(-1)).toBe('finalize a 1');
  });

  it('carries on where it was after a lost connection, sending nothing twice', async () => {
    await keep('a', ['one', 'two']);
    const states: boolean[] = [];
    uploader.subscribe(() => states.push(uploader.snapshot().waiting));
    let sent = 0;
    uploader.onChunk(() => {
      sent += 1;
      if (sent === 1) server.errors = [problem('network', 'network'), problem('x', 'server')];
    });
    uploader.setUser(USER);
    await gone('a');
    expect(server.log).toEqual(['start a', 'chunk a 0', 'chunk a 1', 'finalize a 2']);
    expect(states).toContain(true);
    expect(uploader.snapshot().waiting).toBe(false);
  });

  it('holds a refused recording on the device, sends the others, and tries again when asked', async () => {
    await keep('full', ['one']);
    await keep('ok', ['two'], { segment_no: 2 });
    server.refuseId = 'full';
    uploader.setUser(USER);
    await gone('ok');
    await vi.waitFor(() => {
      expect(uploader.snapshot().pending).toMatchObject([{ id: 'full' }]);
    });
    expect(uploader.snapshot().pending[0]?.refused).toBeTruthy();
    expect(await store.chunks('full')).toHaveLength(1);
    server.refuseId = '';
    uploader.retry();
    await gone('full');
  });

  it('sends the others when the server fails on one of them', async () => {
    await keep('broken', ['one']);
    await keep('ok', ['two'], { segment_no: 2 });
    server.brokenId = 'broken';
    uploader.setUser(USER);
    await gone('ok');
    // It is still kept, and tried again.
    expect(await store.chunks('broken')).toHaveLength(1);
    server.brokenId = '';
    await gone('broken');
  });

  it('forgets a recording whose session was deleted', async () => {
    await keep('a', ['one']);
    server.errors = [problem('session_not_found', 'not_found')];
    uploader.setUser(USER);
    await gone('a');
    expect(server.log).toEqual([]);
  });

  it('closes a recording that was cut off, so what was kept is sent', async () => {
    await keep('cut', ['one'], { closed: false, created_ms: 0 });
    await keep('empty', [], { closed: false, created_ms: 0, segment_no: 2 });
    uploader.setUser(USER);
    await Promise.all([gone('cut'), gone('empty')]);
    expect(server.log).toEqual(['start cut', 'chunk cut 0', 'finalize cut 1']);
  });

  it('leaves unsaved answers on the device, for a week', async () => {
    const draft = { session_id: null, draft_key: 'question.x' };
    await keep('new', ['one'], draft);
    await keep('old', ['two'], { ...draft, created_ms: Date.now() - DRAFT_LIFE_MS - 1 });
    uploader.setUser(USER);
    await gone('old');
    expect(await store.get('new')).toBeDefined();
    expect(server.log).toEqual([]);
    expect(uploader.snapshot().pending).toEqual([]);
    await store.update('new', { attempt_id: 'attempt', draft_key: '' });
    uploader.wake();
    await gone('new');
    expect(server.log).toContain('finalize new 1');
  });

  it('never sends another learner’s recordings', async () => {
    await keep('theirs', ['one'], { user_id: 'someone-else' });
    await keep('mine', ['two']);
    uploader.setUser(USER);
    await gone('mine');
    expect(server.log.join()).not.toContain('theirs');
    expect(await store.get('theirs')).toBeDefined();
  });

  it('forgets what is kept for a deleted session', async () => {
    server.refuseId = 'a';
    await keep('a', ['one']);
    await keep('other', ['two'], { session_id: null, draft_key: 'q' });
    uploader.setUser(USER);
    await uploader.forgetSession('session');
    expect(await store.get('a')).toBeUndefined();
    expect(await store.get('other')).toBeDefined();
  });
});
