# Run Fireworks models in Factory droid

Factory is now free for individual developers. droid can bring its own model through any OpenAI-compatible endpoint, and Fireworks serves open-weight coding flagships (Kimi K3, GLM 5.3, DeepSeek V4.1 Flash) on exactly that API. This repo is the setup runbook: connect droid to Fireworks in about two minutes, pick a model, verify the connection, and follow the practices that keep an agentic coding session fast and cheap.

No subscription is needed. You pay Fireworks per token.

## What you need

| Requirement | Where to get it |
| --- | --- |
| Factory droid (desktop app or CLI) | https://factory.ai, free for individuals |
| Fireworks account and API key | https://app.fireworks.ai/settings/users/api-keys |
| A shell and `curl` (for the check script) | already on macOS and Linux |

## Quickstart

1. Create a Fireworks API key and copy it (it starts with `fw_`).
2. In droid, open the model connection screen and choose **Use an API key or gateway**.
3. Choose **Custom endpoint**, enter the values below, and click **Connect**.
4. Add the Fireworks model IDs you want to use.
5. Run `scripts/verify_fireworks.sh` to confirm the key, the endpoint, and tool calling all work.
6. Switch to the model in droid with `/model`.

### Values for the Custom endpoint form

| Field | Value |
| --- | --- |
| BASE URL | `https://api.fireworks.ai/inference/v1` |
| NAME | `Fireworks` (or anything you like) |
| API key | your `fw_...` key |
| Model IDs | `accounts/fireworks/models/kimi-k3` (add more from the table below) |

The base URL must end in `/inference/v1`. A trailing slash or a missing `/v1` gives a 404.

## Step by step

### 1. Get a Fireworks API key

Open https://app.fireworks.ai/settings/users/api-keys, click **Create API key**, and copy it. Store it somewhere safe; Fireworks only shows it once. For terminal use:

```bash
export FIREWORKS_API_KEY="fw_your_key_here"
```

### 2. Connect droid to Fireworks

On the connection screen, skip the subscription options (ChatGPT, OpenRouter, GitHub Copilot, Vercel AI Gateway) and click **Use an API key or gateway**.

![Use an API key or gateway](screenshots/01-use-api-key-or-gateway.png)

Choose **Custom endpoint (Any OpenAI-compatible URL)**.

![Custom endpoint in the provider list](screenshots/02-api-key-or-gateway.png)

Fill in the base URL, name, key, and model IDs, then connect.

![Custom endpoint form filled in](screenshots/03-custom-endpoint.png)

What happens under the hood: droid writes the model to `~/.factory/settings.json` as a `customModels` entry with `provider: "generic-chat-completion-api"`. The key stays on your machine and is not uploaded to Factory.

### 3. Model IDs worth adding

Add these as separate entries in the form (one **Add model ID** each). Prices are Fireworks serverless Standard rates in USD per 1M tokens: input / cached input / output.

| Model | Model ID | Notes | Price |
| --- | --- | --- | --- |
| Kimi K3 | `accounts/fireworks/models/kimi-k3` | Strong agentic coding model, good default | 3.00 / 0.30 / 15.00 |
| Kimi K3 Fast | `accounts/fireworks/routers/kimi-k3-fast` | Faster output, same model family | 4.50 / 0.45 / 22.50 |
| GLM 5.3 | `accounts/fireworks/models/glm-5p3` | Strong general coding model, cheaper than Kimi | 1.40 / 0.26 / 4.40 |
| GLM 5.3 Flash | `accounts/fireworks/models/glm-5p3-flash` | Cheapest entry point, good for quick iterations | 0.15 / 0.03 / 0.50 |
| DeepSeek V4.1 Flash | `accounts/fireworks/models/deepseek-v4p1-flash` | Very cheap input, fast | 0.30 / 0.006 / 1.20 |
| GLM 5.3 Spot | `accounts/fireworks/models/glm-5p3-spot` | 50% of Standard, best-effort availability | 0.70 / 0.13 / 2.20 |

Add at least two: one strong model for planning and hard edits, one cheap or fast model for small changes.

Spot is meant for work that can wait (background jobs, CI, evals), not interactive coding. It runs at half price with no availability guarantee.

Check the live model library for context windows and current prices: https://app.fireworks.ai/models. Pricing source of truth: https://docs.fireworks.ai/serverless/pricing.

Once connected, the models appear under Custom Models in droid. The session must be in the Local environment, since personal custom models live in `~/.factory/settings.json` and are not available in Cloud sessions:

![droid connected with a Fireworks model selected in the Local environment](screenshots/04-droid-connected.png)

### Optional: Nexus Auto

Nexus is Fireworks' router in front of the same OpenAI-compatible API. Add one more model to let each turn go to a Fireworks open model automatically, and to Claude or ChatGPT models when you connect those accounts.

| Field | Value |
| --- | --- |
| Model ID | `auto` |
| BASE URL | `https://api.fireworks.ai/inference/v1` |

`auto` needs a Nexus account and a key from https://nexus.fireworks.ai/settings/api-keys. Nexus accounts are separate from Fireworks platform accounts (Pro is $8 per month, Team is $10 per seat). A plain Fireworks key gets a 403 saying Nexus Auto is only available on Nexus. You do not need the Nexus CLI here: droid is not one of its supported harnesses, so add `auto` as a custom model with the Nexus key instead. To let `auto` use Claude or ChatGPT models, connect them as Provider Keys in Nexus settings; droid's `settings.json` can also send `x-anthropic-api-key` or `x-openai-api-key` headers per request.

### 4. Optional: configure droid from a file

