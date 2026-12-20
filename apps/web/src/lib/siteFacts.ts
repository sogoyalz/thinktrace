/**
 * Facts about the running site that the legal pages name. The owner fills in what is null before
 * opening the site (docs/LAUNCH_CHECKLIST.md, section 5). Until then the pages say that the site
 * is not open, and use neutral words in place of each missing fact.
 */
export interface SiteFacts {
  /** The person or company responsible for the site and the data. */
  readonly operator: string | null;
  /** An address that a person reads. */
  readonly contactEmail: string | null;
  /** Whose law applies, as in "the law of …". */
  readonly law: string | null;
  /** The companies that run the servers, database and files, and the country of the data. */
  readonly hosting: string | null;
  /** The company that delivers the e-mails. */
  readonly emailService: string | null;
}

export const SITE: SiteFacts = {
  operator: 'Sourav Goyal',
  contactEmail: 'souravvv.goyal@gmail.com',
  law: 'the State of Texas, United States',
  hosting: null,
  emailService: null,
};

export const MINIMUM_AGE = 18;
/** Whoever runs the site must delete its backups by then (docs/DEPLOYMENT.md, "Backups"). */
export const BACKUP_DAYS = 30;
/** When the terms and the privacy notice last changed. */
export const LEGAL_DATE = '20 December 2026';

const MISSING: Readonly<Record<keyof SiteFacts, string>> = {
  operator: 'who runs it',
  contactEmail: 'how to reach them',
  law: 'the law that applies',
  hosting: 'the companies that store your data (with the country)',
  emailService: 'the company that delivers its e-mails',
};

/** What the legal pages cannot name yet, in words. Empty once every fact is filled in. */
export function missingFacts(site: SiteFacts): string[] {
  return (Object.keys(MISSING) as (keyof SiteFacts)[])
    .filter((fact) => site[fact] === null)
    .map((fact) => MISSING[fact]);
}
