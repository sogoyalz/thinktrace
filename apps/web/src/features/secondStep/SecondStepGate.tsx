/**
 * In front of the admin pages. The API refuses them without the second step; this asks for what
 * is missing, in place, so that the page somebody wanted opens right after.
 */
import type { ReactNode } from 'react';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { useSession } from '../auth/session.ts';
import { CodeForm } from './CodeForm.tsx';
import { SetUp } from './SetUp.tsx';
import { useGiveCode, useReadAgain, useSecondStep } from './api.ts';

export function SecondStepGate({ children }: { readonly children: ReactNode }) {
  const { user } = useSession();
  const step = useSecondStep();
  const give = useGiveCode();
  const readAgain = useReadAgain();
  if (user === null || step.isPending)
    return <Skeleton label="Opening the admin pages" className="py-6" />;
  if (step.isError) {
    return (
      <ErrorState
        title="The admin pages did not open"
        error={step.error}
        onRetry={() => void step.refetch()}
      />
    );
  }
  if (step.data.state === 'needed') {
    return (
      <div className="flex max-w-prose flex-col gap-5">
        <h1 className="text-3xl">One more step</h1>
        <p>The admin pages need a code from your authenticator app, every twelve hours.</p>
        <CodeForm
          action="Open the admin pages"
          hint="The six digits in the app, or one of your recovery codes."
          onCode={async (code) => {
            await give.mutateAsync(code);
            await readAgain();
          }}
        />
        <p className="text-sm text-graphite">
          Without your phone and your recovery codes, whoever runs the server can reset this.
        </p>
      </div>
    );
  }
  if (step.data.state === 'off' && step.data.required) {
    return (
      <div className="flex max-w-prose flex-col gap-5">
        <h1 className="text-3xl">Set up a second step</h1>
        <p>
          Administrators can see and change things for everyone, so a password alone does not open
          these pages. You need an authenticator app on your phone, once now and then every twelve
          hours.
        </p>
        <SetUp user={user} />
      </div>
    );
  }
  return children;
}
