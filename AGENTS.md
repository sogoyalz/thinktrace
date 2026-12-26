# Agent instructions

Source of truth: [PROJECT_PLAN.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/PROJECT_PLAN.md) (§15 holds the full rules) and [AUDIO_GENERATION_PLAN.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/archive/audio-plans/AUDIO_GENERATION_PLAN.md), both kept in the history.
Progress: `docs/STATUS.md`.

- Work one phase at a time. A phase is `done` only when its gate passes with real command output.
- Never push, merge, deploy, publish, spend credits, or change billing without the owner's explicit approval.
  Never run `tools.audio.generate --execute` unless the owner approved that exact cap in this session.
- Never print, log or commit secrets. `ELEVENLABS_API_KEY` comes from the environment only.
- Do not use ElevenLabs output to train or evaluate AI models.
- It started as a local tool and is now built as a website for many users ([the plan](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/WEBSITE_BUILD_PLAN.md)). Keep it easy to run locally, typed and accessible, with no paid runtime dependency. Learner code never runs on the host.

Checks (run all of them before reporting):

    uv run ruff check tools tests && uv run mypy && uv run pytest
    uv run python -m tools.audio.validate --scripts-only
