/** Switches (/admin/flags): site features on and off. Each change is confirmed, then applies. */
import { useState } from 'react';
import { Badge } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { Card } from '../../components/ui/Card.tsx';
import { Dialog } from '../../components/ui/Dialog.tsx';
import { Input, Select } from '../../components/ui/FormField.tsx';
import { type Flag, type FlagChange, useChangeFlag, useFlags } from '../../features/admin/api.ts';
import { FLAGS } from '../../features/admin/labels.ts';
import { Loaded } from '../../features/admin/Loaded.tsx';
import { PageHeading } from '../../features/admin/PageHeading.tsx';
import { messageFor } from '../../lib/api/errors.ts';
import { formatWhen } from '../../lib/format.ts';
import { toast } from '../../stores/toasts.ts';

const SIGNUP = [
  { value: 'open', label: 'Open to everyone' },
  { value: 'invite', label: 'By invitation' },
  { value: 'closed', label: 'Closed' },
] as const;

function Setting({
  flag,
  onAsk,
}: {
  readonly flag: Flag;
  readonly onAsk: (change: FlagChange) => void;
}) {
  const { name, hint } = FLAGS[flag.key];
  const [value, setValue] = useState(flag.value ?? '');
  const text = flag.key === 'SIGNUP_MODE' || flag.key === 'AUDIO_TESTERS';
  return (
    <Card
      title={name}
      aside={
        text ? undefined : (
          <Badge tone={flag.enabled ? 'success' : 'neutral'}>{flag.enabled ? 'On' : 'Off'}</Badge>
        )
      }
    >
      <p className="max-w-prose">{hint}</p>
      {text ? (
        <form
          className="flex flex-wrap items-end gap-3"
          onSubmit={(event) => {
            event.preventDefault();
            onAsk({ key: flag.key, value });
          }}
        >
          <div className="min-w-56 flex-1">
            {flag.key === 'SIGNUP_MODE' ? (
              <Select
                label={name}
                labelHidden
                options={SIGNUP}
                value={value}
                onChange={(event) => {
                  setValue(event.target.value);
                }}
              />
            ) : (
              <Input
                label="E-mail addresses"
                optional
                maxLength={5000}
                value={value}
                onChange={(event) => {
                  setValue(event.target.value);
                }}
              />
            )}
          </div>
          <Button type="submit" variant="secondary" disabled={value === (flag.value ?? '')}>
            Change <span className="sr-only">{name}</span>
          </Button>
        </form>
      ) : (
        <Button
          variant="secondary"
          className="self-start"
          onClick={() => {
            onAsk({ key: flag.key, enabled: !flag.enabled });
          }}
        >
          Turn {flag.enabled ? 'off' : 'on'} <span className="sr-only">{name}</span>
        </Button>
      )}
      <p className="text-sm text-graphite">
        {flag.changed_here && flag.updated_at !== null
          ? `Set here ${formatWhen(flag.updated_at)}.`
          : "From the server's own settings."}
      </p>
    </Card>
  );
}

function question(change: FlagChange): string {
  const { name } = FLAGS[change.key];
  if (change.key === 'AUDIO_TESTERS') return 'Change who can test audio?';
  if (change.key === 'SIGNUP_MODE') {
    const choice = SIGNUP.find((option) => option.value === change.value)?.label ?? '';
    return `Change sign-up to “${choice}”?`;
  }
  return `Turn ${change.enabled ? 'on' : 'off'} ${name.toLowerCase()}?`;
}

export function AdminFlagsPage() {
  const flags = useFlags();
  const change = useChangeFlag();
  const [asked, setAsked] = useState<FlagChange | null>(null);
  const close = () => {
    setAsked(null);
  };
  return (
    <>
      <PageHeading title="Switches">
        A change applies to everyone at once and is written to the audit log.
      </PageHeading>
      <Loaded query={flags} what="the switches">
        {(all) => (
          <div className="flex max-w-3xl flex-col gap-4">
            {all.map((flag) => (
              <Setting
                key={`${flag.key}-${flag.value ?? ''}`}
                flag={flag}
                onAsk={(next) => {
                  change.reset(); // What went wrong last time was about another question.
                  setAsked(next);
                }}
              />
            ))}
          </div>
        )}
      </Loaded>
      <Dialog
        open={asked !== null}
        onClose={close}
        title={asked === null ? '' : question(asked)}
        {...(asked === null ? {} : { description: FLAGS[asked.key].hint })}
        footer={
          <>
            <Button variant="secondary" onClick={close}>
              Cancel
            </Button>
            <Button
              loading={change.isPending}
              onClick={() => {
                if (asked === null) return;
                change.mutate(asked, {
                  onSuccess: () => {
                    toast.success(`${FLAGS[asked.key].name} changed.`);
                    close();
                  },
                });
              }}
            >
              Yes, change it
            </Button>
          </>
        }
      >
        {change.isError && (
          <p role="alert" className="text-bad">
            {messageFor(change.error)}
          </p>
        )}
      </Dialog>
    </>
  );
}
