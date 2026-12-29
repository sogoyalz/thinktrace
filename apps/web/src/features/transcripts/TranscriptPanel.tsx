/**
 * What the learner said, as text, on the review page. It asks for their agreement the first
 * time, shows how far the work is, and lets them correct what was misheard; the feedback is then
 * made again from the corrected words.
 */
import { useEffect, useRef, useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Checkbox } from '../../components/ui/Checkbox.tsx';
import { Textarea } from '../../components/ui/FormField.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { TextLink } from '../../components/ui/Link.tsx';
import { messageFor } from '../../lib/api/errors.ts';
import { formatClock } from '../../lib/format.ts';
import { TRANSCRIPTION_NOTICE, TRANSCRIPTION_NOTICE_VERSION } from '../../lib/legal.ts';
import { useSiteFlags } from '../auth/siteFlags.ts';
import type { Jump } from '../replay/useReplay.ts';
import { TRANSCRIPT_HEADING } from './heading.ts';
import { useChangeConsent, useConsents } from '../settings/consents.ts';
import {
  type Segment,
  type Transcript,
  useAskForTranscripts,
  useCorrectSegment,
  wordsOf,
} from './api.ts';

/** Below this the model often misheard, so the learner is asked to check. */
const UNSURE_BELOW = 0.6;

