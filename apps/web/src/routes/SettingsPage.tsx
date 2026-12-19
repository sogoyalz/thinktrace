/**
 * /settings: everything the learner can change about how ThinkTrace works for them. Each change
 * is saved as soon as it is made, and a status line says whether it was. A copy of the data,
 * sign-ins and deleting the account are at the end (features/account).
 */
import { useId, useState } from 'react';
import { Badge } from '../components/ui/Badge.tsx';
import { Button } from '../components/ui/Button.tsx';
import { Card } from '../components/ui/Card.tsx';
import { Checkbox } from '../components/ui/Checkbox.tsx';
import { ErrorState } from '../components/ui/ErrorState.tsx';
import { Select } from '../components/ui/FormField.tsx';
import { Icon } from '../components/ui/Icon.tsx';
import { TextLink } from '../components/ui/Link.tsx';
import { RadioGroup } from '../components/ui/RadioGroup.tsx';
import { Skeleton } from '../components/ui/Skeleton.tsx';
import { DataExportCard } from '../features/account/DataExportCard.tsx';
import { DeleteAccountCard } from '../features/account/DeleteAccountCard.tsx';
import { RetentionChoice } from '../features/account/RetentionChoice.tsx';
import { SignInsCard } from '../features/account/SignInsCard.tsx';
import { ResendVerification } from '../features/auth/ResendVerification.tsx';
import { type User, useSession } from '../features/auth/session.ts';
import {
  DAILY_MINUTES,
  FONT_SIZES,
  GOALS,
  KEYBINDINGS,
  PLAYBACK_RATES,
  THEMES,
} from '../features/settings/choices.ts';
import { useChangeConsent, useConsents } from '../features/settings/consents.ts';
import { type Settings, useSettings, useUpdateSettings } from '../features/settings/settings.ts';
import { cx } from '../lib/cx.ts';
import { messageFor } from '../lib/api/errors.ts';
import { formatMegabytes } from '../lib/format.ts';
import { useRecordingUsage } from '../features/recordings/api.ts';
import { useSiteFlags } from '../features/auth/siteFlags.ts';
import {
  RECORDING_NOTICE,
  RECORDING_NOTICE_VERSION,
  TRANSCRIPTION_NOTICE,
  TRANSCRIPTION_NOTICE_VERSION,
} from '../lib/legal.ts';
import { usePreferences } from '../stores/preferences.ts';

const DATE = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'long', year: 'numeric' });

function timeZones(current: string): string[] {
  const known =
    typeof Intl.supportedValuesOf === 'function' ? Intl.supportedValuesOf('timeZone') : [];
  return known.includes(current) ? known : [current, ...known];
}

export function SettingsPage() {
  const { user } = useSession();
  const settings = useSettings();
  return (
    <div
      className={cx(
        'flex flex-col gap-6',
        // On a wide screen, each panel has its name on the left and its choices on the right.
        'lg:[&>section]:grid lg:[&>section]:grid-cols-[15rem_minmax(0,40rem)] lg:[&>section]:gap-x-8 lg:[&>section]:gap-y-4',
        'lg:[&>section>*]:col-start-2 lg:[&>section>:first-child]:col-start-1 lg:[&>section>:nth-child(2)]:row-start-1',
      )}
    >
      <h1 className="text-3xl">Settings</h1>
      {user === null || settings.isPending ? (
        <Skeleton label="Loading your settings" lines={8} />
      ) : settings.isError ? (
        <ErrorState
          title="Your settings did not load"
          error={settings.error}
          onRetry={() => void settings.refetch()}
        />
      ) : (
        <SettingsForm user={user} settings={settings.data} />
      )}
    </div>
  );
}

interface SettingsFormProps {
  readonly user: User;
  readonly settings: Settings;
}

