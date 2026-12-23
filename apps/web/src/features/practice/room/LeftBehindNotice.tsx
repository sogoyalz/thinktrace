/** Shows what an ended session does not have, but this device still does (leftBehind.ts). */
import { useEffect, useState } from 'react';
import { Button } from '../../../components/ui/Button.tsx';
import { Card } from '../../../components/ui/Card.tsx';
import { Textarea } from '../../../components/ui/FormField.tsx';
import type { SessionDetail } from '../api.ts';
import { findLeftBehind, forgetLeftBehind, type LeftBehind } from '../recorder/leftBehind.ts';

export function LeftBehindNotice({ detail }: { readonly detail: SessionDetail }) {
  const [left, setLeft] = useState<LeftBehind | null>(null);
  useEffect(() => {
    let live = true;
    findLeftBehind(detail).then(
      (found) => {
        if (live) setLeft(found);
      },
      () => undefined,
    );
    return () => {
      live = false;
    };
  }, [detail]);
  if (left === null) return null;
  return (
    <Card title="This device has work that is not in the session">
      <p>
        The session was ended before this work reached ThinkTrace, perhaps on another device. It
        cannot be added now, so copy what you want to keep.
      </p>
      {left.code !== null && (
        <Textarea
          label="Your code on this device"
          value={left.code}
          rows={10}
          readOnly
          required={false}
          className="font-mono"
        />
      )}
      {left.notes !== null && (
        <Textarea
          label="Your notes on this device"
          value={left.notes}
          rows={5}
          readOnly
          required={false}
        />
      )}
      <div>
        <Button
          variant="secondary"
          onClick={() => {
            void forgetLeftBehind(detail.id).then(() => {
              setLeft(null);
            });
          }}
        >
          Remove it from this device
        </Button>
      </div>
    </Card>
  );
}
