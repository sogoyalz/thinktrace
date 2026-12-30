import { TextLink } from '../../components/ui/Link.tsx';
import {
  ACCOUNT_LOG_DAYS,
  BACKUP_DAYS,
  MINIMUM_AGE,
  NO_EMAIL,
  SIGN_IN_LOG_DAYS,
  SITE,
} from '../../lib/siteFacts.ts';
import { Contact, InfoPage } from './InfoPage.tsx';

export function PrivacyPage() {
  return (
    <InfoPage title="Privacy" legal>
      <p>
        This notice says what ThinkTrace keeps about you, why, who else is involved, and what you
        can do about it.
      </p>
      <h2>Who is responsible</h2>
      <p>
        ThinkTrace is an independent student project and not a company.{' '}
        {SITE.operator ?? 'Its owner'} builds and runs it alone, and is responsible for your data.
        “We” in this notice means the same person.
      </p>
      <Contact about="anything to do with your data" />
      <h2>What ThinkTrace keeps, and why</h2>
      <p>To give you an account and your practice, which is what you sign up for:</p>
      <ul>
        <li>
          Your name, your e-mail address, and your password stored only as a one-way hash that
          cannot be turned back into the password.
        </li>
        <li>
          If you continue with Google: the number Google gives your Google account, so that we know
          it is you next time. Google also tells us your name and e-mail address, and whether the
          address is confirmed. It may send your profile picture along, which we do not keep. We
          cannot see or change anything in your Google account, and never see your Google password.
        </li>
        <li>Your settings and your answers from the getting-started questions.</li>
        <li>
          Your plan, if you make one: what you prepare for, the date of your interview, what you
          want more of, and what you ticked.
        </li>
        <li>
          Your practice: the code you write, your notes and typed answers, the tests you run, your
          progress, and the feedback made from them.
        </li>
        <li>Problems you report about a recording, and feedback you disagree with.</li>
      </ul>
      <p>Only if you agree, and until you change your mind in Settings:</p>
      <ul>
        <li>
          Recordings of your voice. Until a recording has been sent, it is kept in your browser on
          this device.
        </li>
        <li>The text of your recordings. It is made on ThinkTrace’s own server.</li>
      </ul>
      <p>To keep accounts and the site safe, and to show what was agreed:</p>
      <ul>
        <li>
          Your sign-ins: a scrambled form of your internet address, and the description your browser
          sends of itself (its name, version and system).
        </li>
        <li>
          Counts of how often you sign in or make changes, under a scrambled form of your e-mail or
          internet address, to stop guessing and overloading.
        </li>
        <li>
          A security log of sign-ins and account changes. It never contains passwords or the
          contents of your answers.
        </li>
        <li>The links we e-mailed you, in a form that cannot be used.</li>
        <li>Which notices you agreed to, and when.</li>
        <li>
          A technical log of each request: which address on the site, when, how long it took and
          whether it worked. It has no names, internet addresses or contents, but an address can
          hold the random number of one of your sessions.
        </li>
      </ul>
      <h2>How the interviewer and the feedback work</h2>
      <p>
        In a mock interview, fixed rules on ThinkTrace’s own server read your notes while you
        practise, and the text of your recordings if you agreed to have one, to choose the next
        question. No AI service reads them.
      </p>
      <p>
        For the feedback, fixed rules on ThinkTrace’s own server compare your words, code and test
        runs with what a good answer covers. The result is only shown to you. No decision about you
        is based on it. If you think it is wrong, you can say so next to it.
      </p>
      <h2>What ThinkTrace does not do</h2>
      <ul>
        <li>No advertising, and no selling of your data.</li>
        <li>No third-party trackers or analytics.</li>
        <li>
          Your recordings and answers are not shown to other learners, and the admin pages do not
          show them either. Those show your name, your e-mail address, when you last signed in, and
          what you write to us when you report a recording or disagree with feedback. They also
          count how much each part of the site is used by everybody together.
        </li>
        <li>Your recordings and answers are not used to train AI models.</li>
      </ul>
      <h2>Who else is involved</h2>
      <p>
        ThinkTrace relies on a few outside services, and only to run the site. Each has a privacy
        policy of its own.
      </p>
      <ul>
        <li>
          <strong>Hosting.</strong>{' '}
          {SITE.hosting ??
            'The services that run the servers, the database and the file storage, and the country where they keep your data, will be named here.'}{' '}
          They also see your internet address, as every host does. Whoever runs the servers could
          technically read what is stored there. We do so only to fix a problem or when the law
          requires it.
        </li>
        <li>
          <strong>E-mail.</strong>{' '}
          {SITE.emailService === NO_EMAIL ? (
            'ThinkTrace sends no e-mail, so no outside service gets your address for that. You use it only to sign in.'
          ) : (
            <>
              {SITE.emailService ?? 'An e-mail service'} delivers our e-mails, so it handles your
              address and name. We write to you only to confirm or change your address, to reset
              your password, to tell you when your account is connected to Google, and about
              important changes to these notices.
            </>
          )}
        </li>
        <li>
          <strong>Google,</strong> only if you choose to continue with Google. Google then learns
          that you sign in to ThinkTrace, and when. It learns nothing about your practice, and its
          own privacy policy says what it does with that. You can always use a password instead.
        </li>
      </ul>
      <p>We give data to authorities only when the law requires it.</p>
      <h2>What stays in your browser</h2>
      <p>
        ThinkTrace uses two cookies, and needs both: one keeps you signed in, and one stops other
        sites from acting in your name. If you continue with Google, two more remember that you
        started, for 10 minutes, and what Google told us until you finish, for at most 30.
      </p>
      <p>
        Your browser’s storage keeps your theme and whether you want less motion, how the pages and
        the parts of the practice room were laid out last time, whether you agreed to recordings and
        kept your time zone, your answers to chapter exercises, answers you have not saved, and work
        that has not been sent yet. Signing out clears what belongs to your account, and asks first
        if something would be lost.
      </p>
      <h2>For how long</h2>
      <ul>
        <li>Your account, practice and answers: until you delete them or your account.</li>
        <li>
          The security log: {SIGN_IN_LOG_DAYS} days for sign-ins and failed tries, and{' '}
          {ACCOUNT_LOG_DAYS} days for changes to accounts. Deleting your account deletes your part
          of it earlier.
        </li>
        <li>
          Recordings and their text: until you delete them, or for the time you choose in Settings
          (30, 90 or 180 days, or one year).
        </li>
        <li>A copy of your data that you asked for: 24 hours.</li>
        <li>Counts of sign-ins and changes: about a day.</li>
        <li>The technical log: as long as the hosting service keeps such logs.</li>
        <li>Ended sign-ins and used e-mail links: 30 days.</li>
        <li>
          Backups of the database: at most {BACKUP_DAYS} days. Something you delete stays in them
          until then, and is used for nothing else. Recordings are not in the backups.
        </li>
      </ul>
      <h2>Your choices and rights</h2>
      <p>
        You can do these yourself in <TextLink to="/settings">Settings</TextLink>:
      </p>
      <ul>
        <li>Correct your name and e-mail address.</li>
        <li>
          Download a copy of everything kept about you, with or without the sound of your
          recordings.
        </li>
        <li>Stop recording, or stop recordings being turned into text.</li>
        <li>See where you are signed in, and sign out anywhere or everywhere.</li>
        <li>
          Delete your account. Your account, practice, answers, recordings, their text and your part
          of the security log are deleted for good. What stays is a note that an account was deleted
          and when, and what an administrator changed about it, such as suspending it, both without
          saying whose it was. For up to a week, our list of finished work also shows the random
          number that named your files, with nothing else about you.
        </li>
      </ul>
      <p>
        Depending on where you live, the law may also give you the right to object to how your data
        is used, to have its use limited, and to complain to your data protection authority.
      </p>
      <h2>Age</h2>
      <p>
        ThinkTrace is for adults. Please do not create an account if you are under {MINIMUM_AGE}. If
        we learn that a younger person has one, we delete it.
      </p>
      <h2>Changes to this notice</h2>
      <p>
        The date at the top says when this notice last changed. If a change affects what happens to
        your data in an important way, we tell you before it takes effect, and ask again where we
        need your agreement.
      </p>
    </InfoPage>
  );
}
