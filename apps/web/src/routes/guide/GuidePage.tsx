/** /guide: how to get ready for an internship and its interviews, in six parts, and a plan to make. */
import { ButtonLink, TextLink } from '../../components/ui/Link.tsx';
import { PageHeader } from '../../components/ui/PageHeader.tsx';
import { Sheet, SheetRow } from '../../components/ui/Sheet.tsx';
import { GUIDE_PARTS } from '../../features/guide/parts.ts';
import { Season } from '../../features/guide/Season.tsx';
import { signupPath } from '../../features/auth/paths.ts';
import { useSession } from '../../features/auth/session.ts';

export function GuidePage() {
  const { user } = useSession();
  return (
    <div className="flex flex-col gap-12">
      <PageHeader title="Internship and interview guide">
        <p>
          From the first application to the first week. Written for students looking for their first
          internship, and useful for any technical interview.
        </p>
      </PageHeader>

      <div className="grid gap-x-14 gap-y-12 xl:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
        <section aria-labelledby="parts-heading" className="flex flex-col gap-4">
          <h2 id="parts-heading" className="text-2xl">
            Six short parts
          </h2>
          <Sheet ordered>
            {GUIDE_PARTS.map(({ id, title, about }, at) => (
              <SheetRow
                key={id}
                to={`/guide/${id}`}
                title={title}
                level={3}
                start={
                  <span aria-hidden="true" className="w-5 self-start text-graphite tabular-nums">
                    {at + 1}
                  </span>
                }
                about={<p className="text-sm text-graphite">{about}</p>}
              />
            ))}
          </Sheet>
        </section>

        <section aria-labelledby="season-heading" className="flex flex-col gap-4">
          <h2 id="season-heading" className="text-2xl">
            When employers look for interns
          </h2>
          <Season />
          <p className="text-sm text-graphite">
            Months from Yale University’s career office. Other countries have other seasons:{' '}
            <TextLink to="/guide/applying">Find places and apply</TextLink> says more.
          </p>
        </section>
      </div>

      <section
        aria-labelledby="own-plan-heading"
        className="flex flex-col gap-x-12 gap-y-5 border-t border-rule pt-8 lg:flex-row lg:items-center lg:justify-between"
      >
        <div className="flex max-w-prose flex-col gap-2">
          <h2 id="own-plan-heading" className="text-2xl">
            Turn it into a plan
          </h2>
          <p className="text-graphite">
            Give your interview date and the time you have. ThinkTrace spreads its lessons, problems
            and questions over your weeks, and ticks off what you do.
            {user === null && ' You need an account, which is free.'}
          </p>
        </div>
        <ButtonLink to={user ? '/plan' : signupPath('/plan')} className="self-start lg:self-center">
          {user ? 'Go to your plan' : 'Create an account'}
        </ButtonLink>
      </section>

      <p className="text-sm text-graphite">
        Something is not answered here? See the <TextLink to="/faq">common questions</TextLink>.
      </p>
    </div>
  );
}
