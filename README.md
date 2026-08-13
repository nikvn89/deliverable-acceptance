# DeliverableAcceptance

A standalone GenLayer Intelligent Contract for qualitative deliverable acceptance.

## Problem

Traditional smart contracts handle deterministic checks well, but they cannot reliably judge whether a real deliverable satisfies a natural-language specification.

Examples include landing-page acceptance, software feature acceptance, DAO grant milestones, procurement deliverables, agency work, and reports.

## Solution

`DeliverableAcceptance` implements this lifecycle:

```text
OPEN -> SUBMITTED -> SNAPSHOT_COMMITTED -> ACCEPTED / REJECTED
```

The contract deliberately separates evidence review from final adjudication.

### Stage 1 — Consensus-reviewed snapshot

The authorized submitter provides a public Evidence URL. Validators render/fetch the evidence and extract a factual snapshot containing:

- `fetch_status`
- `source_url`
- `summary`
- `observed_facts`
- `limitations`

`prompt_comparative` is used for semantic equivalence over material observable facts. The agreed snapshot is committed on-chain.

### Stage 2 — Adjudication

Validators judge only:

```text
locked specification + committed reviewed snapshot
```

The Evidence URL is not fetched again during adjudication.

Final status is `ACCEPTED` or `REJECTED`, with rationale and failed requirements.

## Why GenLayer

This use case requires subjective interpretation of real-world evidence against natural-language acceptance criteria. A normal smart contract cannot inspect and interpret a public page or report in this way.

## Deterministic logic

The contract handles deterministically:

- immutable specification
- specification hash
- authorized submitter
- exact Evidence URL storage
- one-way state transitions
- fail-closed behavior
- bounded snapshot storage
- final status persistence
- rationale and failed-requirement storage

## Security model

- Specification is immutable after deployment.
- Final adjudication uses the committed snapshot, not a fresh URL fetch.
- Fetch/render failure fails closed.
- `commit_reviewed_snapshot()` and `adjudicate()` are permissionless after valid prior state, improving liveness.
- Snapshot normalization preserves valid JSON and avoids raw-string truncation corruption.

## Final StudioNet deployment

**Final V2**

```text
0xbF615B228cB786eBEf189852e7D5D375e6BdA2Fa
```

Explorer:
https://explorer-studio.genlayer.com/address/0xbF615B228cB786eBEf189852e7D5D375e6BdA2Fa

## Historical negative-case deployment

```text
0x616d352e29a282077bF23625Cd3D2e74B0A62C7B
```

Explorer:
https://explorer-studio.genlayer.com/address/0x616d352e29a282077bF23625Cd3D2e74B0A62C7B

## Test evidence

Positive page:
https://nikvn89.github.io/deliverable-acceptance/

Negative page:
https://nikvn89.github.io/deliverable-acceptance/rejected.html

## Reusability

Possible uses include:

- freelancer milestone acceptance
- DAO grant verification
- software feature acceptance
- procurement review
- agency work acceptance
- research/report acceptance

Payment and escrow logic are intentionally excluded from this standalone primitive and belong in a later full Project.

## Submission summary

`DeliverableAcceptance` is a reusable qualitative acceptance primitive for GenLayer. A creator locks a natural-language specification and an authorized submitter provides public evidence. Validators first build and semantically agree on a factual evidence snapshot, which is committed on-chain. A separate consensus stage then adjudicates the locked specification against that committed snapshot and finalizes `ACCEPTED` or `REJECTED` with rationale. The design separates subjective consensus from deterministic state transitions, fails closed when evidence cannot be inspected, and avoids judging directly from a mutable URL.
