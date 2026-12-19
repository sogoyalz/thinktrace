/**
 * Sends the signed-in learner's recordings from any page (used once, by the layout). The store
 * of recordings is large, so it is loaded after the page, and only for someone who is signed in.
 */
import { useQueryClient } from '@tanstack/react-query';
import { useEffect } from 'react';
import { useSession } from '../auth/session.ts';
import { showsRecordings } from './api.ts';

let loading: Promise<typeof import('./uploads.ts')> | null = null;

export function useSendRecordings(): void {
  const client = useQueryClient();
  const userId = useSession().user?.id ?? null;
  useEffect(() => {
    // Nobody has signed in on this page yet, so there is nothing to send or to stop.
    if (userId === null && loading === null) return;
    let current = true;
    let stop: (() => void) | undefined;
    loading ??= import('./uploads.ts');
    loading
      .then(({ recordingUploads }) => {
        if (!current) return;
        recordingUploads.setUser(userId);
        stop = recordingUploads.onDone(() => {
          void client.invalidateQueries({ predicate: ({ queryKey }) => showsRecordings(queryKey) });
        });
      })
      .catch(() => {
        // The connection failed. The recordings stay on this device until the next visit.
        loading = null;
      });
    return () => {
      current = false;
      stop?.();
    };
  }, [client, userId]);
}
