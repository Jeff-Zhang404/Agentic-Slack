# A · Experiment and results slides

## Slide 1 · Can an explicit contract improve coding-agent output?

**On the slide**

- Two Slack-like API tasks · Create Channel and Post Message
- Same agent, MiniMax M2.5 model, starting code, and per-run budget
- Baseline direct prompt vs. Detailed spec with development checks
- Five attempts in each task-condition cell · 20 total
- Same post-run held-out tests for both conditions

**Speaker notes**

We gave the same coding agent two ways to work on the same backend tasks. The baseline got a direct prompt. The Detailed workflow got an API contract with response codes, validation order, and persistence requirements. Its runner could also return development-test failures for repair. Both conditions started from fresh copies of the same app, with the same time and call limits. We scored the generated code using separate held-out tests.

## Slide 2 · Detailed reached five full passes on each task

**On the slide**

Use the [held-out comparison figure](heldout_comparison.png). It shows each scored run and the mean. The group labels show how many of the five attempts passed every test.

**Speaker notes**

For Create Channel, Baseline passed 34.5% of the checks on average. For Post Message, it passed 26.6%. Every scored Baseline run passed some checks. Detailed passed all 11 Create Channel tests and all 16 Post Message tests on every attempt. One Post Message Baseline attempt timed out. We kept it in the five-attempt full-pass denominator, and the average uses the four scored attempts.

## Slide 3 · Where the contract mattered

**On the slide**

| Case | Expected behavior | Baseline passes | Detailed passes |
| --- | --- | ---: | ---: |
| Create Channel receives a JSON array | HTTP 400, database unchanged | 0/5 | 5/5 |
| Post Message receives malformed JSON for a missing channel | HTTP 404, lookup precedes body validation | 0/4 | 5/5 |

**Speaker notes**

Baseline got some ordinary cases right. For example, all scored Post Message Baseline candidates rejected empty messages and returned 404 for a missing channel with a valid body. The harder cases were about the exact API contract. Every Create Channel Baseline returned FastAPI's default 422 for a JSON array, where we wanted 400. The Detailed candidates followed the rule. This is an observed advantage for the Detailed workflow on two tasks with one model. Our design bundles the spec and development checks, and every Detailed attempt passed on its first development-test round. B's controlled demo shows what happens when a development check actually catches a failure.

## Slide 4 · Future work on specification formats

**On the slide**

- Compare a concise checklist, a detailed API contract, and example-based scenarios.
- Run each format with and without development-test feedback.
- Compare held-out pass rate, model calls, and runtime under the same budgets.

**Speaker notes**

We already have Short and Detailed specs, and this benchmark used Detailed. A next experiment could include Short as a checklist and add an example-based version that expresses the same API requirements as Given–When–Then scenarios. For example, given a missing channel, when a request contains malformed JSON, then the API should still return 404. Hold the model, starting code, and held-out tests fixed. Test both feedback settings for every format so we can estimate the contribution of the spec and of the feedback separately.

## Review before presenting

- Confirm the slide labels distinguish **full passes per attempt** from **mean held-out pass rate**.
- Keep the timeout note visible on the results slide.
- If time permits, add one line showing the [Intent Sheet](../specs/intent_sheet.md) connection between developer intent and the exact validation rule.
- Use the [shared demo guide](../docs/PROJECT_DEMO.md) to hand off from A's result to B's repair demonstration and C's API replay.
