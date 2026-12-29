/** Settings, for administrators: turn the second step on or off, and replace the recovery codes. */
import { useState } from 'react';
import { Badge } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { Card } from '../../components/ui/Card.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { toast } from '../../stores/toasts.ts';
import type { User } from '../auth/session.ts';
import { CodeForm } from './CodeForm.tsx';
import { RecoveryCodes } from './RecoveryCodes.tsx';
import { SetUp } from './SetUp.tsx';
import { useNewRecoveryCodes, useReadAgain, useSecondStep, useTurnOff } from './api.ts';

type Doing = 'nothing' | 'replacing' | 'turning-off';

export function SecondStepCard({ user }: { readonly user: User }) {
  const step = useSecondStep();
  const replace = useNewRecoveryCodes();
  const turnOff = useTurnOff();
  const readAgain = useReadAgain();
  const [doing, setDoing] = useState<Doing>('nothing');
  const [codes, setCodes] = useState<readonly string[]>();
  const left = step.data?.recovery_codes_left ?? 0;
  const on = step.data !== undefined && step.data.state !== 'off';
  const stop = () => {
    setDoing('nothing');
  };

  return (
    <Card
      title="Second step for the admin pages"
      aside={step.data && <Badge tone={on ? 'success' : 'neutral'}>{on ? 'On' : 'Off'}</Badge>}
    >
      {step.isPending ? (
        <Skeleton label="Loading your second step" lines={2} />
      ) : step.isError ? (
        <ErrorState
          headingLevel={3}
          title="Your second step did not load"
          error={step.error}
          onRetry={() => void step.refetch()}
        />
      ) : codes !== undefined ? (
        <RecoveryCodes
          codes={codes}
          onKept={() => {
            setCodes(undefined);
            stop();
            void readAgain();
          }}
        />
      ) : !on ? (
        <>
          <p>
            With it, the admin pages open only after a code from an authenticator app on your phone.
            Your password alone is then not enough for anybody.
          </p>
          <SetUp user={user} />
        </>
      ) : doing === 'replacing' ? (
        <CodeForm
          action="Make new recovery codes"
          hint="A code from your app. Your old recovery codes stop working."
          onCancel={stop}
          onCode={async (code) => {
            setCodes((await replace.mutateAsync(code)).recovery_codes);
          }}
        />
      ) : doing === 'turning-off' ? (
        <CodeForm
          action="Turn it off"
          variant="danger"
          hint="A code from your app, or a recovery code."
          onCancel={stop}
          onCode={async (code) => {
            await turnOff.mutateAsync(code);
            stop();
            toast.success('The second step is off.');
            await readAgain();
          }}
        />
      ) : (
        <>
          <p>
            {left === 1 ? '1 recovery code is left.' : `${String(left)} recovery codes are left.`}{' '}
            For a new phone, turn this off with a code and set it up again.
          </p>
          <div className="flex flex-wrap gap-3">
            <Button
              variant="secondary"
              onClick={() => {
                setDoing('replacing');
              }}
            >
              New recovery codes
            </Button>
            <Button
              variant="secondary"
              onClick={() => {
                setDoing('turning-off');
              }}
            >
              Turn it off
            </Button>
          </div>
        </>
      )}
    </Card>
  );
}
