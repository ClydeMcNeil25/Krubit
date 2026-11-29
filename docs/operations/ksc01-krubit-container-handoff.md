# Handoff: Bring Krubit into the `krucial-studios` container on KSC-01

**For:** Gemini (implementer) · **From:** Claude (Krubit session), 2026-11-29
**Host:** KSC-01 (`192.168.1.137`, Ubuntu 24.04, Docker 29, Compose v5)
**Stack:** `/opt/krucial/apps/krucial-studios/` (not a git repo yet)

## Goal

Run Krubit 24/7 **inside** the existing `krucial-studios` container, started by
`entrypoint.sh` like the other services. His database persists at
`/var/lib/krucial/krubit/krubit.db`. Nothing else in the container may change
behaviour.

## Do NOT upgrade the container's Python

This was considered and rejected. Leave the image's Python at 3.12:

- `src/studio/pyproject.toml` (KSHQ-Next) declares `requires-python = ">=3.12,<3.13"`.
- Krubit's pinned dependencies conflict with what the stack already installs in
  the shared environment:

| Package | In the container now | Krubit requires (`uv.lock`) |
|---|---|---|
| `cryptography` | 45.0.7 (stack pins `>=45,<46`) | `==50.0.0` |
| `aiohttp` | 3.14.5 | `==3.14.3` |
| `truststore` | 0.10.5 | `==0.10.4` |

**Design:** the image keeps `python:3.12-slim-bookworm` for everything else.
Krubit gets a **separate Python 3.13 virtualenv at `/opt/krubit-venv`**, built
with `uv` from Krubit's own `pyproject.toml` and `uv.lock`. He never imports the
stack's packages, and the stack never imports his.

## Safety conditions (all must hold)

1. **Only one Krubit at a time.** Krubit currently runs on the Windows workstation
   (`scripts/run_krubit.py` supervising `python -m krubit run`). Two copies with
   the same bot token fight over the Discord gateway session. Stop the workstation
   copy first: the supervisor, then its child process. Confirm no `krubit`
   process remains **before** the container starts him.
2. **Back up before editing**, following the existing pattern: `Dockerfile`,
   `docker-compose.yml` and `entrypoint.sh` each get a
   `.bak_<YYYYMMDD_HHMMSS>` copy.
3. **No secrets in git, logs or chat.** `config/krucial/krubit.env` holds the bot
   token and secrets. Create it with mode `0600`. Never `cat` it, and never echo
   its values.
4. **Least privilege.** Krubit's process must **not** inherit the container's
   compose `env_file` values (`kai-models.env`, `kai-channel-common.env`). Those
   carry `KAI_RUNTIME_API_TOKEN` and other credentials he doesn't need. Start him
   under `env -i`, with only his own env file (see the entrypoint block below).
5. **Clean `PYTHONPATH`.** `entrypoint.sh` exports a 3.12 `PYTHONPATH`
   (kai-models, kai-channels, studio). Krubit's process sets
   `PYTHONPATH=/app/krubit/src` and nothing else.
6. **The existing services stay healthy:** the Runtime API (`:8000`), the KSHQ
   suite (`:8080`), the KCC gateway (`:8083`), every Discord persona, Alexis and
   the Mattermost bridge. See the verification steps.

## Steps

### 0. Get Krubit's code onto KSC-01

**Prerequisite:** PR ClydeMcNeil25/Krubit#1 is merged. It carries the glyph voice,
this handoff, and the KAI Model patch used in step 0b.

You do **not** need ClydeMcNeil25/KAI_System#8 or #9 merged for KSC-01. The patch
in step 0b already contains #8's package and the guard from #9. Those two PRs
bring the KAI-System repo up to date, and their merge order doesn't affect this
handoff.

