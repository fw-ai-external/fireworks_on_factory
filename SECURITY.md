# Security policy

## Reporting a problem

Open a private security advisory through GitHub's **Security** tab, or email the repository owner. Please do not open a public issue for a leaked key or an exploit.

## Keys

This repository never needs your API key committed. Use a local `.env` file, which is gitignored, or the `${VAR_NAME}` form in `~/.factory/settings.json`.

If a key leaks:

1. Revoke it at https://app.fireworks.ai/settings/users/api-keys (or https://nexus.fireworks.ai/settings/api-keys for Nexus keys).
2. Create a replacement.
3. If it was committed, rewrite history before pushing again and rotate anything else that key could reach.

## Scope

The scripts in this repository send your key only to `https://api.fireworks.ai`. They do not phone home anywhere else. Review them before running if you want to confirm.
