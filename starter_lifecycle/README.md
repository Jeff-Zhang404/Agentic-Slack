# Integrated task Starter

This directory is the shared starting point for both workflows of the
integrated lifecycle task. Start it from the copied workspace with
`python -m uvicorn main:app`. Use `SLACK_DB_PATH` to pick an isolated SQLite
file. Both tables are initialized at startup. Health is available and each of
the five task routes returns a placeholder 501 until implemented.