Clone Krubit `main` (after #1 is merged) to
`/opt/krucial/apps/krucial-studios/src/krubit/`, matching how `src/kai-models`
and `src/studio` are laid out. Use `git clone`, so it can be updated later.
Required files: `pyproject.toml`, `uv.lock`, `src/krubit/`, and
`docs/operations/ksc01-krubit-standard-build/`.

### 0a. Separate, urgent fix first: lock the Runtime API's memory routes

This one is not Krubit's change, but do it first. KSC-01's
`src/kai-models/runtime/api.py` serves `POST /v1/memory/record`, `/recall`,
`/correct` and `/share` **without the bearer-token check**.
`_is_protected_route()` doesn't list them, so anyone who can reach port 8000 can
read or write any KAI Model's memory.

1. Back up `runtime/api.py` (`.bak_<timestamp>`).
2. Find every caller of these routes: `grep -rn "/v1/memory/" /opt/krucial/apps/krucial-studios/src`
   (the Mattermost bridge, KCW and Studio, for example). Each caller must send
   `Authorization: Bearer $KAI_RUNTIME_API_TOKEN`. If a caller doesn't, **stop and
   report**: protecting the routes would break it.
3. In `_is_protected_route()`, add this before its final `return`:
   ```python
   if request.method == "POST" and request.url.path.startswith("/v1/memory/"):
       return True
   ```
4. Check which address the API listens on (`ss -ltnp | grep 8000` on the host and
   inside the container), and report it.
5. After the restart in step 7: an unauthenticated
   `curl -s -o /dev/null -w '%{http_code}' -X POST http://127.0.0.1:8000/v1/memory/recall -H 'Content-Type: application/json' -d '{"employee_id":"zariya_kessari"}'`
   must return `401`. The same call with the bearer token must still work.

Background is in KAI_System PR #9, in
`docs/operations/2026-11-29-ksc01-kai-system-drift-report.md` ("Security-relevant drift").

### 0b. Make Krubit a KAI Model in `src/kai-models` (standard build, Service Agent)

Krubit has two halves:
- His **runtime** (step 0) is his body.
- His **KAI Model package** is his identity: the template plus only the Service
  Agent (`agent`) capability, on the same standard build as the other 23 models,
  but **never chattable**.

On KSC-01, KAI-System is the hand-copied `src/kai-models`. It has drifted from
the KAI-System repo, so **don't** re-sync the whole folder. Apply the one patch
that was built and tested against this copy:

`src/krubit/docs/operations/ksc01-krubit-standard-build/krubit-standard-build.patch`

Follow that folder's `README.md`. In short:

```bash
cd /opt/krucial/apps/krucial-studios/src/kai-models
TS=$(date +%Y%m%d_%H%M%S)
cp -a runtime/api.py runtime/api.py.bak_$TS        # 0a may have changed it already; back up again
cp -a scripts/standardize_and_verify_models.py scripts/standardize_and_verify_models.py.bak_$TS
cp -a registry/agent_registry.json registry/agent_registry.json.bak_$TS
git apply --check ../krubit/docs/operations/ksc01-krubit-standard-build/krubit-standard-build.patch
git apply ../krubit/docs/operations/ksc01-krubit-standard-build/krubit-standard-build.patch
```

`git apply` works here even though this folder is not a git checkout. Four `new blank line at EOF` whitespace warnings are expected and harmless.

- **If `--check` fails,** a file the patch touches changed after the snapshot
  (2026-11-29). **Stop and report.** Don't force the patch or hand-merge it.
- **Step 0a and the patch:** 0a edits `_is_protected_route()` and the patch edits
  `_discover_deployable_employees()`. These are far apart in `api.py`, so applying
  0a first doesn't affect the patch.

The patch does three things:

- **It adds Krubit's package, `ai/krubit/`.** This is KAI_System#8's package,
  upgraded to the standard build:
  - the shared-runtime `agent_llm.py`;
  - the standard local Qwen settings in `model_runtime_config.json`;
  - a local-only model stack;
  - read-only tools, with messaging and web denied;
  - the no-punishment boundary and the Zariya handoff docs.
- **It adds his registry entry** to `registry/agent_registry.json` and
  `EMPLOYEE_MODEL_STACKS.md`. Leave `default_agent` unchanged.
- **It keeps Service Agents out of chat.**
  - `runtime/api.py` `_discover_deployable_employees()` skips packages whose
    capabilities are exactly `["agent"]`. It also skips packages whose capabilities
    file is missing or broken.
  - `scripts/standardize_and_verify_models.py` skips them in `--live-test`. It also
    fixes the script's audit, which wrongly flagged every shared-runtime model.

Check right after applying, before the rebuild:

```bash
docker exec -w /app/kai-models krucial-studios python -c "from runtime.api import _discover_deployable_employees as d; print(sorted(d()))"
```

The set must be today's set with no `krubit`: 23 names.

```bash
docker exec -w /app/kai-models krucial-studios python scripts/standardize_and_verify_models.py --check
```

This must list `krubit` as `STD ... OK`. The only expected drift is
`crystal_nelson  backend_preference!=local_preferred`, which existed before.

If the loader has no Service Agent support, **stop and report**, and don't patch
the loader by hand. The sign is that verification 10 errors, or
`orchestrator/agent_loader.py` lacks the `("agent",) -> "service_agent"` mapping.
It was present in the snapshot.

What this does and doesn't do:
- It makes Krubit a KAI Model: a Service Agent on the standard build.
- It does **not** run him. The runtime from step 0 does that.
- It does **not** make him chat. The guard keeps him off the Runtime API's chat
  and model-stack routes, and he has no `channels/discord.json`.
  - Also check that no `config/krucial/kai-discord-krubit.env` exists. If one did,
    the Discord fleet loop would try to start him as a conversational persona.
- **Expected:** the nightly `orchestrator/dream_cycle.py` will include Krubit. He
  has no chat history, so it should do almost nothing.

### 1. Dockerfile: add uv and Krubit's 3.13 venv (append; don't change the base)

```dockerfile
# --- Krubit: isolated Python 3.13 environment (do not touch the 3.12 stack) ---
# Pin a specific uv release tag; never use :latest.
COPY --from=ghcr.io/astral-sh/uv:<PINNED_UV_VERSION> /uv /usr/local/bin/uv
ENV UV_PYTHON_INSTALL_DIR=/opt/uv-python
COPY src/krubit/pyproject.toml src/krubit/uv.lock /tmp/krubit/
RUN uv python install 3.13 \
 && cd /tmp/krubit \
 && UV_PROJECT_ENVIRONMENT=/opt/krubit-venv \
    uv sync --frozen --no-dev --no-install-project --python 3.13 \
 && rm -rf /tmp/krubit /root/.cache/uv
```

The venv holds only Krubit's locked dependencies. His source comes in through the
volume mount in step 2, so code updates don't need a rebuild; only dependency
changes do.

### 2. docker-compose.yml: add a mount and a hosts entry

Under `services.krucial-studios`:

```yaml
    volumes:
      # ...existing mounts unchanged...
      - ./src/krubit:/app/krubit
    extra_hosts:
      - "krubit:127.0.0.1"
```

`krubit:127.0.0.1` lets KAI Studio, which runs in the same container, reach
Krubit's moderation adapter at `http://krubit:18110`. Studio's production URL
rule accepts plain `http` only when the hostname is exactly `krubit`, and binding
to `127.0.0.1` keeps the adapter off the LAN, so no firewall change is needed.
Port 18110 is free on KSC-01 today; ports 18101–18106 are taken. Check again with
`ss -ltn`.

### 3. config/krucial/krubit.env (new file, 0600)

Use `deploy/gx10/env/kai-service-agent-krubit.env.example` from
ClydeMcNeil25/KAI_System#8 as the template. It lists all 33 settings Krubit
reads. Copy the values from the workstation's master `.env`. KSC-01-specific
values:

```dotenv
KRUBIT_CALLBACK_BIND_HOST=127.0.0.1
KRUBIT_CALLBACK_PORT=18110
# Krubit requires an https-shaped value whenever the callback server is on. The
# moderation adapter itself is served over plain HTTP on 127.0.0.1. A stand-in
# is fine while creator-signal OAuth (Meta/TikTok) is off.
KRUBIT_CALLBACK_PUBLIC_BASE_URL=https://krubit.invalid
KRUBIT_MODERATION_ADAPTER_SECRET=<same value as KAI Studio's secret, below>
```

Do **not** set `KRUBIT_DATABASE_PATH` here; the entrypoint sets it. Do **not**
set `PORT`; that is the old Railway liveness server.

### 4. KAI Studio side (same container)

KAI Studio needs `KSHQ_KRUBIT_MODERATION_BASE_URL=http://krubit:18110` (no
trailing slash) and `KSHQ_KRUBIT_MODERATION_ADAPTER_SECRET=<the same secret>`.
Studio reads its environment from the compose `env_file`s, so add these two to
`config/krucial/kai-models.env`. Studio builds its Krubit client only when the
URL, the secret and the `zariya_kessari` employee config are all present.

### 5. entrypoint.sh: start Krubit (insert after the Discord bot fleet, before the Mattermost bridge)

```bash
# Krubit — KAI Service Agent (isolated Python 3.13 venv, clean environment)
if [ -x /opt/krubit-venv/bin/python ] && [ -f /etc/krucial/krubit.env ]; then
    echo " -> Starting Krubit (Service Agent)..."
    mkdir -p /var/lib/krucial/krubit
    (
        while true; do
            env -i \
                PATH=/opt/krubit-venv/bin:/usr/local/bin:/usr/bin:/bin \
                HOME=/var/lib/krucial/krubit \
                PYTHONPATH=/app/krubit/src \
                PYTHONUNBUFFERED=1 \
                KRUBIT_DATABASE_PATH=/var/lib/krucial/krubit/krubit.db \
                bash -c 'set -a; . /etc/krucial/krubit.env; set +a; exec /opt/krubit-venv/bin/python -m krubit run' \
                >> /var/log/krucial/krubit.log 2>&1 || true
            sleep 5
        done
    ) &
    PIDS+=($!)
fi
```

Also add `/var/log/krucial/krubit.log` to the final `tail -F` line.

### 6. Database cutover (workstation → KSC-01)

1. With the workstation Krubit **stopped** (condition 1), copy the file named by
   `KRUBIT_DATABASE_PATH` in the workstation's master `.env` (default
   `data/krubit.db`). Copy any `krubit.db-wal` / `krubit.db-shm` beside it too.
   Use `scp` over Tailscale to `~` on KSC-01.
