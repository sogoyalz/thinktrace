# Changes

What was repaired, commit by commit, is in [23](../23_REPAIRS_AND_REGRESSION_RESULTS.md); why it was broken in [22](../22_BUGS_AND_ROOT_CAUSES.md). To take back a single repair: `git revert <commit>`. The repairs do not depend on each other, except `37b56f5` and `cdd3eb2`, which build on `cc3c651`.
