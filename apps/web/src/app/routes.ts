/**
 * Every page in docs/WEBSITE_BUILD_PLAN.md section 7. Pages load on demand.
 */
import type { ComponentType } from 'react';
import { type RouteObject, redirect } from 'react-router';
import { RequireAdmin, RequireAuth } from '../features/auth/guards.tsx';
import { AppLoading } from './AppLoading.tsx';
import type { RouteHandle } from './handle.ts';
import { Layout } from './Layout.tsx';
import { RootError, RouteError } from './RouteError.tsx';

/** A page: its title, and a loader for its module. */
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
    handle: { title: 'ThinkTrace', layout: 'front' } satisfies RouteHandle,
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
  page('faq', 'Common questions', async () => ({
    Component: (await import('../routes/info/FaqPage.tsx')).FaqPage,
  })),
  page('guide', 'Internship and interview guide', async () => ({
    Component: (await import('../routes/guide/GuidePage.tsx')).GuidePage,
  })),
  page('guide/applying', 'Find places and apply', async () => ({
    Component: (await import('../routes/guide/parts1.tsx')).Applying,
  })),
  page('guide/stages', 'What happens after you apply', async () => ({
    Component: (await import('../routes/guide/parts1.tsx')).Stages,
  })),
  page('guide/coding-interview', 'Prepare for the coding interview', async () => ({
    Component: (await import('../routes/guide/parts1.tsx')).CodingInterview,
  })),
  page('guide/about-you', 'Prepare for questions about you', async () => ({
    Component: (await import('../routes/guide/parts2.tsx')).AboutYou,
  })),
  page('guide/practising', 'Practise so that it sticks', async () => ({
    Component: (await import('../routes/guide/parts2.tsx')).Practising,
  })),
  page('guide/interview-day', 'The day, and what comes after', async () => ({
    Component: (await import('../routes/guide/parts2.tsx')).InterviewDay,
  })),
  page(
    'signup',
    'Create an account',
    async () => ({
      Component: (await import('../routes/account/SignupPage.tsx')).SignupPage,
    }),
    'front',
  ),
  page(
    'login',
    'Sign in',
    async () => ({
      Component: (await import('../routes/account/LoginPage.tsx')).LoginPage,
    }),
    'front',
  ),
  page(
    'google',
    'Continue with Google',
    async () => ({
      Component: (await import('../routes/account/GooglePage.tsx')).GooglePage,
    }),
    'front',
  ),
  page(
    'verify',
    'Confirm your e-mail',
    async () => ({
      Component: (await import('../routes/account/VerifyPage.tsx')).VerifyPage,
    }),
    'front',
  ),
  page(
    'change-email',
    'Change your e-mail',
    async () => ({
      Component: (await import('../routes/account/ChangeEmailPage.tsx')).ChangeEmailPage,
    }),
    'front',
  ),
  page(
    'reset',
    'Reset your password',
    async () => ({
      Component: (await import('../routes/account/ResetRequestPage.tsx')).ResetRequestPage,
    }),
    'front',
  ),
  page(
    'reset/confirm',
    'Choose a new password',
    async () => ({
      Component: (await import('../routes/account/ResetConfirmPage.tsx')).ResetConfirmPage,
    }),
    'front',
  ),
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
  // Nothing links here, but it is what is left of the address below without its last part.
  {
    path: 'practice/:problemId',
    element: null, // Nothing is ever shown; without it the router warns.
    loader: ({ params }) =>
      redirect(`/practice/${encodeURIComponent(params.problemId ?? '')}/setup`),
  },
  page('practice/:problemId/setup', 'Practice problem', async () => ({
    Component: (await import('../routes/practice/PracticeSetupPage.tsx')).PracticeSetupPage,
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
  page('demos', 'Replay library', async () => ({
    Component: (await import('../routes/replay/DemosPage.tsx')).DemosPage,
  })),
  page('demos/:demoId', 'Example session', async () => ({
    Component: (await import('../routes/replay/DemoPage.tsx')).DemoPage,
  })),
];

const signedInPages: RouteObject[] = [
  page('onboarding', 'Getting started', async () => ({
    Component: (await import('../routes/OnboardingPage.tsx')).OnboardingPage,
  })),
  page('dashboard', 'Dashboard', async () => ({
    Component: (await import('../routes/DashboardPage.tsx')).DashboardPage,
  })),
  page('plan', 'Your plan', async () => ({
    Component: (await import('../routes/plan/PlanPage.tsx')).PlanPage,
  })),
  page('settings', 'Settings', async () => ({
    Component: (await import('../routes/SettingsPage.tsx')).SettingsPage,
  })),
  page(
    'practice/session/:sessionId',
    'Practice session',
    async () => ({
      Component: (await import('../routes/practice/PracticeRoomPage.tsx')).PracticeRoomPage,
    }),
    'wide',
  ),
  page('practice/session/:sessionId/processing', 'Preparing your review', async () => ({
    Component: (await import('../routes/replay/ProcessingPage.tsx')).ProcessingPage,
  })),
  page('review/:sessionId', 'Session review', async () => ({
    Component: (await import('../routes/replay/ReviewPage.tsx')).ReviewPage,
  })),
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