function SettingsForm({ user, settings }: SettingsFormProps) {
  const update = useUpdateSettings();
  const setTheme = usePreferences((state) => state.setTheme);
  const setReducedMotion = usePreferences((state) => state.setReducedMotion);
  const zoneId = useId();
  // Changes show at once (a screen reader announces the new state of a checkbox straight
  // away), and stay shown until the API has answered; then the saved value takes over.
  const [pending, setPending] = useState<Partial<Settings>>({});
  const shown: Settings = { ...settings, ...pending };

  function save(patch: Partial<Settings>) {
    setPending((current) => ({ ...current, ...patch }));
    update.mutate(patch, {
      onSettled: () => {
        // Keep a field shown as changed if a newer change to it is still waiting.
        setPending((current) =>
          Object.fromEntries(
            Object.entries(current).filter(
              ([key, value]) => !(key in patch && patch[key as keyof Settings] === value),
            ),
          ),
        );
      },
    });
  }

  return (
    <>
      <p role="status" className="flex items-center gap-2 text-graphite">
        {update.isPending ? (
          'Saving…'
        ) : update.isError ? (
          <span className="flex items-start gap-2 font-semibold text-bad">
            <Icon name="alert" className="mt-0.5 shrink-0" />
            Your last change was not saved: {messageFor(update.error)}
          </span>
        ) : update.isSuccess ? (
          <>
            <Icon name="check" className="text-ok" />
            Saved.
          </>
        ) : (
          'Changes are saved as soon as you make them.'
        )}
      </p>

      <Card title="Your account">
        <dl className="grid gap-x-6 gap-y-2 sm:grid-cols-[auto_1fr]">
          <dt className="font-semibold">Name</dt>
          <dd>{user.display_name}</dd>
          <dt className="font-semibold">E-mail</dt>
          <dd className="flex flex-wrap items-center gap-2 [overflow-wrap:anywhere]">
            {user.email}
            {user.email_verified ? (
              <Badge tone="success">Confirmed</Badge>
            ) : (
              <Badge tone="warning">Not confirmed yet</Badge>
            )}
          </dd>
        </dl>
        {!user.email_verified && (
          <div className="flex flex-col gap-2">
            <p>Confirm your address with the link we e-mailed you. It works for 30 minutes.</p>
            <ResendVerification size="sm" />
          </div>
        )}
        <p>
          <TextLink to="/reset">Change your password</TextLink>{' '}
          <span className="text-graphite">(we e-mail you a link to choose a new one)</span>
        </p>
      </Card>

      <Card title="Daily practice">
        <RadioGroup
          name="settings-goal"
          legend="What brings you to ThinkTrace?"
          options={GOALS}
          value={shown.goal}
          onChange={(goal) => {
            save({ goal });
          }}
        />
        <Select
          label="Daily goal"
          hint="Shown on your dashboard."
          options={DAILY_MINUTES}
          value={String(shown.daily_goal_minutes)}
          onChange={(event) => {
            save({ daily_goal_minutes: Number(event.target.value) });
          }}
        />
        <Select
          id={zoneId}
          label="Time zone"
          hint="Your day starts at midnight here, for the daily goal."
          options={timeZones(shown.timezone).map((zone) => ({
            value: zone,
            label: zone.replaceAll('_', ' '),
          }))}
          value={shown.timezone}
          onChange={(event) => {
            save({ timezone: event.target.value });
          }}
        />
      </Card>

      <Card title="Listening and speaking">
        <Checkbox
          label="Type my answers instead of speaking"
          hint="Nothing needs a microphone. Every exercise can be answered in writing."
          checked={shown.text_only_mode}
          onChange={(event) => {
            save({ text_only_mode: event.target.checked });
          }}
        />
        <Checkbox
          label="Play audio in lessons and questions"
          hint="Turn this off to read everything instead."
          checked={shown.audio_enabled}
          onChange={(event) => {
            save({ audio_enabled: event.target.checked });
          }}
        />
        <Checkbox
          label="Show captions with audio"
          checked={shown.captions_on}
          onChange={(event) => {
            save({ captions_on: event.target.checked });
          }}
        />
        <Select
          label="Playback speed"
          options={PLAYBACK_RATES}
          value={String(shown.playback_rate)}
          onChange={(event) => {
            save({ playback_rate: Number(event.target.value) });
          }}
        />
      </Card>

      <RecordingConsent
        days={shown.recording_retention_days}
        onDays={(recording_retention_days) => {
          save({ recording_retention_days });
        }}
      />
      <TranscriptionConsent />

      <Card title="Appearance">
        <RadioGroup
          name="settings-theme"
          legend="Theme"
          options={THEMES}
          value={shown.theme}
          onChange={(theme) => {
            setTheme(theme);
            save({ theme });
          }}
        />
        <Checkbox
          label="Reduce motion"
          hint="Turns off animations, such as the replay on the front page. Your device’s own setting is followed too."
          checked={shown.reduced_motion}
          onChange={(event) => {
            setReducedMotion(event.target.checked);
            save({ reduced_motion: event.target.checked });
          }}
        />
      </Card>

      <Card title="Code editor">
        <Select
          label="Text size"
          options={FONT_SIZES}
          value={String(shown.editor_font_size)}
          onChange={(event) => {
            save({ editor_font_size: Number(event.target.value) });
          }}
        />
        <RadioGroup
          name="settings-keys"
          legend="Keyboard shortcuts"
          options={KEYBINDINGS}
          value={shown.keybindings}
          onChange={(keybindings) => {
            save({ keybindings });
          }}
        />
      </Card>

      <SignInsCard />
      <DataExportCard />
      <DeleteAccountCard user={user} />
    </>
  );
}

