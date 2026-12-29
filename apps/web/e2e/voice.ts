/**
 * Words said by the computer's own voice (`say` on macOS, espeak-ng elsewhere), which Chrome plays in place of a
 * microphone. The files stay in .local. Never use the lessons' recordings for this: they may not
 * be used to try out speech models.
 */
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, renameSync, rmSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { type Page, test } from '@playwright/test';

const FOLDER = join(import.meta.dirname, '..', '..', '..', '.local', 'e2e-voice');
const RATE = 16_000;

interface Voice {
  readonly path: string;
  /** Null where this computer has no voice. */
  readonly seconds: number | null;
}

export const inChrome = (process.env.E2E_BROWSER ?? 'chromium') === 'chromium';

/** What Chrome has to be started with to have a microphone, which beeps, and to ask nobody. */
export const PRETEND_MICROPHONE = [
  '--use-fake-device-for-media-stream',
  '--use-fake-ui-for-media-stream',
];

/**
 * Safari and Firefox have no pretend microphone that a test can switch on. There a generated
 * beep takes its place, so everything after the microphone is the browser's own: recording,
 * its file format, playing. Asking for permission and a real microphone are for a person to try
 * (docs/ACCESSIBILITY.md).
 */
export const BEEPING_MICROPHONE = `
  // Safari starts sound only inside a click, and asks nothing of a page that has a microphone.
  let context;
  addEventListener('click', () => { context ??= new AudioContext(); void context.resume(); }, true);
  MediaDevices.prototype.getUserMedia = async () => {
    const tone = context.createOscillator();
    const beeps = context.createGain();
    const pulse = context.createOscillator();
    pulse.type = 'square';
    pulse.frequency.value = 2;
    pulse.connect(beeps.gain);
    const out = context.createMediaStreamDestination();
    tone.connect(beeps).connect(out);
    tone.start();
    pulse.start();
    return out.stream;
  };`;

/** Says `words` into a file, once. A new text needs a new `name`. */
export function speak(name: string, words: string): Voice {
  const path = join(FOLDER, `${name}.wav`);
  try {
    if (!existsSync(path)) {
      mkdirSync(FOLDER, { recursive: true });
      // Under another name until it is whole: runs at the same time share the folder.
      const partly = join(FOLDER, `${name}-${String(process.pid)}.wav`);
      if (process.platform === 'darwin') {
        execFileSync('say', ['-o', partly, `--data-format=LEI16@${String(RATE)}`, words]);
      } else {
        const spoken = `${partly}.raw.wav`;
        execFileSync('espeak-ng', ['-v', 'en-us', '-s', '150', '-w', spoken, words]);
        execFileSync('ffmpeg', [
          '-v',
          'error',
          '-i',
          spoken,
          '-ar',
          String(RATE),
          '-ac',
          '1',
          partly,
        ]);
        rmSync(spoken);
      }
      renameSync(partly, path);
    }
    return { path, seconds: statSync(path).size / 2 / RATE };
  } catch {
    return { path, seconds: null };
  }
}

/**
 * What Chrome has to be started with to hear it, once, from when the microphone opens. Without a
 * voice Chrome's own beeps are heard, which is enough to try the recording itself.
 */
export function heardAs(voice: Voice): string[] {
  return [
    ...PRETEND_MICROPHONE,
    ...(voice.seconds === null ? [] : [`--use-file-for-fake-audio-capture=${voice.path}%noloop`]),
  ];
}

/** Playwright's WebKit for Linux is built without MediaRecorder, which Safari has. */
export async function skipWithoutRecorder(page: Page): Promise<void> {
  const missing = await page.evaluate<boolean>(`typeof MediaRecorder === 'undefined'`);
  test.skip(missing, 'this build of the browser cannot record at all');
}

/** Leaves the journey out, and says why, unless `pnpm test:speech` asked for it: then it fails. */
export function skipSpeech(missing: boolean, why: string): void {
  if (missing && process.env.REQUIRE_SPEECH === '1') throw new Error(why);
  test.skip(missing, why);
}
