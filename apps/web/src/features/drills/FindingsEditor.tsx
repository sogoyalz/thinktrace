/** The learner's list of findings in a code review, with a small form to add to it. */
import { useRef, useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Input, Select, Textarea } from '../../components/ui/FormField.tsx';
import { findingKind, findingText } from '../questions/labels.ts';
import type { Finding } from './api.ts';
import { type EntryErrors, type FindingEntry, MAX_FINDINGS, readEntry } from './findings.ts';

interface FindingsEditorProps {
  readonly kinds: readonly string[];
  readonly lines: number;
  readonly findings: readonly Finding[];
  readonly onChange: (findings: readonly Finding[]) => void;
  /** The finding being written, kept by the page so that checking the answer can add it. */
  readonly entry: FindingEntry;
  readonly onEntry: (entry: FindingEntry) => void;
  readonly errors: EntryErrors;
  readonly onErrors: (errors: EntryErrors) => void;
}

export function FindingsEditor({
  kinds,
  lines,
  findings,
  onChange,
  entry,
  onEntry,
  errors,
  onErrors,
}: FindingsEditorProps) {
  const [said, setSaid] = useState('');
  const comment = useRef<HTMLTextAreaElement>(null);

  const add = () => {
    const read = readEntry(entry, lines);
    if ('errors' in read) {
      onErrors(read.errors);
      return;
    }
    onErrors({});
    onChange([...findings, read.finding]);
    onEntry({ ...entry, line: '', comment: '' });
    setSaid(`Finding ${String(findings.length + 1)} added.`);
    comment.current?.focus();
  };

  return (
    <div className="flex max-w-prose flex-col gap-5">
      {findings.length > 0 && (
        <ol aria-label="Your findings" className="flex flex-col divide-y divide-rule">
          {findings.map((finding, at) => (
            <li key={at} className="flex items-start justify-between gap-3 py-2">
              <span className="min-w-0 [overflow-wrap:anywhere]">{findingText(finding)}</span>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  onChange(findings.filter((_, other) => other !== at));
                  setSaid(`Finding ${String(at + 1)} removed.`);
                  comment.current?.focus();
                }}
              >
                Remove <span className="sr-only">finding {at + 1}</span>
              </Button>
            </li>
          ))}
        </ol>
      )}
      <p role="status" className="sr-only">
        {said}
      </p>
      {findings.length < MAX_FINDINGS ? (
        <fieldset className="flex flex-col items-start gap-4">
          <legend className="mb-2 font-semibold">Add a finding</legend>
          <div className="grid w-full gap-4 sm:grid-cols-[minmax(0,1fr)_8rem]">
            <Select
              label="Kind"
              options={kinds.map((kind) => ({ value: kind, label: findingKind(kind) }))}
              value={entry.kind}
              onChange={(event) => {
                onEntry({ ...entry, kind: event.target.value });
              }}
            />
            <Input
              label="Line"
              optional
              inputMode="numeric"
              value={entry.line}
              error={errors.line}
              onChange={(event) => {
                onEntry({ ...entry, line: event.target.value });
              }}
            />
          </div>
          <div className="w-full">
            <Textarea
              ref={comment}
              label="What would you change, and why?"
              rows={3}
              maxLength={2000}
              value={entry.comment}
              error={errors.comment}
              onChange={(event) => {
                onEntry({ ...entry, comment: event.target.value });
              }}
            />
          </div>
          <Button variant="secondary" onClick={add}>
            Add this finding
          </Button>
        </fieldset>
      ) : (
        <p>That is the most findings one review can hold.</p>
      )}
    </div>
  );
}
