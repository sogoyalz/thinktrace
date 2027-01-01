# Security policy

## Report a problem

Please do not describe a security problem in an issue, a discussion or a pull request.

Use GitHub's private form: open the **Security** tab of this repository and choose **Report a vulnerability**. Only you and the maintainer can read the report. Please include:

- what an attacker could do;
- the steps to see it, or a small example;
- the version or commit you looked at.

If the button is not there, open an issue that says only that you want to report a security problem, without any details.

One person maintains ThinkTrace in their spare time. There is no promised time for an answer and no reward for reports. You will be told whether the problem was confirmed and when it is fixed, and named in the advisory if you want to be.

## What counts

Reading or changing someone else's data, getting around signing in, running script in another person's page, and code in the practice room that reaches the network or the learner's account are all worth a report.

These are known and written down in [docs/SECURITY.md](../docs/SECURITY.md#known-limits): test results can be faked in one's own browser, hidden tests can be read, and creating an account says whether an address has one.

Test only on your own copy, with accounts and data you made yourself.

## Versions

Only the newest commit on the default branch is maintained. A demo of it is online; it has not been launched for real learners.

## How learners are protected

[docs/SECURITY.md](../docs/SECURITY.md) describes the protections, the limits, the dependency checks and the known gaps. No outside expert has tested them.
