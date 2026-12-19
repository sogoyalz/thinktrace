/** Words for the example sessions. */
import { text, isFields } from '../replay/replay.ts';

export const DEMO_KINDS = [
  {
    category: 'full-interview',
    name: 'Full interviews',
    about: 'A strong candidate, from the question to the final tests.',
  },
  {
    category: 'worked-interview',
    name: 'Worked interviews',
    about: 'A good answer, with each step explained.',
  },
  {
    category: 'contrast-interview',
    name: 'A wrong start, put right',
    about: 'The candidate makes a mistake, notices it and recovers.',
  },
] as const;

export interface DemoFinding {
  readonly criterion: string;
  readonly observed: boolean;
  /** Where it can be seen. */
  readonly atMs: readonly number[];
}

function capital(word: string): string {
  return word.charAt(0).toUpperCase() + word.slice(1);
}

/** Which parts of explaining a demo shows, and when. Its feedback is content JSON. */
export function demoFindings(
  feedback: readonly unknown[],
  moments: readonly { readonly id: string; readonly atMs: number }[],
): DemoFinding[] {
  const at = new Map(moments.map(({ id, atMs }) => [id, atMs]));
  return feedback.filter(isFields).map((item) => {
    const evidence = Array.isArray(item.evidence) ? item.evidence.map(text) : [];
    const times = evidence.flatMap((id) => at.get(id.replace(/^test_run:/, 'run:')) ?? []);
    return {
      criterion: capital(text(item.criterion)),
      observed: times.length > 0,
      atMs: [...new Set(times)].sort((a, b) => a - b),
    };
  });
}
