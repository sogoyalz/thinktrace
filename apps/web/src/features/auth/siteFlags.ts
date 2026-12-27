/** The public switches from /health: who may sign up, whether audio is public, and so on. */
import { useQuery } from '@tanstack/react-query';
import { api, call } from '../../lib/api/client.ts';
import { NO_EMAIL, SITE } from '../../lib/siteFacts.ts';

export function useSiteFlags() {
  return useQuery({
    queryKey: ['site', 'flags'],
    queryFn: async () => (await call(api.GET('/health'))).flags,
    staleTime: 5 * 60_000,
  });
}

/** Whether this site can e-mail links. Until /health has answered, what the build was told. */
export function useSendsEmail(): boolean {
  return useSiteFlags().data?.sends_email ?? SITE.emailService !== NO_EMAIL;
}
