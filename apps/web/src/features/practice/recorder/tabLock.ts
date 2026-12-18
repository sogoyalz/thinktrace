/**
 * One tab records a session at a time. Two tabs writing the same session would number their
 * events the same way and conflict, so a second tab is told the session is open elsewhere.
 * Browsers without the Web Locks API get no lock (and no warning).
 */
export interface TabLock {
  release(): void;
}

const NO_LOCK: TabLock = { release: () => undefined };

function tryLock(name: string): Promise<TabLock | null> {
  return new Promise((resolve) => {
    let release: () => void = () => undefined;
    const held = new Promise<void>((done) => {
      release = done;
    });
    navigator.locks
      .request(name, { ifAvailable: true }, async (lock) => {
        if (lock === null) {
          resolve(null);
          return;
        }
        resolve({ release });
        await held;
      })
      .catch(() => {
        resolve(NO_LOCK);
      });
  });
}

/** The lock for a session, or null when another tab has it. Retries briefly, because a tab that
 * just closed the session (or a page re-mounting) may still be letting go. */
export async function lockSession(
  sessionId: string,
  attempts = 4,
  pauseMs = 150,
): Promise<TabLock | null> {
  if (!('locks' in navigator)) return NO_LOCK;
  const name = `thinktrace-session-${sessionId}`;
  for (let attempt = 1; ; attempt += 1) {
    const lock = await tryLock(name);
    if (lock !== null || attempt >= attempts) return lock;
    await new Promise((resolve) => setTimeout(resolve, pauseMs));
  }
}
