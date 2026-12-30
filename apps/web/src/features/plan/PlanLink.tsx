/** A link in a text to the learner's plan, or for a visitor to the account they need for one. */
import type { ReactNode } from 'react';
import { TextLink } from '../../components/ui/Link.tsx';
import { signupPath } from '../auth/paths.ts';
import { useSession } from '../auth/session.ts';

export function PlanLink({ children }: { readonly children: ReactNode }) {
  const { user } = useSession();
  return <TextLink to={user ? '/plan' : signupPath('/plan')}>{children}</TextLink>;
}
