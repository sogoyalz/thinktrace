/**
 * The recording controls with everything behind them: asking for the learner's consent the first
 * time, opening the microphone, and showing how loud and how long it is while it records.
 */
import { type ReactNode, useEffect, useState } from 'react';
import { Recorder } from '../../components/ui/Recorder.tsx';
import { TextLink } from '../../components/ui/Link.tsx';
import { messageFor } from '../../lib/api/errors.ts';
import { RECORDING_NOTICE, RECORDING_NOTICE_VERSION } from '../../lib/legal.ts';
import { useChangeConsent, useConsents } from '../settings/consents.ts';
import type { RecorderControl, RecordingPlan } from './recorderControl.ts';
import { useRecorderPhase } from './useRecorderPhase.ts';

const FRAME_MS = 100;

/** The loudness and length of the recording, about ten times a second while it runs. */
function useMeter(control: RecorderControl, recording: boolean) {
  const [now, setNow] = useState({ level: 0, elapsedMs: 0 });
  useEffect(() => {
    if (!recording) return;
    const timer = setInterval(() => {
      setNow(control.read());
    }, FRAME_MS);
    return () => {
      clearInterval(timer);
    };
  }, [control, recording]);
  return now;
}

interface RecorderPanelProps {
  readonly control: RecorderControl;
  /** What to record next; asked for when the learner presses Start. */
  readonly plan: () => RecordingPlan;
  readonly note?: ReactNode;
  readonly startLabel?: string;
  readonly plain?: boolean;
}

export function RecorderPanel({ control, plan, note, startLabel, plain }: RecorderPanelProps) {
  const phase = useRecorderPhase(control);
  const { level, elapsedMs } = useMeter(control, phase.kind === 'recording');
  const consents = useConsents();
  const change = useChangeConsent();
  const [ticked, setTicked] = useState(false);
  const [refused, setRefused] = useState<string | null>(null);
  const agreed = consents.data?.some((consent) => consent.kind === 'recording') ?? false;

  async function start() {
    setRefused(null);
    if (!agreed) {
      try {
        await change.mutateAsync({
          kind: 'recording',
          version: RECORDING_NOTICE_VERSION,
          granted: true,
        });
      } catch (error) {
        setRefused(
          `Your agreement could not be saved, so nothing is recorded. ${messageFor(error)}`,
        );
        return;
      }
    }
    await control.start(plan());
  }

  const problem = refused ?? (phase.kind === 'problem' ? phase.message : undefined);
  return (
    <Recorder
      state={problem === undefined ? phase.kind : 'problem'}
      level={level}
      elapsedMs={elapsedMs}
      problem={problem}
      {...(agreed || consents.isPending
        ? {}
        : {
            consent: {
              text: (
                <>
                  {RECORDING_NOTICE} You can change your mind in{' '}
                  <TextLink to="/settings">Settings</TextLink>.
                </>
              ),
              ticked,
              onChange: setTicked,
            },
          })}
      {...(note === undefined ? {} : { note })}
      {...(startLabel === undefined ? {} : { startLabel })}
      {...(plain === undefined ? {} : { plain })}
      onStart={() => {
        void start();
      }}
      onStop={() => {
        setRefused(null);
        void control.stop('stopped');
      }}
    />
  );
}
