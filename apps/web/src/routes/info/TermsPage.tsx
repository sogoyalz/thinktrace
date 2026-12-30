import { ExternalLink, TextLink } from '../../components/ui/Link.tsx';
import { MINIMUM_AGE, NO_EMAIL, REPOSITORY, SITE } from '../../lib/siteFacts.ts';
import { Contact, InfoPage } from './InfoPage.tsx';

export function TermsPage() {
  return (
    <InfoPage title="Terms of use" legal>
      <p>
        ThinkTrace is an independent student project and not a company. These terms are an agreement
        between you and {SITE.operator ?? 'its owner'} (“we”), who builds and runs it alone. By
        creating an account, you accept them.
      </p>
      <h2>What ThinkTrace is for</h2>
      <p>
        ThinkTrace is a tool for practising interviews. Its feedback comes from fixed rules and
        describes your practice sessions. It can be wrong. It is not an assessment of your ability,
        and it does not predict interview results or hiring decisions.
      </p>
      <p>
        Lessons, problems and answers were drafted with the help of AI and may contain mistakes.
        Please tell us when you find one.
      </p>
      <h2>Your account</h2>
      <ul>
        <li>You must be at least {MINIMUM_AGE} years old.</li>
        <li>
          One account is for one person. Keep your password to yourself, and change it if you think
          someone else knows it.
        </li>
        <li>
          Use an e-mail address that is yours.{' '}
          {SITE.emailService !== NO_EMAIL && 'We need it to help you back into your account.'}
        </li>
        <li>
          You can stop using ThinkTrace at any time, and delete your account in{' '}
          <TextLink to="/settings">Settings</TextLink>. Download a copy of your data first if you
          want to keep it: a deleted account cannot be brought back.
        </li>
      </ul>
      <h2>Using ThinkTrace fairly</h2>
      <ul>
        <li>Do not try to break, overload or get around the security of the site.</li>
        <li>Do not put other people’s personal details into your answers or recordings.</li>
        <li>
          Do not use ThinkTrace to get help during a real interview or exam. It is for practice.
        </li>
        <li>Do not use it for anything that is against the law.</li>
      </ul>
      <p>
        If you break these rules, we may suspend your account. Where we can, we tell you why and
        give you a chance to put it right. You can ask us to look at the decision again.
      </p>
      <h2>What you write and say</h2>
      <p>
        Your code, answers and recordings stay yours. You allow us to store and process them only to
        give you the service, as the <TextLink to="/privacy">privacy notice</TextLink> describes.
        That ends when you delete them.
      </p>
      <h2>What we provide</h2>
      <p>
        You may use everything here for your own practice. The code and the written lessons,
        problems and questions are{' '}
        <ExternalLink href={REPOSITORY}>published with their licences</ExternalLink>, which say what
        else you may do with them. The recordings, the name and the logo are not part of that:
        please do not copy or publish them.
      </p>
      <h2>Availability and changes to the site</h2>
      <p>
        One person looks after ThinkTrace. We try to keep it working, but cannot promise that it is
        always available or free of errors. Parts of it may change or end. If we close it for good,
        we tell you in advance, so that you can download your data.
      </p>
      <h2>Our responsibility</h2>
      <p>
        ThinkTrace is provided as it is. As far as the law allows, we are not responsible for the
        result of an interview or an application, for losses that could not have been foreseen, or
        for work lost because the site was not available. Nothing here limits responsibility that
        the law does not allow us to limit, or rights that you have as a consumer.
      </p>
      <h2>Changes to these terms</h2>
      <p>
        The date at the top says when these terms last changed. We tell you about important changes
        before they apply. If you do not agree, you can delete your account before then.
      </p>
      <h2>The law that applies</h2>
      <p>
        {SITE.law === null
          ? 'The law that applies will be named here before ThinkTrace opens to the public. '
          : `These terms follow the law of ${SITE.law}. `}
        You keep the protection that the consumer law of your own country gives you.
      </p>
      <h2>Contact</h2>
      <Contact about="questions about these terms" />
    </InfoPage>
  );
}
