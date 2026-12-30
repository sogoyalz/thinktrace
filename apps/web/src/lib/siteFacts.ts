/**
 * Facts about the running site that the legal pages name. The owner fills in what is null before
 * opening the site (docs/LAUNCH_CHECKLIST.md, section 5). Until then the pages say that the site
 * is not open, and use neutral words in place of each missing fact. Who hosts the site and who
 * sends its e-mails differ between copies of the site, so each build is told (infra/hosting).
 */
export interface SiteFacts {
  /** The person responsible for the site and the data. No company stands behind it. */
  readonly operator: string | null;
  /** An address that a person reads. */
  readonly contactEmail: string | null;
  /** Whose law applies, as in "the law of …". */
  readonly law: string | null;
  /** The services that run the servers, database and files, and the country of the data. */
  readonly hosting: string | null;
  /** The service that delivers the e-mails, or NO_EMAIL. */
  readonly emailService: string | null;
}

/** For a site that sends no e-mail at all (the API's EMAIL_BACKEND=none). */
export const NO_EMAIL = 'none';

export const SITE: SiteFacts = {
  operator: 'Sourav Goyal',
  contactEmail: 'souravvv.goyal@gmail.com',
  law: 'the State of Texas, United States',
  hosting: import.meta.env.VITE_HOSTING ?? null,
  emailService: import.meta.env.VITE_EMAIL_SERVICE ?? null,
};

/** The source, with its licences. */
export const REPOSITORY = 'https://github.com/sogoyalz/thinktrace';

export const MINIMUM_AGE = 18;
/** Whoever runs the site must delete its backups by then (docs/DEPLOYMENT.md, "Backups"). */
export const BACKUP_DAYS = 30;
/** Days the security log is kept: the API's SIGNIN_LOG_DAYS and ADMIN_LOG_DAYS must match. */
export const SIGN_IN_LOG_DAYS = 90;
export const ACCOUNT_LOG_DAYS = 365;
/** When the terms and the privacy notice last changed. */
export const LEGAL_DATE = '30 December 2026';

const MISSING: Readonly<Record<keyof SiteFacts, string>> = {
  operator: 'who runs it',
  contactEmail: 'how to reach them',
  law: 'the law that applies',
  hosting: 'the services that store your data (with the country)',
  emailService: 'the service that delivers its e-mails',
};

/** What the legal pages cannot name yet, in words. Empty once every fact is filled in. */
export function missingFacts(site: SiteFacts): string[] {
  return (Object.keys(MISSING) as (keyof SiteFacts)[])
    .filter((fact) => site[fact] === null)
    .map((fact) => MISSING[fact]);
}
