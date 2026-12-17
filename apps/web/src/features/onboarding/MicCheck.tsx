/**
 * "Check my microphone": asks for the microphone only when clicked, shows a level meter while
 * the learner speaks, and says in words when it hears them. Stopping (or leaving the page)
 * releases the microphone.
 */
import { useEffect, useId, useRef, useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { type MicProblem, type MicSource, MicError, openMicrophone } from './microphone.ts';

const HEARD_LEVEL = 0.4;
const FRAME_MS = 66; // about 15 updates a second is smooth enough and keeps rendering cheap

const PROBLEMS: Record<MicProblem, string> = {
  unsupported:
    'This browser cannot use a microphone here. You can still type your answers everywhere.',
  blocked:
    'The microphone is blocked for this site. Allow it in your browser’s site settings (often the icon next to the address), then try again.',
  missing: 'No microphone was found. Connect one and try again, or type your answers instead.',
  failed:
    'The microphone could not be started. Close other apps that are using it, then try again.',
};

type Status = 'idle' | 'asking' | 'listening' | MicProblem;

interface MicCheckProps {
  /** Opens the microphone; tests pass a fake. */
  readonly open?: () => Promise<MicSource>;
}

export function MicCheck({ open = openMicrophone }: MicCheckProps) {
  const [status, setStatus] = useState<Status>('idle');
  const [source, setSource] = useState<MicSource | null>(null);
  const [level, setLevel] = useState(0);
  const [heard, setHeard] = useState(false);
  const mounted = useRef(true);
  const labelId = useId();

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  // While the microphone is open, sample its level; closing it stops sampling.
  useEffect(() => {
    if (source === null) return;
    let frame = 0;
    let last = 0;
    const tick = (time: number) => {
      if (time - last >= FRAME_MS) {
        last = time;
        const now = source.level();
        setLevel(now);
        if (now >= HEARD_LEVEL) setHeard(true);
      }
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(frame);
      source.stop();
    };
  }, [source]);

  async function start() {
    setStatus('asking');
    setHeard(false);
    try {
      const opened = await open();
      if (!mounted.current) {
        opened.stop();
        return;
      }
      setSource(opened);
      setStatus('listening');
    } catch (error) {
      setStatus(error instanceof MicError ? error.problem : 'failed');
    }
  }

  function stop() {
    setSource(null);
    setLevel(0);
    setStatus('idle');
  }

  const percent = Math.round(level * 100);
  const listening = status === 'listening';
  const problem = status in PROBLEMS ? PROBLEMS[status as MicProblem] : null;

  return (
    <div className="flex flex-col gap-3 rounded-panel border border-rule bg-surface p-4">
      <p className="text-graphite">
        Nothing is recorded during this check. The sound is measured in your browser and then
        dropped; it is not saved or sent anywhere.
      </p>
      {listening ? (
        <>
          <div className="flex flex-col gap-1.5">
            <span id={labelId} className="text-sm font-semibold">
              Microphone level
            </span>
            <div
              role="meter"
              aria-labelledby={labelId}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={percent}
              className="h-4 w-full overflow-hidden rounded-full border border-edge bg-sunken"
            >
              <div className="h-full bg-pen" style={{ width: `${String(percent)}%` }} />
            </div>
          </div>
          <p role="status" className="flex items-center gap-2 font-semibold">
            {heard ? (
              <>
                <Icon name="check" className="text-ok" />
                We can hear you. Your microphone works.
              </>
            ) : (
              'Listening. Say a sentence out loud, as you would in an interview.'
            )}
          </p>
          <Button variant="secondary" className="self-start" onClick={stop}>
            <Icon name="stop" />
            Stop the check
          </Button>
        </>
      ) : (
        <>
          <Button
            variant="secondary"
            className="self-start"
            loading={status === 'asking'}
            onClick={() => void start()}
          >
            <Icon name="mic" />
            {status === 'idle' || status === 'asking' ? 'Check my microphone' : 'Try again'}
          </Button>
          {status === 'asking' && (
            <p role="status">Your browser is asking whether ThinkTrace may use the microphone.</p>
          )}
          {problem !== null && (
            <p role="alert" className="flex items-start gap-2 font-semibold text-bad">
              <Icon name="alert" className="mt-0.5 shrink-0" />
              <span>{problem}</span>
            </p>
          )}
        </>
      )}
    </div>
  );
}
