/**
 * The page that every account form (sign up, sign in, reset) sits in: the form, and next to it on
 * a wide screen what an account is for: a session on its tracks, as the review shows it.
 */
import type { ReactNode } from 'react';
import { loudness } from '../../lib/voice.ts';
import { SessionMoments } from '../home/SessionMoments.tsx';

interface AuthFrameProps {
  readonly title: string;
  readonly intro?: ReactNode;
  readonly children?: ReactNode;
  /** Links to the neighbouring pages, below a rule. */
  readonly footer?: ReactNode;
}

const TRACK = 'relative h-9 flex-1 border-b border-rule';
const BARS = 44;

/** Words, code and tests on one timeline. Where each piece sits is in percent of the track. */
function Tracks() {
  const row = 'flex items-end gap-4';
  const name = 'w-12 shrink-0 text-graphite';
  return (
    <div className="flex flex-col gap-3">
      <div className={row}>
        <span className={name}>Words</span>
        <span className={TRACK}>
          <span className="absolute inset-x-0 bottom-1.5 flex h-7 items-center justify-between">
            {Array.from({ length: BARS }, (_, bar) => (
              <span
                key={bar}
                className="w-[3px] rounded-full bg-voice"
                // Nobody speaks all the time: a pause to think, and one while the tests run.
                style={{
                  height: `${String(100 * loudness(bar))}%`,
                  visibility: (bar > 14 && bar < 20) || bar > 36 ? 'hidden' : undefined,
                }}
              />
            ))}
          </span>
        </span>
      </div>
      <div className={row}>
        <span className={name}>Code</span>
        <span className={TRACK}>
          <span className="absolute bottom-3 left-[38%] h-2 w-[24%] rounded-full bg-code" />
          <span className="absolute bottom-3 left-[68%] h-2 w-[13%] rounded-full bg-code" />
        </span>
      </div>
      <div className={row}>
        <span className={name}>Tests</span>
        <span className={TRACK}>
          <span className="absolute bottom-2 left-[64%] size-3.5 rounded-full bg-bad" />
          <span className="absolute bottom-2 left-[88%] size-3.5 rounded-full bg-test" />
        </span>
      </div>
    </div>
  );
}

export function AuthFrame({ title, intro, children, footer }: AuthFrameProps) {
  return (
    <div className="mx-auto grid w-full max-w-lg sm:overflow-hidden sm:rounded-dialog sm:border sm:border-rule lg:max-w-none lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <div className="flex flex-col gap-6 sm:p-9 lg:p-12">
        <div className="flex flex-col gap-2">
          <h1 className="text-3xl">{title}</h1>
          {intro !== undefined && <div className="flex flex-col gap-2 text-graphite">{intro}</div>}
        </div>
        {children}
        {footer !== undefined && (
          <div className="flex flex-col gap-2 border-t border-rule pt-4">{footer}</div>
        )}
      </div>
      <div className="studio hidden flex-col justify-center gap-10 border-l border-rule bg-paper p-12 lg:flex">
        <p className="max-w-[18ch] text-4xl font-semibold tracking-[-0.025em]">
          Say it out loud. Then see what you said.
        </p>
        <div aria-hidden="true" className="flex flex-col gap-8 text-sm">
          <Tracks />
          <SessionMoments />
        </div>
      </div>
    </div>
  );
}
