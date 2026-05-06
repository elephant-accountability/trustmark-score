# trustmark-score

Reference scoring service for the [Elephant Accountability Trustmark](https://github.com/elephant-accountability/trustmark).

Takes an EVI audit result and applies the Trustmark gate logic — returns the issued tier (Bronze / Silver / Gold) or null with reasons.

## Status

**Pre-release.** This package is a scaffold; the issuance method raises `NotImplementedError` until the canonical implementation lands. The canonical scorer lives in the Elephant Accountability orchestrator. This repo is the public, pip-installable mirror.

## Install (when released)

```bash
pip install trustmark-score evi
```

## Planned API

```python
from trustmark_score import issue
from evi import audit

evi_result = audit("example.com")
trustmark = issue(evi_result)

print(trustmark.tier)         # "bronze" | "silver" | "gold" | None
print(trustmark.reasons)      # list of gate decisions, including any failures
print(trustmark.badge_url)    # link to the embeddable SVG badge
print(trustmark.verify_url)   # public verification URL
```

## What this package does

Given an `AuditResult` from `evi`, applies the Trustmark v2 gate logic per [`trustmark/spec/trustmark-v2.md`](https://github.com/elephant-accountability/trustmark/blob/main/spec/trustmark-v2.md):

1. **Overall score check** — Bronze ≥50, Silver ≥70, Gold ≥85.
2. **Axis-minimum check** — per-axis floors per tier.
3. **Auto-fail check** — bright-line disqualifiers.

Returns the issued tier and the reasons trail (passed/failed gates).

## What this package does NOT do

- It does not run the EVI scan. That's `evi`. Pass an `AuditResult` from there.
- It does not issue the actual Trustmark cert. Cert issuance is a server-side process at Elephant Accountability that includes signing, manifest generation, and registration of the verification URL. This package returns a self-attested-style result useful for self-audits and CI gating.
- It does not verify externally-displayed Trustmarks. For that, hit the verification URL directly per [`trustmark/spec/verification.md`](https://github.com/elephant-accountability/trustmark/blob/main/spec/verification.md).

## Versioning policy

Tracks the Trustmark spec version:

- `trustmark-score 0.x` → tracks `trustmark-spec v2.x` draft.
- `trustmark-score 1.x` → first stable release after Trustmark v2 ships.
- Material spec changes that affect issued tiers bump the package major version.

## License

MIT.

---

Maintained by [Elephant Accountability](https://eaccountability.org).
