/**
 * Every page in docs/WEBSITE_BUILD_PLAN.md section 7. Pages load on demand. Pages that a later
 * build step makes show a placeholder that names the step; when a step builds a page, it swaps
 * the `placeholder` loader for the page's own module.
 */
import type { ComponentType } from 'react';
import type { RouteObject } from 'react-router';
import { RequireAdmin, RequireAuth } from '../features/auth/guards.tsx';
import { AppLoading } from './AppLoading.tsx';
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

/** A built page: its title, and a loader for its module. */
function page(
  path: string,
  title: string,
  load: () => Promise<{ Component: ComponentType }>,
  layout?: RouteHandle['layout'],
): RouteObject {
  const handle: RouteHandle = layout === undefined ? { title } : { title, layout };
  return { path, handle, lazy: load };
}

const lessonPage = async () => ({
  Component: (await import('../routes/learn/LessonPage.tsx')).LessonPage,
});

const publicPages: RouteObject[] = [
  {
    index: true,
    handle: { title: 'ThinkTrace' } satisfies RouteHandle,
    lazy: async () => ({ Component: (await import('../routes/HomePage.tsx')).HomePage }),
  },
  page('about', 'About ThinkTrace', async () => ({
    Component: (await import('../routes/info/AboutPage.tsx')).AboutPage,
  })),
  page('privacy', 'Privacy', async () => ({
    Component: (await import('../routes/info/PrivacyPage.tsx')).PrivacyPage,
  })),
  page('terms', 'Terms of use', async () => ({
    Component: (await import('../routes/info/TermsPage.tsx')).TermsPage,
  })),
  page('accessibility', 'Accessibility', async () => ({
    Component: (await import('../routes/info/AccessibilityPage.tsx')).AccessibilityPage,
  })),
  page('signup', 'Create an account', async () => ({
    Component: (await import('../routes/account/SignupPage.tsx')).SignupPage,
  })),
  page('login', 'Sign in', async () => ({
    Component: (await import('../routes/account/LoginPage.tsx')).LoginPage,
  })),
  page('verify', 'Confirm your e-mail', async () => ({
    Component: (await import('../routes/account/VerifyPage.tsx')).VerifyPage,
  })),
  page('reset', 'Reset your password', async () => ({
    Component: (await import('../routes/account/ResetRequestPage.tsx')).ResetRequestPage,
  })),
  page('reset/confirm', 'Choose a new password', async () => ({
    Component: (await import('../routes/account/ResetConfirmPage.tsx')).ResetConfirmPage,
  })),
  {
    path: 'status',
    handle: { title: 'System status' } satisfies RouteHandle,
    lazy: async () => ({ Component: (await import('../routes/StatusPage.tsx')).StatusPage }),
  },
  page('learn', 'Learn', async () => ({
    Component: (await import('../routes/learn/LearnPage.tsx')).LearnPage,
  })),
  page('learn/course/:lessonId', 'Course chapter', lessonPage),
  page('learn/algohear/:lessonId', 'Listening lesson', lessonPage),
  page('learn/interviews/:lessonId', 'Example interview', lessonPage),
  page('practice', 'Practice problems', async () => ({
    Component: (await import('../routes/practice/PracticeCatalogPage.tsx')).PracticeCatalogPage,
  })),
  page('questions', 'Questions', async () => ({
    Component: (await import('../routes/questions/QuestionsPage.tsx')).QuestionsPage,
  })),
  page('questions/:moduleId', 'Question set', async () => ({
    Component: (await import('../routes/questions/QuestionListPage.tsx')).QuestionListPage,
  })),
  page('drills', 'Drills', async () => ({
    Component: (await import('../routes/drills/DrillsPage.tsx')).DrillsPage,
  })),
  page('drills/:moduleId', 'Drills', async () => ({
    Component: (await import('../routes/drills/DrillListPage.tsx')).DrillListPage,
  })),
  soon('demos', 'Replay library', 16, 'Example sessions to replay and learn from.'),
  soon('demos/:demoId', 'Replay', 16, 'An example session, replayed step by step.'),
];

