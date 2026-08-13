# DeliverableAcceptance — Testing Guide

## Final contract

```text
0xbF615B228cB786eBEf189852e7D5D375e6BdA2Fa
```

Explorer:
https://explorer-studio.genlayer.com/address/0xbF615B228cB786eBEf189852e7D5D375e6BdA2Fa

## Constructor used for final smoke test

**title**
```text
Landing Page Acceptance Final
```

**specification**
```text
The submitted public landing page must: 1. display a visible project title; 2. include a visible Pricing section; 3. include a visible wallet-connect button or control; 4. include a visible link to documentation or README.
```

**authorized_submitter**
```text
0xE7241B8b44e3f8a0FcCdff6f4b76380d152F2A61
```

## Positive test

Evidence:
```text
https://nikvn89.github.io/deliverable-acceptance/
```

1. Authorized submitter calls `submit_deliverable(url)`.
2. Expected: `get_status() -> SUBMITTED`.
3. Call `commit_reviewed_snapshot()`.
4. Expected: `get_status() -> SNAPSHOT_COMMITTED`.
5. Inspect `get_reviewed_snapshot()` and confirm `fetch_status: OK` plus the required visible facts.
6. Call `adjudicate()`.
7. Expected: `get_status() -> ACCEPTED` and `get_failed_requirements() -> ""`.

Final V2 rationale observed:

> The committed snapshot supports all required visible elements: a project title ("Deliverable Acceptance Test"), a visible Pricing section, a visible "Connect Wallet" control, and a visible link-like "View README / Documentation" entry. The noted limitations concern functionality/destination, which are not required by the locked specification.

## Negative test

Historical deployment:
```text
0x616d352e29a282077bF23625Cd3D2e74B0A62C7B
```

Evidence:
```text
https://nikvn89.github.io/deliverable-acceptance/rejected.html
```

The page intentionally omits the Pricing section.

The reviewed snapshot correctly recorded:

```text
No visible section labeled "Pricing" appears in the provided rendered evidence.
```

This demonstrates that Stage 1 does not invent missing evidence.

## State machine

```text
OPEN
  -> submit_deliverable()
SUBMITTED
  -> commit_reviewed_snapshot()
SNAPSHOT_COMMITTED
  -> adjudicate()
ACCEPTED / REJECTED
```

The adjudication stage does not fetch the Evidence URL again. It uses only the immutable specification and the snapshot already committed on-chain.