2. `install -m 0640` it to `/var/lib/krucial/krubit/krubit.db`.
3. Keep the workstation copy for rollback (about 2 weeks). Delete the copy in
   `~` once Krubit has been verified on KSC-01.

### 7. Rebuild and restart

```bash
cd /opt/krucial/apps/krucial-studios
docker compose build krucial-studios
docker compose up -d krucial-studios
```

The restart briefly takes down every service in the container, which is
expected for this stack. Do it in a quiet window.

## Verification (report each result)

1. `docker exec krucial-studios /opt/krubit-venv/bin/python --version` → `Python 3.13.x`
2. `docker exec krucial-studios python --version` → still `Python 3.12.x`
3. `docker exec krucial-studios python -c "import cryptography; print(cryptography.__version__)"` → still `45.x`
4. Read-only config check, which parses all settings and never touches the DB or Discord:
   `docker exec krucial-studios env -i PYTHONPATH=/app/krubit/src bash -c 'set -a; . /etc/krucial/krubit.env; exec /opt/krubit-venv/bin/python -m krubit install-url'`
   → prints an install URL, with no `SettingsError`
5. `/var/log/krucial/krubit.log` shows a Discord gateway login and no traceback.
   The `Message Content` privileged-intent warning is expected and non-fatal.
6. Adapter reachable: `docker exec krucial-studios curl -s -o /dev/null -w '%{http_code}' -X POST http://krubit:18110/moderation/adapter -H 'Content-Type: application/json' -d '{}'`
   → `403`, meaning the route is up and unsigned calls are rejected. `404` means
   the route isn't registered, so check the three callback/secret settings.