const signedInPages: RouteObject[] = [
  page('onboarding', 'Getting started', async () => ({
    Component: (await import('../routes/OnboardingPage.tsx')).OnboardingPage,
  })),
  page('dashboard', 'Dashboard', async () => ({
    Component: (await import('../routes/DashboardPage.tsx')).DashboardPage,
  })),
  page('settings', 'Settings', async () => ({
    Component: (await import('../routes/SettingsPage.tsx')).SettingsPage,
  })),
  page('practice/:problemId/setup', 'Set up a practice session', async () => ({
    Component: (await import('../routes/practice/PracticeSetupPage.tsx')).PracticeSetupPage,
  })),
  page(
    'practice/session/:sessionId',
    'Practice session',
    async () => ({
      Component: (await import('../routes/practice/PracticeRoomPage.tsx')).PracticeRoomPage,
    }),
    'wide',
  ),
  soon(
    'practice/session/:sessionId/processing',
    'Preparing your feedback',
    16,
    'Saving your session and preparing feedback.',
  ),
  soon('review/:sessionId', 'Review', 16, 'Replay your session with feedback on each part.'),
  page('questions/item/:itemId', 'Answer a question', async () => ({
    Component: (await import('../routes/questions/QuestionPage.tsx')).QuestionPage,
  })),
  page('drills/:moduleId/:itemId', 'Drill', async () => ({
    Component: (await import('../routes/drills/DrillPage.tsx')).DrillPage,
  })),
  page('simulator', 'Interview simulator', async () => ({
    Component: (await import('../routes/simulator/SimulatorPage.tsx')).SimulatorPage,
  })),
  page('history', 'History', async () => ({
    Component: (await import('../routes/HistoryPage.tsx')).HistoryPage,
  })),
];

/** Tools for development. The routes exist only in development builds, so production has none of them. */
const devPages: RouteObject[] = import.meta.env.DEV
  ? [
      page('dev/runner', 'Runner lab', async () => ({
        Component: (await import('../routes/dev/RunnerLabPage.tsx')).RunnerLabPage,
      })),
    ]
  : [];

const adminPages: RouteObject[] = [
  {
    index: true,
    handle: { title: 'Admin' } satisfies RouteHandle,
    lazy: async () => ({
      Component: (await import('../routes/admin/AdminOverviewPage.tsx')).AdminOverviewPage,
    }),
  },
  page('content', 'Content', async () => ({
    Component: (await import('../routes/admin/AdminContentPage.tsx')).AdminContentPage,
  })),
  page('clips', 'Audio clips', async () => ({
    Component: (await import('../routes/admin/AdminClipsPage.tsx')).AdminClipsPage,
  })),
  page('clip-reports', 'Clip reports', async () => ({
    Component: (await import('../routes/admin/AdminClipReportsPage.tsx')).AdminClipReportsPage,
  })),
  page('disputes', 'Disputes', async () => ({
    Component: (await import('../routes/admin/AdminDisputesPage.tsx')).AdminDisputesPage,
  })),
  page('budget', 'Audio budget', async () => ({
    Component: (await import('../routes/admin/AdminBudgetPage.tsx')).AdminBudgetPage,
  })),
  page('users', 'Users', async () => ({
    Component: (await import('../routes/admin/AdminUsersPage.tsx')).AdminUsersPage,
  })),
  page('sessions', 'Practice in numbers', async () => ({
    Component: (await import('../routes/admin/AdminSessionsPage.tsx')).AdminSessionsPage,
  })),
  page('jobs', 'Jobs', async () => ({
    Component: (await import('../routes/admin/AdminJobsPage.tsx')).AdminJobsPage,
  })),
  page('flags', 'Switches', async () => ({
    Component: (await import('../routes/admin/AdminFlagsPage.tsx')).AdminFlagsPage,
  })),
  page('audit', 'Audit log', async () => ({
    Component: (await import('../routes/admin/AdminAuditPage.tsx')).AdminAuditPage,
  })),
];

export const routes: RouteObject[] = [
  {
    path: '/',
    Component: Layout,
    ErrorBoundary: RootError,
    HydrateFallback: AppLoading,
    children: [
      {
        ErrorBoundary: RouteError,
        children: [
          ...publicPages,
          ...devPages,
          { Component: RequireAuth, children: signedInPages },
          {
            path: 'admin',
            Component: RequireAdmin,
            children: [
              {
                lazy: async () => ({
                  Component: (await import('../features/admin/AdminLayout.tsx')).AdminLayout,
                }),
                children: adminPages,
              },
            ],
          },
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
