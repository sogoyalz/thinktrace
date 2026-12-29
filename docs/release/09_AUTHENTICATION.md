# Accounts and signing in

| What | State | Evidence | Status |
|---|---|---|---|
| Second step for administrators | Every admin route needs a code from an authenticator app, given in this browser in the last 12 hours. Required in staging and production | 9 API tests, one that tries every admin route, 4 website tests, one journey with codes worked out apart from our library. The QR code was read back from a picture of the page by another program | IMPLEMENTED — EXTERNAL VERIFICATION PENDING: nobody has scanned it with a phone |
| An administrator who lost the phone | Ten recovery codes; `reset-second-step` on the server when those are lost too | API tests, command line test | FIXED AND VERIFIED |
| Accounts still on UTC | The dashboard asks, once in each browser, only when a day in UTC starts at another time on the learner's clock. Nothing changes until they answer | 10 website tests, one journey | FIXED AND VERIFIED |
| Password reset | Works with the e-mails that are written to a file | journey | IMPLEMENTED — EXTERNAL VERIFICATION PENDING: no real e-mail was sent |
| Continue with Google | Works with a stand-in | API tests, journey | IMPLEMENTED — EXTERNAL VERIFICATION PENDING: needs the owner's client at Google |
| A sign-in that ends during a session | The work stays, "Sign in to save it" leads to sign in and back | journey | FIXED AND VERIFIED |

How each works, and what it does not protect from: [SECURITY.md](../SECURITY.md). How to set up e-mail and Google: [DEPLOYMENT.md](../DEPLOYMENT.md).

**For the owner:** after the first deployment, open `/admin` and set the second step up at once. Until then, whoever has the password could do it first.

**Changes:** two packages for the API, `pyotp` (codes) and `segno` (QR codes), neither of which needs others; migration `0019` with two tables and one column. Accounts and sign-ins that exist stay as they are.
