import { Badge } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { Card } from '../../components/ui/Card.tsx';
import { ErrorState } from '../../components/ui/ErrorState.tsx';
import { Skeleton } from '../../components/ui/Skeleton.tsx';
import { messageFor } from '../../lib/api/errors.ts';
import { formatWhen } from '../../lib/format.ts';
import { toast } from '../../stores/toasts.ts';
import { useEndOtherSignIns, useEndSignIn, useSignIns } from './api.ts';
import { describeBrowser } from './describeBrowser.ts';
import { useLeave } from './useLeave.tsx';

export function SignInsCard() {
  const signIns = useSignIns();
  const end = useEndSignIn();
  const endOthers = useEndOtherSignIns();
  const { leave, busy, dialog } = useLeave();
  const others = signIns.data?.filter((item) => !item.current) ?? [];
  const error = end.error ?? endOthers.error;
  return (
    <Card title="Where you are signed in">
      {signIns.isPending ? (
        <Skeleton label="Loading where you are signed in" lines={2} />
      ) : signIns.isError ? (
        <ErrorState
          headingLevel={3}
          title="Your sign-ins did not load"
          error={signIns.error}
          onRetry={() => void signIns.refetch()}
        />
      ) : (
        <ul className="flex flex-col divide-y divide-rule">
          {signIns.data.map((item) => {
            const name = describeBrowser(item.user_agent);
            return (
              <li
                key={item.id}
                className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 py-3"
              >
                <div>
                  <p className="flex flex-wrap items-center gap-2 font-semibold">
                    {name}
                    {item.current && <Badge tone="success">This browser</Badge>}
                  </p>
                  <p className="text-sm text-graphite">
                    Signed in {formatWhen(item.created_at)}, last used{' '}
                    {formatWhen(item.last_seen_at)}
                  </p>
                </div>
                {!item.current && (
                  <Button
                    size="sm"
                    variant="secondary"
                    disabled={end.isPending}
                    aria-label={`Sign out of ${name}`}
                    onClick={() => {
                      end.mutate(item.id, {
                        onSuccess: () => {
                          toast.success(`Signed out of ${name}.`);
                        },
                      });
                    }}
                  >
                    Sign out
                  </Button>
                )}
              </li>
            );
          })}
        </ul>
      )}
      <p role="alert" className="font-semibold text-bad empty:hidden">
        {error === null ? null : messageFor(error)}
      </p>
      <div className="flex flex-wrap gap-3">
        {others.length > 0 && (
          <Button
            variant="secondary"
            loading={endOthers.isPending}
            onClick={() => {
              endOthers.mutate(undefined, {
                onSuccess: () => {
                  toast.success('You are signed out everywhere else.');
                },
              });
            }}
          >
            Sign out everywhere else
          </Button>
        )}
        <Button variant="secondary" loading={busy} onClick={() => void leave(true)}>
          Sign out everywhere
        </Button>
      </div>
      <p className="text-sm text-graphite">
        If you see a sign-in that is not yours, sign out everywhere and choose a new password.
      </p>
      {dialog}
    </Card>
  );
}
