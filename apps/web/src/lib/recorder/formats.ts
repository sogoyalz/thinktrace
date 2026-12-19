/** Which kind of audio file this browser can record: WebM with Opus, or MP4 with AAC (Safari). */
export type RecordingMime = 'audio/webm' | 'audio/mp4';

export interface RecordingFormat {
  /** What the server is told. */
  readonly mime: RecordingMime;
  /** What MediaRecorder is asked for. */
  readonly recorderType: string;
}

const FORMATS: readonly RecordingFormat[] = [
  { mime: 'audio/webm', recorderType: 'audio/webm;codecs=opus' },
  { mime: 'audio/mp4', recorderType: 'audio/mp4;codecs=mp4a.40.2' },
  { mime: 'audio/mp4', recorderType: 'audio/mp4' },
];

/** The first format this browser can record, or null when it cannot record at all. */
export function pickFormat(): RecordingFormat | null {
  if (!('MediaRecorder' in globalThis)) return null;
  return FORMATS.find((format) => MediaRecorder.isTypeSupported(format.recorderType)) ?? null;
}

/** Whether this browser can open a microphone and record from it. */
export function canRecord(): boolean {
  return 'mediaDevices' in navigator && 'AudioContext' in globalThis && pickFormat() !== null;
}
