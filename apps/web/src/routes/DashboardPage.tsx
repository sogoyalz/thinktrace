/**
 * Dashboard (/dashboard): today's goal, what to do next and why, and how practice is going.
 * Everything comes from the learner's own work. There is no overall score. What has not been
 * started takes one line, so that the page stays short enough to read.
 */
import type { UseQueryResult } from '@tanstack/react-query';
import { type ReactNode, useId } from 'react';
import { Badge } from '../components/ui/Badge.tsx';
import { ErrorState } from '../components/ui/ErrorState.tsx';
import { Icon } from '../components/ui/Icon.tsx';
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
  type AreaTotal,
  areaTotals,
  DUE_SECTION,
  isNew,
  itemPath,
  LEVEL_MEANINGS,
  plural,
  recentPath,
  reviewPath,
  targetPath,
} from '../features/dashboard/labels.ts';
import { ProblemTotals } from '../features/dashboard/ProblemTotals.tsx';
import { LevelBox, SkillTrend } from '../features/dashboard/SkillTrend.tsx';
import { MODE_LABELS, STATUS_LABELS, type StoredMode } from '../features/practice/labels.ts';
import { ratingLabel } from '../features/questions/labels.ts';
import { usePlan } from '../features/plan/api.ts';
import { ThisWeek } from '../features/plan/ThisWeek.tsx';
import { useSettings } from '../features/settings/settings.ts';
import { ZoneQuestion } from '../features/settings/ZoneQuestion.tsx';
import { cx } from '../lib/cx.ts';
import { useFirstAnswers } from '../lib/useFirstAnswers.ts';
import { formatDate, formatDay } from '../lib/format.ts';

