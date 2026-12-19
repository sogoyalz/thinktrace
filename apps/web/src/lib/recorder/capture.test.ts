import { fakeMicrophone, removeMicrophone } from '../../test/media.ts';
import { Capture, type CaptureOptions, sha256OfBytes, type StopReason } from './capture.ts';
import { canRecord, pickFormat } from './formats.ts';
import { MAX_CHUNK_BYTES } from './limits.ts';
import { isLiveHere } from './locks.ts';
import { openMicrophone } from './microphone.ts';
import { MemoryStore, openRecordings, type RecordingStore } from './store.ts';
import { FakeMediaRecorder } from '../../test/media.ts';

let mic: ReturnType<typeof fakeMicrophone>;

beforeEach(() => {
  mic = fakeMicrophone();
});
afterEach(removeMicrophone);

const text = (data: ArrayBuffer) => new TextDecoder().decode(data);

async function start(store: RecordingStore, extra: Partial<CaptureOptions> = {}) {
  const format = pickFormat();
  if (format === null) throw new Error('The fake browser can record.');
  const stops: StopReason[] = [];
  const capture = await Capture.start({
    store,
    recording: {
      id: crypto.randomUUID(),
      user_id: 'learner',
      segment_no: 1,
      session_id: 's',
      attempt_id: null,
      draft_key: '',
    },
    mic: await openMicrophone(),
    format,
    onStop: (reason) => stops.push(reason),
    ...extra,
  });
  return { capture, stops };
}

describe('the recording format', () => {
  it('prefers WebM, falls back to MP4, and is null when the browser can do neither', () => {
    expect(pickFormat()?.mime).toBe('audio/webm');
    FakeMediaRecorder.supported = ['audio/mp4'];
    expect(pickFormat()).toEqual({ mime: 'audio/mp4', recorderType: 'audio/mp4' });
    FakeMediaRecorder.supported = [];
    expect(pickFormat()).toBeNull();
    expect(canRecord()).toBe(false);
    removeMicrophone();
    expect(pickFormat()).toBeNull();
  });
});

describe('Capture', () => {
  it('keeps every part in order on the device, and closes the recording when stopped', async () => {
    const store = await openRecordings(`capture-${crypto.randomUUID()}`);
    expect(store.persistent).toBe(true);
    const { capture, stops } = await start(store);
    expect(mic.recorder().timeslice).toBe(5000);
    expect(isLiveHere(capture.id)).toBe(true);
    mic.recorder().give('one ');
    mic.recorder().give('');
    mic.recorder().give('two ');
    mic.recorder().rest = 'three';
    await Promise.all([capture.stop('stopped'), capture.stop('session_ended')]);

    const chunks = await store.chunks(capture.id);
    expect(chunks.map((chunk) => [chunk.idx, text(chunk.data)])).toEqual([
      [0, 'one '],
      [1, 'two '],
      [2, 'three'],
    ]);
    expect(chunks[0]?.sha256).toBe(await sha256OfBytes(new TextEncoder().encode('one ').buffer));
    expect(await store.get(capture.id)).toMatchObject({ chunks: 3, closed: true });
    expect(stops).toEqual(['stopped']);
    expect(mic.open).toBe(0);
    expect(isLiveHere(capture.id)).toBe(false);
  });

  it('hands over what there is when the page is being left', async () => {
    const store = new MemoryStore();
    const { capture } = await start(store);
    mic.recorder().rest = 'so far';
    window.dispatchEvent(new Event('pagehide'));
    await vi.waitFor(async () => {
      expect(await store.chunks(capture.id)).toHaveLength(1);
    });
    // Still open: after a reload it is recognised as cut off.
    expect(await store.get(capture.id)).toMatchObject({ closed: false });
    await capture.stop('stopped');
  });

  it('stops at the limit', async () => {
    const { capture, stops } = await start(new MemoryStore(), { limitMs: 10 });
    await vi.waitFor(() => {
      expect(stops).toEqual(['limit']);
    });
    await capture.stop('stopped');
    expect(mic.open).toBe(0);
  });

  it('keeps what it has when the microphone goes away', async () => {
    const store = new MemoryStore();
    const { capture, stops } = await start(store);
    mic.recorder().give('before');
    mic.recorder().stop();
    await vi.waitFor(() => {
      expect(stops).toEqual(['interrupted']);
    });
    await capture.stop('stopped');
    expect(await store.get(capture.id)).toMatchObject({ closed: true, chunks: 2 });
  });

  it('stops when the device has no room left, and keeps the parts before that', async () => {
    const store = new MemoryStore();
    const add = store.addChunk.bind(store);
    vi.spyOn(store, 'addChunk').mockImplementation((chunk, duration) =>
      chunk.idx === 1
        ? Promise.reject(new DOMException('Full', 'QuotaExceededError'))
        : add(chunk, duration),
    );
    const { capture, stops } = await start(store);
    mic.recorder().give('fits');
    mic.recorder().give('does not');
    await vi.waitFor(() => {
      expect(stops).toEqual(['interrupted']);
    });
    await capture.stop('stopped');
    expect(await store.chunks(capture.id)).toHaveLength(1);
    expect(await store.get(capture.id)).toMatchObject({ closed: true, chunks: 1 });
  });

  it('forgets a recording with no sound at all', async () => {
    const store = new MemoryStore();
    const { capture } = await start(store);
    mic.recorder().rest = '';
    await capture.stop('stopped');
    expect(await store.get(capture.id)).toBeUndefined();
  });

  it('splits a part that the server would refuse as too large', async () => {
    const store = new MemoryStore();
    const { capture } = await start(store);
    mic.recorder().rest = '';
    mic.recorder().give(new Blob([new Uint8Array(MAX_CHUNK_BYTES + 5)]));
    await capture.stop('stopped');
    const sizes = (await store.chunks(capture.id)).map((chunk) => chunk.data.byteLength);
    expect(sizes).toEqual([MAX_CHUNK_BYTES, 5]);
  });

  it('lets go of the microphone when recording cannot start', async () => {
    const store = new MemoryStore();
    vi.spyOn(store, 'add').mockRejectedValue(new Error('No room'));
    await expect(start(store)).rejects.toThrow('No room');
    expect(mic.open).toBe(0);
  });
});
