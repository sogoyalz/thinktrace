/**
 * Signing out without leaving work behind for the next person, and without losing any. When
 * something is only in this browser the learner chooses: delete it, or keep it here for next
 * time. Otherwise everything the account left in this browser goes, with no question asked.
 */
import { useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Dialog } from '../../components/ui/Dialog.tsx';
import { toast } from '../../stores/toasts.ts';
import { useSession, useSignOut } from '../auth/session.ts';
import { describeOnlyHere } from './onlyHere.ts';
import { useGoHome } from './useGoHome.ts';

const deviceData = () => import('./deviceData.ts');

export function useLeave() {
  const userId = useSession().user?.id ?? null;
  const signOut = useSignOut();
  const goHome = useGoHome();
  const [busy, setBusy] = useState(false);
  const [asking, setAsking] = useState<{ everywhere: boolean; items: string[] } | null>(null);

  async function go(everywhere: boolean, clear: boolean) {
    setAsking(null);
    setBusy(true);
    // Leave first. A page for signed-in people would otherwise send them to sign in again, and a
    // page that keeps drafts could write one after this browser was cleared.
    await goHome();
    try {
      if (clear && userId !== null) {
        await deviceData()
          .then((device) => device.clearDeviceData(userId))
          .catch(() => {
            toast.error(
              'This browser could not delete everything you left in it. Clear its data for this site to be sure.',
            );
          });
      }
      await signOut.mutateAsync({ everywhere });
      toast.info(everywhere ? 'You are signed out everywhere.' : 'You are signed out.');
    } catch {
      toast.error(
        everywhere
          ? 'Signing out did not reach the server, so your other devices are still signed in. Sign in and try again.'
          : 'Signing out did not reach the server. This browser has forgotten you anyway.',
      );
    } finally {
      setBusy(false);
    }
  }

  async function leave(everywhere = false) {
    if (userId === null || busy) return;
    setBusy(true);
    let items: string[] = [];
    try {
      items = describeOnlyHere(await (await deviceData()).findOnlyHere(userId));
    } catch {
      // This browser's storage cannot be read, so there is nothing to show or to keep.
    }
    setBusy(false);
    if (items.length > 0) setAsking({ everywhere, items });
    else await go(everywhere, true);
  }

  const dialog = (
    <Dialog
      open={asking !== null}
      onClose={() => {
        setAsking(null);
      }}
      title="Some of your work is only in this browser"
      description="Nobody can get it back once it is deleted."
      footer={
        <>
          <Button
            variant="ghost"
            onClick={() => {
              setAsking(null);
            }}
          >
            Stay signed in
          </Button>
          <Button variant="secondary" onClick={() => void go(asking?.everywhere === true, false)}>
            Keep it here and sign out
          </Button>
          <Button variant="danger" onClick={() => void go(asking?.everywhere === true, true)}>
            Delete it and sign out
          </Button>
        </>
      }
    >
      <ul className="flex list-disc flex-col gap-1 pl-6">
        {asking?.items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
      <p>
        If other people use this browser, delete it: they could open it. If you keep it, it will be
        here the next time you sign in.
      </p>
    </Dialog>
  );

  return { leave, busy, dialog };
}
