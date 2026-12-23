/** Which drawing goes with a set of questions or drills. */
import type { GlyphName } from '../../components/ui/Glyph.tsx';

const BY_MODULE: Readonly<Record<string, GlyphName>> = {
  os: 'chip',
  concurrency: 'threads',
  databases: 'database',
  networking: 'network',
  oop: 'objects',
  testing: 'checks',
  resume: 'page',
  behavioral: 'people',
  'system-design': 'system',
  exercises: 'speak',
  gym: 'timer',
  interruptions: 'interrupt',
  pressure: 'pressure',
  debugging: 'bug',
  'code-review': 'review',
  consistency: 'match',
  studio: 'compare',
};

export function moduleGlyph(id: string): GlyphName {
  return BY_MODULE[id] ?? 'page';
}
