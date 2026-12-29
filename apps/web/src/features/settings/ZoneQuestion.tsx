/** Asks a learner whose day is counted in UTC whether it should follow their clock (zone.ts). */
import { useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { messageFor } from '../../lib/api/errors.ts';
import { toast } from '../../stores/toasts.ts';
import { useSession } from '../auth/session.ts';
import { useSettings, useUpdateSettings } from './settings.ts';
import { keepsUtc, keepUtc, zoneOffer } from './zone.ts';

/** The pressed button is about to go: the keyboard goes on from the top of the page. */
function focusPage(): void {
  document.getElementById('main')?.focus({ preventScroll: true });
}

export function ZoneQuestion() {
  const { user } = useSession();
  const settings = useSettings();
  const update = useUpdateSettings();
  const [answered, setAnswered] = useState(false);
  if (user === null || settings.data === undefined || answered || keepsUtc(user.id)) return null;
  const offer = zoneOffer(settings.data.timezone);
  if (offer === null) return null;
  const place = offer.zone.replaceAll('_', ' ');

  return (
    <section
      aria-label="Your time zone"
      className="flex flex-col gap-3 rounded-panel border border-rule bg-surface p-4 sm:flex-row sm:items-center sm:justify-between"
    >
      <div className="flex items-start gap-2">
        <Icon name="info" className="mt-0.5 shrink-0 text-pen" />
        <div>
          <p>
            Your practice days are counted in UTC, so a new day starts at {offer.startsAt} on your
            clock. Should it start at midnight in {place}?
          </p>
          <p className="text-sm text-graphite">Days already counted stay as they are.</p>
          {update.isError && (
            <p role="alert" className="font-semibold text-bad">
              That was not saved: {messageFor(update.error)}
            </p>
          )}
        </div>
      </div>
      <div className="flex shrink-0 flex-wrap gap-2">
        <Button
          size="sm"
          onClick={() => {
            update.mutate(
              { timezone: offer.zone },
              {
                onSuccess: () => {
                  toast.success(`Your days now start at midnight in ${place}.`);
                  focusPage();
                },
              },
            );
          }}
        >
          Yes, use {place}
        </Button>
        <Button
          size="sm"
          variant="secondary"
          onClick={() => {
            keepUtc(user.id);
            setAnswered(true);
            focusPage();
          }}
        >
          Keep UTC
        </Button>
      </div>
    </section>
  );
}
