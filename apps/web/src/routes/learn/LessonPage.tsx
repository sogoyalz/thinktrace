/**
 * The lesson player (/learn/course/:id, /learn/algohear/:id, /learn/interviews/:id): the words
 * turn by turn with the current turn marked, sound when this learner may have it, the code of
 * an interview, a chapter's exercise, and the learner's place.
 */
import { useEffect, useEffectEvent, useRef, useState } from 'react';
import { Navigate, useLocation, useParams } from 'react-router';
import { Badge } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { EmptyState } from '../../components/ui/EmptyState.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { loginPath } from '../../features/auth/paths.ts';
import { useSession } from '../../features/auth/session.ts';
import { useSiteFlags } from '../../features/auth/siteFlags.ts';
import { LessonCode } from '../../features/learn/LessonCode.tsx';
import { LessonExercise } from '../../features/learn/LessonExercise.tsx';
import { PlayerControls } from '../../features/learn/PlayerControls.tsx';
import { Transcript } from '../../features/learn/Transcript.tsx';
import { type Lesson, useLesson, useLessons } from '../../features/learn/api.ts';
import {
  ALL_OF_SECTION,
  INTERVIEW_VERSIONS,
  SECTION_NAMES,
  exerciseText,
  interviewVersion,
  lessonPath,
  shortTitle,
  speakerName,
} from '../../features/learn/labels.ts';
import { useListening } from '../../features/learn/listening.ts';
import { useLessonPlayer } from '../../features/learn/useLessonPlayer.ts';
import { useSavedPlace } from '../../features/learn/useSavedPlace.ts';
import { useSettings } from '../../features/settings/settings.ts';
import { isApiError } from '../../lib/api/errors.ts';
import { formatMinutes } from '../../lib/format.ts';
import { usePageTitle } from '../../stores/pageTitle.ts';

const FICTIONAL =
  'The people in this lesson are made up, and their voices are synthetic. It is not a recording of a real interview.';

/** Whether this learner may hear audio: yes, no, or not known yet. */
function useMayPlayAudio(): boolean | null {
  const { user, status } = useSession();
  const flags = useSiteFlags();
  if (status === 'pending') return null;
  if (user) return user.can_play_audio;
  return flags.isPending ? null : (flags.data?.audio_public ?? false);
}

/** What else to open: the next lesson, or the same problem told another way. */
function KeepGoing({ lesson }: { readonly lesson: Lesson }) {
  const { data } = useLessons();
  const others = (data ?? []).filter((item) => item.module_id === lesson.module_id);
  const versions =
    lesson.module_kind === 'interviews'
      ? others.filter((item) => item.problem_id === lesson.problem_id && item.id !== lesson.id)
      : [];
  const at = others.findIndex((item) => item.id === lesson.id);
  const next = lesson.module_kind === 'interviews' || at < 0 ? undefined : others[at + 1];
  return (
    <nav aria-labelledby="keep-going" className="flex flex-col gap-3 border-t border-rule pt-6">
      <h2 id="keep-going" className="text-xl">
        Keep going
      </h2>
      <ul className="flex flex-col gap-2">
        {next && (
          <li>
            Next: <TextLink to={lessonPath(next)}>{shortTitle(next)}</TextLink>
          </li>
        )}
        {versions.map((item) => {
          const version = interviewVersion(item.category);
          return (
            <li key={item.id}>
              {version ? `${INTERVIEW_VERSIONS[version]}: ` : ''}
              <TextLink to={lessonPath(item)}>{item.title}</TextLink>
              {item.id === lesson.compare_with && (
                <span className="text-graphite"> (compare it with this one)</span>
              )}
            </li>
          );
        })}
        {lesson.problem_id !== null && (
          <li>
            Your turn:{' '}
            <TextLink to={`/practice/${lesson.problem_id}/setup`}>
              practise {lesson.problem_title ?? 'this problem'} yourself
            </TextLink>
          </li>
        )}
        <li>
          <TextLink to={`/learn?show=${lesson.module_kind}`}>
            {ALL_OF_SECTION[lesson.module_kind]}
          </TextLink>
        </li>
      </ul>
    </nav>
  );
}

