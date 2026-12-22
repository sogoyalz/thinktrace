/**
 * Dashboard (/dashboard): today's goal, what to do next and why, and how practice is going.
 * Everything comes from the learner's own work. There is no overall score.
 */
import type { UseQueryResult } from '@tanstack/react-query';
import { type ReactNode, useId } from 'react';
import { Badge } from '../components/ui/Badge.tsx';
import { ErrorState } from '../components/ui/ErrorState.tsx';
import { ButtonLink, RowLink, TextLink } from '../components/ui/Link.tsx';
import { ProgressBar } from '../components/ui/ProgressBar.tsx';
import { ProgressRing } from '../components/ui/ProgressRing.tsx';
import { Skeleton } from '../components/ui/Skeleton.tsx';
import { ActivityCalendar } from '../features/dashboard/ActivityCalendar.tsx';
import {
  type Recent,
  type Summary,
  useActivity,
  useRecommendations,
  useReviewQueue,
  useSkills,
  useSummary,
} from '../features/dashboard/api.ts';
import {
  areaTotals,
  DUE_SECTION,
  isNew,
  itemPath,
  plural,
  recentPath,
  reviewPath,
  targetPath,
} from '../features/dashboard/labels.ts';
import { ProblemTotals } from '../features/dashboard/ProblemTotals.tsx';
import { SkillTrend } from '../features/dashboard/SkillTrend.tsx';
import { MODE_LABELS, STATUS_LABELS, type StoredMode } from '../features/practice/labels.ts';
import { ratingLabel } from '../features/questions/labels.ts';
import { useSettings } from '../features/settings/settings.ts';
import { cx } from '../lib/cx.ts';
import { formatDay, formatWhen } from '../lib/format.ts';

function Section({
  title,
  id,
  className,
  children,
}: {
  readonly title: string;
  readonly id?: string;
  readonly className?: string;
  readonly children: ReactNode;
}) {
  const heading = useId();
  return (
    <section
      id={id}
      aria-labelledby={heading}
      className={cx(
        'flex min-w-0 flex-col gap-4 rounded-panel border border-rule bg-surface p-5 sm:p-6',
        className,
      )}
    >
      <h2 id={heading} className="text-lg">
        {title}
      </h2>
      {children}
    </section>
  );
}

/** A panel's own loading and error states, so one that fails leaves the others usable. */
function Loaded<T>({
  query,
  what,
  children,
}: {
  readonly query: UseQueryResult<T>;
  readonly what: string;
  readonly children: (data: T) => ReactNode;
}) {
  if (query.data !== undefined) return children(query.data);
  if (query.isError) {
    return (
      <ErrorState
        title={`${what} could not be loaded`}
        error={query.error}
        headingLevel={3}
        onRetry={() => {
          void query.refetch();
        }}
      />
    );
  }
  return <Skeleton label={`Loading: ${what.toLowerCase()}`} lines={4} />;
}

function Today({ summary }: { readonly summary: Summary }) {
  const { today, resume } = summary;
  const goal = today.goal_minutes;
  const left = goal - today.minutes;
  const done = [
    ...(today.sessions > 0 ? [plural(today.sessions, 'session')] : []),
    ...(today.attempts > 0 ? [plural(today.attempts, 'answer')] : []),
  ].join(' and ');
  return (
    <div className="flex flex-col gap-5">
      <div className="flex items-center gap-5">
        {goal > 0 && (
          <ProgressRing
            value={today.minutes}
            max={goal}
            label="Minutes practised today"
            size={112}
          />
        )}
        <div className="flex flex-col gap-1">
          <p className="text-lg font-semibold">
            {goal === 0
              ? `${plural(today.minutes, 'minute')} today`
              : left <= 0
                ? 'You reached today’s goal'
                : today.minutes === 0
                  ? `Your goal today is ${plural(goal, 'minute')}`
                  : `${plural(left, 'minute')} to go today`}
          </p>
          <p className="text-graphite">
            {today.minutes > goal && goal > 0 && `${plural(today.minutes, 'minute')} so far. `}
            {done === '' ? 'Nothing saved yet today.' : `${done} saved.`}{' '}
            <TextLink to="/settings">Change your goal</TextLink>
          </p>
        </div>
      </div>
      {resume && (
        <div className="flex flex-col items-start gap-2 border-t border-rule pt-4">
          <p>
            <span className="text-graphite">
              {resume.kind === 'session' ? 'You left a session open:' : 'You were listening to:'}
            </span>{' '}
            <span className="font-semibold">{resume.title}</span>
          </p>
          <ButtonLink
            to={
              resume.kind === 'session'
                ? `/practice/session/${resume.id}`
                : `/learn/${resume.detail}/${resume.id}`
            }
          >
            Continue
          </ButtonLink>
        </div>
      )}
    </div>
  );
}

