/**
 * Words said by the computer's own voice (`say`, on macOS), which Chrome plays in place of a
 * microphone. The files stay in .local. Never use the lessons' recordings for this: they may not
 * be used to try out speech models.
 */
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, renameSync, statSync } from 'node:fs';
import { join } from 'node:path';

const FOLDER = join(import.meta.dirname, '..', '..', '..', '.local', 'e2e-voice');
const RATE = 16_000;

interface Voice {
  readonly path: string;
  /** Null where this computer has no voice. */
  readonly seconds: number | null;
}

/** Says `words` into a file, once. A new text needs a new `name`. */
export function speak(name: string, words: string): Voice {
  const path = join(FOLDER, `${name}.wav`);
  try {
    if (!existsSync(path)) {
      mkdirSync(FOLDER, { recursive: true });
      // Under another name until it is whole: runs at the same time share the folder.
      const partly = join(FOLDER, `${name}-${String(process.pid)}.wav`);
      execFileSync('say', ['-o', partly, `--data-format=LEI16@${String(RATE)}`, words]);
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
    '--use-fake-device-for-media-stream',
    '--use-fake-ui-for-media-stream',
    ...(voice.seconds === null ? [] : [`--use-file-for-fake-audio-capture=${voice.path}%noloop`]),
  ];
}
