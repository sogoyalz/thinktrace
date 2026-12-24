import { finding } from '../../test/review.ts';
import { drillsFor } from './nextDrills.ts';

const drill = { module_id: 'gym', item_id: 'gym-1', position: 0, title: 'Say the cost' };
const other = { ...drill, item_id: 'gym-2', title: 'Name the edge' };

describe('the exercises to do next', () => {
  it('gives each once, the most useful first', () => {
    const found = drillsFor([
      finding({ criterion_name: 'Approach', suggested_drill: other }),
      finding({ criterion_name: 'Testing', level: 'not_observed', suggested_drill: drill }),
      finding({ criterion_name: 'Correctness', level: 'conflict', suggested_drill: drill }),
      finding({ criterion_name: 'Complexity' }),
    ]);
    expect(found).toEqual([
      { drill, about: 'correctness and testing' },
      { drill: other, about: 'approach' },
    ]);
  });

  it('does not send anybody somewhere over a finding they called wrong', () => {
    expect(drillsFor([finding({ suggested_drill: drill, dispute_status: 'open' })])).toEqual([]);
  });
});
