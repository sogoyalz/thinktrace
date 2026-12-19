/** Plays a recording: one the server has, or one that is still only on this device. */
import { useEffect, useRef, useState } from 'react';
import { deviceRecordings } from '../../lib/recorder/store.ts';

interface PlaybackProps {
  readonly src: string;
  /** "Your answer", "Recording 2". */
  readonly label: string;
}

/** Recordings are the learner's own voice, so there is no other text of them to show yet. */
export function Playback({ src, label }: PlaybackProps) {
  const [failed, setFailed] = useState(false);
  const measured = useRef(false);
  return (
    <div className="flex w-full flex-col gap-1">
      {/* The learner's own words: there is no text of them until transcripts exist (Step 19). */}
      {/* eslint-disable-next-line jsx-a11y/media-has-caption */}
      <audio
        controls
        preload="none"
        src={src}
        aria-label={label}
        className="w-full max-w-md"
        onLoadedMetadata={({ currentTarget }) => {
          // A recording straight from the browser does not say how long it is. Jumping past its
          // end makes the player find out; then it goes back to the start.
          if (currentTarget.duration !== Number.POSITIVE_INFINITY || measured.current) return;
          measured.current = true;
          currentTarget.currentTime = Number.MAX_SAFE_INTEGER;
          currentTarget.addEventListener(
            'timeupdate',
            () => {
              currentTarget.currentTime = 0;
            },
            { once: true },
          );
        }}
        onPlay={() => {
          setFailed(false);
        }}
        onError={() => {
          setFailed(true);
        }}
      />
      <p role="status" className="text-sm">
        {failed && 'This recording could not be played. Try again in a moment.'}
      </p>
    </div>
  );
}

/** A recording kept on this device. */
export function DevicePlayback({ id, label }: { readonly id: string; readonly label: string }) {
  const [src, setSrc] = useState<string | null>(null);
  useEffect(() => {
    const left = new AbortController();
    let url: string | null = null;
    const load = async () => {
      const store = await deviceRecordings();
      const [recording, chunks] = await Promise.all([store.get(id), store.chunks(id)]);
      // Parts already sent are gone from this device; the rest alone cannot be played.
      if (left.signal.aborted || recording?.chunks !== chunks.length) return;
      const parts = chunks.map((chunk) => chunk.data);
      url = URL.createObjectURL(new Blob(parts, { type: recording.mime }));
      setSrc(url);
    };
    load().catch(() => undefined);
    return () => {
      left.abort();
      if (url !== null) URL.revokeObjectURL(url);
    };
  }, [id]);
  return src === null ? null : <Playback src={src} label={label} />;
}
