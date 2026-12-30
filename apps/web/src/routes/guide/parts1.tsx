/** The guide's first three parts: applying, what happens then, and the coding interview. */
import { TextLink } from '../../components/ui/Link.tsx';
import { Season } from '../../features/guide/Season.tsx';
import { Example, GuideFrame } from './GuideFrame.tsx';

export function Applying() {
  return (
    <GuideFrame
      part="applying"
      sources={['yale', 'higherin', 'georgiaTech', 'naceSkills', 'google']}
    >
      <h2>When to apply</h2>
      <p>
        Earlier than most people think. Large companies fill their summer places the autumn before,
        and many read applications as they arrive, so an early one has more places to go to.
      </p>
      <Season />
      <p>
        In the United Kingdom, applications usually open in September for the next summer, and some
        places are gone by December. In other countries the season can be a different one, and
        colleges often have a hiring season of their own. The date on the employer’s own page is the
        one that counts.
      </p>
      <p>
        <strong>If you are late,</strong> you are not out. Start-ups, research groups, your
        university’s own offices and small companies near you often look in spring, and some never
        advertise. Write to them.
      </p>
      <h2>Where to look</h2>
      <ul>
        <li>
          <strong>Your university’s career office.</strong> It has employers who want students from
          your university, and people who read resumes for free.
        </li>
        <li>
          <strong>Employers’ own pages.</strong> Pick 20 to 30 places you would really go to and
          look at them every week.
        </li>
        <li>
          <strong>Older students.</strong> Ask those who interned somewhere how it was. If they
          offer to recommend you, say yes: Yale’s career office writes that this greatly raises the
          chance of an interview.
        </li>
        <li>
          <strong>Job boards and career fairs.</strong> Good for finding names you did not know.
          Then apply on the employer’s own page.
        </li>
      </ul>
      <p>
        Be careful with offers that come out of nowhere. An honest employer does not ask you to pay
        for a job, for training or for equipment.
      </p>
      <h2>Your resume</h2>
      <p>
        One page is enough at the start of a career. Whoever reads it first may give it only a few
        seconds, so put what matters at the top: your studies and when you finish, your projects and
        work, then your skills.
      </p>
      <p>
        Do not only name a skill. Show it: say what you did, with what, and what came of it. In a
        2026 survey, employers asked most for teamwork, solving problems and clear communication,
        and wanted examples of them.
      </p>
      <Example title="The same project, twice">
        <p>
          <strong>Before:</strong> “Worked on a library app. Skills: Python, teamwork.”
        </p>
        <p>
          <strong>After:</strong> “Built the search for a library app in Python with two classmates.
          Cut the time for a search from 4 seconds to under 1 by adding an index.”
        </p>
      </Example>
      <p>
        Use only numbers you can explain, and list only languages you want to be asked about. What
        is on your resume is fair game in the interview.
      </p>
      <h2>No experience yet</h2>
      <p>
        Then your projects are your experience. One that works and that you can explain is better
        than five you started. For each project, be ready to say:
      </p>
      <ul>
        <li>what it does, and for whom;</li>
        <li>which part you did yourself;</li>
        <li>one decision you made, and what you gave up for it;</li>
        <li>one thing that went wrong, and how you found out why.</li>
      </ul>
      <p>
        You can practise exactly that with the{' '}
        <TextLink to="/questions/resume">questions about your projects and resume</TextLink>.
      </p>
      <h2>Keep a list</h2>
      <p>
        A simple table is enough: the employer, the link, the day you applied, where it stands, and
        the next date. It shows you which applications deserve a short, polite question after two
        weeks, and which resume you sent.
      </p>
    </GuideFrame>
  );
}

export function Stages() {
  return (
    <GuideFrame part="stages" sources={['amazon', 'google', 'yale', 'naceInterns']}>
      <p>
        Every employer does it a little differently. Most of them use some of these steps, in this
        order.
      </p>
      <h2>The online test</h2>
      <p>
        A link arrives, with a date to finish by. You solve coding problems on your own against the
        clock, usually on a page that runs hidden tests. For interns, Amazon describes about 90
        minutes, of which about 70 are for coding.
      </p>
      <ul>
        <li>Do the practice test first if there is one, so that the page is not new to you.</li>
        <li>Use the language you know best, not the one that looks best.</li>
        <li>Read every problem before you start, and begin with the easiest.</li>
        <li>A slow solution that works is worth more than a fast one that does not run.</li>
        <li>Do it alone and follow the rules of the test. They say what you may use.</li>
      </ul>
      <h2>The first call</h2>
      <p>
        Often 20 to 30 minutes with a recruiter. It is about you: why this place, what you study,
        when you can start. Have two sentences ready for each, and your resume in front of you.
      </p>
      <h2>The technical interviews</h2>
      <p>
        Live, with an engineer, in a shared editor or at a whiteboard. Google’s guide for interns
        describes two of 45 minutes each. You get a problem, and you are expected to talk while you
        solve it. This is what ThinkTrace is for: see{' '}
        <TextLink to="/guide/coding-interview">Prepare for the coding interview</TextLink>.
      </p>
      <h2>Questions about you</h2>
      <p>
        Sometimes a conversation of its own, sometimes ten minutes inside a technical one. See{' '}
        <TextLink to="/guide/about-you">Prepare for questions about you</TextLink>.
      </p>
      <h2>The answer</h2>
      <p>
        It can take days or weeks. If they gave you a date and it has passed, ask once, politely.
        With an offer in hand and another interview still open, say so to both: asking for a few
        more days is normal.
      </p>
      <p>
        An internship is often the way into a first job. In a 2026 survey of mostly American
        employers, 63% of the interns of the year before were taken on afterwards.
      </p>
      <h2>What to ask the recruiter</h2>
      <p>These questions are normal, and the answers tell you what to practise:</p>
      <ul>
        <li>How many interviews are there, and how long is each?</li>
        <li>Which languages can I use? Can I run the code?</li>
        <li>Is it about algorithms, a small project, or how computers work?</li>
        <li>When will I hear from you?</li>
        <li>
          I need more time, or another way to take the test. How do I ask for that? Employers are
          used to this question, and the earlier you ask, the easier it is.
        </li>
      </ul>
    </GuideFrame>
  );
}