The UI writes `~/.factory/settings.json`. You can also edit it directly. A ready-to-copy example lives at `examples/factory-settings.json`:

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
    },
    {
      "id": "custom:fireworks-glm-5p3-flash",
      "displayName": "Fireworks GLM 5.3 Flash",
      "model": "accounts/fireworks/models/glm-5p3-flash",
      "baseUrl": "https://api.fireworks.ai/inference/v1",
      "apiKey": "${FIREWORKS_API_KEY}",
      "provider": "generic-chat-completion-api",
      "maxOutputTokens": 16384
    }
  ]
}
```

The `${FIREWORKS_API_KEY}` form reads the key from your environment, so the file never holds the secret. On droid CLI you can also add models interactively with `/settings` → **Custom models** → **Add model**.

`maxOutputTokens` caps a single response. `maxContextLimit` tells droid how much context the model has; droid assumes 250,000 tokens when you leave it unset. Set both to match the model card.

### 5. Verify the connection

```bash
export FIREWORKS_API_KEY="fw_your_key_here"   # if not already exported
scripts/verify_fireworks.sh
```

The script runs two live checks against the default model (`accounts/fireworks/models/glm-5p3-flash`, override with `MODEL=...`):

1. Authentication and a basic chat completion, with timing.
2. A tool-calling round trip, which is what agentic coding actually depends on.

Expected result: `all checks passed`. If a check fails, see Troubleshooting.

## Best practices

**Pick a model large enough for agentic work.** Factory notes that models under 30B parameters perform significantly worse on agentic coding tasks. Stick to the flagships in the table above. The Flash models are still useful, but treat them as the cheap/fast tier, not the default for complex refactors.

**Keep a stable prefix for prompt caching.** Fireworks enables prompt caching automatically on all models, and cached input costs a fraction of fresh input (for example 0.30 vs 3.00 per 1M tokens on Kimi K3). droid resends the system prompt and repo context each turn; do not churn them unnecessarily. Check cache behavior with `/cost` in droid.

**Set `maxOutputTokens` deliberately.** A low cap truncates multi-file edits. 16,384 tokens is a safe starting point; raise it to the model card's limit for large generation tasks.

**Keep keys local and out of git.** droid stores custom model credentials in `~/.factory/settings.json`, not on Factory servers. Use `${ENV_VAR}` interpolation or `apiKeyHelper` instead of pasting the key into a committed file. This repo's `.gitignore` excludes `.env`.

**Match the model to the task.**
- Planning, architecture, hard debugging: Kimi K3 or GLM 5.3.
- Small edits, boilerplate, test fixes: GLM 5.3 Flash or DeepSeek V4.1 Flash.
- Background jobs and CI: the Spot variants, at 50% of Standard.

**Watch the rate limits.** Serverless limits depend on your account tier; check https://docs.fireworks.ai/serverless/rate-limits if you see 429s.

**Use the Anthropic-compatible endpoint only where you control the base URL.** Fireworks also serves an Anthropic Messages API at `https://api.fireworks.ai/inference` (path `/v1/messages`), but the Factory "Anthropic" card talks to Anthropic's own endpoint. For droid, the Custom endpoint path above is the supported route.

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| 401 Unauthorized | Key missing, wrong, or revoked | Re-copy from the API keys page; check `echo $FIREWORKS_API_KEY` |
| Connect button stays disabled | BASE URL is empty (the gray `https://api.example.com/v1` is placeholder text) or a field has only whitespace | Enter `https://api.fireworks.ai/inference/v1` in BASE URL and remove trailing spaces |
| Onboarding screen does not advance after Connect | Connect already saved the model to `~/.factory/settings.json`; that screen has no Continue button | Quit and reopen Factory, then open a folder and use `/model` |
| "Couldn't save Model" / "Session defaults could not be saved" | The session is on a Cloud environment; personal custom models are local-only | Switch the environment selector at the bottom of the composer to **Local**, reselect the Fireworks model, and save again |
| 404 on connect | Base URL wrong | Use exactly `https://api.fireworks.ai/inference/v1` |
| `model not found` | Model ID incomplete | Use the full `accounts/fireworks/models/...` ID |
| Model connects but replies fail | Output cap too low or tool calling unsupported on a variant | Raise `maxOutputTokens`; switch to a flagship model |
| Slow or timeouts | Large context or a slower tier | Try GLM 5.3 Flash to isolate; check rate limits |
| 429 Too Many Requests | Tier rate limit | Back off, or see https://docs.fireworks.ai/serverless/rate-limits |

The Custom endpoint form also has an **Advanced** section and a **Connection help** link that shows the exact request droid makes.

## Try it end to end

`demo/TASK.md` is a short prompt you can hand to droid to prove the whole loop works: the model plans, edits files, runs a command, and reports back. It takes about five minutes.

## Repo layout

```
README.md                     this runbook
screenshots/                  setup screenshots used above
scripts/verify_fireworks.sh   key, endpoint, and tool-calling check
examples/factory-settings.json  copy-paste droid custom model config
demo/TASK.md                  a small task to run with droid
```

## Links

- Factory: model independence and BYOK docs, https://docs.factory.com/model-independence/byok
- Factory announcement (free for individuals): https://www.linkedin.com/posts/factory-is-now-free-for-individual-developers-share-7531402782805798913-Ykt-
- Fireworks serverless quickstart: https://docs.fireworks.ai/getting-started/quickstart
- Fireworks pricing: https://docs.fireworks.ai/serverless/pricing
- Fireworks prompt caching: https://docs.fireworks.ai/guides/prompt-caching
- Fireworks model library: https://app.fireworks.ai/models

## License

MIT, see `LICENSE`.
