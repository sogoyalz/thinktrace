/**
 * Reads a drill's content into a shape for its kind. The API passes the content file's own
 * fields through in `body`, so everything here is checked before it is used.
 */
import { type Body, type Checklist, text, texts } from '../questions/content.ts';
import type { Drill } from './api.ts';

export type Label = 'consistent' | 'inconsistent';

/** What a function did with an input: gave a value, or stopped with an error. */
export interface Behaviour {
  readonly raises: boolean;
  readonly value: unknown;
}

export interface Case {
  readonly args: readonly unknown[];
  readonly expected: unknown;
}

export interface ExpectedFinding {
  readonly kind: string;
  readonly line: number | null;
  readonly comment: string;
  /** An input the submission gets wrong, and the right answer. */
  readonly counterexample: {
    readonly input: Readonly<Record<string, unknown>>;
    readonly expected: unknown;
  } | null;
}

export interface Approach {
  readonly id: string;
  readonly name: string;
  readonly time: string;
  readonly space: string;
  readonly preferWhen: string;
}

export type DrillContent =
  | {
      readonly kind: 'exercises';
      readonly hints: readonly string[];
      readonly checklist: Checklist;
      readonly alternatives: readonly string[];
      readonly mistakes: readonly string[];
      readonly model: string;
    }
  | {
      readonly kind: 'gym';
      readonly seconds: number;
      readonly hints: readonly string[];
      /** An explanation to improve, for the exercises that start from one. */
      readonly weakVersion: string | null;
      readonly focus: readonly string[];
      readonly checklist: Checklist;
      readonly otherCriteria: readonly string[];
      readonly model: string;
    }
  | {
      readonly kind: 'interruptions';
      readonly when: string;
      readonly model: string;
      readonly principle: string;
    }
  | {
      readonly kind: 'pressure';
      readonly whatChanges: string;
      readonly checklist: Checklist;
      readonly alternatives: readonly string[];
      readonly model: string;
      readonly coaching: string;
    }
  | {
      readonly kind: 'debugging';
      readonly question: string;
      readonly hint: string | null;
      readonly functionName: string;
      readonly trees: boolean;
      readonly cases: readonly Case[];
      readonly revealCase: Case | null;
      readonly actual: Behaviour;
      readonly buggyCode: string;
      readonly fixedCode: string;
      readonly rootCause: string;
      readonly fix: string;
    }
  | {
      readonly kind: 'code_review';
      readonly submission: string;
      readonly findings: readonly ExpectedFinding[];
      readonly improved: string;
    }
  | {
      readonly kind: 'consistency';
      readonly code: string;
      readonly functionName: string;
      readonly label: Label;
      readonly evidence: Case & { readonly actual: Behaviour };
      readonly explanation: string;
    }
  | {
      readonly kind: 'studio';
      readonly question: string;
      readonly approaches: readonly Approach[];
      readonly usual: string | null;
      readonly summary: string;
    };

type Fields = Readonly<Record<string, unknown>>;

function fields(value: unknown): Fields {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
    ? (value as Fields)
    : {};
}

function list(value: unknown): readonly unknown[] {
  return Array.isArray(value) ? (value as readonly unknown[]) : [];
}

function word(body: Body, name: string): string {
  return text(body, name) ?? '';
}

function behaviour(value: unknown): Behaviour {
  const { kind, value: returned, detail } = fields(value);
  return kind === 'raises' ? { raises: true, value: detail } : { raises: false, value: returned };
}

function capital(value: string): string {
  return value.charAt(0).toUpperCase() + value.slice(1);
}

function criterion(name: string, criteria: Readonly<Record<string, string>>): string {
  const meaning = criteria[name];
  return meaning === undefined ? capital(name) : `${capital(name)}: ${meaning}`;
}

