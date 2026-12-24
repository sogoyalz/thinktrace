/**
 * Whether what a learner says out loud can count in their feedback. Listening to a recording
 * again and having it read for feedback are two different things, and the second needs a server
 * that can turn speech into text and the learner's agreement. This says which it is wherever they
 * are about to speak, are speaking, or look back at what they said.
 */
import { Button } from '../../components/ui/Button.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { TextLink } from '../../components/ui/Link.tsx';
import { messageFor } from '../../lib/api/errors.ts';
import { cx } from '../../lib/cx.ts';
import { TRANSCRIPTION_NOTICE, TRANSCRIPTION_NOTICE_VERSION } from '../../lib/legal.ts';
import { useChangeConsent } from '../settings/consents.ts';
import { type SpokenWords, useSpokenWords } from './useSpokenWords.ts';

const SHORT: Readonly<Record<SpokenWords, string>> = {
  counts: 'What you say counts: it becomes text after you stop, and your feedback reads it.',
  ask: 'What you say is kept for replay only, until you agree to have it turned into text. Your review asks you. Your notes always count.',
  replay:
    'For replay only: this site cannot turn speech into text, so your feedback will not include what you say. Write your main points in the notes.',
};

/** One line beside the microphone. */
export function SpokenWordsLine() {
  const spoken = useSpokenWords();
  if (spoken === null) return null;
  return (
    <p
      className={cx(
        'flex items-start gap-2 text-sm',
        spoken === 'counts' ? 'text-graphite' : 'font-semibold',
      )}
    >
      <Icon
        name={spoken === 'counts' ? 'check' : 'alert'}
        size={18}
        className={cx('mt-0.5 shrink-0', spoken === 'counts' ? 'text-ok' : 'text-warn')}
      />
      <span>{SHORT[spoken]}</span>
    </p>
  );
}

const TITLES: Readonly<Record<SpokenWords, string>> = {
  counts: 'Your spoken words will count in the feedback',
  ask: 'Your spoken words will not count yet',
  replay: 'Your spoken words will not be in the feedback',
};

/** Before a session: what happens to what they say, and the agreement it takes. */
export function SpokenWordsNotice() {
  const spoken = useSpokenWords();
  const change = useChangeConsent();
  if (spoken === null) return null;
  return (
    <div
      role="group"
      aria-label="What happens to what you say"
      className={cx(
        'flex flex-col items-start gap-3 rounded-control border p-4',
        spoken === 'counts' ? 'border-rule bg-sunken' : 'border-warn bg-warn-soft',
      )}
    >
      <p role="status" className="flex items-start gap-2 font-semibold">
        <Icon
          name={spoken === 'counts' ? 'check' : 'alert'}
          className={cx('mt-0.5 shrink-0', spoken === 'counts' ? 'text-ok' : 'text-warn')}
        />
        {TITLES[spoken]}
      </p>
      {spoken === 'counts' && (
        <p className="max-w-prose">
          After the session, your recording becomes text on ThinkTrace’s own server. You can correct
          it, and the feedback is made again from your corrections.
        </p>
      )}
      {spoken === 'ask' && (
        <>
          <p className="max-w-prose">
            {TRANSCRIPTION_NOTICE} You can change your mind in{' '}
            <TextLink to="/settings">Settings</TextLink>.
          </p>
          <Button
            size="sm"
            loading={change.isPending}
            onClick={() => {
              change.mutate({
                kind: 'transcription',
                version: TRANSCRIPTION_NOTICE_VERSION,
                granted: true,
              });
            }}
          >
            Agree to have recordings turned into text
          </Button>
          {change.isError && (
            <p role="alert" className="font-semibold text-bad">
              {messageFor(change.error)}
            </p>
          )}
        </>
      )}
      {spoken === 'replay' && (
        <p className="max-w-prose">
          This site cannot turn speech into text right now. You can still record yourself and listen
          to it again, which is good practice. The feedback will read your notes, code and test
          runs, so write your main points in the notes as well.
        </p>
      )}
    </div>
  );
}
