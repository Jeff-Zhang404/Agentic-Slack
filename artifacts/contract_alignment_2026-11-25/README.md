# Contract Alignment Validation - 2026-11-25

No model calls were made. This checkpoint validates development checks against the written contract; it is not C's independent grading or a new benchmark trial.

| Temporary target | Revised checks | Purpose |
| --- | --- | --- |
| Handwritten temporary contract oracle | 47 passed | Sanity-check the revised development tests; not an Agent-generated implementation or reported model score. |
| Unchanged archived Create Channel Structured candidate | 9 passed, 6 failed | New malformed/non-object JSON cases expose behavior outside the earlier 9-check set. |
| Unchanged archived Post Message Structured candidate | 28 passed, 4 failed | Truthy non-object JSON bodies expose behavior outside the earlier 16-check set. |

All candidate checks were executed in temporary copies. The original candidates, historical logs, and earlier reports remain unchanged. The two legacy rows use new test versions and must not replace the earlier scores or be combined with formal benchmark results.

Full pytest outputs and JUnit reports are retained in the corresponding directories, with frozen check copies in `checks/dev/`. The [summary](summary.json) records counts and zero model calls; the [manifest](manifest.json) identifies the revised check hashes and original run IDs. The temporary handwritten oracle is not a deliverable app and is not included as a candidate.

The [current Specs](../../specs/) now explicitly describe the body-type and whitespace rules already stated in the [Intent Sheet](../../specs/intent_sheet.md). C still needs to provide the fixed independent evaluation suite, including the declared request-time requirement. The [frozen repair demo](../../agent/REPAIR_DEMO.md) continues using its original archived input and check version.
