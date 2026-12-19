/** The same limits as the API (apps/api/thinktrace_api/recordings). */
export const CHUNK_MS = 5000;
export const MAX_CHUNK_BYTES = 2 * 1024 * 1024;
export const MAX_RECORDING_MS = 30 * 60 * 1000;
/** Clear speech; 30 minutes is about 11 MB. */
export const AUDIO_BITS_PER_SECOND = 48_000;
