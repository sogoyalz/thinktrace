/**
 * A button that reads one clip out. The same words are always on the page, so when the clip
 * cannot be played it says so and nothing is lost. Nothing is requested before it is pressed.
 */
import { useEffect, useEffectEvent, useRef, useState } from 'react';
import { Button } from '../../components/ui/Button.tsx';
import { Icon } from '../../components/ui/Icon.tsx';
import { useMayPlayAudio } from '../auth/useMayPlayAudio.ts';
import { ReportClip } from '../learn/ReportClip.tsx';
import { clipUrl } from '../learn/useLessonPlayer.ts';
import { useSettings } from '../settings/settings.ts';

interface HearClipProps {
  readonly clipId: string | null;
  /** "Hear the question". */
  readonly label: string;
  /** Which clip the button plays, for screen readers, when the page has several. */
  readonly name?: string;
  /** False where the reader is the one who handles reports. */
  readonly reportable?: boolean;
}

/** The clip being played: starting another one stops it. */
let nowPlaying: HTMLAudioElement | null = null;

export function HearClip({ clipId, label, name, reportable = true }: HearClipProps) {
  const mayPlay = useMayPlayAudio();
  const settings = useSettings().data;
  const audio = useRef<HTMLAudioElement | null>(null);
  const [playing, setPlaying] = useState(false);
  const [failed, setFailed] = useState(false);
  const [heard, setHeard] = useState(false);
  const rate = settings?.playback_rate ?? 1;

  const onMediaEvent = useEffectEvent((event: Event) => {
    if (event.type === 'play') {
      setPlaying(true);
      setHeard(true);
      return;
    }
    setPlaying(false);
    if (event.type === 'error' && audio.current?.hasAttribute('src')) {
      // Without its address, the clip is asked for afresh next time.
      audio.current.removeAttribute('src');
      setFailed(true);
    }
  });
  useEffect(() => {
    const element = new Audio();
    element.preload = 'none';
    const listen = (event: Event) => {
      onMediaEvent(event);
    };
    const types = ['play', 'pause', 'ended', 'error'];
    for (const type of types) element.addEventListener(type, listen);
    audio.current = element;
    return () => {
      for (const type of types) element.removeEventListener(type, listen);
      element.pause();
      element.removeAttribute('src');
      audio.current = null;
      if (nowPlaying === element) nowPlaying = null;
    };
  }, []);

  if (clipId === null || mayPlay !== true || settings?.audio_enabled === false) return null;

  const toggle = () => {
    const element = audio.current;
    if (element === null) return;
    if (playing) {
      element.pause();
      element.currentTime = 0;
      return;
    }
    setFailed(false);
    if (nowPlaying !== element) nowPlaying?.pause();
    nowPlaying = element;
    if (element.getAttribute('src') !== clipUrl(clipId)) element.src = clipUrl(clipId);
    element.defaultPlaybackRate = rate;
    element.playbackRate = rate;
    // A clip that fails also sends an error event, which says so on the page.
    element.play().catch(() => undefined);
  };

  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
      <Button variant="secondary" size="sm" onClick={toggle}>
        <Icon name={playing ? 'stop' : 'sound'} size={18} />
        {playing ? 'Stop' : label}
        {name !== undefined && <span className="sr-only"> {name}</span>}
      </Button>
      <span role="status" className="text-sm">
        {failed && 'The audio could not be played. The same words are on this page.'}
      </span>
      {heard && reportable && <ReportClip clipId={clipId} />}
    </div>
  );
}
