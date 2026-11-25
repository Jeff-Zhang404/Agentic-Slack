# Controlled Repair Demo - 2026-11-24

Run: [20261125T010852Z-adee31ee2f87](20261125T010852Z-adee31ee2f87/). The harness introduces one declared fault in a copy of the archived Create Channel candidate: duplicate names return HTTP 400 instead of 409.

| Step | Verified evidence |
| --- | --- |
| Scripted faulty submission; zero model calls | [Seed fault](20261125T010852Z-adee31ee2f87/seed_fault.diff), [explicit submission record](20261125T010852Z-adee31ee2f87/agent-0.json) |
| Real pytest failure: 1 failed, 8 passed | [First test output](20261125T010852Z-adee31ee2f87/checks-0.txt) |
| Runner sends the failure to MiniMax; model repairs the code | [Real model trajectory](20261125T010852Z-adee31ee2f87/agent-1.json), [implementation diff](20261125T010852Z-adee31ee2f87/changes.diff) |
| Real pytest retest: 9 passed | [Final test output](20261125T010852Z-adee31ee2f87/checks-1.txt) |
| Complete acceptance proof | [proof.json](20261125T010852Z-adee31ee2f87/proof.json), [run log](20261125T010852Z-adee31ee2f87/log.json) |

Elapsed: **24.32 seconds**. Live model calls: **6**. Runner repairs: **1**. Estimated model cost: **USD 0.0066234**. The recorded in-run human interventions are zero; the controlled fault was prepared before execution.

The initial faulty submission is scripted, not a model-generated failure. Only the subsequent repair uses the live model. This demonstrates the existing Runner's failure-feedback-repair-retest path; it is excluded from the Baseline/Structured benchmark. It does not show that the model naturally failed on its first attempt.

Evidence files are byte-for-byte copies, excluding databases and caches. [manifest.json](manifest.json) provides raw-byte checksums. See the [harness guide](../../agent/REPAIR_DEMO.md) for reproduction and the [B progress note](../../progress_checks/2026-11-24_B.md) for the handoff.
