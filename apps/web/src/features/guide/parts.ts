/** The parts of the guide, in the order somebody needs them. */
export interface GuidePart {
  readonly id: string;
  readonly title: string;
  readonly about: string;
}

export const GUIDE_PARTS = [
  {
    id: 'applying',
    title: 'Find places and apply',
    about: 'When applications open, where to look, and a resume that shows what you did.',
  },
  {
    id: 'stages',
    title: 'What happens after you apply',
    about: 'The online test, the calls and the offer, and what to ask the recruiter.',
  },
  {
    id: 'coding-interview',
    title: 'Prepare for the coding interview',
    about: 'What to learn first, how to work through a problem, and what to do when you are stuck.',
  },
  {
    id: 'about-you',
    title: 'Prepare for questions about you',
    about: 'Six short stories from your own work, told so that an interviewer can follow them.',
  },
  {
    id: 'practising',
    title: 'Practise so that it sticks',
    about: 'How to spread your time, test yourself and keep going. For courses and exams as well.',
  },
  {
    id: 'interview-day',
    title: 'The day, and what comes after',
    about: 'The last week, the interview itself, a yes or a no, and your first weeks as an intern.',
  },
] as const satisfies readonly GuidePart[];

export type GuidePartId = (typeof GUIDE_PARTS)[number]['id'];
