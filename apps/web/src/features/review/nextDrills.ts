/** The drills that a session's feedback suggests, each once, the most useful first. */
import type { Finding } from './api.ts';

type Drill = NonNullable<Finding['suggested_drill']>;

export interface NextDrill {
  readonly drill: Drill;
  /** The parts of explaining it is for: "correctness and testing". */
  readonly about: string;
}

/** What does not fit together comes first, then what was not found or not checked, then the rest. */
const ORDER: Readonly<Record<Finding['level'], number>> = {
  conflict: 0,
  not_observed: 1,
  unchecked: 2,
  partly: 3,
  found: 4,
};

export function drillsFor(findings: readonly Finding[]): readonly NextDrill[] {
  const byDrill = new Map<string, { drill: Drill; parts: string[] }>();
  // What the learner called wrong does not send them anywhere.
  const usable = findings.filter(({ dispute_status: status }) =>
    ['none', 'rejected'].includes(status),
  );
  for (const finding of [...usable].sort((a, b) => ORDER[a.level] - ORDER[b.level])) {
    const drill = finding.suggested_drill;
    if (drill === null) continue;
    const key = `${drill.module_id}/${drill.item_id}`;
    const known = byDrill.get(key) ?? { drill, parts: [] };
    known.parts.push(finding.criterion_name.toLowerCase());
    byDrill.set(key, known);
  }
  return [...byDrill.values()].map(({ drill, parts }) => ({
    drill,
    about: new Intl.ListFormat('en').format(parts),
  }));
}
