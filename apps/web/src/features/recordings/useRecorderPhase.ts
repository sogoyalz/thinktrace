import { useSyncExternalStore } from 'react';
import type { RecorderControl, RecorderPhase } from './recorderControl.ts';

export function useRecorderPhase(control: RecorderControl): RecorderPhase {
  return useSyncExternalStore(control.subscribe, control.phase);
}