7. Krubit's process doesn't hold the runtime token:
   `docker exec krucial-studios sh -c 'tr "\0" "\n" < /proc/$(pgrep -f "krubit run" | head -1)/environ | grep -c KAI_RUNTIME_API_TOKEN'` → `0`
8. Existing services are unchanged: `curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $KAI_RUNTIME_API_TOKEN" http://127.0.0.1:8000/health/ready` → `200`. Ports 8080 and 8083 respond. Every `discord-*.log`, `discord-alexis.log` and `mattermost-bridge.log` shows a fresh, healthy start.
9. In Krucial Town: `/fetch status` returns a card whose author line is a glyph line, which confirms the glyph voice is live.
10. KAI Models knows Krubit as a Service Agent: `docker exec -w /app/kai-models krucial-studios python -c "from orchestrator.agent_loader import get_registry_entry as g; print(g('krubit'))"` prints his entry with no error.
11. He can't be chatted with.
    - `curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $KAI_RUNTIME_API_TOKEN" http://127.0.0.1:8000/v1/model-stacks/krubit` → `404`.
    - A full chat request to `/v1/employee-chat/krubit` also returns `404`. Use the exact body in `ksc01-krubit-standard-build/README.md`; a `422` means the body is wrong, not the guard.
    - Spot-check one real employee, for example `/v1/model-stacks/zariya_kessari` → `200`, to prove the guard didn't block everyone.
