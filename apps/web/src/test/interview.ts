/** The real interview rules with the real pair-sum follow-ups, as the API sends them. */
import policyFile from '../../../../content/simulator/policy.json';
import pairSum from '../../../../content/problems/pair-sum/problem.json';
import type { InterviewScript } from '../features/simulator/api.ts';

const ladder = Object.values(policyFile.hint_ladder).map((rung) => rung.clip);

function lineIds(): string[] {
  const said = policyFile.rules.flatMap((rule) =>
    rule.say.flatMap((selector) => selector.split('|')).filter((option) => !option.includes(':')),
  );
  const hints = ladder.map((clip) => clip.replace('{problem}', 'pair-sum'));
  return [...new Set([...said, ...hints, ...pairSum.follow_ups.map((item) => item.id)])];
}

/** Each line reads "Line <id>." */
export function interviewScript(hasAudio: (id: string) => boolean = () => true): InterviewScript {
  return {
    policy: {
      start_stage: policyFile.start_stage,
      stages: policyFile.stages,
      signals: Object.keys(policyFile.events),
      max_hint_level: policyFile.max_hint_level,
      hint_ladder: ladder,
      rules: policyFile.rules.map(({ stage, event, say, next }) => ({ stage, event, say, next })),
      probes: { ...policyFile.probes, max_per_stage: policyFile.probes.max_per_stage.standard },
    },
    problem: {
      id: 'pair-sum',
      follow_ups: pairSum.follow_ups.map(({ id, stage }) => ({ id, stage })),
    },
    lines: lineIds().map((id) => ({ id, text: `Line ${id}.`, has_audio: hasAudio(id) })),
    key_idea: {
      name: 'One pass with a complement map',
      idea: 'Look up target minus value among earlier values.',
      time: 'O(n)',
      space: 'O(n)',
    },
  };
}
