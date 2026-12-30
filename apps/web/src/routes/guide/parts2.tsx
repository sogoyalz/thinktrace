/** The guide's last three parts: questions about you, practising, and the day itself. */
import { TextLink } from '../../components/ui/Link.tsx';
import { PlanLink } from '../../features/plan/PlanLink.tsx';
import { Example, GuideFrame } from './GuideFrame.tsx';

export function AboutYou() {
  return (
    <GuideFrame part="about-you" sources={['northwestern', 'mit', 'naceSkills']}>
      <h2>What they want to know</h2>
      <p>
        “Tell me about a time when…” asks for something that really happened. The idea behind it:
        what you did before says more about you than what you would do. So answer with one story,
        not with an opinion.
      </p>
      <h2>Four parts for every story</h2>
      <p>Career offices call it STAR. It keeps an answer to one or two minutes.</p>
      <ul>
        <li>
          <strong>Situation.</strong> Where was this? One or two sentences.
        </li>
        <li>
          <strong>Task.</strong> What did you have to do?
        </li>
        <li>
          <strong>Action.</strong> What did you do, step by step, and why? This is at least half of
          the answer. Say “I” for your part, also when it was a team.
        </li>
        <li>
          <strong>Result.</strong> What came of it, and what did you learn?
        </li>
      </ul>
      <Example title="“Tell me about a problem in a team.” A made-up answer">
        <p>
          <strong>Situation:</strong> “Four of us built a booking site for a course. Two weeks
          before the end, nothing fitted together.”
        </p>
        <p>
          <strong>Task:</strong> “I was responsible for the bookings, but without the other parts I
          could not test mine.”
        </p>
        <p>
          <strong>Action:</strong> “I asked everyone to show what they had. We saw that two of us
          had understood the dates differently. I wrote the format down on one page, changed my part
          first, and suggested putting our work together every evening instead of at the end.”
        </p>
        <p>
          <strong>Result:</strong> “After three days it ran, and we handed it in on time. Since then
          I agree on the format before I write any code.”
        </p>
      </Example>
      <h2>Six stories are enough</h2>
      <p>
        Write down a few key words for each, not whole sentences. Learned by heart, it sounds like
        it. One story often answers several questions.
      </p>
      <ol>
        <li>Something you built and are proud of.</li>
        <li>A problem that was hard, and how you found the cause.</li>
        <li>A disagreement, and how it ended.</li>
        <li>A mistake of your own, and what you do differently now.</li>
        <li>Something you had to learn quickly.</li>
        <li>A time you helped somebody, or took the lead.</li>
      </ol>
      <p>
        They do not have to come from a job. A course project, a club, a part-time job in a shop or
        looking after your family all count.
      </p>
      <h2>Questions that nearly always come</h2>
      <ul>
        <li>
          “Tell me about yourself.” One minute: what you study, what you like building, why here.
        </li>
        <li>“Why us?” Name one thing they make or do, and what interests you about it.</li>
        <li>“Tell me about this project.” Expect three more questions about the details.</li>
        <li>“Do you have questions for us?” Always have two or three.</li>
      </ul>
      <h2>Practise them here</h2>
      <p>
        There are <TextLink to="/questions/behavioral">behavioural questions</TextLink> and{' '}
        <TextLink to="/questions/resume">questions about your projects</TextLink>. Say your answer
        out loud, then check what it should include. If you record yourself, listen for three
        things: is there an “I”, is there a result, and is it under two minutes?
      </p>
      <p>
        Stay with the truth. Made-up stories fall apart at the second question, and your real ones
        are better than you think.
      </p>
    </GuideFrame>
  );
}

