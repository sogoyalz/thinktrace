/**
 * Audio clips (/admin/clips): listen to a clip, compare it with its script and keep the verdict.
 * It opens on the clips that most need an ear. A reviewed clip stays in its place until the list
 * is refreshed, so nothing moves under the reader. Making audio again is not done here.
 */
import { useState } from 'react';
import { Badge } from '../../components/ui/Badge.tsx';
import { Button } from '../../components/ui/Button.tsx';
import { EmptyState } from '../../components/ui/EmptyState.tsx';
import { Input, Select } from '../../components/ui/FormField.tsx';
import { Pagination } from '../../components/ui/Pagination.tsx';
import { SearchBox } from '../../components/ui/SearchBox.tsx';
import {
  type Clip,
  type ClipFilters,
  exportClips,
  PAGE_SIZE,
  useClipFilterOptions,
  useClips,
  useReviewClip,
} from '../../features/admin/api.ts';
import { count, REVIEW_STATUS, TRANSCRIPT_CHECK, words } from '../../features/admin/labels.ts';
import { Loaded } from '../../features/admin/Loaded.tsx';
import { PageHeading } from '../../features/admin/PageHeading.tsx';
import { useFilters } from '../../features/admin/useFilters.ts';
import { HearClip } from '../../features/questions/HearClip.tsx';
import { useSettings } from '../../features/settings/settings.ts';
import { messageFor } from '../../lib/api/errors.ts';
import { formatClock } from '../../lib/format.ts';
import { useLastPage } from '../../lib/useLastPage.ts';
import { toast } from '../../stores/toasts.ts';

const SHOW = [
  { value: 'needs', label: 'Needs listening' },
  { value: 'all', label: 'All clips' },
  { value: 'unheard', label: 'Not heard' },
  { value: 'ok', label: 'OK' },
  { value: 'retake_wanted', label: 'Retake wanted' },
] as const;

function ClipRow({ clip }: { readonly clip: Clip }) {
  const review = useReviewClip();
  const [note, setNote] = useState(clip.review.note ?? '');
  const heard = REVIEW_STATUS[clip.review.status];
  const check = clip.stt_status === null ? undefined : TRANSCRIPT_CHECK[clip.stt_status];

  function save(status: 'ok' | 'retake_wanted' | 'unheard') {
    review.mutate({ id: clip.asset_id, status, note: note.trim() || null });
  }

  return (
    <li className="flex flex-col gap-3 rounded-panel border border-rule bg-surface p-4">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <h2 className="font-mono text-base break-all">{clip.asset_id}</h2>
        <span role="status">
          <Badge tone={heard.tone}>{heard.text}</Badge>
        </span>
        {check?.tone === 'warning' && <Badge tone="warning">{check.text}</Badge>}
        {clip.open_reports > 0 && (
          <Badge tone="warning">{count(clip.open_reports, 'report')}</Badge>
        )}
      </div>
      <p className="text-sm text-graphite">
        {clip.group_title}. {words(clip.speaker_role)}
        {clip.duration_ms !== null && `, ${formatClock(clip.duration_ms)}`}
      </p>
      <p className="max-w-prose text-lg">{clip.display_text}</p>
      {clip.has_audio ? (
        <HearClip clipId={clip.asset_id} label="Play" name={clip.asset_id} reportable={false} />
      ) : (
        <p className="text-graphite">This clip has no audio file.</p>
      )}
      <div className="flex flex-wrap items-end gap-3">
        <div className="min-w-56 flex-1">
          <Input
            label="Note"
            optional
            value={note}
            maxLength={1000}
            onChange={(event) => {
              setNote(event.target.value);
            }}
          />
        </div>
        <Button
          variant={clip.review.status === 'ok' ? 'primary' : 'secondary'}
          aria-pressed={clip.review.status === 'ok'}
          disabled={review.isPending}
          onClick={() => {
            save('ok');
          }}
        >
          Sounds right <span className="sr-only">: {clip.asset_id}</span>
        </Button>
        <Button
          variant={clip.review.status === 'retake_wanted' ? 'primary' : 'secondary'}
          aria-pressed={clip.review.status === 'retake_wanted'}
          disabled={review.isPending}
          onClick={() => {
            save('retake_wanted');
          }}
        >
          Wants a retake <span className="sr-only">: {clip.asset_id}</span>
        </Button>
        {clip.review.status !== 'unheard' && (
          <Button
            variant="ghost"
            disabled={review.isPending}
            onClick={() => {
              save('unheard');
            }}
          >
            Undo <span className="sr-only">the review of {clip.asset_id}</span>
          </Button>
        )}
      </div>
      {review.isError && (
        <p role="alert" className="text-bad">
          Not saved. {messageFor(review.error)}
        </p>
      )}
    </li>
  );
}

function download(name: string, data: unknown) {
  const link = document.createElement('a');
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }),
  );
  link.href = url;
  link.download = name;
  link.click();
  URL.revokeObjectURL(url);
}

