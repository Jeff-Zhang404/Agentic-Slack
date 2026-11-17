# Agentic-Slack
Exploring intent-guided AI coding agents for automated software development and benchmarking using Slack-like tasks.

Proposal:
*Intent-Guided Agentic Development for Slack Channel Messaging (some parts refer to Columbia)*

For this project, we plan to build a lightweight agentic system that can capture developer intent and help a coding agent complete software development tasks. We will focus on three specific tasks from a Slack Clone: creating channels, posting messages, and retrieving message history. For each task, we will provide specifications and test cases. We will include situations such as duplicate channel names, invalid channel IDs, and empty messages. We aim to build a “press-play” workflow that allows an existing coding agent to implement these tasks, run automated tests, then record results. To evaluate our system, we will compare two approaches: giving the agent natural-language instructions directly and providing structured specifications with feedback from automated tests. Then we will evaluate their performance by multiple metrics, such as time and passed cases.

## Model and Agent

We use mini-SWE-agent (tested with v2.4.6) and MiniMax M2.5 through Amazon Bedrock in `us-east-2`. Both the natural-language baseline and the structured-specification workflow will use the same agent and model.

## Agent Adapter

`agent/adapter.py` takes a task description, a working directory, and a path for the run log. It starts an interactive mini-SWE-agent run and saves the trajectory as JSON. In our smoke test, the agent changed the requested return value in `toy.py` and saved the trajectory.

## Next Step

We will add `agent/run.py` to run `pytest`, pass failure output back to the agent through the adapter, and rerun the tests after the agent makes a fix.