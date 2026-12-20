import { SITE, missingFacts } from './siteFacts.ts';

describe('missingFacts', () => {
  it('names only what is not filled in', () => {
    const filled = {
      operator: 'A',
      contactEmail: 'a@example.com',
      law: 'B',
      hosting: 'C',
      emailService: 'D',
    };
    expect(missingFacts(filled)).toEqual([]);
    expect(missingFacts({ ...filled, emailService: null, operator: null })).toEqual([
      'who runs it',
      'the company that delivers its e-mails',
    ]);
  });

  it('keeps the note on the pages until the hosts and the e-mail company are known', () => {
    expect(missingFacts(SITE).length === 0).toBe(
      SITE.hosting !== null && SITE.emailService !== null,
    );
  });
});
