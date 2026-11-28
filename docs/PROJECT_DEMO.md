# Agentic-Slack presentation demonstration

## B · Show the runner repair loop

Start with the [archived repair demonstration](../artifacts/repair_demo_2026-11-24/README.md). It follows a controlled duplicate-channel fault through four verified steps.

| Step | What to show |
| --- | --- |
| Introduce one fault | The scripted candidate returns HTTP 400 for a duplicate channel. The expected response is HTTP 409. |
| Run the development checks | Initial pytest output shows 8 passes and 1 failure. |
| Send the failure to the agent | The runner passes the pytest output to MiniMax. The archived diff shows the agent changing 400 to 409. |
| Retest | The final pytest output shows 9 passes. The proof file records one repair and six model calls. |

The initial fault was scripted. The repair was a live agent edit. The formal batch covered 20 separate attempts and triggered zero automated repairs. See the [formal results](../artifacts/formal/20261128T175509Z-dc1d5b372d2a/RESULTS.md) for the benchmark outcome.

## C · Show the API contract

From the repository root, run the demonstration with the existing virtual environment.

```powershell
& .\agent\.venv\Scripts\python.exe -B .\demo\api_demo.py
```

The script sends FastAPI TestClient requests to the first Detailed candidate for each task. The two archived apps share a fresh temporary SQLite database during the demo. The Create Channel candidate supplies the ID, then the Post Message candidate uses it. The demo works offline.

| Request | Expected result |
| --- | --- |
| Health check | HTTP 200 |
| Create channel `demo` | HTTP 201 with its generated ID |
| Repeat the channel name | HTTP 409 |
| Post a message to the created channel | HTTP 201 with the message and channel IDs |
| Post whitespace-only content to the created channel | HTTP 400 |
| Post malformed JSON to a missing channel | HTTP 404 because channel lookup precedes body validation |
| Inspect the SQLite database | One channel and one message |

C supplied the FastAPI/SQLite Starter and development checks. During generation, development checks can provide feedback to the Detailed workflow. After generation, B's held-out checks score both conditions using the same task-specific cases. The [scoring table](../artifacts/formal/20261128T175509Z-dc1d5b372d2a/run_metrics.csv) joins those scores and the runner logs by `run_id`.

The demonstrated candidates scored [11/11 on Create Channel](../artifacts/formal/20261128T175509Z-dc1d5b372d2a/heldout/20261128T175557Z-b7223124a9b3/pytest.xml) and [16/16 on Post Message](../artifacts/formal/20261128T175509Z-dc1d5b372d2a/heldout/20261128T175658Z-3d0ca337e739/pytest.xml).
