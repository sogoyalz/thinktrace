/**
 * Small line icons drawn with the same pen stroke as the logo. Always decorative
 * (aria-hidden): the text next to an icon carries the meaning, never the icon alone.
 */
import type { SVGProps } from 'react';

export type IconName =
  | 'check'
  | 'cross'
  | 'alert'
  | 'info'
  | 'close'
  | 'play'
  | 'pause'
  | 'mic'
  | 'stop'
  | 'chevron-left'
  | 'chevron-right'
  | 'chevron-down'
  | 'search'
  | 'clock'
  | 'captions'
  | 'bookmark'
  | 'repeat'
  | 'sound'
  | 'dashboard'
  | 'book'
  | 'code'
  | 'people'
  | 'question'
  | 'target'
  | 'history'
  | 'calendar'
  | 'signpost';

const PATHS: Record<IconName, string> = {
  check: 'M4 12.5l5 5L20 6.5',
  cross: 'M6 6l12 12M18 6L6 18',
  alert: 'M12 4l9 16H3L12 4zM12 10v4.5M12 17.5v.01',
  info: 'M12 21a9 9 0 100-18 9 9 0 000 18zM12 11v5.5M12 7.5v.01',
  close: 'M6 6l12 12M18 6L6 18',
  play: 'M7 4.5v15l12-7.5L7 4.5z',
  pause: 'M8 5v14M16 5v14',
  mic: 'M12 3a3 3 0 013 3v6a3 3 0 01-6 0V6a3 3 0 013-3zM5.5 11.5a6.5 6.5 0 0013 0M12 18v3',
  stop: 'M6.5 6.5h11v11h-11z',
  'chevron-left': 'M14.5 5.5L8 12l6.5 6.5',
  'chevron-right': 'M9.5 5.5L16 12l-6.5 6.5',
  'chevron-down': 'M5.5 9.5L12 16l6.5-6.5',
  search: 'M10.5 17a6.5 6.5 0 100-13 6.5 6.5 0 000 13zM15.5 15.5L20 20',
  clock: 'M12 21a9 9 0 100-18 9 9 0 000 18zM12 7.5V12l3 2',
  captions: 'M3.5 6.5h17v11h-17zM7 11h4M13 11h4M7 14h7',
  bookmark: 'M6.5 4h11v16L12 15.5 6.5 20V4z',
  repeat: 'M5 12a7 7 0 107-7H7M10 2L7 5l3 3',
  sound: 'M4 9.5v5h3.5L12 19V5L7.5 9.5H4zM15.5 9a4 4 0 010 6M18 6.5a7.5 7.5 0 010 11',
  dashboard: 'M4 4h7v9H4zM14 4h6v5h-6zM14 12h6v8h-6zM4 16h7v4H4z',
  book: 'M12 6.5C10 5 7 4.5 3.5 4.5v13c3.5 0 6.5.5 8.5 2 2-1.5 5-2 8.5-2v-13C17 4.5 14 5 12 6.500zM12 6.500v13',
  code: 'M8.5 7L3.5 12l5 5M15.5 7l5 5-5 5M13.5 5l-3 14',
  people:
    'M9 11.500a3.5 3.5 0 100-7 3.5 3.5 0 000 7zM2.5 19.500c0-3.5 2.5-5.5 6.5-5.500s6.5 2 6.5 5.500M16 4.800a3.5 3.5 0 010 6.400M18 14.300c2.2.7 3.5 2.5 3.5 5.2',
  question: 'M4 5h16v11.500h-8L7 20.500v-4H4zM10 9a2 2 0 113 1.700c-.7.4-1 .7-1 1.300M12 14v.01',
  target: 'M12 21a9 9 0 100-18 9 9 0 000 18zM12 16.500a4.5 4.5 0 100-9 4.5 4.5 0 000 9zM12 12v.01',
  calendar: 'M4 6h16v14H4zM4 10.500h16M8.5 3.500V8M15.5 3.500V8',
  signpost: 'M12 3v18M12 5h6.500L21 7.500 18.500 10H12M12 11.500H5.500L3 14l2.500 2.500H12',
  history: 'M4 12a8 8 0 108-8 8 8 0 00-7 4.200M4.5 4v4.500H9M12 8v4.500l3 1.8',
};

interface IconProps extends Omit<SVGProps<SVGSVGElement>, 'name'> {
  readonly name: IconName;
  readonly size?: number;
}

export function Icon({ name, size = 20, className, ...rest }: IconProps) {
  return (
    <svg
      viewBox="0 0 24 24"
      width={size}
      height={size}
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
      className={className}
      {...rest}
    >
      <path d={PATHS[name]} />
    </svg>
  );
}

export function Spinner({ size = 18 }: { readonly size?: number }) {
  return (
    <svg
      viewBox="0 0 24 24"
      width={size}
      height={size}
      aria-hidden="true"
      focusable="false"
      className="animate-spin"
    >
      <circle
        cx="12"
        cy="12"
        r="9"
        fill="none"
        stroke="currentColor"
        strokeOpacity="0.25"
        strokeWidth="2.5"
      />
      <path
        d="M21 12a9 9 0 00-9-9"
        fill="none"
        stroke="currentColor"
        strokeWidth="2.5"
        strokeLinecap="round"
      />
    </svg>
  );
}