function Suggestions({ newHere }: { readonly newHere: boolean }) {
  const suggestions = useRecommendations();
  const due = useReviewQueue();
  const settings = useSettings();
  return (
    <Loaded query={suggestions} what="Suggestions">
      {(found) => (
        <>
          {newHere && (
            <p className="max-w-prose">
              Your progress appears here once you start. Any of these is a good first step.
            </p>
          )}
          {newHere && settings.data?.onboarded_at === null && (
            <p>
              <TextLink to="/onboarding">Set your daily goal and how you want to answer</TextLink>
            </p>
          )}
          {found.length === 0 ? (
            <p>
              You are up to date. Pick anything you like from{' '}
              <TextLink to="/practice">the problems</TextLink> or{' '}
              <TextLink to="/drills">the drills</TextLink>.
            </p>
          ) : (
            <ul className="flex flex-col">
              {found.map((item) => (
                <li
                  key={item.rule}
                  className="relative flex flex-col gap-0.5 border-t border-rule py-3 first:border-t-0 first:pt-0"
                >
                  <RowLink to={targetPath(item.target, due.data?.items ?? [])}>
                    {item.title}
                  </RowLink>
                  <p className="max-w-prose text-sm text-graphite">Because {item.reason}</p>
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </Loaded>
  );
}

function ActivityPanel({ streak }: { readonly streak: Summary['streak'] | undefined }) {
  const activity = useActivity();
  return (
    <>
      {streak && (
        <p>
          {streak.current === 0 ? (
            streak.best === 0 ? (
              'Practise on any day to start a streak.'
            ) : (
              `Your longest streak is ${plural(streak.best, 'day')}. Practise today to start another.`
            )
          ) : (
            <>
              <span className="font-semibold">{plural(streak.current, 'day')} in a row.</span>{' '}
              {streak.current === streak.best
                ? 'That is your longest so far.'
                : `Your longest is ${plural(streak.best, 'day')}.`}
            </>
          )}
        </p>
      )}
      <Loaded query={activity} what="Your activity">
        {(data) => <ActivityCalendar activity={data} />}
      </Loaded>
    </>
  );
}

function Due() {
  const queue = useReviewQueue();
  const settings = useSettings();
  return (
    <Loaded query={queue} what="Reviews">
      {({ total, items, next_at }) => {
        const start = reviewPath(items);
        if (start === null) {
          return (
            <p className="max-w-prose">
              Nothing is due.{' '}
              {next_at === null
                ? 'After you answer a question or a drill, it comes back here on the day to review it.'
                : `Your next review is on ${formatDay(next_at, settings.data?.timezone)}.`}
            </p>
          );
        }
        return (
          <>
            <ul className="flex flex-col">
              {items.map((item) => (
                <li
                  key={`${item.module_id}/${item.id}`}
                  className="relative flex flex-col border-t border-rule py-2 first:border-t-0 first:pt-0"
                >
                  <RowLink to={itemPath(item)}>{item.title}</RowLink>
                  <span className="text-sm text-graphite">{item.module_title}</span>
                </li>
              ))}
            </ul>
            {total > items.length && (
              <p className="text-graphite">And {total - items.length} more after these.</p>
            )}
            <ButtonLink to={start} variant="secondary" className="self-start">
              Start reviewing
            </ButtonLink>
          </>
        );
      }}
    </Loaded>
  );
}

function SkillsPanel() {
  const skills = useSkills();
  return (
    <Loaded query={skills} what="Feedback on your explanations">
      {(data) =>
        data.sessions === 0 ? (
          <p className="max-w-prose">
            After a practice session you see what fixed rules found in six parts of your
            explanation. What they found from session to session shows here.
          </p>
        ) : (
          <>
            <p className="max-w-prose text-graphite">
              From your last {data.sessions === 1 ? 'session' : `${String(data.sessions)} sessions`}
              . A full box means the rules found what they look for, a low one that they found some
              of it, and a dashed one that there was nothing to go on. None of these is a grade: the
              rules see words, not whether your reasoning is right.
            </p>
            <ul>
              {data.skills.map((skill) => (
                <SkillTrend key={skill.id} skill={skill} />
              ))}
            </ul>
          </>
        )
      }
    </Loaded>
  );
}

function RecentRow({ recent }: { readonly recent: Recent }) {
  const active = recent.status === 'active';
  const detail =
    recent.kind === 'session'
      ? MODE_LABELS[recent.mode as StoredMode].name
      : [recent.module_title, recent.rating === null ? null : ratingLabel(recent.rating)]
          .filter((part) => part !== null && part !== '')
          .join('. ');
  return (
    <li className="relative grid gap-1 border-t border-rule py-3 first:border-t-0 first:pt-0 sm:grid-cols-[minmax(0,1fr)_auto] sm:gap-6">
      <div className="flex min-w-0 flex-col">
        <RowLink to={recentPath(recent)}>{recent.title}</RowLink>
        <span className="text-sm text-graphite">{detail}</span>
      </div>
      <div className="flex items-center gap-3 text-sm text-graphite">
        {active && <Badge tone="mark">{STATUS_LABELS.active}</Badge>}
        {formatWhen(recent.when)}
      </div>
    </li>
  );
}

function Areas({ summary }: { readonly summary: Summary }) {
  return (
    <ul className="grid gap-x-10 gap-y-5 sm:grid-cols-2 lg:grid-cols-3">
      {areaTotals(summary).map((area) => (
        <li key={area.id} className="relative flex flex-col gap-2">
          <div className="flex flex-wrap items-baseline justify-between gap-x-4">
            <RowLink to={area.to}>{area.name}</RowLink>
            <span className="text-sm text-graphite tabular-nums">
              {area.done} of {area.total} {area.verb}
            </span>
          </div>
          <ProgressBar value={area.done} max={area.total} label={`${area.name} ${area.verb}`} />
        </li>
      ))}
    </ul>
  );
}

export function DashboardPage() {
  const summary = useSummary();
  const newHere = summary.data !== undefined && isNew(summary.data);
  return (
    <div className="flex flex-col gap-5 sm:gap-6">
      <h1 className="mb-2 text-3xl">Dashboard</h1>

      <div className="grid gap-5 sm:gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
        <Section title="Today">
          <Loaded query={summary} what="Today">
            {(data) => <Today summary={data} />}
          </Loaded>
        </Section>
        <Section title={newHere ? 'Where to start' : 'What to do next'}>
          <Suggestions newHere={newHere} />
        </Section>
      </div>

      <div className="grid gap-5 sm:gap-6 lg:grid-cols-2">
        <Section title="Your last 12 weeks">
          <ActivityPanel streak={summary.data?.streak} />
        </Section>
        <Section title="Due for review" id={DUE_SECTION} className="scroll-mt-24">
          <Due />
        </Section>
      </div>

      <div className="grid gap-5 sm:gap-6 lg:grid-cols-2">
        <Section title="How you explain">
          <SkillsPanel />
        </Section>
        <Section title="Problems">
          <Loaded query={summary} what="Problems">
            {(data) => <ProblemTotals problems={data.problems} />}
          </Loaded>
        </Section>
      </div>

      <Section title="Progress by area">
        <Loaded query={summary} what="Progress">
          {(data) => <Areas summary={data} />}
        </Loaded>
      </Section>

      <Section title="Recent work">
        <Loaded query={summary} what="Recent work">
          {(data) =>
            data.recent.length === 0 ? (
              <p>Your sessions and answers show here, newest first.</p>
            ) : (
              <>
                <ul>
                  {data.recent.map((recent) => (
                    <RecentRow key={recent.id} recent={recent} />
                  ))}
                </ul>
                <p>
                  <TextLink to="/history">All your sessions</TextLink>
                </p>
              </>
            )
          }
        </Loaded>
      </Section>
    </div>
  );
}
