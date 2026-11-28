# Zariya–Krubit Moderation Integration Handoff

**Status:** Design handoff for implementation review  
**Audience:** Claude, implementing in the Krubit repository  
**Scope:** Krubit moderation companion upgrades and the governed link between Zariya and Krubit

## Objective

Give Zariya a reliable moderation operations partner without turning Krubit into a second conversational moderator.

Zariya provides context and judgment. Krubit provides durable records, deterministic workflow, action receipts, timers, deduplication, and private moderator notifications. Human administrators remain the decision authority for consequential actions.

Normal Zariya conversation, Discord direct chat, KCTS task execution, and moderation operations remain separate paths.

## Responsibilities

### Zariya

- Observe and interpret Discord context.
- Distinguish evidence, inference, and uncertainty.
- Classify the situation and severity.
- Review the member-facing context and communicate appropriately.
- Recommend a proportional action using the moderation policy.
- Request Krubit operations through the adapter contract.
- Never treat a recommendation as an executed action until Krubit returns a Discord receipt.

### Krubit

- Maintain the authoritative incident ledger.
- Track member history by Discord member ID.
- Store minimal evidence references, not unnecessary personal data or raw private-message content.
- Enforce incident and action deduplication.
- Track approval, appeal, review, expiration, and closure state.
- Execute only pre-authorized Discord actions.
- Record Discord action receipts and failures.
- Run timeout and review timers.
- Send structured private notifications to `#mod-room`.
- Expose admin controls through the existing `/fetch admin` command group.

### Human authority

- Administrator owns final decisions.
- Authorized backup moderators may acknowledge and renew protective restrictions within policy.
- Permanent bans, extended restrictions, appeals, and other sensitive decisions require the appropriate human approval.

## Integration boundary

Use a typed internal Krubit moderation adapter/API. Do not make Zariya type Discord commands into `#mod-room` as the machine-to-machine protocol.

The Discord command surface remains for humans. `#mod-room` remains the human-readable audit, notification, and approval projection. The adapter is the reliable service-to-service path.

```text
Discord event
  -> Zariya moderation skill and judgment
  -> typed Zariya–Krubit adapter request
  -> Krubit ledger / policy / approval state
  -> pre-authorized Discord action, if allowed
  -> Discord receipt
  -> structured adapter response
  -> private #mod-room notification and audit mirror
```

The adapter must not use KCTS task bindings or task authorization. It must not route through normal direct chat.

## Initial capability contract

Names are illustrative and may be refined by Claude, but the behavior is required.

### Read operations

- `get_member_moderation_history(member_id)`
- `get_incident(incident_id)`
- `get_incident_status(incident_id)`
- `get_action_receipt(receipt_id)`
- `get_pending_reviews()`

### Write and workflow operations

- `record_incident(incident_request)`
- `submit_action_recommendation(incident_id, recommendation)`
- `request_human_approval(incident_id, action_request)`
- `execute_approved_action(approval_id)`
- `close_incident(incident_id, decision)`
- `submit_appeal(incident_id, appeal_request)`

Krubit must return structured results with stable identifiers, status, required next step, and receipt state. Responses must distinguish:

- recorded;
- approval required;
- approved;
- rejected;
- executed;
- execution failed;
- duplicate;
- expired;
- closed.

## Minimum incident record

The authoritative record should contain only:

- incident ID;
- Discord member ID;
- occurrence and report timestamps;
- category and severity;
- offense number;
- recommended and executed action;
- action expiration;
- status;
- evidence reference;
- review deadline;
- reviewer and decision;
- appeal status;
- close timestamp.

Do not store names, addresses, emails, personal background, personality judgments, or unnecessary private-message content in the moderation ledger.

## State and safety rules

- Recording an incident and executing an action are separate transitions.
- A recommendation never implies execution.
- Every mutating Discord action requires an idempotency key.
- Duplicate requests return the existing incident/action/receipt rather than performing a second mutation.
- Evidence references must be recorded before destructive cleanup.
- A failed or missing Discord receipt leaves the action unresolved and visible for review.
- Timeout renewals record the reviewer, reason, expiration, and next review time.
- Protective timeouts are temporary containment, not indefinite punishment.
- Overturned or dismissed incidents do not count toward progressive discipline.
- All timestamps are UTC.

## `/fetch admin` surface

Extend the existing Krubit admin command group rather than adding a new top-level moderation command family. New commands should be admin-gated, server-only, and use ephemeral responses where appropriate.

Candidate moderation controls:

- list or inspect open incidents;
- inspect a member’s moderation history;
- view pending approvals and review deadlines;
- approve or reject a recommended action;
- renew or release a protective timeout;
- inspect action receipts and failures;
- close or reopen an incident according to policy;
- review appeals.

The command group is a human control surface. Zariya must use the adapter contract instead.

## `#mod-room` projection

Krubit should post structured, private notifications for standard incidents and severe escalations. Notifications should include incident ID, member ID, category, offense/severity, action, expiration, status, evidence reference, and next required decision.

Notifications are projections of the ledger, not the authoritative record. A message failure must not erase or invalidate the ledger entry.

## Implementation phases

### Phase 1 — shared contract

- Define request/response models and stable status codes.
- Define incident, approval, action, receipt, timer, and appeal states.
- Define idempotency and error behavior.
- Add contract tests before implementation.

### Phase 2 — Krubit moderation core

- Add or extend durable incident storage.
- Implement action/receipt records and deduplication.
- Implement approval and appeal state transitions.
- Implement timeout/review timers.
- Add private `#mod-room` projections.

### Phase 3 — human admin controls

- Add `/fetch admin` moderation commands.
- Enforce administrator/authorized-moderator permissions.
- Keep all responses private or ephemeral.
- Test authorization and state-transition guards.

### Phase 4 — Zariya adapter and skill

- Implement the typed adapter client.
- Add Zariya skill guidance for when and how to call Krubit.
- Ensure Zariya receives structured receipts and pending-approval states.
- Keep machine-to-machine calls out of Discord message parsing.

### Phase 5 — controlled verification

- Test ordinary disagreement and dismissed incidents.
- Test first, second, third, and severe-offense paths.
- Test duplicate incident and duplicate action requests.
- Test failed Discord actions and missing receipts.
- Test timeout expiration, renewal, and early release.
- Test approval, rejection, appeal, and closure.
- Test private `#mod-room` notification failures independently from ledger durability.

## Explicit non-goals

- No `/task` command integration.
- No KCTS task authorization.
- No moderation logic embedded in normal direct chat.
- No Krubit replacement of Zariya’s contextual judgment.
- No autonomous permanent bans.
- No storage of unnecessary personal data or raw private-message content.
- No implementation in KAI-Studio as part of the first Krubit upgrade.

## Claude implementation guidance

Before coding, review this handoff against Krubit’s existing `/fetch admin` commands, storage abstractions, watchdog/incident models, authorization helpers, Discord adapters, and notification paths. Reuse existing durable patterns where they fit.

If an existing Krubit abstraction conflicts with this contract, document the conflict and propose the smallest compatible refinement before implementation. Do not silently merge moderation state into unrelated activity, watchdog, task, or chat state.
