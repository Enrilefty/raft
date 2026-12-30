# AGENTS.md

Instructions for AI coding agents, and a quick start for people.

A Raft consensus core in pure Python: leader election, log replication, PreVote and leadership transfer.

## Set up and check

```bash
python -m unittest discover -s tests -v
```

There is nothing to install. On Windows two `FileStorage` tests currently fail with `PermissionError` ([#3](https://github.com/Sanjays2402/raft/issues/3)).

## Where things are

- `raft/node.py`: the algorithm itself
- `raft/log.py`: the replicated log
- `raft/rpc.py`: message types
- `raft/storage.py`: term, vote and log on disk
- `raft/transport.py`: in-memory and TCP transports
- `raft/server.py`: the command-line server
- `tests/cluster.py`: helpers for test clusters

## Rules for this project

- Safety comes first. A committed entry must never be lost or replaced, and no server may apply an entry that isn't committed.
- Term, vote and log changes must be saved before a node replies to a message that depends on them.
- For changes to elections or replication, say which rule of the Raft paper you rely on.
- Tests run on a virtual clock through `LocalTransport`. Don't use real sleeps or real time in them.
- No runtime dependencies. Python 3.9 and newer must work.

## Pull requests

- Fix one issue per pull request, and keep the change small.
- Start with a test that fails, then fix the code. The test should pass afterwards.
- Run every check above and say in the pull request what you ran and what happened. If something fails, say so.
- Link the issue, for example `Fixes #1`, and explain in plain words what was wrong and why the change fixes it.
- Don't reformat code you didn't change, add dependencies without a reason, or weaken a test to make it pass.
- Never commit keys, tokens or personal data. Use made-up values in tests.

Good places to start: [issues labelled `agent-friendly`](https://github.com/Sanjays2402/raft/issues?q=is%3Aissue+is%3Aopen+label%3Aagent-friendly). Each one says when the work counts as done.