export function AdminClipsPage() {
  const filters = useFilters();
  const search = filters.get('q');
  const [typed, setTyped] = useState(search);
  const [exporting, setExporting] = useState(false);
  const options = useClipFilterOptions().data;
  const settings = useSettings().data;
  const show = filters.choice(
    'show',
    SHOW.map((choice) => choice.value),
  );
  // A search or a category looks through everything; the bare page is the listening queue.
  const searching = [search, filters.get('category'), filters.get('speaker')].some(Boolean);
  const shown = show ?? (searching ? 'all' : 'needs');
  const query: ClipFilters = {
    ...(shown === 'needs' ? { needs_listening: true } : shown === 'all' ? {} : { review: shown }),
    ...(filters.get('category') === '' ? {} : { category: filters.get('category') }),
    ...(filters.get('speaker') === '' ? {} : { speaker: filters.get('speaker') }),
    ...(search === '' ? {} : { q: search }),
  };
  const clips = useClips(query, filters.page);
  useLastPage(clips.data, filters.replacePage);

  /** A clip that the filters would no longer find: the next pages have moved up by one. */
  const left = (clip: Clip) =>
    (shown === 'needs' && clip.review.status !== 'unheard') ||
    (shown !== 'needs' && shown !== 'all' && clip.review.status !== shown);

  function exportAll() {
    setExporting(true);
    exportClips(query)
      .then((data) => {
        download(`clips-${shown}.json`, data);
        toast.success(`Saved a list of ${count(data.clips.length, 'clip')}.`);
      })
      .catch((error: unknown) => {
        toast.error(`The list could not be made. ${messageFor(error)}`);
      })
      .finally(() => {
        setExporting(false);
      });
  }

  return (
    <>
      <PageHeading title="Audio clips">
        Play a clip and compare it with its script. Your verdict stays with the clip when new
        content is released.
      </PageHeading>
      {options && (
        <p role="status" className="font-semibold">
          {count(options.needs_listening)} to hear first, {count(options.unheard)} not heard in all,{' '}
          {count(options.retake_wanted, 'retake')} wanted.
        </p>
      )}
      {settings?.audio_enabled === false && (
        <p className="rounded-panel bg-warn-soft p-4">
          Audio is turned off in your settings, so the play buttons are hidden.
        </p>
      )}
      <div className="grid items-end gap-4 sm:grid-cols-3">
        <Select
          label="Show"
          required={false}
          options={SHOW}
          value={shown}
          onChange={(event) => {
            filters.set({ show: event.target.value });
          }}
        />
        <Select
          label="Category"
          required={false}
          options={[
            { value: '', label: 'All categories' },
            ...(options?.categories ?? []).map((value) => ({ value, label: words(value) })),
          ]}
          value={filters.get('category')}
          onChange={(event) => {
            filters.set({ category: event.target.value });
          }}
        />
        <Select
          label="Speaker"
          required={false}
          options={[
            { value: '', label: 'All speakers' },
            ...(options?.speakers ?? []).map((value) => ({ value, label: words(value) })),
          ]}
          value={filters.get('speaker')}
          onChange={(event) => {
            filters.set({ speaker: event.target.value });
          }}
        />
      </div>
      <SearchBox
        label="Search clips by id or words"
        value={typed}
        onChange={setTyped}
        onSearch={(value) => {
          filters.set({ q: value });
        }}
      />
      <Loaded query={clips} what="the clips">
        {(page) =>
          page.items.length === 0 ? (
            <EmptyState title={shown === 'needs' ? 'Nothing left to hear first' : 'No clips found'}>
              {shown === 'needs'
                ? 'Every clip with a reason to check it has been heard. The rest are under All clips.'
                : 'Try other words or filters.'}
            </EmptyState>
          ) : (
            <>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <p className="text-graphite">{count(page.total, 'clip')} found.</p>
                <Button variant="secondary" size="sm" loading={exporting} onClick={exportAll}>
                  Save this list as JSON
                </Button>
              </div>
              <ul className="flex flex-col gap-3">
                {page.items.map((clip) => (
                  <ClipRow key={clip.asset_id} clip={clip} />
                ))}
              </ul>
              {page.items.some(left) ? (
                <div className="flex flex-wrap items-center gap-3">
                  <Button
                    loading={clips.isFetching}
                    onClick={() => {
                      void clips.refetch();
                      window.scrollTo({ top: 0 });
                    }}
                  >
                    Load more clips
                  </Button>
                  <p className="text-graphite">The ones you have reviewed leave this list.</p>
                </div>
              ) : (
                <Pagination
                  page={page.page}
                  pageSize={PAGE_SIZE}
                  total={page.total}
                  label="Pages of clips"
                  onPageChange={filters.setPage}
                />
              )}
            </>
          )
        }
      </Loaded>
    </>
  );
}