12. Standard build: inside the container, `python scripts/standardize_and_verify_models.py --check --live-test` (in `/app/kai-models`).
    - It must show `SKIP krubit ... Service Agent (not chattable)`.
    - It must live-test the other 23 models.
    - It must show no new drift.
13. Memory routes are locked, per step 0a.5: `401` without the token.

## Rollback

1. Restore the three `.bak_*` files and run `docker compose up -d --build krucial-studios`.
   - To also undo step 0b, run this in `src/kai-models` **before** restarting:
     `git apply -R ../krubit/docs/operations/ksc01-krubit-standard-build/krubit-standard-build.patch`.
     It removes `ai/krubit/` and reverts the guard and the script. The `.bak_*`
     copies are the fallback if it fails.
   - Keep step 0a (the memory-route lock) even if you roll back Krubit.
2. Confirm that no Krubit runs in the container (`pgrep -f "krubit run"` inside it is empty).
   **Then** restart `scripts/run_krubit.py` on the workstation with the retained DB.
3. Any rows Krubit wrote on KSC-01 are lost unless you copy
   `/var/lib/krucial/krubit/krubit.db` back first, with both sides stopped.

## Out of scope (follow-ups)

- Turning `/opt/krucial/apps/krucial-studios` into the **Krucial Studios git
  repo**. When that happens: `.gitignore` all of `config/krucial/` (replace it
  with `*.env.example` templates), and decide how `src/kai-models`, `src/studio`
  and `src/krubit` are brought in (submodules, a pinned-commit sync, or
  directories in one repo).
- Reconcile the drift between `src/kai-models` and the KAI-System repo. The
  Service Agent guard is already upstreamed, as opt-in discovery, in
  ClydeMcNeil25/KAI_System#9. That PR's drift report lists the KSC-01-only
  changes and 13 owner questions. Several of them loosen security gates, so don't
  copy them into the repo unreviewed.
- **Rule for Gemini:** every change made directly in `src/kai-models` widens that
  drift. Note each one, for example in `src/kai-models/DEVLOG.md`, until the
  Krucial Studios repo exists.
- KAI_System#8's `kai-service-agent@.service` systemd unit is the plan for
  non-Docker hosts. On KSC-01 this container approach replaces it.
- Retiring Krubit's `.github/workflows/krubit-health-check.yml`, which polls
  Railway and cannot see KSC-01.
