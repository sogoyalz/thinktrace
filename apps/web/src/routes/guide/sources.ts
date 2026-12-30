/** Where the guide's facts come from. Each part lists the ones it uses. */
export interface Source {
  readonly title: string;
  readonly by: string;
  readonly href: string;
}

export const SOURCES = {
  yale: {
    title: 'Technical interview preparation guide',
    by: 'Yale University, Office of Career Strategy',
    href: 'https://ocs.yale.edu/resources/yale-computer-science-technical-interview-preparation-guide/',
  },
  higherin: {
    title: 'Software engineering internships',
    by: 'Higherin, United Kingdom',
    href: 'https://higherin.com/career-guides/it/software-engineering-internships',
  },
  georgiaTech: {
    title: 'Resume guide (PDF)',
    by: 'Georgia Institute of Technology, College of Computing',
    href: 'https://www.cc.gatech.edu/sites/default/files/documents/2026/GT%20CS%20Resume%20Guide%20compressed_1.pdf',
  },
  naceSkills: {
    title: 'The skills students should show on their resumes',
    by: 'National Association of Colleges and Employers, April 2026',
    href: 'https://naceweb.org/about-us/press/2026/the-high-impact-skills-college-students-should-showcase-on-their-resumes',
  },
  naceInterns: {
    title: 'How many interns are hired afterwards',
    by: 'National Association of Colleges and Employers, April 2026',
    href: 'https://naceweb.org/talent-acquisition/internships/intern-conversion-rate-hits-highest-mark-in-five-years',
  },
  amazon: {
    title: 'What to expect in the online assessment',
    by: 'Amazon',
    href: 'https://www.amazon.jobs/content/en/how-we-hire/university/sde-oa',
  },
  google: {
    title: 'Preparing for technical internship interviews (PDF, 2018)',
    by: 'Google',
    href: 'https://services.google.com/fh/files/misc/preparing_for_google_technical_internship_interviews.pdf',
  },
  northwestern: {
    title: 'Behavioral interviewing and the STAR approach',
    by: 'Northwestern University, Career Advancement',
    href: 'https://www.northwestern.edu/careers/jobs-internships/interviewing/the-star-approach.html',
  },
  mit: {
    title: 'Using the STAR method',
    by: 'Massachusetts Institute of Technology, Career Advising',
    href: 'https://capd.mit.edu/resources/the-star-method-for-behavioral-interviews',
  },
  cepeda: {
    title: 'Distributed practice in verbal recall tasks',
    by: 'Cepeda and others, 2006',
    href: 'https://pubmed.ncbi.nlm.nih.gov/16719566/',
  },
  latimier: {
    title: 'The benefit of spacing out retrieval practice',
    by: 'Latimier, Peyre and Ramus, 2020',
    href: 'https://doi.org/10.1007/s10648-020-09572-8',
  },
  gollwitzer: {
    title: 'Implementation intentions',
    by: 'Gollwitzer and Sheeran, National Cancer Institute',
    href: 'https://cancercontrol.cancer.gov/brp/research/constructs/implementation-intentions',
  },
} as const satisfies Readonly<Record<string, Source>>;

export type SourceId = keyof typeof SOURCES;
