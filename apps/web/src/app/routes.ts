/**
 * Every page in docs/WEBSITE_BUILD_PLAN.md section 7. Pages load on demand. Pages that a later
 * build step makes show a placeholder that names the step; when a step builds a page, it swaps
 * the `placeholder` loader for the page's own module.
 */
import type { RouteObject } from 'react-router';
import { RequireAdmin, RequireAuth } from '../features/auth/guards.tsx';
import type { RouteHandle } from './handle.ts';
import { Layout } from './Layout.tsx';
import { RootError, RouteError } from './RouteError.tsx';

const placeholder = async () => ({
  Component: (await import('../routes/PlaceholderPage.tsx')).PlaceholderPage,
});

function soon(path: string, title: string, step: number, summary: string): RouteObject {
  const handle: RouteHandle = { title, placeholder: { summary, step } };
  return { path, handle, lazy: placeholder };
}

const publicPages: RouteObject[] = [
  {
    index: true,
    handle: { title: 'ThinkTrace' } satisfies RouteHandle,
    lazy: async () => ({ Component: (await import('../routes/HomePage.tsx')).HomePage }),
  },
  soon('about', 'About ThinkTrace', 7, 'Who makes ThinkTrace and why.'),
  soon('privacy', 'Privacy', 7, 'What ThinkTrace stores, why, and how to delete it.'),
  soon('terms', 'Terms of use', 7, 'The rules for using ThinkTrace.'),
  soon(
    'accessibility',
    'Accessibility',
    7,
    'How ThinkTrace works with assistive technology, and how to report a problem.',
  ),
  soon('signup', 'Create an account', 7, 'Create an account with your e-mail address.'),
  soon('login', 'Sign in', 7, 'Sign in with your e-mail address and password.'),
  soon(
    'verify',
    'Confirm your e-mail',
    7,
    'Confirm your e-mail address with the link we sent you.',
  ),
  soon('reset', 'Reset your password', 7, 'Ask for a link to choose a new password.'),
  soon(
    'reset/confirm',
    'Choose a new password',
    7,
    'Choose a new password from the link we sent you.',
  ),
  {
    path: 'status',
    handle: { title: 'System status' } satisfies RouteHandle,
    lazy: async () => ({ Component: (await import('../routes/StatusPage.tsx')).StatusPage }),
  },
  soon('learn', 'Learn', 10, 'Course chapters, listening lessons and worked interviews.'),
  soon(
    'learn/course/:lessonId',
    'Lesson',
    10,
    'A course lesson, turn by turn, with captions and a code panel.',
  ),
  soon(
    'learn/algohear/:lessonId',
    'Listening lesson',
    10,
    'An algorithm explained out loud, with captions and code.',
  ),
  soon(
    'learn/interviews/:lessonId',
    'Worked interview',
    10,
    'A full interview to read or listen to, with notes.',
  ),
  soon(
    'practice',
    'Practice problems',
    9,
    'Coding problems to solve while you explain your thinking.',
  ),
  soon('questions', 'Questions', 11, 'Knowledge, resume, behavioural and system design questions.'),
  soon('questions/:moduleId', 'Question set', 11, 'The questions in one set, with your progress.'),
  soon('drills', 'Drills', 12, 'Short exercises for one skill at a time.'),
  soon('demos', 'Replay library', 16, 'Example sessions to replay and learn from.'),
  soon('demos/:demoId', 'Replay', 16, 'An example session, replayed step by step.'),
];

const signedInPages: RouteObject[] = [
  soon(
    'onboarding',
    'Getting started',
    7,
    'Choose your goal, your daily time, and whether to speak or type.',
  ),
  soon(
    'dashboard',
    'Dashboard',
    17,
    'Your goal for today, your progress and what to practise next.',
  ),
  soon('settings', 'Settings', 7, 'Audio, captions, theme, editor and your data.'),
  soon(
    'practice/:problemId/setup',
    'Set up a practice session',
    9,
    'Choose how to practise this problem.',
  ),
  soon(
    'practice/session/:sessionId',
    'Practice session',
    9,
    'Solve the problem in the editor and explain as you go.',
  ),
  soon(
    'practice/session/:sessionId/processing',
    'Preparing your feedback',
    14,
    'Saving your session and preparing feedback.',
  ),
  soon('review/:sessionId', 'Review', 16, 'Replay your session with feedback on each part.'),
  soon(
    'questions/item/:itemId',
    'Answer a question',
    11,
    'Answer by typing or speaking, then compare with the key points.',
  ),
  soon('drills/:moduleId/:itemId', 'Drill', 12, 'One drill, then the model answer.'),
  soon('simulator', 'Interview simulator', 13, 'A full mock interview, stage by stage.'),
  soon('history', 'History', 9, 'Your past sessions and answers.'),
];

const adminPages: RouteObject[] = [
  {
    index: true,
    handle: {
      title: 'Admin',
      placeholder: { summary: 'Users, activity, jobs and content at a glance.', step: 18 },
    } satisfies RouteHandle,
    lazy: placeholder,
  },
  soon('content', 'Content releases', 18, 'Content releases and the modules in them.'),
  soon('clips', 'Audio clips', 18, 'Every audio clip, with its script and review status.'),
  soon('clip-reports', 'Clip reports', 18, 'Problems that learners reported with audio clips.'),
  soon('budget', 'Audio budget', 18, 'Audio credits used and left, read from the release files.'),
  soon('users', 'Users', 18, 'Find accounts, change roles and suspend accounts.'),
  soon(
    'sessions',
    'Sessions and attempts',
    18,
    'Counts and completion rates. No answers or recordings.',
  ),
  soon('jobs', 'Jobs', 18, 'Background jobs, failures and retries.'),
  soon('flags', 'Feature flags', 18, 'Turn site features on and off.'),
  soon('audit', 'Audit log', 18, 'Admin and security events.'),
];

export const routes: RouteObject[] = [
  {
    path: '/',
    Component: Layout,
    ErrorBoundary: RootError,
    children: [
      {
        ErrorBoundary: RouteError,
        children: [
          ...publicPages,
          { Component: RequireAuth, children: signedInPages },
          { path: 'admin', Component: RequireAdmin, children: adminPages },
          {
            path: '*',
            handle: { title: 'Page not found' } satisfies RouteHandle,
            lazy: async () => ({
              Component: (await import('../routes/NotFoundPage.tsx')).NotFoundPage,
            }),
          },
        ],
      },
    ],
  },
];