export function readDrill(drill: Pick<Drill, 'module_kind' | 'body' | 'criteria'>): DrillContent {
  const { module_kind: kind, body, criteria } = drill;
  switch (kind) {
    case 'exercises':
      return {
        kind,
        hints: texts({ hints: [body.hint] }, 'hints'),
        checklist: {
          id: 'required_concepts',
          title: 'What a good answer covers',
          points: texts(body, 'required_concepts'),
        },
        alternatives: texts(body, 'accepted_alternatives'),
        mistakes: texts(body, 'misconceptions'),
        model: word(body, 'model_answer'),
      };
    case 'gym': {
      const focus = texts(body, 'focus');
      return {
        kind,
        seconds: typeof body.time_limit_s === 'number' ? body.time_limit_s : 60,
        hints: texts(body, 'hints'),
        weakVersion: text(body, 'weak_version'),
        focus: focus.map(capital),
        checklist: {
          id: 'focus',
          title: 'What this one practises',
          points: focus.map((name) => criterion(name, criteria)),
        },
        otherCriteria: Object.keys(criteria)
          .filter((name) => !focus.includes(name))
          .map((name) => criterion(name, criteria)),
        model: word(body, 'model_answer'),
      };
    }
    case 'interruptions':
      return {
        kind,
        when: capital(word(body, 'when')),
        model: word(body, 'model_recovery'),
        principle: word(body, 'principle'),
      };
    case 'pressure':
      return {
        kind,
        whatChanges: word(body, 'what_changes'),
        checklist: {
          id: 'expected_reasoning',
          title: 'Reasoning to say out loud',
          points: texts(body, 'expected_reasoning'),
        },
        alternatives: texts(body, 'alternatives'),
        model: word(body, 'model_response'),
        coaching: word(body, 'coaching'),
      };
    case 'debugging': {
      const cases = list(body.cases)
        .map(fields)
        .map(({ args, expected }) => ({
          args: list(args),
          expected,
        }));
      return {
        kind,
        question: word(body, 'question'),
        hint: text(body, 'hint'),
        functionName: word(body, 'function'),
        trees: body.input_format === 'tree',
        cases,
        revealCase: cases[Number(body.reveal_case)] ?? null,
        actual: behaviour(body.actual_behaviour),
        buggyCode: word(body, 'buggy_code'),
        fixedCode: word(body, 'fixed_code'),
        rootCause: word(body, 'root_cause'),
        fix: word(body, 'fix'),
      };
    }
    case 'code_review':
      return {
        kind,
        submission: word(body, 'submission'),
        findings: list(body.findings)
          .map(fields)
          .map((finding) => {
            const { input, expected } = fields(finding.counterexample);
            return {
              kind: word(finding, 'kind'),
              line: typeof finding.line === 'number' ? finding.line : null,
              comment: word(finding, 'comment'),
              counterexample: input === undefined ? null : { input: fields(input), expected },
            };
          }),
        improved: word(body, 'improved'),
      };
    case 'consistency': {
      const evidence = fields(body.evidence);
      const { expected } = evidence;
      return {
        kind,
        code: word(body, 'code_source'),
        functionName: word(body, 'function'),
        label: body.label === 'consistent' ? 'consistent' : 'inconsistent',
        evidence: {
          args: list(evidence.case),
          expected,
          // Code that does what it claims gives the expected answer.
          actual:
            evidence.actual === undefined
              ? { raises: false, value: expected }
              : behaviour(evidence.actual),
        },
        explanation: word(body, 'explanation'),
      };
    }
    case 'studio':
      return {
        kind,
        question: word(body, 'deciding_question'),
        approaches: list(body.approaches)
          .map(fields)
          .map((approach) => ({
            id: word(approach, 'id'),
            name: word(approach, 'name'),
            time: word(approach, 'time'),
            space: word(approach, 'space'),
            preferWhen: word(approach, 'prefer_when'),
          })),
        usual: text(body, 'default_approach'),
        summary: word(body, 'summary'),
      };
  }
}

/** The lists that a saved answer is compared with, as the API names them. */
export function checkedLists(content: DrillContent): readonly Checklist[] {
  if (content.kind === 'code_review') {
    const points = content.findings.map(({ comment }) => comment);
    return [{ id: 'findings', title: 'Findings', points }];
  }
  return 'checklist' in content ? [content.checklist] : [];
}
