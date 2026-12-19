import { useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Dialog } from '../../components/ui/Dialog.tsx';
import { Select } from '../../components/ui/FormField.tsx';
import type { Settings } from '../settings/settings.ts';

type Days = Settings['recording_retention_days'];

const CHOICES: readonly { value: string; days: Days; label: string }[] = [
  { value: '0', days: 0, label: 'Until I delete them' },
  { value: '30', days: 30, label: '30 days' },
  { value: '90', days: 90, label: '90 days' },
  { value: '180', days: 180, label: '180 days' },
  { value: '365', days: 365, label: 'One year' },
];

interface RetentionChoiceProps {
  readonly days: Days;
  readonly onChange: (days: Days) => void;
}

/** How long recordings are kept. A shorter time deletes old ones, so it asks first. */
export function RetentionChoice({ days, onChange }: RetentionChoiceProps) {
  const [asking, setAsking] = useState<Days>();
  return (
    <>
      <Select
        label="Keep recordings for"
        hint="After this time a recording is deleted, with its text. Your code and typed answers stay."
        options={CHOICES.map(({ value, label }) => ({ value, label }))}
        value={String(days)}
        onChange={(event) => {
          const chosen = CHOICES.find(({ value }) => value === event.target.value)?.days ?? 0;
          if (chosen !== 0 && (days === 0 || chosen < days)) setAsking(chosen);
          else onChange(chosen);
        }}
      />
      <Dialog
        open={asking !== undefined}
        onClose={() => {
          setAsking(undefined);
        }}
        title="Delete older recordings?"
        description={`Recordings older than ${String(asking ?? 0)} days are deleted in the next few minutes, and later ones when they reach that age. This cannot be undone.`}
        footer={
          <>
            <Button
              variant="ghost"
              onClick={() => {
                setAsking(undefined);
              }}
            >
              Cancel
            </Button>
            <Button
              variant="danger"
              onClick={() => {
                if (asking !== undefined) onChange(asking);
                setAsking(undefined);
              }}
            >
              Delete older recordings
            </Button>
          </>
        }
      />
    </>
  );
}
