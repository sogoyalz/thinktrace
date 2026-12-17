import { act, renderHook } from '@testing-library/react';
import { ApiError, networkError } from './api/errors.ts';
import {
  emailProblem,
  newPasswordProblem,
  problemsIn,
  serverProblems,
  useFormValidation,
} from './forms.ts';

describe('field checks', () => {
  it('asks for an e-mail address that looks like one', () => {
    expect(emailProblem('')).toBe('Enter your e-mail address.');
    expect(emailProblem('   ')).toBe('Enter your e-mail address.');
    expect(emailProblem('ada')).toMatch(/like name@example.com/);
    expect(emailProblem('ada@example')).toMatch(/like name@example.com/);
    expect(emailProblem('ada @example.com')).toMatch(/like name@example.com/);
    expect(emailProblem(` ada@example.com `)).toBeUndefined();
    expect(emailProblem(`${'a'.repeat(250)}@example.com`)).toMatch(/like name@example.com/);
  });

  it('asks for a long enough password that is not the e-mail address', () => {
    expect(newPasswordProblem('')).toBe('Choose a password.');
    expect(newPasswordProblem('short')).toBe('Use at least 12 characters. You have 5.');
    expect(newPasswordProblem('x'.repeat(257))).toBe('Use at most 256 characters.');
    expect(newPasswordProblem('correct horse battery')).toBeUndefined();
    expect(newPasswordProblem('Ada@Example.com', 'ada@example.com ')).toBe(
      'Your password cannot be your e-mail address.',
    );
  });
});

describe('problem lists', () => {
  it('lists problems in the order of the fields, with their ids', () => {
    const errors = { password: 'Choose a password.', email: 'Enter your e-mail address.' };
    expect(problemsIn(errors, ['email', 'password', 'name'], (field) => `f-${field}`)).toEqual([
      { fieldId: 'f-email', message: 'Enter your e-mail address.' },
      { fieldId: 'f-password', message: 'Choose a password.' },
    ]);
  });

  it('links the API’s field problems to the form’s fields', () => {
    const error = new ApiError({
      kind: 'invalid',
      status: 422,
      code: 'validation_error',
      message: 'Some fields are missing or invalid.',
      retryable: false,
      fields: [
        { location: 'body.email', message: 'value is not a valid email address' },
        { location: 'body.colour', message: 'Extra inputs are not permitted' },
      ],
    });
    expect(serverProblems(error, ['email'], (field) => `f-${field}`)).toEqual({
      message: 'Some fields are missing or invalid.',
      problems: [{ fieldId: 'f-email', message: 'value is not a valid email address' }],
    });
  });

  it('says how long to wait after too many attempts', () => {
    const limited = (seconds: number) =>
      new ApiError({
        kind: 'rate_limited',
        status: 429,
        code: 'rate_limited',
        message: 'Too many attempts.',
        retryable: true,
        retryAfterSeconds: seconds,
      });
    expect(serverProblems(limited(20), [], String).message).toBe(
      'Too many attempts. You can try again in a minute.',
    );
    expect(serverProblems(limited(600), [], String).message).toBe(
      'Too many attempts. You can try again in 10 minutes.',
    );
  });

  it('explains errors that are not from the API', () => {
    expect(serverProblems(networkError(new TypeError('offline')), [], String).message).toMatch(
      /Could not reach ThinkTrace/,
    );
    expect(serverProblems(new Error('boom'), [], String).message).toMatch(/went wrong/);
  });
});

describe('useFormValidation', () => {
  it('shows a field’s error only after the field is left or the form submitted', () => {
    const errors = { email: 'Enter your e-mail address.', name: 'Enter your name.' };
    const { result } = renderHook(() => useFormValidation(errors));
    expect(result.current.shown('email')).toBeUndefined();
    act(() => {
      result.current.touch('email')();
    });
    expect(result.current.shown('email')).toBe('Enter your e-mail address.');
    expect(result.current.shown('name')).toBeUndefined();
    expect(result.current.showProblems).toBe(false);

    let allowed = true;
    act(() => {
      allowed = result.current.submit();
    });
    expect(allowed).toBe(false);
    expect(result.current.shown('name')).toBe('Enter your name.');
    expect(result.current.showProblems).toBe(true);
    expect(result.current.focusKey).toBe(1);
  });

  it('lets a valid form through without moving focus', () => {
    const { result } = renderHook(() => useFormValidation({ email: undefined }));
    let allowed = false;
    act(() => {
      allowed = result.current.submit();
    });
    expect(allowed).toBe(true);
    expect(result.current.showProblems).toBe(false);
    expect(result.current.focusKey).toBe(0);
    act(() => {
      result.current.focusSummary();
    });
    expect(result.current.focusKey).toBe(1);
  });
});
