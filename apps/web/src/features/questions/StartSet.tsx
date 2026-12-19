/** Buttons that start a short set of questions or drills, then open its first one. */
import { useMutation } from '@tanstack/react-query';
import { useLocation, useNavigate } from 'react-router';
import { Button } from '../../components/ui/Button.tsx';
import { ButtonLink } from '../../components/ui/Link.tsx';
import { toast } from '../../stores/toasts.ts';
import { loginPath } from '../auth/paths.ts';
import { useSession } from '../auth/session.ts';
import { SET_SIZE } from './api.ts';
import type { StudyArea } from './area.ts';

interface StartSetProps {
  readonly area: StudyArea;
  /** One module, or all of them when left out. */
  readonly module?: string;
  readonly level?: string | null;
  /** How many reviews are due; 0 hides that button. */
  readonly due: number;
}

export function StartSet({ area, module, level = null, due }: StartSetProps) {
  const { user, status } = useSession();
  const { pathname, search } = useLocation();
  const navigate = useNavigate();
  // A new random set every time, so never cached.
  const set = useMutation({ mutationFn: area.start });

  if (status === 'pending') return null;
  if (user === null) {
    return (
      <div className="flex flex-wrap items-center gap-3">
        <ButtonLink to={loginPath(`${pathname}${search}`)}>Sign in to practise</ButtonLink>
        <p className="text-graphite">Your answers and review dates are kept in your account.</p>
      </div>
    );
  }

  const start = (pick: 'random' | 'due') => {
    const where = module === undefined ? {} : { module };
    set.mutate(
      { pick, ...where, level: pick === 'random' ? level : null },
      {
        onSuccess: (path) => {
          if (path === null) toast.info(`There are no ${area.many} to practise here.`);
          else void navigate(path);
        },
        onError: () => {
          toast.error(`The ${area.many} could not be chosen. Try again.`);
        },
      },
    );
  };
  const starting = (pick: 'random' | 'due') => set.isPending && set.variables.pick === pick;
  return (
    <div className="flex flex-wrap gap-3">
      {due > 0 && (
        <Button
          loading={starting('due')}
          onClick={() => {
            start('due');
          }}
        >
          {due > SET_SIZE
            ? `Review ${String(SET_SIZE)} of ${String(due)} due`
            : `Review ${String(due)} due`}
        </Button>
      )}
      <Button
        variant={due > 0 ? 'secondary' : 'primary'}
        loading={starting('random')}
        onClick={() => {
          start('random');
        }}
      >
        Practise {SET_SIZE} at random
      </Button>
    </div>
  );
}