const RECENT_SHOWN = 5;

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
      <h2 id={heading} className="text-xl">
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
    <div className="grid gap-5 lg:grid-cols-2 lg:items-center lg:gap-6">
      <div className="flex items-center gap-5">
        {goal > 0 && (
          <ProgressRing
            value={today.minutes}
            max={goal}
            label="Minutes practised today"
            size={72}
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
        <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 border-t border-rule pt-4 lg:border-t-0 lg:border-l lg:pt-0 lg:pl-6">
          <p className="flex min-w-0 flex-col">
            <span className="text-sm text-graphite">
              {resume.kind === 'session' ? 'You left a session open' : 'You were listening to'}
            </span>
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
            <ul className="-mx-5 divide-y divide-rule border-y border-rule sm:-mx-6">
              {found.map((item) => (
                <li
                  key={item.rule}
                  className="group relative flex items-center gap-4 px-5 py-3 transition-colors hover:bg-rail sm:px-6"
                >
                  <div className="flex min-w-0 flex-1 flex-col gap-0.5">
                    <RowLink to={targetPath(item.target, due.data?.items ?? [])}>
                      {item.title}
                    </RowLink>
                    <p className="text-sm text-graphite">Because {item.reason}</p>
                  </div>
                  <Icon name="chevron-right" size={18} className="shrink-0 text-graphite" />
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

/** When the next answer comes back, while there is none to go over today. */
function NextReview() {
  const queue = useReviewQueue();
  const settings = useSettings();
  if (!queue.data || queue.data.items.length > 0) return null;
  const next = queue.data.next_at;
  return (
    <p className="text-sm text-graphite">
      {next === null
        ? 'After you answer a question or a drill, it comes back here on the day to review it.'
        : `Nothing is due for review. The next one is on ${formatDay(next, settings.data?.timezone)}.`}
    </p>
  );
}

/** For somebody without a plan. One line, because not everybody wants one. */
function OfferPlan() {
  const plan = usePlan();
  if (plan.data !== null) return null;
  return (
    <p className="text-graphite">
      Preparing for an internship or an interview?{' '}
      <TextLink to="/plan">Make a plan, week by week</TextLink>
    </p>
  );
}

/** The answers to go over again. No panel while there are none. */
function Due() {
  const queue = useReviewQueue();
  const start = queue.data ? reviewPath(queue.data.items) : null;
  if (queue.data && start === null) return null;
  return (
    <Section title="Due for review" id={DUE_SECTION} className="scroll-mt-24">
      <Loaded query={queue} what="Reviews">
        {({ total, items }) => (
          <>
            <ul className="grid gap-x-10 sm:grid-cols-2">
              {items.map((item) => (
                <li
                  key={`${item.module_id}/${item.id}`}
                  className="relative flex flex-col border-t border-rule py-2"
                >
                  <RowLink to={itemPath(item)}>{item.title}</RowLink>
                  <span className="text-sm text-graphite">{item.module_title}</span>
                </li>
              ))}
            </ul>
            {total > items.length && (
              <p className="text-graphite">And {total - items.length} more after these.</p>
            )}
            {start !== null && (
              <ButtonLink to={start} variant="secondary" className="self-start">
                Start reviewing
              </ButtonLink>
            )}
          </>
        )}
      </Loaded>
    </Section>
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
            <p className="text-graphite">
              Your last {data.sessions === 1 ? 'session' : `${String(data.sessions)} sessions`} with
              feedback, oldest first. Not a grade.
            </p>
            <ul>
              {data.skills.map((skill) => (
                <SkillTrend key={skill.id} skill={skill} />
              ))}
            </ul>
            <details>
              <summary className="cursor-pointer text-pen">What the boxes mean</summary>
              <ul className="mt-2 flex flex-col gap-1.5">
                {(['found', 'partly', 'unchecked', 'conflict', 'not_observed'] as const).map(
                  (level) => (
                    <li key={level} className="flex items-center gap-3">
                      <LevelBox level={level} />
                      {LEVEL_MEANINGS[level]}
                    </li>
                  ),
                )}
              </ul>
            </details>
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
    <li className="relative grid grid-cols-[minmax(0,1fr)_auto] items-start gap-4 border-t border-rule py-2.5 first:border-t-0 first:pt-0">
      <div className="flex min-w-0 flex-col">
        <RowLink to={recentPath(recent)}>{recent.title}</RowLink>
        <span className="text-sm text-graphite">{detail}</span>
      </div>
      <div className="flex flex-col items-end gap-1 pt-0.5 text-sm text-graphite sm:flex-row-reverse sm:gap-3">
        {!active && formatDate(recent.when)}
        {active && <Badge tone="mark">{STATUS_LABELS.active}</Badge>}
      </div>
    </li>
  );
}

function AreaList({ areas }: { readonly areas: readonly AreaTotal[] }) {
  return (
    <ul className="flex flex-col gap-3">
      {areas.map((area) => (
        <li key={area.id} className="relative flex flex-col gap-1.5">
          <div className="flex flex-wrap items-baseline justify-between gap-x-4">
            <RowLink to={area.to}>{area.name}</RowLink>
            <span className="text-graphite tabular-nums">
              {area.done} of {area.total} {area.verb}
            </span>
          </div>
          <ProgressBar value={area.done} max={area.total} label={`${area.name} ${area.verb}`} />
        </li>
      ))}
    </ul>
  );
}

/** The problems have bars of their own, so here are the other areas: those begun, then the rest. */
function Areas({ summary }: { readonly summary: Summary }) {
  const areas = areaTotals(summary).filter((area) => area.id !== 'problems');
  const begun = areas.filter((area) => area.done > 0);
  const rest = areas.filter((area) => area.done === 0);
  return (
    <>
      {begun.length > 0 && <AreaList areas={begun} />}
      {rest.length > 0 && (
        <details>
          <summary className="cursor-pointer text-pen">
            {begun.length === 0 ? 'Lessons, questions and drills' : 'Other areas'}: {rest.length}{' '}
            not started
          </summary>
          <ul className="mt-2 grid gap-x-8 gap-y-1 sm:grid-cols-2">
            {rest.map((area) => (
              <li key={area.id} className="flex flex-wrap justify-between gap-x-3">
                <TextLink to={area.to}>{area.name}</TextLink>
                <span className="text-graphite tabular-nums">{area.total}</span>
              </li>
            ))}
          </ul>
        </details>
      )}
    </>
  );
}

export function DashboardPage() {
  const summary = useSummary();
  const plan = usePlan();
  // What the panels at the top are made of; further down each waits for its own.
  const { waiting } = useFirstAnswers(
    summary,
    useSettings(),
    useRecommendations(),
    useReviewQueue(),
    useSkills(),
    plan,
  );
  const newHere = summary.data !== undefined && isNew(summary.data);
  const heading = <h1 className="text-4xl">Dashboard</h1>;
  if (waiting) {
    return (
      <div className="flex flex-col gap-5 sm:gap-6">
        {heading}
        <Skeleton label="Loading your dashboard" lines={8} />
      </div>
    );
  }
  return (
    <div className="flex flex-col gap-5 sm:gap-6">
      {heading}
      <ZoneQuestion />

      <Section title="Today">
        <Loaded query={summary} what="Today">
          {(data) => <Today summary={data} />}
        </Loaded>
      </Section>

      {(plan.isError || plan.data) && (
        <Section title="Your plan">
          <Loaded query={plan} what="Your plan">
            {(data) => data && <ThisWeek plan={data} />}
          </Loaded>
        </Section>
      )}

      <Section title={newHere ? 'Where to start' : 'What to do next'}>
        <Suggestions newHere={newHere} />
        <NextReview />
        <OfferPlan />
      </Section>

      <Due />

      <div className="grid gap-5 sm:gap-6 lg:grid-cols-2">
        <div className="flex min-w-0 flex-col gap-5 sm:gap-6">
          <Section title="How you explain">
            <SkillsPanel />
          </Section>
          <Section title="Recent work">
            <Loaded query={summary} what="Recent work">
              {(data) =>
                data.recent.length === 0 ? (
                  <p>Your sessions and answers show here, newest first.</p>
                ) : (
                  <>
                    <ul>
                      {data.recent.slice(0, RECENT_SHOWN).map((recent) => (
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
        <div className="flex min-w-0 flex-col gap-5 sm:gap-6">
          <Section title="Progress">
            <Loaded query={summary} what="Progress">
              {(data) => (
                <>
                  <ProblemTotals problems={data.problems} />
                  <Areas summary={data} />
                </>
              )}
            </Loaded>
          </Section>
          <Section title="Your last 12 weeks">
            <ActivityPanel streak={summary.data?.streak} />
          </Section>
        </div>
      </div>
    </div>
  );
}
