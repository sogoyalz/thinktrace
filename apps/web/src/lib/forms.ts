/**
 * Form validation that works the same on every page:
 * - a field's error shows once the person has left the field, or after they press submit;
 * - a submit with problems lists them all in a summary at the top and moves focus there;
 * - the summary links to each field.
 */
import { useState } from 'react';
import { isApiError, messageFor } from './api/errors.ts';

export type FieldErrors<F extends string> = Readonly<Partial<Record<F, string | undefined>>>;

export interface Problem {
  /** The id of the control to move to. */
  readonly fieldId: string;
  readonly message: string;
}

export function hasErrors<F extends string>(errors: FieldErrors<F>): boolean {
  return Object.values(errors).some((message) => message !== undefined);
}

/** The problems in the order the fields appear on the page. */
export function problemsIn<F extends string>(
  errors: FieldErrors<F>,
  fields: readonly F[],
  idFor: (field: F) => string,
): Problem[] {
  return fields.flatMap((field) => {
    const message = errors[field];
    return message === undefined ? [] : [{ fieldId: idFor(field), message }];
  });
}

export function useFormValidation<F extends string>(errors: FieldErrors<F>) {
  const [touched, setTouched] = useState<ReadonlySet<F>>(() => new Set());
  const [submitted, setSubmitted] = useState(false);
  const [focusKey, setFocusKey] = useState(0);
  const invalid = hasErrors(errors);
  return {
    /** The error to show next to a field now. */
    shown(field: F): string | undefined {
      return submitted || touched.has(field) ? errors[field] : undefined;
    },
    /** onBlur handler for a field. */
    touch(field: F): () => void {
      return () => {
        setTouched((previous) => (previous.has(field) ? previous : new Set(previous).add(field)));
      };
    },
    /** Call when the form is submitted: true when it can be sent. */
    submit(): boolean {
      setSubmitted(true);
      if (invalid) setFocusKey((key) => key + 1);
      return !invalid;
    },
    /** Move focus to the summary again, e.g. after the server refused the form. */
    focusSummary(): void {
      setFocusKey((key) => key + 1);
    },
    /** True after a submit while the form still has problems. */
    showProblems: submitted && invalid,
    focusKey,
  };
}

const EMAIL_SHAPE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
export const PASSWORD_MIN = 12;
export const PASSWORD_MAX = 256;

export function emailProblem(value: string): string | undefined {
  const email = value.trim();
  if (email === '') return 'Enter your e-mail address.';
  if (email.length > 254 || !EMAIL_SHAPE.test(email))
    return 'Enter an e-mail address like name@example.com.';
  return undefined;
}

export function newPasswordProblem(value: string, email = ''): string | undefined {
  if (value === '') return 'Choose a password.';
  if (value.length < PASSWORD_MIN)
    return `Use at least ${String(PASSWORD_MIN)} characters. You have ${String(value.length)}.`;
  if (value.length > PASSWORD_MAX) return `Use at most ${String(PASSWORD_MAX)} characters.`;
  if (email !== '' && value.trim().toLowerCase() === email.trim().toLowerCase())
    return 'Your password cannot be your e-mail address.';
  return undefined;
}

/**
 * What to show for a refused submit: the API's message, and its field problems linked to the
 * fields this form has (the API names them "body.<field>").
 */
export function serverProblems<F extends string>(
  error: unknown,
  fields: readonly F[],
  idFor: (field: F) => string,
): { message: string; problems: Problem[] } {
  let message = messageFor(error);
  if (!isApiError(error)) return { message, problems: [] };
  if (error.kind === 'rate_limited' && error.retryAfterSeconds !== null) {
    const minutes = Math.max(1, Math.ceil(error.retryAfterSeconds / 60));
    message = `${message} You can try again in ${minutes === 1 ? 'a minute' : `${String(minutes)} minutes`}.`;
  }
  const problems = error.fields.flatMap((problem) => {
    const field = fields.find((name) => problem.location === `body.${name}`);
    return field === undefined ? [] : [{ fieldId: idFor(field), message: problem.message }];
  });
  return { message, problems };
}
