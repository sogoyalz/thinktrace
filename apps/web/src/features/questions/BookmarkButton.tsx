import { Icon } from '../../components/ui/Icon.tsx';
import { cx } from '../../lib/cx.ts';
import { toast } from '../../stores/toasts.ts';
import { useBookmark } from './api.ts';

interface BookmarkButtonProps {
  readonly item: {
    readonly module_id: string;
    readonly id: string;
    readonly title: string;
    readonly bookmarked: boolean;
  };
  /** In a list, say which question this is for. */
  readonly named?: boolean;
}

export function BookmarkButton({ item, named = false }: BookmarkButtonProps) {
  const bookmark = useBookmark(item);
  // Show the choice at once, and go back if it could not be saved.
  const on = bookmark.isPending ? bookmark.variables : item.bookmarked;
  return (
    <button
      type="button"
      aria-pressed={on}
      onClick={() => {
        bookmark.mutate(!on, {
          onError: () => {
            toast.error('The bookmark could not be changed. Try again.');
          },
        });
      }}
      className={cx(
        'inline-flex min-h-9 items-center gap-1.5 rounded-control px-2 text-sm font-semibold',
        on ? 'bg-pen-soft text-pen' : 'text-graphite hover:bg-sunken',
      )}
    >
      <Icon name="bookmark" size={18} className={on ? 'fill-current' : ''} />
      Bookmark
      {named && (
        <>
          {' '}
          <span className="sr-only">{item.title}</span>
        </>
      )}
    </button>
  );
}
