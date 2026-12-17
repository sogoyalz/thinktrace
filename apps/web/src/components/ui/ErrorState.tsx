import { messageFor } from '../../lib/api/errors.ts';
import { Button } from './Button.tsx';
import { Icon } from './Icon.tsx';

interface ErrorStateProps {
  readonly title?: string;
  /** The error to explain; ApiError messages come from the API in plain language. */
  readonly error?: unknown;
  readonly message?: string;
  readonly onRetry?: () => void;
  readonly headingLevel?: 2 | 3;
}

/** Something failed: say what happened and offer a way forward. */
export function ErrorState({
  title = 'This did not load',
  error,
  message,
  onRetry,
  headingLevel = 2,
}: ErrorStateProps) {
  const Heading = headingLevel === 2 ? 'h2' : 'h3';
  return (
    <div
      role="alert"
      className="flex flex-col items-start gap-3 rounded-panel border border-bad bg-bad-soft p-6 text-ink"
    >
      <div className="flex items-center gap-2 text-bad">
        <Icon name="alert" />
        <Heading className="text-xl text-ink">{title}</Heading>
      </div>
      <p className="max-w-prose">{message ?? messageFor(error)}</p>
      {onRetry && (
        <Button variant="secondary" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
  );
}
