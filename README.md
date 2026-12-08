# Fireworks on Factory

Run open-weight coding models (Kimi K3, GLM 5.3, DeepSeek V4.1 Flash) inside [Factory](https://factory.com) Droid, served by [Fireworks AI](https://fireworks.ai).

Created by [John Neil](https://github.com/jneil17).

Factory is free for individual developers and supports bring-your-own-key (BYOK) through any OpenAI-compatible endpoint. Fireworks serves that API. Setup takes about five minutes and you pay Fireworks per token. The optional Nexus Auto section at the end needs a paid Nexus plan; everything else works with a plain Fireworks key.

![Droid running a Fireworks model](screenshots/04-droid-connected.png)

## Contents

- [Before you start](#before-you-start)
- [Setup](#setup)
- [Choose models](#choose-models)
- [Verify](#verify)
- [Add every Fireworks model at once](#add-every-fireworks-model-at-once)
- [Configure from a file (CLI)](#configure-from-a-file-cli)
- [Optional: Nexus Auto](#optional-nexus-auto)
- [Best practices](#best-practices)
- [Troubleshooting](#troubleshooting)

## Before you start

| You need | Where |
| --- | --- |
| Factory desktop app or Droid CLI | https://factory.com |
| Fireworks API key (starts with `fw_`) | https://app.fireworks.ai/settings/users/api-keys |
| `curl`, for the check scripts | preinstalled on macOS and Linux |
| `python3`, for the model sync script | https://www.python.org, or your package manager |
| `git`, if you want the scripts and examples | https://git-scm.com |

The UI setup needs nothing from this repo. For the scripts, clone it once:

```bash
git clone https://github.com/jneil17/fireworks_on_factory.git
cd fireworks_on_factory
```

## Setup

**1. Create a Fireworks API key.** Open the [API keys page](https://app.fireworks.ai/settings/users/api-keys), click **Create API key**, and copy it. Fireworks shows it only once.

**2. Open the connection screen in Factory.** During onboarding it appears automatically. Later, open **Settings > Custom Models** and click **Add Model**. Skip the subscription options and click **Use an API key or gateway**.

![Use an API key or gateway](screenshots/01-use-api-key-or-gateway.png)

**3. Choose Custom endpoint.**

![Custom endpoint in the provider list](screenshots/02-api-key-or-gateway.png)

**4. Fill in the form.**

| Field | Value |
| --- | --- |
| BASE URL | `https://api.fireworks.ai/inference/v1` |
| NAME | `Fireworks` |
| API key | your `fw_...` key |
| Model IDs | one per row, see [Choose models](#choose-models) |

Factory checks the key and lists the models it found. Click **Connect**.

![Custom endpoint form with access confirmed](screenshots/03-custom-endpoint.png)

**5. Start a Local session.** In the composer, set the environment selector to **Local**, then pick a Fireworks model from the model menu (or `/model` in the CLI). Personal custom models live in `~/.factory/settings.json` on your machine, so they are not available in Cloud sessions.

Your key stays on your machine. Factory does not upload BYOK keys to its servers.

## Choose models

Add at least two: a strong model for planning and hard edits, and a cheap or fast one for small changes.

| Model | Model ID | Use it for | Price (USD per 1M tokens: input / cached / output) |
| --- | --- | --- | --- |
| Kimi K3 | `accounts/fireworks/models/kimi-k3` | Default for agentic coding | 3.00 / 0.30 / 15.00 |
| Kimi K3.1 Pro | `accounts/fireworks/models/kimi-k3p1-pro` | Newer Kimi, priced below K3 | 2.00 / 0.20 / 10.00 |
| Kimi K3 Fast | `accounts/fireworks/routers/kimi-k3-fast` | Same model, faster output | 4.50 / 0.45 / 22.50 |
| GLM 5.3 | `accounts/fireworks/models/glm-5p3` | Strong and cheaper than Kimi | 1.40 / 0.26 / 4.40 |
| GLM 5.3 Flash | `accounts/fireworks/models/glm-5p3-flash` | Quick edits, lowest cost | 0.15 / 0.03 / 0.50 |
| DeepSeek V4.1 Flash | `accounts/fireworks/models/deepseek-v4p1-flash` | Fast, very cheap cached input | 0.30 / 0.006 / 1.20 |
| GLM 5.3 Spot | `accounts/fireworks/models/glm-5p3-spot` | Background or CI work, 50% off, best effort. Needs a Tier 3+ account ($500 spent or in credits); other accounts get a 403 | 0.70 / 0.13 / 2.20 |

Prices are Fireworks serverless Standard rates as of December 2026. Check the [pricing page](https://docs.fireworks.ai/serverless/pricing) and [model library](https://app.fireworks.ai/models) for current prices and context windows. Spot has no availability guarantee and works only on Tier 3+ accounts, so keep it out of interactive sessions.

## Verify

The check script confirms your key, the endpoint, and tool calling, which is what agentic coding depends on.

```bash
git clone https://github.com/jneil17/fireworks_on_factory.git
cd fireworks_on_factory
cp .env.example .env            # then paste your key into .env
set -a && source .env && set +a
./scripts/verify_fireworks.sh
```

Expected output ends with `all checks passed`. It tests `glm-5p3-flash` by default; test another model with `MODEL=accounts/fireworks/models/kimi-k3 ./scripts/verify_fireworks.sh`. Each run costs a fraction of a cent.

`scripts/check-free-models.sh` does a quick reachability pass over every model in the table, which is useful if a model is retired or renamed. Spot is reported as skipped when the account is not entitled to it. CI runs both scripts on pushes, pull requests, and weekly when a `FIREWORKS_API_KEY` repository secret is set.

For a real end-to-end test, open an empty folder in Droid and paste the prompt from [`demo/TASK.md`](demo/TASK.md). The model plans, writes a small CLI with tests, and runs them.

## Add every Fireworks model at once

`scripts/sync_droid_models.py` reads the live Fireworks catalog, keeps public models that support tool calling, and adds them to Droid with the right context window and image support. Re-run it any time to pick up new models; it only replaces entries it created (ids starting with `custom:fw-`) and backs up your settings first.

```bash
set -a && source .env && set +a
python3 scripts/sync_droid_models.py                 # preview
python3 scripts/sync_droid_models.py --probe --write # add to ~/.factory/settings.json
```

Options: `--include-variants` adds Fast, Flex, Spot, and Ultra-fast IDs. `--include-auto` adds Nexus Auto using `${NEXUS_API_KEY}`. `--inline-key` stores the key itself instead of `${FIREWORKS_API_KEY}`, for the desktop app. A pre-generated list is in [`examples/factory-settings.all.json`](examples/factory-settings.all.json).

The catalog API can include pre-release models that an employee or early-access key sees but the public docs do not list. Only commit model IDs that appear on the [pricing page](https://docs.fireworks.ai/serverless/pricing).

To let an agent do this, the repo's [`AGENTS.md`](AGENTS.md) tells it how. In Droid, open this folder and say "update with newest models". To use it from your own project, add this to your `AGENTS.md`:

```markdown
## Fireworks models in Droid
When I say "update Fireworks models", run:
`python3 /path/to/fireworks_on_factory/scripts/sync_droid_models.py --probe --write`
with FIREWORKS_API_KEY set. Then tell me to restart Factory and use a Local session.
```

## Configure from a file (CLI)

The form writes to `~/.factory/settings.json`. You can edit that file directly instead. [`examples/factory-settings.json`](examples/factory-settings.json) adds Kimi K3, GLM 5.3, and GLM 5.3 Flash:

```json
{
  "customModels": [
    {
      "id": "custom:fireworks-kimi-k3",
      "displayName": "Fireworks Kimi K3",
      "model": "accounts/fireworks/models/kimi-k3",
      "baseUrl": "https://api.fireworks.ai/inference/v1",
      "apiKey": "${FIREWORKS_API_KEY}",
      "provider": "generic-chat-completion-api",
      "maxOutputTokens": 16384
    }
  ]
}
```

Merge the entries into your existing `customModels` array rather than replacing the file. Back it up first.

`"${FIREWORKS_API_KEY}"` reads the key from the environment Droid runs in, which works well for the CLI. The desktop app may not see variables exported in your shell profile, so for the desktop app, enter the key in the form instead.

Optional fields:
- `maxOutputTokens` caps one response. 16,384 tokens is a safe start; a low cap truncates multi-file edits.
- `maxContextLimit` is the model's context window. Droid assumes 250,000 tokens if unset, so set it from the model card.
- `apiKeyHelper` runs a command that prints a short-lived key, if you rotate keys.

Full field reference: [Factory BYOK docs](https://docs.factory.com/model-independence/byok).

## Optional: Nexus Auto

[Nexus](https://nexus.fireworks.ai) is Fireworks' router. Its `auto` model sends each turn to a Fireworks open model, or to Claude or ChatGPT models if you connect those accounts. Add it as one more custom model:

| Field | Value |
| --- | --- |
| BASE URL | `https://api.fireworks.ai/inference/v1` |
| API key | a Nexus key from https://nexus.fireworks.ai/settings/api-keys |
| Model ID | `auto` |

Nexus accounts and keys are separate from Fireworks platform accounts. A platform key typically returns `403 Nexus Auto is only available on Nexus`. The Nexus CLI does not support Droid as a harness, so use this custom endpoint setup. To let `auto` use Claude or ChatGPT models, add them as [Provider Keys](https://docs.fireworks.ai/nexus/provider-keys) in Nexus, or send `x-anthropic-api-key` / `x-openai-api-key` headers from Droid's `extraHeaders` block if you prefer per-request credentials. See [Nexus plans](https://docs.fireworks.ai/nexus/plans) for pricing.

Factory also has its own router (Auto Model). A custom model can join it when its `settings.json` entry sets `useInRouter: true` and a `baseModelId`, subject to the org policy `allowFactoryRouterByok`. That router optimizes across Factory's whole model pool. It is a different choice from `auto`, which routes per user turn among Fireworks open models and, when you connect those accounts, Anthropic or OpenAI models.

## Best practices

- **Use a large model for real work.** Factory reports that models under 30B parameters do much worse on agentic coding. The models above are all well past that.
- **Let prompt caching work.** Fireworks caches prompt prefixes automatically, and cached input costs about a tenth of fresh input on Kimi K3. Long sessions in one folder benefit most. Check usage with `/cost` in Droid.
- **Keep keys out of git.** Use `.env` (ignored by this repo's `.gitignore`), the `${VAR}` form, or `apiKeyHelper`. Never commit `~/.factory/settings.json`.
- **Match model to task.** Kimi K3 or GLM 5.3 for planning and debugging, GLM 5.3 Flash or DeepSeek V4.1 Flash for small edits, Spot for background jobs.
- **Expect rate limits by tier.** If you see 429s, see [serverless rate limits](https://docs.fireworks.ai/serverless/rate-limits).

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Connect button stays disabled | BASE URL is empty; the gray `https://api.example.com/v1` is placeholder text | Type `https://api.fireworks.ai/inference/v1` and remove stray spaces |
| Onboarding does not move on after Connect | The models are already saved; that screen has no Continue button | Quit and reopen Factory |
| "Couldn't save Model" / "Session defaults could not be saved" | The session is set to a Cloud environment | Switch the environment selector to **Local**, then select the model again |
| Model missing from the picker | Session is Cloud, or the entry did not save | Switch to Local; check `customModels` in `~/.factory/settings.json` |
| 401 Unauthorized | Wrong, revoked, or empty key | Create a new key and re-enter it |
| 403 on model `auto` | Using a Fireworks platform key | Use a Nexus key, see [Nexus Auto](#optional-nexus-auto) |
| 404 | Base URL is wrong | Use exactly `https://api.fireworks.ai/inference/v1`, no trailing slash |
| Model not found | Short model ID | Use the full `accounts/fireworks/models/...` ID |
| 429 Too Many Requests | Account tier rate limit | Wait and retry, or see [rate limits](https://docs.fireworks.ai/serverless/rate-limits) |
| Replies cut off | `maxOutputTokens` too low | Raise it in `settings.json` |

## What's in this repo

| Path | What it is |
| --- | --- |
| `README.md` | This guide |
| `scripts/verify_fireworks.sh` | Checks key, endpoint, and tool calling |
| `scripts/check-free-models.sh` | Reachability pass over every recommended model |
| `scripts/sync_droid_models.py` | Adds every current Fireworks tool-calling model to Droid |
| `AGENTS.md` | Instructions so an agent can "update with newest models" |
| `examples/factory-settings.json` | Droid custom model config for three models |
| `examples/factory-settings.all.json` | Generated config for every current model |
| `demo/TASK.md` | A five-minute end-to-end task for Droid |
| `.env.example` | Template for your local key |
| `screenshots/` | Images used in this guide |

Issues and pull requests are welcome, especially new model IDs and setup gotchas.

## Links

- [Factory BYOK docs](https://docs.factory.com/model-independence/byok)
- [Fireworks serverless quickstart](https://docs.fireworks.ai/getting-started/quickstart)
- [Fireworks pricing](https://docs.fireworks.ai/serverless/pricing)
- [Fireworks prompt caching](https://docs.fireworks.ai/guides/prompt-caching)
- [Nexus Auto](https://docs.fireworks.ai/nexus/auto)

## Disclosure

The author works at Fireworks AI. This is an unofficial guide. Model availability, prices, and Factory's UI change; the links above are the source of truth.

## License

[MIT](LICENSE)
