/** Puts the practice days that are left into the learner's own calendar, as a file to open there. */
import { type SubmitEvent, useId, useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Dialog } from '../../components/ui/Dialog.tsx';
import { Input } from '../../components/ui/FormField.tsx';
import { downloadFile } from '../../lib/download.ts';
import { toast } from '../../stores/toasts.ts';
import type { Plan } from './api.ts';
import { WEEKDAYS, calendarFile, practiceDates, usualDays } from './calendar.ts';

export function ToCalendar({ plan }: { readonly plan: Plan }) {
  const [open, setOpen] = useState(false);
  const close = () => {
    setOpen(false);
  };
  return (
    <>
      <Button
        variant="secondary"
        onClick={() => {
          setOpen(true);
        }}
      >
        Add to my calendar
      </Button>
      <Dialog
        open={open}
        onClose={close}
        title="Add your plan to your calendar"
        description="You get a file with your practice days and the steps of each week. Open it with your calendar app, or import it in Google Calendar."
      >
        <Times plan={plan} onDone={close} />
      </Dialog>
    </>
  );
}

function Times({ plan, onDone }: { readonly plan: Plan; readonly onDone: () => void }) {
  const [days, setDays] = useState(usualDays(plan.days_a_week));
  const [time, setTime] = useState('18:00');
  const [tried, setTried] = useState(false);
  const form = useId();
  const problem = useId();

  const noDays =
    days.length === 0
      ? 'Choose at least one day.'
      : practiceDates(plan, days).length === 0
        ? 'None of these days is left in your plan. Choose another one.'
        : undefined;
  const noTime = time === '' ? 'Choose a time.' : undefined;

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    setTried(true);
    if (noDays !== undefined || noTime !== undefined) {
      document.getElementById(noDays === undefined ? `${form}-time` : `${form}-1`)?.focus();
      return;
    }
    const file = calendarFile(plan, { days, time }, window.location.origin, new Date());
    downloadFile('thinktrace-plan.ics', file, 'text/calendar');
    toast.success('Your calendar file is downloaded. Open it to add the days.');
    onDone();
  }

  return (
    <form noValidate onSubmit={submit} className="flex flex-col gap-5">
      <fieldset
        aria-describedby={tried && noDays !== undefined ? problem : undefined}
        className="flex flex-col gap-2"
      >
        <legend className="mb-1 font-semibold">Which days?</legend>
        <div className="grid grid-cols-2 gap-x-6 sm:grid-cols-3">
          {WEEKDAYS.map(({ day, label }) => (
            <label key={day} className="flex min-h-10 items-center gap-3">
              <input
                id={`${form}-${String(day)}`}
                type="checkbox"
                checked={days.includes(day)}
                onChange={(event) => {
                  setDays((now) =>
                    event.target.checked ? [...now, day] : now.filter((one) => one !== day),
                  );
                }}
                className="size-5 shrink-0 accent-pen"
              />
              {label}
            </label>
          ))}
        </div>
        {tried && noDays !== undefined && (
          <p id={problem} role="alert" className="font-semibold text-bad">
            {noDays}
          </p>
        )}
      </fieldset>
      <Input
        id={`${form}-time`}
        type="time"
        label="At what time?"
        value={time}
        error={tried ? noTime : undefined}
        className="max-w-40"
        onChange={(event) => {
          setTime(event.target.value);
        }}
      />
      <p className="text-sm text-graphite">
        Your calendar does not follow later changes to your plan. After a change, delete the old
        events and download a new file.
      </p>
      <div className="flex flex-wrap justify-end gap-3">
        <Button variant="secondary" onClick={onDone}>
          Cancel
        </Button>
        <Button type="submit">Download file</Button>
      </div>
    </form>
  );
}
