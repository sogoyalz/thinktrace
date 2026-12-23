/**
 * The first thing to try on the front page: the same moment of an interview said badly, then said
 * well. The clips are two turns of a lesson. Nothing plays or is requested until Play is pressed,
 * and where there is no sound, playing follows the words at speaking pace.
 */
import { useState } from 'react';
import { Icon } from '../../components/ui/Icon.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { TextLink } from '../../components/ui/Link.tsx';
import { cx } from '../../lib/cx.ts';
import { loudness } from '../../lib/voice.ts';
import { useMayPlayAudio } from '../auth/useMayPlayAudio.ts';
import { useLessonPlayer } from '../learn/useLessonPlayer.ts';
import { useSettings } from '../settings/settings.ts';
import { ANSWERS, type Answer, LESSON_ID } from './answers.ts';

const TURNS = ANSWERS.map(({ turn }) => turn);
const BARS = 34;

function Bars({ from, className }: { readonly from: number; readonly className: string }) {
  return (
    <span className="absolute inset-0 flex items-center justify-between">
      {Array.from({ length: BARS }, (_, bar) => (
        <span
          key={bar}
          className={cx('w-[3px] rounded-full forced-color-adjust-none', className)}
          style={{ height: `${String(100 * loudness(from + bar))}%` }}
        />
      ))}
    </span>
  );
}

interface AnswerCardProps {
  readonly answer: Answer;
  readonly current: boolean;
  readonly playing: boolean;
  /** The drawing moves: playing, and not waiting for the clip. */
  readonly moving: boolean;
  /** Changes when the clip starts over, so that the drawing does too. */
  readonly take: number;
  readonly rate: number;
  readonly onPlay: () => void;
}

function AnswerCard({ answer, current, playing, moving, take, rate, onPlay }: AnswerCardProps) {
  const { name, why, good, from, turn } = answer;
  const colour = cx(good ? 'bg-ok' : 'bg-bad', 'forced-colors:bg-[CanvasText]');
  return (
    <li
      aria-current={current && playing ? 'step' : undefined}
      className={cx(
        'flex flex-col gap-3 rounded-panel border bg-surface p-4 transition-colors sm:p-5',
        current && playing ? 'border-pen' : 'border-rule',
      )}
    >
      <div className="flex items-center gap-3">
        <h3 className={cx('text-base', good ? 'text-ok' : 'text-bad')}>{name}</h3>
        <Button
          variant="ghost"
          size="sm"
          className="ml-auto"
          aria-label={`Play the ${name.toLowerCase()} alone`}
          onClick={onPlay}
        >
          <Icon name="sound" size={18} />
        </Button>
      </div>
      <div aria-hidden="true" className="relative h-9">
        <Bars from={from} className="bg-edge/50 forced-colors:bg-[GrayText]" />
        {current && (
          <span
            key={take}
            className="absolute inset-0"
            // The colour moves along the drawing for as long as the clip lasts.
            style={{
              animation: `tt-hear ${String((turn.duration_ms ?? 0) / rate)}ms linear both`,
              animationPlayState: moving ? 'running' : 'paused',
            }}
          >
            <Bars from={from} className={colour} />
          </span>
        )}
      </div>
      <p className="text-lg leading-snug">“{turn.text}”</p>
      <p className="mt-auto text-sm text-graphite">{why}</p>
    </li>
  );
}

export function WeakAndStrong() {
  const mayPlay = useMayPlayAudio();
  const settings = useSettings().data;
  const rate = settings?.playback_rate ?? 1;
  const sound = mayPlay === true && settings?.audio_enabled !== false;
  /** The answer played from its own button, which stops there. */
  const [only, setOnly] = useState<number>();
  const player = useLessonPlayer({ turns: TURNS, startAt: 0, rate, sound, stopAfter: only });
  const { index, playing, finished, take } = player;
  const started = playing || finished || take > 0;
  const silent = mayPlay !== null && (!sound || player.soundFailed);

  return (
    <section
      aria-labelledby="hear-heading"
      className="mx-auto flex w-full max-w-4xl flex-col gap-4 rounded-dialog border border-rule bg-paper p-3 text-left sm:p-5"
    >
      <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
        <Button
          onClick={() => {
            setOnly(undefined);
            player.toggle();
          }}
          className="min-h-12 px-5"
        >
          <Icon name={playing ? 'pause' : 'play'} size={20} />
          {playing ? 'Pause' : finished ? 'Hear them again' : 'Hear the difference'}
        </Button>
        <div className="min-w-0 flex-1 basis-64">
          <h2 id="hear-heading" className="text-lg">
            “How would you start?”
          </h2>
          <p className="text-sm text-graphite">The same question, answered twice in 12 seconds.</p>
        </div>
      </div>
      <ol className="grid gap-3 sm:grid-cols-2 sm:gap-4">
        {ANSWERS.map((answer, at) => (
          <AnswerCard
            key={answer.name}
            answer={answer}
            current={started && at === index}
            playing={playing}
            moving={playing && !player.loading}
            take={take}
            rate={rate}
            onPlay={() => {
              setOnly(at);
              player.goTo(at);
              player.repeat();
            }}
          />
        ))}
      </ol>
      <p className="text-sm text-graphite">
        <span role="status">
          {silent && 'There is no sound here, so playing follows the words instead. '}
        </span>
        The voices are synthetic. This is from the lesson{' '}
        <TextLink to={`/learn/course/${LESSON_ID}`}>Initial approach</TextLink>.
      </p>
    </section>
  );
}
