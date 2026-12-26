# Sharing the site from this computer, for free

One command gives a copy of ThinkTrace a temporary public link. It costs nothing and needs no account and no domain. It suits showing the site to people you know. It is not a launch: `DEPLOYMENT.md` and `LAUNCH_CHECKLIST.md` are for that.

## Once

1. Docker, Node.js, pnpm and the lesson voices, as for `pnpm dev` (`DEVELOPMENT.md`).
2. `cloudflared`, Cloudflare's tunnel program: from [its releases](https://github.com/cloudflare/cloudflared/releases), unpacked to `.local/bin/cloudflared`, or with `brew install cloudflared`.

## Going online

```bash
bash scripts/share.sh
```

It prints the link and an invite code. **From that moment, anyone who has the link can open the site.** Anyone can listen to the lessons and read the problems. Only the invite code gives an account: 10 sign-ups in 7 days (`SHARE_GUESTS=20` for 20).

Leave the window open, the lid open and the power connected. `pnpm dev` can keep running next to it.

**Ctrl-C takes it offline.** If the window was closed or the computer stopped, check with:

```bash
bash scripts/share.sh --stop
```

## What guests can reach

| | |
|---|---|
| Your accounts and sessions | No. Guests have a database of their own, and the server they use has no way out: not to the internet, your home network or your own database |
| Lesson voices | They hear them. The server can only read the files |
| Your other files | No. Only the built website, the voices and the folder for e-mails are shared with the containers |
| Learners' code | Runs in each guest's own browser, as always |

Cloudflare carries the traffic, so it can technically see it. Guests' accounts, notes and recordings are on your computer. Tell them so, and ask them not to use a password they use elsewhere.

## Limits

- **The link changes at each start.** Accounts stay, but guests need the new link and must sign in again.
- **No e-mails are sent.** Guests see a yellow line that asks them to confirm their address; they can ignore it. If someone forgets a password, let them ask for a link on the site, then send them the newest file in `.local/share-link/outbox` yourself. Its link is as good as their password.
- **Three new accounts an hour from one internet connection.** Friends on the same Wi-Fi may have to wait.
- **Google sign-in and speech to text are off.**
- Cloudflare promises nothing about these links: [at most 200 requests at once, and no guarantee that they stay up](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/).

## Afterwards

This deletes the guests' accounts, sessions, recordings and e-mails for good, after asking. Your own stay:

```bash
bash scripts/share.sh --delete
```

## How it works

`infra/share` has a web server that puts the website and the API behind one address, so the sign-in cookie works without a domain of one's own. It listens on `127.0.0.1:8790` (`SHARE_PORT`). The script asks Cloudflare for a link first, builds the website for that address, and only then starts the server behind it. The API runs with development's settings, because staging's insist on a bucket and an e-mail service; the secure cookie, sign-up by invitation and quiet error logs are set by hand, and the API's documentation is hidden.
