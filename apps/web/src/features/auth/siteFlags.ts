/** The public switches from /health: who may sign up, and whether audio is public. */
import { useQuery } from '@tanstack/react-query';
import { api, call } from '../../lib/api/client.ts';

export function useSiteFlags() {
  return useQuery({
    queryKey: ['site', 'flags'],
    queryFn: async () => (await call(api.GET('/health'))).flags,
    staleTime: 5 * 60_000,
  });
}
