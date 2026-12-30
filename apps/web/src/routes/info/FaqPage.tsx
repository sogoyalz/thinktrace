/** /faq: common questions, with answers that promise nothing the site cannot do. */
import { ExternalLink, TextLink } from '../../components/ui/Link.tsx';
import { Question, Questions } from '../../features/faq/Question.tsx';
import { PlanLink } from '../../features/plan/PlanLink.tsx';
import { MINIMUM_AGE, REPOSITORY } from '../../lib/siteFacts.ts';
import { Contact, InfoPage } from './InfoPage.tsx';

export function FaqPage() {
  return (
    <InfoPage title="Common questions">
      <h2>Getting started</h2>
      <Questions>
        <Question ask="What is ThinkTrace for?">
          <p>
            For practising the part of a technical interview that most coding sites leave out:
            saying what you think while you solve the problem. You listen to examples, solve
            problems, answer questions and look back at what you said and wrote.
          </p>
        </Question>
        <Question ask="Is it free?">
          <p>Yes. There is nothing to buy, and there is no advertising. It is a student project.</p>
        </Question>
        <Question ask="Do I need an account?">
          <p>
            Not to look around: every lesson, problem and example replay is open. To solve problems
            and answer questions you need one, because your work and your progress are kept in it.
          </p>
        </Question>
        <Question ask="Who can have an account?">
          <p>Anybody who is {MINIMUM_AGE} or older.</p>
        </Question>
        <Question ask="Where should I begin?">
          <p>
            With an interview ahead, <PlanLink>make a plan</PlanLink>: it gives you a list for each
            week. Without one, listen to the first chapters of{' '}
            <TextLink to="/learn">the course</TextLink>, then solve{' '}
            <TextLink to="/practice?difficulty=easy">an easy problem</TextLink> and say every step
            out loud.
          </p>
        </Question>
      </Questions>

      <h2>Practising</h2>
      <Questions>
        <Question ask="Do I need a microphone?">
          <p>
            No. Everything can be answered in writing. Speaking is closer to a real interview, so
            try it when you can. Even without recording it helps to say your answer out loud.
          </p>
        </Question>
        <Question ask="Which programming languages can I use?">
          <p>
            Python, for now. It runs in your own browser, so there is nothing to install. How you
            explain a solution is the same in every language. In the real interview, use the one you
            know best.
          </p>
        </Question>
        <Question ask="Is the interviewer a person?">
          <p>
            No. It follows fixed rules: it reads your notes, and the text of your recording if you
            agreed to that, and asks about one thing that is missing or does not fit. It quotes your
            sentence, so you see what it is about.
          </p>
        </Question>
        <Question ask="How does the plan decide what I do?">
          <p>
            From your answers: what you prepare for, the date, the days and minutes you have, and
            what you want more of. Fixed rules spread the lessons, problems and questions over the
            weeks, easy ones first. Mock interviews come after about a third of the time, or sooner
            if you ask for more of them. The last week is a light one. What you do anywhere on the
            site is ticked off by itself.
          </p>
        </Question>
        <Question ask="Can I put the plan in my calendar?">
          <p>
            Yes. On the page of your plan, choose “Add to my calendar”, then the days and the time.
            You get a file that calendar apps can open. Your calendar does not follow later changes:
            after one, delete the old events and download a new file.
          </p>
        </Question>
        <Question ask="Does it work on a phone?">
          <p>
            Yes. Lessons, questions and drills fit a phone well. Writing code is easier with a real
            keyboard.
          </p>
        </Question>
      </Questions>

      <h2>Feedback and results</h2>
      <Questions>
        <Question ask="Will I pass my interview?">
          <p>
            Nobody can tell you that, and ThinkTrace does not pretend to. It shows what happened in
            your practice. Whether you get a place depends on many things that no website sees.
          </p>
        </Question>
        <Question ask="Why is there no score?">
          <p>
            Because a number would say more than the rules know. They look for six parts of a good
            explanation and show you the sentence, the code or the test run they rest on.
          </p>
        </Question>
        <Question ask="Can the feedback be wrong?">
          <p>
            Yes. The rules compare words, code and test runs. They miss some mistakes, and sometimes
            praise what they should not. Next to each point you can say that it is wrong.
          </p>
        </Question>
        <Question ask="Can I trust the lessons and answers?">
          <p>
            Programs check them, and every reference solution is run against its tests. No expert
            has approved them yet, so there may be mistakes. If you find one, please write to us.{' '}
            <TextLink to="/about">About ThinkTrace</TextLink> says how they were made.
          </p>
        </Question>
      </Questions>

      <h2>Internships</h2>
      <Questions>
        <Question ask="When should I apply for a summer internship?">
          <p>
            For large companies, in the autumn before. Start-ups often look in spring.{' '}
            <TextLink to="/guide/applying">Find places and apply</TextLink> shows the months.
          </p>
        </Question>
        <Question ask="I have never had a job. Can I still apply?">
          <p>
            Yes. Internships are for people who are learning. Show a project you can explain from
            start to end; the guide has{' '}
            <TextLink to="/guide/applying">examples for your resume</TextLink>.
          </p>
        </Question>
        <Question ask="How long does it take to prepare?">
          <p>
            That depends on where you start. Without a date, the plan here is eight weeks long. With
            one it uses the weeks you have, even if it is only one. Regular short practice matters
            more than the number of weeks: see{' '}
            <TextLink to="/guide/practising">Practise so that it sticks</TextLink>.
          </p>
        </Question>
        <Question ask="Can I use ThinkTrace during a real interview?">
          <p>
            No. It is for practising before one. Follow the rules of the employer in the interview
            itself.
          </p>
        </Question>
      </Questions>

      <h2>Your data</h2>
      <Questions>
        <Question ask="Who sees my answers and recordings?">
          <p>
            You do. Other learners and employers do not, and the admin pages do not show them. The{' '}
            <TextLink to="/privacy">privacy notice</TextLink> says exactly what is kept and who is
            involved.
          </p>
        </Question>
        <Question ask="Are they used for training a model?">
          <p>No, and they are not sold or used for advertising either.</p>
        </Question>
        <Question ask="Can I take my data with me, or delete it?">
          <p>
            Both, at any time, in <TextLink to="/settings">Settings</TextLink>. The copy holds
            everything that is kept about you. Deleting your account deletes your practice, answers,
            recordings and plan with it.
          </p>
        </Question>
        <Question ask="Who makes ThinkTrace?">
          <p>
            One student, without a company. The source is{' '}
            <ExternalLink href={REPOSITORY}>open on GitHub</ExternalLink>.
          </p>
        </Question>
      </Questions>

      <h2>Something else</h2>
      <Contact about="a question that is not answered here" />
    </InfoPage>
  );
}
