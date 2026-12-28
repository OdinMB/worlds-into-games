# Launch checklist

What is left before Salt Caravan is public. Delete a line once it is done, and the file once it is
empty. What to look at right after the first deploy is in `.context/deployment.md`, "Not yet deployed".

## Before the repository becomes public

- **Hide the owner's private email address in the history** (his decision, 2026-12-28): rewrite the
  authors to GitHub's no-reply address, and set that address for new commits. It replaces the history
  on GitHub, so it needs his word again right before it runs.
- **Then make the repository public.** The AGPL and the site's footer promise the source, so this
  comes no later than the launch.

## The owner, by ear and on a phone

- Loop seams, the balance of music and effects, the wind, how often sounds come. He keeps the present
  settings until he has listened (2026-12-28).
- An iPhone and Safari: its silent switch mutes the game. A real phone held upright shows the note that
  asks to turn it.

## The owner, in his accounts

- **Database:** the agent hands him the catalogue check of the `side-project-render` skill, then one
  block of SQL; he runs both and types `DATABASE_URL` into Render.
- **ntfy**, on the Supporter account (until 2027-12-12):
  1. Make up the topic: `narrative-rogue-` plus about 20 random letters and digits.
  2. In ntfy.sh/app, open Account, then Access tokens, and create a token.
  3. On the phone: install the app; under Settings, then Manage users, log in to `https://ntfy.sh`;
     subscribe to the topic; on Android, also allow unrestricted battery use or turn on instant
     delivery for the subscription.
  4. On the desktop: open ntfy.sh/app in Chrome or Edge, log in, subscribe, allow notifications and
     install it as an app.
  5. Set `NTFY_TOPIC` and `NTFY_TOKEN` on Render, on the backend's Environment page.
  6. After the deploy, start a run: "A run was started" arrives without a sound.
- **Simple Analytics:** a free slot (five sites on the free plan), and the site added there. The footer's
  credit must carry the site's real host name (`PUBLIC_HOST` in `client/vite.config.ts`).
- **OpenAI:** the agreement and the 30-day retention that the privacy page states.
- **Contact address** on the legal pages: a test mail reaches him.
- **`LANGSMITH_API_KEY`:** Render asks for it; leave it empty, since tracing is fixed off.

## Known limits of the privacy page

- What it says about Simple Analytics and Render (no stored IP address, data kept in the EU, 14 days of
  logs, 7 days of backups) comes from their documentation, read 2026-12-28.