function Player({ lesson }: { readonly lesson: Lesson }) {
  const { user, status } = useSession();
  const { pathname } = useLocation();
  const settings = useSettings().data;
  const listening = useListening();
  const mayPlay = useMayPlayAudio();
  const title = shortTitle(lesson);
  usePageTitle(title);

  const { progress } = lesson;
  const complete = progress?.completed_at != null;
  // A finished lesson opens at the start; any other where the learner left off.
  const [startAt] = useState(() =>
    complete ? 0 : Math.min(progress?.last_turn_index ?? 0, lesson.turns.length - 1),
  );
  const [resumed, setResumed] = useState(startAt > 0);

  const rate = listening.rate ?? settings?.playback_rate ?? 1;
  const wantsSound = listening.audio ?? settings?.audio_enabled ?? true;
  const soundOn = mayPlay === true && wantsSound;
  const captionsOn = listening.captions ?? settings?.captions_on ?? true;
  const player = useLessonPlayer({
    turns: lesson.turns,
    startAt,
    rate,
    sound: soundOn,
  });
  const { index, playing } = player;
  const place = useSavedPlace({ lessonId: lesson.id, index, signedIn: user !== null });

  // K, J, L and R work while focus is inside the player, never across the whole page, so they
  // do not take keys from a screen reader or from typing (WCAG 2.1.4).
  const root = useRef<HTMLElement>(null);
  const onShortcut = useEffectEvent((event: KeyboardEvent) => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.repeat) return;
    if (event.target instanceof HTMLElement && event.target.closest('input, select, textarea')) {
      return;
    }
    const actions: Readonly<Record<string, () => void>> = {
      k: player.toggle,
      j: player.previous,
      l: player.next,
      r: player.repeat,
    };
    const action = actions[event.key.toLowerCase()];
    if (action === undefined) return;
    event.preventDefault();
    action();
  });
  useEffect(() => {
    const element = root.current;
    if (element === null) return;
    element.addEventListener('keydown', onShortcut);
    return () => {
      element.removeEventListener('keydown', onShortcut);
    };
  }, []);

  const turn = lesson.turns[index];
  const exercise = lesson.module_kind === 'course' ? exerciseText(lesson.turns) : null;
  const hasCode = lesson.code.length > 0;
  const minutes = formatMinutes(
    lesson.turns.reduce((total, item) => total + (item.duration_ms ?? 0), 0),
  );
  // Read out as the lesson moves, except over the sound itself.
  const moved = player.take > 0 || playing;
  const announced =
    moved && turn && !(playing && player.audible)
      ? `Turn ${String(index + 1)}. ${speakerName(turn.speaker_role)}: ${turn.text}`
      : '';

  return (
    <div className="flex flex-col gap-8">
      <header className="flex max-w-prose flex-col items-start gap-3">
        <TextLink to={`/learn?show=${lesson.module_kind}`} className="text-sm">
          {SECTION_NAMES[lesson.module_kind]}
        </TextLink>
        <h1 className="text-3xl">{title}</h1>
        <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-graphite">
          {lesson.turns.length} turns, {minutes}
          {complete && <Badge tone="success">Complete</Badge>}
        </p>
        {resumed && (
          <p className="flex flex-wrap items-center gap-x-3 gap-y-1">
            You left off at turn {startAt + 1}.
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setResumed(false);
                player.goTo(0);
              }}
            >
              Start from the beginning
            </Button>
          </p>
        )}
        {mayPlay === false && (
          <p className="flex items-start gap-2 text-graphite">
            <Icon name="captions" className="mt-1 shrink-0" />
            Audio is not available yet. Read along instead: Play moves through the turns at speaking
            pace.
          </p>
        )}
      </header>

      <div
        className={
          hasCode ? 'grid gap-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]' : 'max-w-[46rem]'
        }
      >
        <section ref={root} aria-label="Lesson player" className="flex min-w-0 flex-col gap-3">
          <PlayerControls
            player={player}
            rate={rate}
            onRate={(value) => {
              listening.choose({ rate: value });
            }}
            soundOn={mayPlay === true ? wantsSound : null}
            onSound={(on) => {
              listening.choose({ audio: on });
            }}
            captionsOn={captionsOn}
            onCaptions={(on) => {
              listening.choose({ captions: on });
            }}
          />
          <div role="status">
            {player.soundFailed && (
              <p className="flex flex-wrap items-center gap-x-3 gap-y-1 rounded-control bg-warn-soft px-3 py-2">
                The audio could not be played, so the lesson carries on as text.
              </p>
            )}
          </div>
          {player.soundFailed && (
            <Button
              variant="secondary"
              size="sm"
              className="self-start"
              onClick={player.retrySound}
            >
              Try the audio again
            </Button>
          )}
          <Transcript
            turns={lesson.turns}
            index={index}
            playing={playing}
            showWords={captionsOn || !player.audible}
            onSelect={player.goTo}
          />
          <p role="status" className="sr-only">
            {announced}
          </p>
          <details>
            <summary className="cursor-pointer font-semibold text-pen">Keyboard shortcuts</summary>
            <p className="mt-2 max-w-prose text-graphite">
              With the focus on any button in the player: <kbd>K</kbd> plays or pauses, <kbd>J</kbd>{' '}
              goes back a turn, <kbd>L</kbd> goes forward and <kbd>R</kbd> repeats the turn.
            </p>
          </details>
        </section>
        {hasCode && (
          <div className="min-w-0 lg:sticky lg:top-4 lg:max-h-[calc(100dvh-2rem)] lg:self-start lg:overflow-y-auto">
            <LessonCode lesson={lesson} index={index} />
          </div>
        )}
      </div>

      {exercise !== null && status !== 'pending' && (
        <LessonExercise
          key={user?.id ?? 'guest'}
          lessonId={lesson.id}
          exercise={exercise}
          owner={user?.id ?? null}
        />
      )}

      <section aria-label="Your progress" className="flex flex-col items-start gap-2">
        {user ? (
          <>
            <Button
              variant={complete ? 'secondary' : 'primary'}
              onClick={() => {
                place.setComplete(!complete);
              }}
            >
              {complete ? 'Mark as not complete' : 'Mark as complete'}
            </Button>
            <p role="status" className={place.failed ? 'text-bad' : 'text-sm text-graphite'}>
              {place.failed
                ? 'Your place could not be saved. It is tried again when you move to another turn.'
                : 'Your place is saved as you go.'}
            </p>
          </>
        ) : (
          status === 'success' && (
            <p>
              <TextLink to={loginPath(pathname)}>Sign in</TextLink> to keep your place and mark
              lessons as complete.
            </p>
          )
        )}
      </section>

      <KeepGoing lesson={lesson} />
      <p className="max-w-prose text-sm text-graphite">{lesson.group.disclosure ?? FICTIONAL}</p>
    </div>
  );
}

export function LessonPage() {
  const { lessonId = '' } = useParams();
  const { pathname } = useLocation();
  const lesson = useLesson(lessonId);

  if (lesson.isPending) return <Skeleton label="Loading the lesson" lines={8} />;
  if (lesson.isError) {
    if (isApiError(lesson.error) && (lesson.error.status === 404 || lesson.error.status === 422)) {
      return (
        <div className="flex flex-col gap-6">
          <h1 className="text-3xl">Lesson not found</h1>
          <EmptyState
            title="There is no lesson at this address"
            action={<ButtonLink to="/learn">See all lessons</ButtonLink>}
          >
            <p>It may have been renamed, or the link may be cut short.</p>
          </EmptyState>
        </div>
      );
    }
    return (
      <div className="flex flex-col gap-6">
        <h1 className="text-3xl">Lesson</h1>
        <ErrorState
          title="The lesson could not be loaded"
          error={lesson.error}
          onRetry={() => {
            void lesson.refetch();
          }}
        />
      </div>
    );
  }
  const path = lessonPath(lesson.data);
  if (pathname !== path) return <Navigate to={path} replace />;
  return <Player key={lesson.data.id} lesson={lesson.data} />;
}
