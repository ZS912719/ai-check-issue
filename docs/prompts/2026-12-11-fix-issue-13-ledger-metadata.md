# Issue #13: fail closed on ambiguous budget metadata

## Reproducible request

Fix the newly reported F-040-002 budget-accounting defect. Use existing Issue #13, assigned to ZS912719. Missing run timestamps and ambiguous review execution metadata must not silently exclude potentially billed reviews. Preserve the F-040-001 pagination fix, legitimate non-billed exclusions, current-run exclusion, and ordinary queued/skipped job behavior. Run offline tests only. Submit the changes directly to main, push them, and close Issue #13 and milestone v0.4.0 only after acceptance passes.

## Implementation and verification

Validate positive integer run/job IDs, non-empty job names, timezone-aware timestamps, recognized review execution states, and consistent conclusions. Convert valid timestamps to UTC before day comparison. Raise BudgetLedgerError on ambiguous accounting metadata so the existing review admission handler stops before calling the provider.

Add regression tests for missing/invalid run dates and IDs, missing/invalid job identity/state/start metadata, and conflicting state/conclusion. Assert budget_exhausted, zero calls_made, and zero provider invocations for malformed fixtures. Add positive controls for valid queued, waiting, pending, requested, skipped, in-progress, completed, and UTC-boundary records. Retain all prior billing/pagination fixtures.

Run `python -m unittest discover -s tests -v`, `.local/verify-v0.4.0.py` (the existing local packaging checker), and `git diff --check`. Record actual results in AI_LOG.md and the acceptance report. Offline fixtures do not establish live API anomaly behavior, provider billing, or deployed GitHub Actions operation. No release tag or GitHub Release is requested.
