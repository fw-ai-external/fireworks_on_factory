# Demo task: prove the loop works

Paste the prompt below into droid after connecting Fireworks. It exercises the full agentic loop with no external dependencies: the model plans, writes files, runs tests, and reports results.

## Prompt

> Build a small Python CLI called `fwinfo` in this folder. It calls the Fireworks chat completions API and prints a one-line summary of the response.
>
> Requirements:
> - `fwinfo.py`, standard library only.
> - Reads the API key from `FIREWORKS_API_KEY` and the model from `--model`, defaulting to `accounts/fireworks/models/glm-5p3-flash`.
> - Sends the prompt from `--prompt` to `POST https://api.fireworks.ai/inference/v1/chat/completions`.
> - Prints the model reply, token usage, and wall-clock latency.
> - Handles a non-200 response by printing the status and the API error, then exiting non-zero.
> - `test_fwinfo.py` using `unittest`, with a fake HTTP layer so the tests do not need a key or network.
> - A short `README.md` with usage examples.
>
> Run `python3 -m unittest -v` and `python3 fwinfo.py --prompt "Say hi in five words"` before reporting back.

## What this proves

- droid can plan and write multiple files with the Fireworks model.
- droid can run commands and tests, which needs working tool calling.
- A real (tiny) billable request succeeds end to end.

If the tests pass and `fwinfo.py` prints a Fireworks reply, the setup is good. Delete the generated files or keep them as a starting point.
