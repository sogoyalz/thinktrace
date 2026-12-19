/** Plays the interviewer's clips, one at a time, through a single audio element. */
import { clipUrl } from '../learn/useLessonPlayer.ts';

export interface Speaker {
  /** Play a clip. Exactly one of the two is called, unless stop() comes first. */
  play(clipId: string, done: { ended: () => void; failed: () => void }): void;
  stop(): void;
  setRate(rate: number): void;
}

export class ClipSpeaker implements Speaker {
  #audio: HTMLAudioElement | null = null;
  #rate = 1;
  #take = 0;

  play(clipId: string, done: { ended: () => void; failed: () => void }): void {
    this.stop();
    const audio = (this.#audio ??= new Audio());
    const take = this.#take;
    // Only the first answer for this clip counts: a blocked play() may also send an error event.
    const once = (answer: () => void) => () => {
      if (take !== this.#take) return;
      this.#take += 1;
      answer();
    };
    const failed = once(done.failed);
    audio.onended = once(done.ended);
    audio.onerror = failed;
    audio.src = clipUrl(clipId);
    audio.defaultPlaybackRate = this.#rate;
    audio.playbackRate = this.#rate;
    audio.play().catch(failed);
  }

  stop(): void {
    this.#take += 1;
    this.#audio?.pause();
  }

  setRate(rate: number): void {
    this.#rate = rate;
    if (this.#audio !== null) this.#audio.playbackRate = rate;
  }
}
