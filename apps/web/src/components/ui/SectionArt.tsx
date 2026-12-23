/**
 * The drawing at the top of a section's page. All of them are made of the same parts as a replay:
 * a voice, code and tests on tracks. Only decoration, so hidden from screen readers.
 */
import type { ReactNode } from 'react';
import { loudness } from '../../lib/voice.ts';

export type SectionArtKind =
  'voice' | 'code' | 'question' | 'drill' | 'interview' | 'replay' | 'sessions';

const VOICE = 'var(--tt-voice)';
const CODE = 'var(--tt-code)';
const TEST = 'var(--tt-test)';
const QUIET = 'var(--tt-rule)';

interface SpeechProps {
  readonly x: number;
  /** The middle of the track. */
  readonly y: number;
  readonly bars: number;
  readonly height: number;
  readonly colour?: string;
  /** Where in the drawn voice this piece starts, so that two pieces do not look alike. */
  readonly from?: number;
}

function Speech({ x, y, bars, height, colour = QUIET, from = 0 }: SpeechProps) {
  return Array.from({ length: bars }, (_, bar) => {
    const tall = height * loudness(from + bar);
    return (
      <rect
        key={bar}
        x={x + bar * 9}
        y={y - tall / 2}
        width="5"
        height={tall}
        rx="2.5"
        fill={colour}
      />
    );
  });
}

function Line({
  x,
  y,
  width,
  colour = QUIET,
}: {
  readonly x: number;
  readonly y: number;
  readonly width: number;
  readonly colour?: string;
}) {
  return <rect x={x} y={y} width={width} height="9" rx="4.5" fill={colour} />;
}

function Passed({ x, y }: { readonly x: number; readonly y: number }) {
  return (
    <path
      d={`M${String(x)} ${String(y)}l7 7 13-15`}
      fill="none"
      stroke={TEST}
      strokeWidth="5"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  );
}

const ART: Record<SectionArtKind, ReactNode> = {
  voice: (
    <>
      <Speech x={4} y={80} bars={13} height={130} />
      <Speech x={121} y={80} bars={14} height={150} colour={VOICE} from={13} />
      <Speech x={247} y={80} bars={13} height={130} from={27} />
    </>
  ),
  code: (
    <>
      <Line x={10} y={14} width={150} colour={CODE} />
      <Line x={44} y={42} width={210} />
      <Line x={78} y={70} width={176} colour={VOICE} />
      <Line x={78} y={98} width={120} />
      <Line x={44} y={126} width={94} colour={CODE} />
      <Passed x={312} y={46} />
      <Passed x={312} y={76} />
      <Passed x={312} y={106} />
    </>
  ),
  question: (
    <>
      <Speech x={10} y={38} bars={13} height={56} colour={CODE} from={4} />
      <Speech x={112} y={112} bars={27} height={84} colour={VOICE} from={20} />
    </>
  ),
  drill: (
    <>
      <Speech x={8} y={80} bars={5} height={120} from={2} />
      <Speech x={84} y={80} bars={5} height={120} from={8} />
      <Speech x={160} y={80} bars={5} height={150} colour={VOICE} from={16} />
      <Speech x={236} y={80} bars={5} height={120} from={21} />
      <Speech x={312} y={80} bars={5} height={120} from={28} />
    </>
  ),
  interview: (
    <>
      <Speech x={10} y={36} bars={11} height={60} colour={CODE} />
      <Speech x={120} y={112} bars={10} height={84} colour={VOICE} from={11} />
      <Speech x={222} y={36} bars={5} height={60} colour={CODE} from={30} />
      <Speech x={276} y={112} bars={9} height={84} colour={VOICE} from={36} />
    </>
  ),
  replay: (
    <>
      <Speech x={10} y={34} bars={12} height={60} colour={VOICE} />
      <Speech x={190} y={34} bars={18} height={60} from={14} />
      <Line x={74} y={82} width={76} colour={CODE} />
      <Line x={176} y={82} width={50} />
      <Line x={262} y={82} width={84} />
      <Passed x={148} y={128} />
      <path d="M236 134l9-16 9 16z" fill={QUIET} />
      <path d="M342 134l9-16 9 16z" fill={QUIET} />
      <rect x="168" y="0" width="4" height="150" rx="2" fill="var(--tt-ink)" />
    </>
  ),
  sessions: (
    <>
      <Speech x={10} y={26} bars={36} height={44} colour={VOICE} />
      <Speech x={10} y={78} bars={25} height={44} from={9} />
      <Speech x={10} y={130} bars={17} height={44} from={24} />
    </>
  ),
};

export function SectionArt({
  kind,
  className,
}: {
  readonly kind: SectionArtKind;
  readonly className?: string;
}) {
  return (
    <svg viewBox="0 0 368 156" aria-hidden="true" focusable="false" className={className}>
      {ART[kind]}
    </svg>
  );
}