export function CodingInterview() {
  return (
    <GuideFrame part="coding-interview" sources={['google', 'yale']}>
      <h2>What they look at</h2>
      <p>
        Not only whether the code works. Google tells its candidates that the engineers want to
        understand how they think: how they take a problem apart, which assumptions they make, and
        which options they compare. If you are silent, nobody can see that.
      </p>
      <h2>What to learn first</h2>
      <p>
        In this order, because each step uses the one before. Go on when you can explain an easy
        problem of the kind without looking anything up.
      </p>
      <ol>
        <li>
          Lists, strings and <TextLink to="/practice?q=hash">hash maps</TextLink>. They are in most
          other problems too.
        </li>
        <li>
          <TextLink to="/practice?q=pointers">Two pointers</TextLink> and{' '}
          <TextLink to="/practice?q=sliding">sliding windows</TextLink>.
        </li>
        <li>
          <TextLink to="/practice?q=stack">Stacks</TextLink>, queues and{' '}
          <TextLink to="/practice?q=linked">linked lists</TextLink>.
        </li>
        <li>
          <TextLink to="/practice?q=binary%20search">Binary search</TextLink> and sorting.
        </li>
        <li>
          <TextLink to="/practice?q=tree">Trees</TextLink> and{' '}
          <TextLink to="/practice?q=graph">graphs</TextLink>, breadth first and depth first.
        </li>
        <li>
          Last, <TextLink to="/practice?q=dynamic">dynamic programming</TextLink>, heaps and
          backtracking.
        </li>
      </ol>
      <p>
        Interns are also asked about the basics of{' '}
        <TextLink to="/questions/oop">object-oriented programming</TextLink>,{' '}
        <TextLink to="/questions/databases">databases</TextLink> and{' '}
        <TextLink to="/questions/os">operating systems</TextLink>. Short answers in your own words
        are enough.
      </p>
      <h2>How to work through a problem</h2>
      <p>Do these six things every time, out loud, also when you are alone:</p>
      <ol>
        <li>
          <strong>Say it back.</strong> “So I get a list of numbers and a target, and I return two
          positions. Can the same number come twice?” Many problems leave something out on purpose.
        </li>
        <li>
          <strong>Try a small example</strong> by hand, and one odd one: empty, one element, all the
          same.
        </li>
        <li>
          <strong>Say the simple way first,</strong> with its cost. “I could try every pair. That is
          quadratic.”
        </li>
        <li>
          <strong>Make it better,</strong> and say what you pay for it. “With a map I need one pass
          and some memory.” Ask whether that is fine before you write.
        </li>
        <li>
          <strong>Write it,</strong> and say what each part is for, not what each letter is.
        </li>
        <li>
          <strong>Test it yourself.</strong> Walk one example through your code before you say that
          you are done.
        </li>
      </ol>
      <p>
        The <TextLink to="/learn">course</TextLink> has a short chapter on each of these steps, and
        in the{' '}
        <TextLink to="/learn/course/course-03-initial-approach">
          chapter on the first approach
        </TextLink>{' '}
        you hear a weak and a strong answer side by side.
      </p>
      <h2>When you are stuck</h2>
      <ul>
        <li>Say so, and say where. “I can find one number, but not the second without a loop.”</li>
        <li>Go back to the small example and do it by hand, slowly.</li>
        <li>Ask yourself what you look up again and again. That is what a map or a set is for.</li>
        <li>Take a hint. The interviewer wants to see what you do with it.</li>
        <li>
          With ten minutes left, write the simple solution. Something that runs can be improved.
        </li>
      </ul>
      <h2>How much is enough</h2>
      <p>
        Nobody can give you a number that is enough, and nobody can promise you a place. It is a
        good sign when you can take an easy or medium problem you have not seen, say a plan within a
        few minutes and explain it until it works. Repeat a problem after some days: if you can
        still explain it, you have learned it.
      </p>
      <p>
        When single problems go well, try a <TextLink to="/simulator">mock interview</TextLink>. The
        interviewer there asks about what you said.
      </p>
    </GuideFrame>
  );
}
