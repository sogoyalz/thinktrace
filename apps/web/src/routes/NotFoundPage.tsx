import { useLocation } from 'react-router';
import { Band } from '../components/ui/Band.tsx';
import { ButtonLink, TextLink } from '../components/ui/Link.tsx';

export function NotFoundPage() {
  const { pathname } = useLocation();
  return (
    <div className="flex max-w-prose flex-col items-start gap-4">
      <Band>
        <h1 className="text-4xl">Page not found</h1>
      </Band>
      <p>
        There is no page at{' '}
        <code className="rounded-control bg-sunken px-1.5 py-0.5 break-all">{pathname}</code>. If
        you followed a link here, it may be out of date.
      </p>
      <div className="flex flex-wrap items-center gap-4">
        <ButtonLink to="/">Go to the home page</ButtonLink>
        <TextLink to="/practice">Browse practice problems</TextLink>
      </div>
    </div>
  );
}
