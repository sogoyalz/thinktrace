/** The front page's way to the guide, the plan and the common questions. */
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { signupPath } from '../auth/paths.ts';
import { useSession } from '../auth/session.ts';
import { Question, Questions } from '../faq/Question.tsx';
import { Season } from '../guide/Season.tsx';

export function Prepare() {
  const { user } = useSession();
  return (
    <div className="flex flex-col gap-20 sm:gap-24">
      <section
        aria-labelledby="internship-heading"
        className="grid gap-x-14 gap-y-8 lg:grid-cols-2 lg:items-center"
      >
        <div className="flex flex-col items-start gap-5">
          <h2 id="internship-heading" className="text-4xl">
            Looking for an internship?
          </h2>
          <p className="max-w-[52ch] text-lg text-graphite">
            Many places are filled months ahead. The guide goes from the first application to the
            first week. With an account, you get a plan made for your date and your time.
          </p>
          <div className="flex flex-wrap gap-3">
            <ButtonLink to="/guide">Read the guide</ButtonLink>
            <ButtonLink to={user ? '/plan' : signupPath('/plan')} variant="secondary">
              {user ? 'Go to your plan' : 'Make a plan'}
            </ButtonLink>
          </div>
        </div>
        <Season />
      </section>

      <section
        aria-labelledby="questions-heading"
        className="grid gap-x-14 gap-y-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)]"
      >
        <div className="flex flex-col gap-3">
          <h2 id="questions-heading" className="text-4xl">
            Common questions
          </h2>
          <p>
            <TextLink to="/faq">All questions and answers</TextLink>
          </p>
        </div>
        <Questions>
          <Question ask="Is it free?">
            <p>
              Yes. There is nothing to buy, and there is no advertising. It is a student project.
            </p>
          </Question>
          <Question ask="Do I need a microphone?">
            <p>
              No. Everything can be answered in writing. Speaking is closer to a real interview, so
              try it when you can.
            </p>
          </Question>
          <Question ask="Which programming languages can I use?">
            <p>
              Python, for now. It runs in your own browser, so there is nothing to install. How you
              explain a solution is the same in every language.
            </p>
          </Question>
          <Question ask="Who sees my answers and recordings?">
            <p>
              You do. Other learners and employers do not. The{' '}
              <TextLink to="/privacy">privacy notice</TextLink> says what is kept.
            </p>
          </Question>
        </Questions>
      </section>
    </div>
  );
}
