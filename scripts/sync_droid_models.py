#!/usr/bin/env python3
"""Sync Fireworks models into Factory Droid's custom model list.

Reads the live model catalog from the Fireworks API, keeps public models that
support tool calling (required for agentic coding), and writes them as
`customModels` entries for ~/.factory/settings.json.

Entries this script manages have ids that start with `custom:fw-`. Re-running
replaces only those entries, so models you added by hand are left alone.

Examples:
  # Preview what would be added (no files change)
  python3 scripts/sync_droid_models.py

  # Merge into ~/.factory/settings.json (backs up the old file first)
  python3 scripts/sync_droid_models.py --write

  # Also add Fast / Flex / Spot / Ultra-fast variants, and skip any model
  # that does not answer a test request right now
  python3 scripts/sync_droid_models.py --include-variants --probe --write

  # Regenerate the example file in this repo
  python3 scripts/sync_droid_models.py --out examples/factory-settings.all.json

Requires FIREWORKS_API_KEY in the environment. Standard library only.
"""

import argparse
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request

BASE_URL = os.environ.get("FIREWORKS_BASE_URL", "https://api.fireworks.ai/inference/v1")
SETTINGS_PATH = os.path.expanduser("~/.factory/settings.json")
ID_PREFIX = "custom:fw-"
PUBLIC_MODELS = "accounts/fireworks/models/"
PUBLIC_ROUTERS = "accounts/fireworks/routers/"
DEFAULT_MAX_OUTPUT = 16384


def api(path, key, body=None, timeout=60):
    req = urllib.request.Request(
        BASE_URL + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST" if body is not None else "GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def probe(model_id, key):
    try:
        api(
            "/chat/completions",
            key,
            {"model": model_id, "messages": [{"role": "user", "content": "hi"}], "max_tokens": 4},
        )
        return True
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError):
        return False


def short_name(model_id):
    return model_id.split("/")[-1]


def select(catalog, include_variants, include_auto):
    picked = []
    for m in catalog:
        mid = m.get("id", "")
        kind = m.get("kind")
        if mid == "auto" and include_auto:
            picked.append(m)
            continue
        if kind != "HF_BASE_MODEL" or not m.get("supports_tools"):
            continue
        if mid.startswith(PUBLIC_MODELS):
            picked.append(m)
        elif include_variants and mid.startswith(PUBLIC_ROUTERS):
            picked.append(m)
        # Anything else (your own fine-tunes, embeddings, other accounts) is skipped.
    return sorted(picked, key=lambda m: m["id"])


def to_entry(m, api_key_value):
    mid = m["id"]
    name = short_name(mid)
    entry = {
        "id": f"{ID_PREFIX}{name}",
        "displayName": f"Fireworks · {name}",
        "model": mid,
        "baseUrl": BASE_URL,
        "apiKey": api_key_value,
        "provider": "generic-chat-completion-api",
        "maxOutputTokens": DEFAULT_MAX_OUTPUT,
    }
    if m.get("context_length"):
        entry["maxContextLimit"] = int(m["context_length"])
    # generic-chat-completion-api defaults noImageSupport to true, so be explicit.
    entry["noImageSupport"] = not bool(m.get("supports_image_input"))
    return entry


def merge(existing, entries):
    kept = [e for e in existing.get("customModels", []) if not str(e.get("id", "")).startswith(ID_PREFIX)]
    # Hand-added entries first so they win on duplicate ids, then managed entries.
    existing["customModels"] = kept + entries
    return existing, len(kept)


def write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write", action="store_true", help=f"merge into {SETTINGS_PATH}")
    p.add_argument("--out", help="write a standalone settings file to this path instead")
    p.add_argument("--include-variants", action="store_true", help="add Fast, Flex, Spot, and Ultra-fast router IDs")
    p.add_argument("--include-auto", action="store_true", help="add Nexus Auto (needs a Nexus key)")
    p.add_argument("--probe", action="store_true", help="skip models that fail a live test request")
    p.add_argument(
        "--inline-key",
        action="store_true",
        help="store the key itself instead of ${FIREWORKS_API_KEY} (for the desktop app, which may not see shell env vars)",
    )
    args = p.parse_args()

    key = os.environ.get("FIREWORKS_API_KEY")
    if not key:
        sys.exit("FIREWORKS_API_KEY is not set. Create one at https://app.fireworks.ai/settings/users/api-keys")
    if args.inline_key and args.out:
        sys.exit("--inline-key cannot be combined with --out; never put a real key in a file you might commit.")

    try:
        catalog = api("/models", key).get("data", [])
    except urllib.error.HTTPError as e:
        sys.exit(f"Could not list models: HTTP {e.code}. Check the key.")
    except (urllib.error.URLError, TimeoutError) as e:
        sys.exit(f"Could not reach {BASE_URL}: {e}. Check your network.")

    models = select(catalog, args.include_variants, args.include_auto)

    if args.probe:
        alive = []
        for m in models:
            if m["id"] == "auto":
                print(f"SKIP  {m['id']} (needs a Nexus key)", file=sys.stderr)
                alive.append(m)
                continue
            ok = probe(m["id"], key)
            print(f"{'PASS' if ok else 'SKIP'}  {m['id']}", file=sys.stderr)
            if ok:
                alive.append(m)
            time.sleep(0.2)
        models = alive

    def key_for(m):
        if m["id"] == "auto":
            if args.inline_key and os.environ.get("NEXUS_API_KEY"):
                return os.environ["NEXUS_API_KEY"]
            return "${NEXUS_API_KEY}"
        return key if args.inline_key else "${FIREWORKS_API_KEY}"

    entries = [to_entry(m, key_for(m)) for m in models]

    if args.out:
        write_json(args.out, {"customModels": entries})
        print(f"Wrote {len(entries)} models to {args.out}")
    elif args.write:
        existing = {}
        if os.path.exists(SETTINGS_PATH):
            backup = f"{SETTINGS_PATH}.bak-{time.strftime('%Y%m%d-%H%M%S')}"
            shutil.copy2(SETTINGS_PATH, backup)
            print(f"Backed up {SETTINGS_PATH} to {backup}")
            with open(SETTINGS_PATH) as f:
                existing = json.load(f)
        else:
            os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
        merged, kept = merge(existing, entries)
        write_json(SETTINGS_PATH, merged)
        print(f"Synced {len(entries)} Fireworks models into {SETTINGS_PATH} (kept {kept} other entries).")
        print("Restart Factory or open /model to see them.")
    else:
        for e in entries:
            ctx = e.get("maxContextLimit", "?")
            print(f"{e['model']:<60} context={ctx}")
        print(f"\n{len(entries)} models. Run with --write to add them to Droid.")


if __name__ == "__main__":
    main()
