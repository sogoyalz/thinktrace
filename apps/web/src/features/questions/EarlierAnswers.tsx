/** The learner's earlier answers to a question or drill, closed until they ask for them. */
import { useState } from 'react';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { Pagination } from '../../components/ui/Pagination.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { SavedRecording } from '../recordings/SavedRecording.tsx';
import { formatWhen } from '../../lib/format.ts';
import { pointsFound } from './check.ts';
import {
  ATTEMPT_PAGE_SIZE,
  type Attempt,
  type ItemKey,
  type ItemProgress,
  useAttempts,
} from './api.ts';
import { CodeBlock } from './CodeBlock.tsx';
import { findingText, ratingLabel } from './labels.ts';

type ChoiceName = (choice: string) => string;

/** What they chose, listed or wrote in a drill. */
function Response({
  attempt,
  choiceName,
}: {
  readonly attempt: Attempt;
  readonly choiceName: ChoiceName;
}) {
  const { choice, findings, code, tests } = attempt.response ?? {};
  const correct = attempt.auto_check?.choice?.correct;
  return (
    <>
      {choice != null && (
        <p>
          You chose: {choiceName(choice)}.
          {correct !== undefined && (correct ? ' That was right.' : ' That was not right.')}
        </p>
      )}
      {findings != null && (
        <ul className="flex list-disc flex-col gap-1 pl-6">
          {findings.map((finding, at) => (
            <li key={at}>{findingText(finding)}</li>
          ))}
        </ul>
      )}
      {tests != null && (
        <p>
          Your code passed {tests.passed} of {tests.total} cases.
        </p>
      )}
      {code != null && <CodeBlock label="Your code" code={code} />}
    </>
  );
}

function Answer({
  attempt,
  choiceName,
}: {
  readonly attempt: Attempt;
  readonly choiceName: ChoiceName;
}) {
  const check = attempt.self_check;
  const covered = check ? Object.values(check.covered).flat().length : 0;
  const found = pointsFound(attempt.auto_check);
  return (
    <li className="flex flex-col gap-1 border-t border-rule py-3">
      <p className="text-sm text-graphite">
        <time dateTime={attempt.created_at}>{formatWhen(attempt.created_at)}</time>
        {attempt.rating !== null && `. ${ratingLabel(attempt.rating)}`}
        {check &&
          check.total > 0 &&
          `. ${String(covered)} of ${String(check.total)} points covered.`}
        {found !== null && found > 0 && ` ${String(found)} found in your words.`}
      </p>
      <Response attempt={attempt} choiceName={choiceName} />
      {attempt.answer_text === null ? (
        attempt.answer_mode === 'spoken' &&
        attempt.recording === null &&
        attempt.response?.choice == null && (
          <p className="text-graphite">Answered out loud, so there is no text.</p>
        )
      ) : (
        <p className="[overflow-wrap:anywhere] whitespace-pre-wrap">{attempt.answer_text}</p>
      )}
      {attempt.recording !== null && (
        <SavedRecording
          recording={attempt.recording}
          label={`Your spoken answer, ${formatWhen(attempt.created_at)}`}
        />
      )}
    </li>
  );
}

interface EarlierAnswersProps {
  readonly item: ItemKey & { readonly progress?: ItemProgress | null | undefined };
  /** The words for a choice made in a drill. */
  readonly choiceName?: ChoiceName;
}

function AnswerList({ item, choiceName = String }: EarlierAnswersProps) {
  const [page, setPage] = useState(1);
  const attempts = useAttempts(item, page);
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
          <Answer key={attempt.id} attempt={attempt} choiceName={choiceName} />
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

export function EarlierAnswers(props: EarlierAnswersProps) {
  const [open, setOpen] = useState(false);
  const count = props.item.progress?.attempts_count ?? 0;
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
      <div className="mt-3 flex flex-col gap-3">{open && <AnswerList {...props} />}</div>
    </details>
  );
}