function Editor({ segment, onClose }: { readonly segment: Segment; readonly onClose: () => void }) {
  const correct = useCorrectSegment();
  const [text, setText] = useState(wordsOf(segment));
  const field = useRef<HTMLTextAreaElement>(null);
  useEffect(() => {
    field.current?.focus();
  }, []);
  const save = (words: string | null) => {
    correct.mutate({ id: segment.id, text: words }, { onSuccess: onClose });
  };
  return (
    <form
      className="flex flex-col gap-3"
      onSubmit={(event) => {
        event.preventDefault();
        save(text.trim());
      }}
    >
      <Textarea
        ref={field}
        label="What you said"
        hint="Leave it empty if you said nothing here."
        rows={3}
        maxLength={2000}
        value={text}
        onChange={(event) => {
          setText(event.target.value);
        }}
        error={correct.isError ? messageFor(correct.error) : undefined}
      />
      <div className="flex flex-wrap gap-2">
        <Button type="submit" size="sm" loading={correct.isPending}>
          Save
        </Button>
        {segment.corrected_text !== null && (
          <Button
            type="button"
            size="sm"
            variant="secondary"
            onClick={() => {
              save(null);
            }}
          >
            Go back to what was heard
          </Button>
        )}
        <Button type="button" size="sm" variant="ghost" onClick={onClose}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

function Passage({
  segment,
  atMs,
  onJump,
}: {
  readonly segment: Segment;
  readonly atMs: number;
  readonly onJump: Jump;
}) {
  const [editing, setEditing] = useState(false);
  const row = useRef<HTMLLIElement>(null);
  const words = wordsOf(segment);
  const at = formatClock(atMs);
  const unsure =
    segment.corrected_text === null &&
    segment.confidence !== null &&
    segment.confidence < UNSURE_BELOW;

  // The Correct button comes back when the editor closes. An effect runs once it is on the page;
  // the next frame can come before that, and the focus would be lost.
  const wasEditing = useRef(false);
  useEffect(() => {
    if (wasEditing.current && !editing) {
      row.current?.querySelector<HTMLButtonElement>('[data-correct]')?.focus();
    }
    wasEditing.current = editing;
  }, [editing]);

  return (
    <li ref={row} className="flex flex-col gap-2 border-b border-rule py-3">
      {editing ? (
        <Editor
          segment={segment}
          onClose={() => {
            setEditing(false);
          }}
        />
      ) : (
        <div className="flex flex-wrap items-start gap-x-3 gap-y-1">
          <Button
            variant="ghost"
            size="sm"
            onClick={(event) => {
              onJump(atMs, event.currentTarget);
            }}
          >
            {at} <span className="sr-only">Show this in the replay</span>
          </Button>
          <div className="flex min-w-48 flex-1 flex-col gap-1 py-1.5">
            <p className="[overflow-wrap:anywhere]">
              {words === '' ? <span className="text-graphite">Nothing was said here.</span> : words}
            </p>
            {unsure && (
              <p className="text-sm text-graphite">This may have been misheard. Please check it.</p>
            )}
            {segment.corrected_text !== null && (
              <p className="text-sm text-graphite">Corrected by you</p>
            )}
          </div>
          <Button
            data-correct
            variant="ghost"
            size="sm"
            onClick={() => {
              setEditing(true);
            }}
          >
            Correct <span className="sr-only">what you said at {at}</span>
          </Button>
        </div>
      )}
    </li>
  );
}

function AskForText({
  recordingIds,
  again,
}: {
  readonly recordingIds: readonly string[];
  readonly again: boolean;
}) {
  const consents = useConsents();
  const change = useChangeConsent();
  const ask = useAskForTranscripts();
  const [ticked, setTicked] = useState(false);
  const agreed = consents.data?.some(({ kind }) => kind === 'transcription') ?? false;
  const problem = change.error ?? ask.error;

  async function start() {
    try {
      if (!agreed) {
        await change.mutateAsync({
          kind: 'transcription',
          version: TRANSCRIPTION_NOTICE_VERSION,
          granted: true,
        });
      }
      await ask.mutateAsync(recordingIds);
    } catch {
      // Both requests keep their error, which is shown below.
    }
  }

  if (consents.isPending) return null;
  return (
    <div className="flex flex-col items-start gap-4">
      {!agreed && (
        <>
          <p className="max-w-prose">{TRANSCRIPTION_NOTICE}</p>
          <Checkbox
            label="I agree that ThinkTrace turns my recordings into text"
            hint={
              <>
                This also covers sessions you record later. You can change your mind in{' '}
                <TextLink to="/settings">Settings</TextLink>.
              </>
            }
            checked={ticked}
            onChange={(event) => {
              setTicked(event.target.checked);
            }}
          />
        </>
      )}
      <Button
        disabled={!agreed && !ticked}
        loading={change.isPending || ask.isPending}
        onClick={() => {
          void start();
        }}
      >
        {again
          ? 'Try again'
          : recordingIds.length === 1
            ? 'Turn my recording into text'
            : 'Turn my recordings into text'}
      </Button>
      <div role="alert">
        {problem !== null && <p className="text-bad">{messageFor(problem)}</p>}
      </div>
    </div>
  );
}

/** Why spoken words are not in the feedback, and what there is instead. */
function whyNot(switchedOn: boolean, failed: readonly Transcript[]): string {
  if (!switchedOn || failed.some(({ failure }) => failure === 'unavailable')) {
    return 'ThinkTrace cannot turn speech into text right now. Your recording is safe and you can listen to it in the replay. The feedback read only your notes, code and test runs.';
  }
  if (failed.length > 0) {
    return 'Your recording could not be turned into text. The recording itself is safe, and you can try again. Until then, the feedback read only your notes, code and test runs.';
  }
  return 'Your recording has not been turned into text yet, so the feedback read only your notes, code and test runs. Turn it into text, and the feedback is made again with your words.';
}

interface TranscriptPanelProps {
  readonly transcripts: readonly Transcript[];
  /** When each recording starts in the session. */
  readonly startsAt: ReadonlyMap<string, number>;
  readonly onJump: Jump;
}

export function TranscriptPanel({ transcripts, startsAt, onJump }: TranscriptPanelProps) {
  const canListen = useSiteFlags().data?.transcription_ready;
  const switchedOn = canListen === true;
  const ready = transcripts.filter(({ status }) => status === 'ready');
  const working = transcripts.some(({ status }) => status === 'working');
  const failed = transcripts.filter(({ status }) => status === 'failed');
  const left = transcripts.filter(({ status }) => status === 'none' || status === 'failed');
  // Until the site has said whether it can, nothing is said here either.
  if (transcripts.length === 0 || (canListen === undefined && ready.length === 0)) return null;
  const passages = ready.flatMap(({ recording_id: id, segments }) =>
    segments.map((segment, at) => ({
      // A correction gives every part a new id, but not a new place.
      key: `${id}-${String(at)}`,
      segment,
      atMs: (startsAt.get(id) ?? 0) + segment.start_ms,
    })),
  );
  return (
    <section aria-labelledby={TRANSCRIPT_HEADING} className="flex flex-col gap-4">
      <h2 id={TRANSCRIPT_HEADING} tabIndex={-1} className="text-2xl">
        Your words as text
      </h2>
      <div role="status">
        {working && (
          <p className="rounded-control bg-sunken p-4">
            Turning your recording into text. This can take a few minutes. You can leave this page:
            the text and new feedback will be here when you come back.
          </p>
        )}
        {ready.length > 0 && passages.length === 0 && (
          <p>
            We found no words in your recording, so the feedback has none of them. Listen to it in
            the replay: the microphone may have been off or too far away.
          </p>
        )}
        {!working && left.length > 0 && (
          <div className="flex items-start gap-2 rounded-control border border-warn bg-warn-soft p-4">
            <Icon name="alert" className="mt-0.5 shrink-0 text-warn" />
            <div className="flex max-w-prose flex-col gap-1">
              <p className="font-semibold">
                {ready.length > 0
                  ? 'Some of what you said is not in the feedback below'
                  : 'What you said is not in the feedback below'}
              </p>
              <p>{whyNot(switchedOn, failed)}</p>
            </div>
          </div>
        )}
      </div>
      {passages.length > 0 && (
        <>
          <p className="max-w-prose">
            This was written down by a computer, so some words may be wrong. Correct them, and your
            feedback is made again.
          </p>
          <ol aria-label="What you said" className="flex flex-col border-t border-rule">
            {passages.map(({ key, segment, atMs }) => (
              <Passage key={key} segment={segment} atMs={atMs} onJump={onJump} />
            ))}
          </ol>
        </>
      )}
      {switchedOn && !working && left.length > 0 && (
        <AskForText
          recordingIds={left.map(({ recording_id: id }) => id)}
          again={failed.length > 0}
        />
      )}
    </section>
  );
}
