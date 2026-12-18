/**
 * Session time: milliseconds from the start of a session, on the page's monotonic clock
 * (performance.now), so changing the computer's clock does not move it. After a reload, time
 * carries on from the last saved event: the time the page was closed is not counted.
 */

/** The contract's limit: a session's time stays within seven days. */
export const MAX_SESSION_MS = 7 * 24 * 60 * 60 * 1000;

export class SessionClock {
  readonly #now: () => number;
  readonly #origin: number;
  readonly #offset: number;
  #last: number;

  constructor(offsetMs: number, now: () => number = () => performance.now()) {
    this.#now = now;
    this.#origin = now();
    this.#offset = offsetMs;
    this.#last = offsetMs;
  }

  /** The time now. It never goes backwards. */
  read(): number {
    const elapsed = Math.round(this.#now() - this.#origin);
    this.#last = Math.min(MAX_SESSION_MS, Math.max(this.#last, this.#offset + elapsed));
    return this.#last;
  }
}
