# AGENTS.md

Instructions for coding agents (Factory Droid, Claude Code, Codex, Cursor, and others) working in this repository.

## What this repo is

A setup guide for running Fireworks AI models in Factory Droid through a custom OpenAI-compatible endpoint. The main artifacts are `README.md`, the scripts in `scripts/`, and the example configs in `examples/`.

## Task: "update with newest models" / "sync Fireworks models"

Run these steps in order. Each one needs `FIREWORKS_API_KEY` in the environment. If `.env` exists, load it with `set -a && source .env && set +a`.

1. Preview the live catalog:

   ```bash
   python3 scripts/sync_droid_models.py
   ```

2. Add them to the user's Droid config. This backs up `~/.factory/settings.json` first and replaces only entries whose id starts with `custom:fw-`, so hand-added models stay:

   ```bash
   python3 scripts/sync_droid_models.py --probe --write
   ```

   Add `--include-variants` if the user wants Fast, Flex, Spot, and Ultra-fast IDs. Add `--include-auto` only if they have a Nexus key. Add `--inline-key` only for the desktop app when it cannot see the environment variable, and only when writing to `~/.factory/settings.json`.

3. If you are updating this repo itself, regenerate the example and check it:

   ```bash
   python3 scripts/sync_droid_models.py --probe --out examples/factory-settings.all.json
   ./scripts/check-free-models.sh
   ```

4. Tell the user to restart Factory or open `/model`, and remind them custom models only appear in **Local** sessions.

## Rules

- Never print, log, or commit an API key. `.env` and `internal/` are gitignored; keep it that way.
- Only public `accounts/fireworks/...` models belong in committed files. The catalog API also returns the caller's private fine-tunes, so the sync script filters them out; do not bypass that filter.
- The catalog can also expose pre-release models that employee or early-access keys see. Before committing a model ID, confirm it appears on the public pricing page (https://docs.fireworks.ai/serverless/pricing). If it does not, leave it out.
- Do not include models the changelog lists as migrating off serverless in the generated examples.
- Spot models need a Tier 3+ account. Never treat a 403 on a Spot model as a failure.
- For Nexus Auto, the model entry uses `${NEXUS_API_KEY}`; a Fireworks platform key returns 403 for `auto`.
- The README model table is curated with prices. If a model in it disappears from the catalog, remove it from the table and from `scripts/check-free-models.sh`. Take prices only from https://docs.fireworks.ai/serverless/pricing and update the "as of" month.
- Keep `examples/factory-settings.json` short (three models). The full list lives in `examples/factory-settings.all.json`.
- Before committing, run `bash -n` on changed shell scripts and confirm JSON files parse.

## Useful facts

- Base URL: `https://api.fireworks.ai/inference/v1`; provider: `generic-chat-completion-api`.
- Model catalog: `GET https://api.fireworks.ai/inference/v1/models` returns `supports_tools`, `supports_image_input`, and `context_length` per model. Its `supports_chat` flag is not reliable; probe with a real request instead.
- Droid config reference: https://docs.factory.com/model-independence/byok
