/** The parts of an answer page that questions and drills share. */
import { type ReactNode, useEffect, useId, useRef, useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Checkbox } from '../../components/ui/Checkbox.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { ButtonLink } from '../../components/ui/Link.tsx';
import { RadioGroup } from '../../components/ui/RadioGroup.tsx';
import { formatDay } from '../../lib/format.ts';
import { useSettings } from '../settings/settings.ts';
import type { AttemptSaved, useSaveAttempt } from './api.ts';
import type { Checklist } from './content.ts';
import { RATINGS, type Rating } from './labels.ts';
import type { SetPlace } from './questionSet.ts';

export function PlainList({
  title,
  items,
  children,
}: {
  readonly title: string;
  readonly items: readonly string[];
  readonly children?: ReactNode;
}) {
  if (items.length === 0) return null;
  return (
    <section aria-label={title} className="flex flex-col gap-2">
      <h3 className="text-lg">{title}</h3>
      {children}
      <ul className="flex list-disc flex-col gap-1 pl-6">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </section>
  );
}

export function PointChecklist({
  list,
  covered,
  disabled,
  onChange,
}: {
  readonly list: Checklist;
  readonly covered: readonly number[];
  readonly disabled: boolean;
  readonly onChange: (covered: readonly number[]) => void;
}) {
  return (
    <fieldset className="flex flex-col gap-3" disabled={disabled}>
      <legend className="mb-2 font-casual text-lg font-bold">{list.title}</legend>
      {list.points.map((point, at) => (
        <Checkbox
          key={point}
          label={point}
          checked={covered.includes(at)}
          onChange={(event) => {
            onChange(
              event.target.checked ? [...covered, at] : covered.filter((item) => item !== at),
            );
          }}
        />
      ))}
    </fieldset>
  );
}

interface RateAndSaveProps {
  readonly one: string;
  readonly save: ReturnType<typeof useSaveAttempt>;
  readonly onSave: (rating: number) => void;
}

/** The learner's own rating of their answer, and the save button. */
export function RateAndSave({ one, save, onSave }: RateAndSaveProps) {
  const [rating, setRating] = useState<Rating | null>(null);
  const [needsRating, setNeedsRating] = useState(false);
  const name = useId();
  const submit = () => {
    if (rating === null) {
      setNeedsRating(true);
      document.getElementById(`${name}-0`)?.focus();
    } else onSave(Number(rating));
  };
  return (
    <section
      aria-label="Rate and save"
      className="flex flex-col items-start gap-4 rounded-panel border border-rule bg-surface p-5"
    >
      <RadioGroup
        legend="How did it go?"
        name={name}
        hint={`Your choice sets when this ${one} comes back for review.`}
        options={RATINGS}
        value={rating}
        onChange={(value) => {
          setRating(value);
          setNeedsRating(false);
        }}
        error={needsRating ? 'Choose how it went, then save.' : undefined}
      />
      {save.isError ? (
        <ErrorState title="Your answer was not saved" error={save.error} onRetry={submit} />
      ) : (
        <Button loading={save.isPending} onClick={submit}>
          Save my answer
        </Button>
      )}
    </section>
  );
}

interface SavedProps {
  readonly one: string;
  readonly saved: AttemptSaved;
  readonly place: SetPlace | null;
  /** Where to go next: the next one, or the list. */
  readonly next: { readonly to: string; readonly label: string };
  readonly onAgain: () => void;
}

/** After saving: when it comes back, and where to go next. */
export function Saved({ one, saved, place, next, onAgain }: SavedProps) {
  const settings = useSettings().data;
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    heading.current?.focus();
  }, []);
  const review = saved.progress.next_review_at;
  return (
    <section
      aria-labelledby="saved-heading"
      className="flex flex-col items-start gap-3 rounded-panel bg-ok-soft p-5"
    >
      <h2 id="saved-heading" ref={heading} tabIndex={-1} className="text-xl">
        Answer saved
      </h2>
      {review !== null && (
        <p>
          This {one} comes back for review on {formatDay(review, settings?.timezone)}.
        </p>
      )}
      {place?.next === null && (
        <p>
          That was the last of {place.ids.length} {one}
          {place.ids.length === 1 ? '' : 's'} in this set.
        </p>
      )}
      <div className="flex flex-wrap gap-3">
        <ButtonLink to={next.to}>{next.label}</ButtonLink>
        <Button variant="secondary" onClick={onAgain}>
          Answer it again
        </Button>
      </div>
    </section>
  );
}