interface ConsentChoiceProps {
  readonly kind: 'recording' | 'transcription';
  readonly version: string;
  /** "keep recordings", as in "You agreed to keep recordings". */
  readonly what: string;
  readonly stop: string;
  readonly notYet: string;
  readonly afterwards: string;
}

function ConsentChoice({ kind, version, what, stop, notYet, afterwards }: ConsentChoiceProps) {
  const consents = useConsents();
  const change = useChangeConsent();
  const given = consents.data?.find((consent) => consent.kind === kind);
  return (
    <>
      {consents.isPending ? (
        <Skeleton label="Loading your choices" lines={1} />
      ) : consents.isError ? (
        <ErrorState
          headingLevel={3}
          title="Your choices did not load"
          error={consents.error}
          onRetry={() => void consents.refetch()}
        />
      ) : given ? (
        <div className="flex flex-col items-start gap-2">
          <p>
            You agreed to {what} on {DATE.format(new Date(given.granted_at))}.
          </p>
          <Button
            variant="secondary"
            loading={change.isPending}
            onClick={() => {
              change.mutate({ kind, version: given.version, granted: false });
            }}
          >
            {stop}
          </Button>
          <p className="text-sm text-graphite">{afterwards}</p>
        </div>
      ) : (
        <div className="flex flex-col items-start gap-2">
          <p>{notYet}</p>
          <Button
            variant="secondary"
            loading={change.isPending}
            onClick={() => {
              change.mutate({ kind, version, granted: true });
            }}
          >
            Agree to {what}
          </Button>
        </div>
      )}
      <p role="status" className="text-sm">
        {change.isError && (
          <span className="font-semibold text-bad">{messageFor(change.error)}</span>
        )}
      </p>
    </>
  );
}

interface RecordingConsentProps {
  readonly days: Settings['recording_retention_days'];
  readonly onDays: (days: Settings['recording_retention_days']) => void;
}

function RecordingConsent({ days, onDays }: RecordingConsentProps) {
  const usage = useRecordingUsage().data;
  return (
    <Card title="Recordings">
      <p className="text-graphite">{RECORDING_NOTICE}</p>
      {usage !== undefined && usage.recordings > 0 && (
        <p>
          You have{' '}
          {usage.recordings === 1 ? '1 recording' : `${String(usage.recordings)} recordings`}, using{' '}
          {formatMegabytes(usage.used_bytes)} of {formatMegabytes(usage.limit_bytes)}. Delete
          recordings from your <TextLink to="/history">history</TextLink>, or under your earlier
          answers to a question or drill.
        </p>
      )}
      <RetentionChoice days={days} onChange={onDays} />
      <ConsentChoice
        kind="recording"
        version={RECORDING_NOTICE_VERSION}
        what="keep recordings"
        stop="Stop keeping recordings"
        notYet="You have not agreed to keep recordings. ThinkTrace asks before your first one."
        afterwards="ThinkTrace will then ask again before your next recording. Recordings you already have stay for the time chosen above."
      />
    </Card>
  );
}

/** Shown while turning speech into text is switched on, or to take back an earlier agreement. */
function TranscriptionConsent() {
  const switchedOn = useSiteFlags().data?.transcription_enabled === true;
  const agreed = useConsents().data?.some(({ kind }) => kind === 'transcription') === true;
  if (!switchedOn && !agreed) return null;
  return (
    <Card title="Recordings as text">
      <p className="text-graphite">{TRANSCRIPTION_NOTICE}</p>
      <ConsentChoice
        kind="transcription"
        version={TRANSCRIPTION_NOTICE_VERSION}
        what="have recordings turned into text"
        stop="Stop turning recordings into text"
        notYet="You have not agreed to this, so your recordings stay as sound only."
        afterwards="New recordings then stay as sound only. Text you already have stays until you delete its recording."
      />
    </Card>
  );
}
