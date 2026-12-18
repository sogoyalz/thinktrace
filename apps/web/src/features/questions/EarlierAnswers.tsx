/** The learner's earlier answers to a question, closed until they ask for them. */
import { useState } from 'react';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { Pagination } from '../../components/ui/Pagination.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { formatWhen } from '../../lib/format.ts';
import { ATTEMPT_PAGE_SIZE, type Attempt, type Question, useAttempts } from './api.ts';
import { ratingLabel } from './labels.ts';

function Answer({ attempt }: { readonly attempt: Attempt }) {
  const check = attempt.self_check;
  const covered = check ? Object.values(check.covered).flat().length : 0;
  return (
    <li className="flex flex-col gap-1 border-t border-rule py-3">
      <p className="text-sm text-graphite">
        <time dateTime={attempt.created_at}>{formatWhen(attempt.created_at)}</time>
        {attempt.rating !== null && `. ${ratingLabel(attempt.rating)}`}
        {check && `. ${String(covered)} of ${String(check.total)} points covered.`}
      </p>
      {attempt.answer_text === null ? (
        <p className="text-graphite">Answered out loud, so there is no text.</p>
      ) : (
        <p className="[overflow-wrap:anywhere] whitespace-pre-wrap">{attempt.answer_text}</p>
      )}
    </li>
  );
}

function AnswerList({ question }: { readonly question: Question }) {
  const [page, setPage] = useState(1);
  const attempts = useAttempts(question, page);
  if (attempts.isPending) return <Skeleton label="Loading your earlier answers" lines={3} />;
  if (attempts.isError) {
    return (
      <ErrorState
        title="Your earlier answers could not be loaded"
        error={attempts.error}
        onRetry={() => {
          void attempts.refetch();
        }}
      />
    );
  }
  return (
    <>
      <ol aria-label="Earlier answers, newest first">
        {attempts.data.items.map((attempt) => (
          <Answer key={attempt.id} attempt={attempt} />
        ))}
      </ol>
      <Pagination
        label="Earlier answer pages"
        page={page}
        pageSize={ATTEMPT_PAGE_SIZE}
        total={attempts.data.total}
        onPageChange={setPage}
      />
    </>
  );
}

export function EarlierAnswers({ question }: { readonly question: Question }) {
  const [open, setOpen] = useState(false);
  const count = question.progress?.attempts_count ?? 0;
  if (count === 0) return null;
  return (
    <details
      className="max-w-prose"
      onToggle={(event) => {
        setOpen(event.currentTarget.open);
      }}
    >
      <summary className="cursor-pointer font-semibold text-pen">
        Your earlier answers ({count})
      </summary>
      <div className="mt-3 flex flex-col gap-3">{open && <AnswerList question={question} />}</div>
    </details>
  );
}