export function Practising() {
  return (
    <GuideFrame part="practising" sources={['cepeda', 'latimier', 'gollwitzer']}>
      <p>
        This part is about learning in general. It works as well for an exam or a course as it does
        for an interview.
      </p>
      <h2>A little, often</h2>
      <p>
        Five times 30 minutes beats one long Sunday. That people remember more when they spread
        their practice is one of the best tested findings about learning: a review in 2006 looked at
        more than 300 experiments.
      </p>
      <h2>Test yourself, and leave a gap</h2>
      <p>
        Reading a solution again feels good and teaches little. Close it and explain it from memory,
        then check. Do it again after a few days, just before you would forget. When researchers put
        many studies together in 2020, tests with gaps between them were clearly better than the
        same tests in a row.
      </p>
      <p>
        ThinkTrace does the counting for you: what you answer comes back after some days, sooner if
        it was hard.
      </p>
      <h2>Decide when and where</h2>
      <p>
        “I will practise more” rarely happens. “When I have had breakfast, I solve one problem at
        the kitchen table” happens more often. In 94 studies, people who made such a plan reached
        their goals more often than those who only meant to.
      </p>
      <h2>Out loud, even alone</h2>
      <p>
        Knowing a solution and saying it are two skills. Explain to a friend, to your phone or to
        the wall. It feels strange for about a week. When you get stuck in a sentence, you have
        found what to look at next.
      </p>
      <h2>A week that works</h2>
      <Example title="Five days with 45 minutes each">
        <ul>
          <li>Monday: one new problem, with your plan said out loud first.</li>
          <li>Tuesday: ten short questions, and what is due for review.</li>
          <li>Wednesday: another new problem of the same kind.</li>
          <li>Thursday: two stories about you, and a drill.</li>
          <li>Saturday: a mock interview, then look back at it.</li>
        </ul>
      </Example>
      <p>
        You do not have to make this yourself. <PlanLink>Your plan</PlanLink> spreads lessons,
        problems and questions over the weeks you have. You need an account for it.
      </p>
      <h2>Keep going, and stop in time</h2>
      <ul>
        <li>Missed a day? Do the next one. Do not make up for it at night.</li>
        <li>After 30 minutes without a new idea, open the first hint and go on from there.</li>
        <li>Write down one thing after every problem: what would have helped me sooner?</li>
        <li>Take days off. Sleep and friends are part of preparing.</li>
      </ul>
    </GuideFrame>
  );
}

export function InterviewDay() {
  return (
    <GuideFrame part="interview-day" sources={['google', 'northwestern']}>
      <h2>The last week</h2>
      <ul>
        <li>Learn nothing big any more. Repeat problems you know, and explain them well.</li>
        <li>Do one mock interview, a few days before. Not the evening before.</li>
        <li>Read your resume as if you were the interviewer. Can you explain every line?</li>
        <li>Write down three questions to ask them.</li>
        <li>Try out the link, the camera and the sound, in the room you will sit in.</li>
        <li>Know whom to call if the connection breaks.</li>
      </ul>
      <h2>Questions to ask them</h2>
      <ul>
        <li>What did your last intern work on?</li>
        <li>Who would I ask when I am stuck?</li>
        <li>What does a normal week look like in your team?</li>
        <li>What do you like about working here, and what would you change?</li>
      </ul>
      <h2>In the interview</h2>
      <ul>
        <li>Have water, paper and a pen next to you.</li>
        <li>
          Take a breath before you answer. Ten seconds of thinking is fine if you say that you do.
        </li>
        <li>Did not understand something? Ask. It is expected of you.</li>
        <li>Listen to the interviewer. A question like “are you sure?” is often a hint.</li>
        <li>
          If something goes wrong, say so, correct it and go on. Interviewers see that every day.
        </li>
      </ul>
      <h2>Right after</h2>
      <p>
        Write down the questions while you remember them, and what you would say now. That is the
        best list to practise from. A short thank-you message is polite. It does not need more than
        two sentences.
      </p>
      <h2>If it is a no</h2>
      <p>
        It will be, many times, and for nearly everybody. Often it says more about the number of
        places than about you. Ask whether they can tell you one thing to work on, note the date
        from which you can apply again, and send the next application the same week.
      </p>
      <h2>If it is a yes</h2>
      <p>
        Read the offer calmly: the dates, the pay, the place and until when you must answer. Ask
        about whatever is not clear, in writing. Once you have accepted, tell the others that you
        are no longer looking.
      </p>
      <h2>Your first weeks as an intern</h2>
      <ul>
        <li>
          Ask early. After half an hour without progress, say what you tried and where you are.
        </li>
        <li>Repeat a task in your own words before you begin: “So I should…, by Thursday?”</li>
        <li>Keep a page with what you did each week. You will need it for your resume.</li>
        <li>Ask for feedback after two weeks, while there is time to use it.</li>
        <li>At the end, show what you made, thank the people who helped, and stay in touch.</li>
      </ul>
      <p>
        All of this is easier for people who can explain what they are doing and why. You will have
        practised that.
      </p>
    </GuideFrame>
  );
}
