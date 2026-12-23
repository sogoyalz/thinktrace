/**
 * The microphone: its sound, and how loud it is now. Opening it only listens; recording is
 * capture.ts. The onboarding check uses the loudness alone, so nothing is kept there.
 */
export interface MicSource {
  /** The current loudness, from 0 (silence) to 1. */
  level(): number;
  /** Release the microphone (the browser's recording indicator goes off). */
  stop(): void;
}

/** An open microphone whose sound can also be recorded. */
export interface OpenMic extends MicSource {
  readonly stream: MediaStream;
}

export type MicProblem = 'unsupported' | 'blocked' | 'missing' | 'failed';

/** What to tell the learner, in words. */
export const MIC_PROBLEMS: Record<MicProblem, string> = {
  unsupported:
    'This browser cannot use a microphone here. You can still type your answers everywhere.',
  blocked:
    'The microphone is blocked for this site. Allow it in your browser’s site settings (often the icon next to the address) and try again, or type your answers instead.',
  missing: 'No microphone was found. Connect one and try again, or type your answers instead.',
  failed:
    'The microphone could not be started. Close other apps that are using it, then try again.',
};

export class MicError extends Error {
  readonly problem: MicProblem;

  constructor(problem: MicProblem) {
    super(`Microphone check failed: ${problem}`);
    this.name = 'MicError';
    this.problem = problem;
  }
}

function problemFor(error: unknown): MicProblem {
  const name = error instanceof DOMException ? error.name : '';
  if (name === 'NotAllowedError' || name === 'SecurityError') return 'blocked';
  if (name === 'NotFoundError' || name === 'OverconstrainedError') return 'missing';
  return 'failed';
}

/** Loudness on a decibel scale, so speech fills the middle of the meter: -60 dB is 0, 0 dB is 1. */
export function levelFromSamples(samples: Float32Array): number {
  if (samples.length === 0) return 0;
  let sum = 0;
  for (const sample of samples) sum += sample * sample;
  const rms = Math.sqrt(sum / samples.length);
  if (rms <= 0) return 0;
  const decibels = 20 * Math.log10(rms);
  return Math.min(1, Math.max(0, (decibels + 60) / 60));
}

export async function openMicrophone(): Promise<OpenMic> {
  if (!('mediaDevices' in navigator) || !('AudioContext' in globalThis)) {
    throw new MicError('unsupported');
  }
  let stream: MediaStream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch (error) {
    throw new MicError(problemFor(error));
  }
  const context = new AudioContext();
  const analyser = context.createAnalyser();
  analyser.fftSize = 1024;
  context.createMediaStreamSource(stream).connect(analyser);
  const samples = new Float32Array(analyser.fftSize);
  return {
    stream,
    level() {
      analyser.getFloatTimeDomainData(samples);
      return levelFromSamples(samples);
    },
    stop() {
      for (const track of stream.getTracks()) track.stop();
      void context.close();
    },
  };
}
