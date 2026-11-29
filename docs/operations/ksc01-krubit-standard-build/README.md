# Krubit on the KAI Model standard build (KSC-01 patch)

`krubit-standard-build.patch` adds Krubit to the hand-copied KAI-System in the
Krucial Studios container on KSC-01 as a **Service Agent KAI Model**:

- the same template and standard build as the other 23 models;
- only the `agent` capability package;
- **never chattable**.

It replaces the hand-patch of the Service Agent guard described in
`../ksc01-krubit-container-handoff.md`.

- **Target:** `/opt/krucial/apps/krucial-studios/src/kai-models/`
- **Built against:** a read-only snapshot of that folder taken on 2026-11-29 (about 11:15 server time).
- **Krubit's package comes from:** ClydeMcNeil25/KAI_System PR #8 (`claude/krubit-service-agent`).
- **Tested:** I applied the patch to that snapshot and ran the KAI-System test suite on the tree before and after.
  - The unpatched tree already fails 442 tests, from KSC-01's own drift; see the drift report.
  - The patched tree fails the **same 442 tests, with none added or fixed**, and its 18 new tests pass.
  - Before writing this, I checked live KSC-01 (read-only): the 8 shared files it touches are unchanged since the snapshot, and none of the new files exist yet.

## What the patch changes

**Krubit's package, `ai/krubit/` (new).** It is #8's package, upgraded to the standard build:
- `runtime/agent_llm.py` is the same shared-runtime layer (Workstream M, `orchestrator/unified_agent_runtime.py`) the other 19 standard-build models use. It replaces #8's older per-model runtime.
- `config/model_runtime_config.json` uses the standard local settings: LM Studio at `http://192.168.1.100:8888/v1`, `qwen3.8-27b-sglang` for every lane, `local_preferred`.
- `model-stack/stack.yaml` stays local-only Qwen, as decided for #8.
- `config/tools_config.json` stays read-only, with messaging and web denied. Through the standard build, Krubit also gains the read-only `fs_find` and `fs_view` file tools.

**Shared files.**

| File | Change |
|---|---|
| `runtime/api.py` | `_discover_deployable_employees()` skips Service Agents (capabilities exactly `["agent"]`). It also skips packages whose capabilities file is missing, unreadable, malformed or empty. Krubit therefore never becomes a `/v1/employee-chat/` target. Every other model stays chattable as today. |
| `scripts/standardize_and_verify_models.py` | `--live-test` skips Service Agents; the build audit still covers them. **It also fixes an existing bug**, described below. |
| `registry/agent_registry.json`, `EMPLOYEE_MODEL_STACKS.md` | Krubit entries, from #8. |
| `docs/architecture/service-agent-archetype.md` | From #8. |
| `tests/test_ksc01_service_agent_guard.py` (new), `tests/test_krubit_service_agent.py` (from #8) | New tests. |
| 4 existing package-count tests | Updated for 24 models, from #8. |

**The standardize-script bug.** The audit searched for `def generate_agent_reply`. The standard-build models export it as `generate_agent_reply = _RUNTIME.generate_agent_reply`, so all 19 showed as drifted. Worse, `--fix` appended a last-resort stub to their runtime files that calls `render_agent_response`, which those files don't define. The audit now accepts the shared-runtime binding. With the patch, `--check` reports 23 of 24 models as standard. The one left is `crystal_nelson`, flagged `backend_preference!=local_preferred`, which already drifted on KSC-01 before this patch.

## Apply it (on KSC-01)

```bash
cd /opt/krucial/apps/krucial-studios/src/kai-models
cp -a runtime/api.py runtime/api.py.bak_pre_krubit
cp -a scripts/standardize_and_verify_models.py scripts/standardize_and_verify_models.py.bak_pre_krubit
git apply --check /path/to/krubit-standard-build.patch   # must print nothing
git apply /path/to/krubit-standard-build.patch
```

`git apply` works here even though the folder is not a git checkout. Four `new blank line at EOF` whitespace warnings are expected and harmless. If `--check` fails, someone changed one of these files on KSC-01 after the snapshot. Don't force the patch: re-diff against the live file, or ask for a fresh patch.

Then restart the KAI runtime API inside the `krucial-studios` container. The deployable roster is computed once, at import time.

## Verify

```bash
# 1. Krubit passes the standard build audit; only crystal_nelson's existing drift shows
python3 scripts/standardize_and_verify_models.py --check

# 2. Live chat: 23 models tested, Krubit listed as "SKIP ... Service Agent"
python3 scripts/standardize_and_verify_models.py --check --live-test   # inside the container

# 3. Krubit is not a chat target: expect 404 (a 422 means the body is wrong, not the guard)
curl -s -o /dev/null -w '%{http_code}\n' -X POST \
  -H "Authorization: Bearer $KAI_RUNTIME_API_TOKEN" -H 'Content-Type: application/json' \
  -d '{"employee_id":"krubit","channel_type":"dm","channel_id":"std-verify","guild_id":null,"message_id":"std-verify-krubit","author_id":"std_verify","author_display_name":"Mal","content":"hi","conversation_key":"dm:std-verify:krubit","reply_mode":"normal"}' \
  http://127.0.0.1:8000/v1/employee-chat/krubit
```

Checked locally against the patched tree: that request returns 404. `GET /v1/model-stacks/krubit` also returns 404, because the same roster gates it.

## Not in this patch

- **Unauthenticated memory routes.** `/v1/memory/*` on KSC-01 still has no bearer-token check. See the drift report, KAI_System PR #9: `docs/operations/2026-11-29-ksc01-kai-system-drift-report.md`.
- **`orchestrator/dream_cycle.py`.** Its `discover_agents()` will include Krubit in the nightly memory cycle. Krubit has no chat history, so it should be a near no-op. I left it in, since the cycle is one of the standard upgrades. Exclude him there too if you'd rather.
- **#8's gx10 systemd and deploy templates.** Not included: Krubit runs in the Krucial Studios container on KSC-01, not as a systemd unit.
- **The Krubit repo's own service** (moderation adapter, watchdog and so on). It still runs as its own process; this patch only registers and builds his KAI Model package.
