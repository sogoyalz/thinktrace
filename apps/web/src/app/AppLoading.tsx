/** Shown while the first page's code loads, before the layout can draw. */
import { Spinner } from '../components/ui/Icon.tsx';

export function AppLoading() {
  return (
    <div role="status" className="flex min-h-dvh items-center justify-center gap-3 text-graphite">
      <Spinner />
      Loading ThinkTrace
    </div>
  );
}
