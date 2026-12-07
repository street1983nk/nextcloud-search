---
phase: quick-261207-1rk
plan: 01
subsystem: backend/docker
tags: [harp, tunnel, tls, issue-61]
requires: []
provides: ["bounded startup wait for /certs/frp in harp_connect.sh"]
affects: [backend/docker/harp_connect.sh, backend/tests/test_harp_connect_supervisor.py, docs/harp-tunnel.md]
tech-stack:
  added: []
  patterns: ["one mechanism per window: wait before the first frpc start, supervisor loop after it"]
key-files:
  created: []
  modified:
    - backend/docker/harp_connect.sh
    - backend/tests/test_harp_connect_supervisor.py
    - docs/harp-tunnel.md
decisions:
  - "The wait lives in the startup path only; restart_frpc and choose_mode stay single-read (D1)"
  - "wait_for_certs runs before running_fp=$(fingerprint), so the loop does not see a change on its first poll (D2)"
  - "Shipped bound 15 s, injectable through FINDLING_HARP_CERT_WAIT_SECONDS, validated with check_count minimum 0 (D4)"
metrics:
  duration: "ca. 60 min"
  completed: 2026-12-07
---

# Quick 261207-1rk: HaRP connect waits for the client certificates Summary

The startup path of `backend/docker/harp_connect.sh` now looks for `client.crt`,
`client.key` and `ca.crt` in one second steps for up to 15 seconds before
`choose_mode` takes the weaker transport, so the sub-second race of issue #61
(HaRP still placing the files on the very first container start) ends in mutual
TLS instead of a fallback plus a pair of log lines that read like a permission
problem.

## What changed

- `backend/docker/harp_connect.sh`: new knob `FINDLING_HARP_CERT_WAIT_SECONDS`
  (default 15) in the documented block of test knobs, validated with
  `check_count ... 0` and normalised with `$((10#...))`; new function
  `wait_for_certs` below `certs_readable`; one call in the startup path before
  `running_fp=$(fingerprint)`; one comment at the `choose_mode` call inside
  `restart_frpc` stating why that path never waits. `choose_mode` itself is
  untouched, so every string the CI greps for is byte-identical.
- `backend/tests/test_harp_connect_supervisor.py`: needle constant `APPEARED`
  and six cases, five of them under the new section "The bounded wait for the
  certificates at startup (issue #61)" and the bad-value case among the existing
  configuration-error cases.
- `docs/harp-tunnel.md`: one Limits bullet (the 15 s look, the two cases that are
  never delayed, the two log outcomes) and the new cases in the Proof list.

## Counter proof

Unreadability is modelled by the three files being absent, never by `chmod 000`,
because the gates job of python.yml may run as root where mode 000 is still
readable.

Red, against the unchanged script (Linux container, pytest 9.2.0):

```
FAILED test_a_certificate_wait_that_is_not_a_number_is_a_configuration_error
FAILED test_certificates_that_appear_during_the_startup_wait_reach_mutual_tls
2 failed, 4 passed, 32 deselected in 20.10s
```

The counter proof failed on the fallback configuration
(`assert 'transport.tls.certFile' in 'serverAddr = ... transport.tls.enable = true ...'`),
the bad-value case failed on a 15 s process timeout because the unknown variable
was simply ignored, and the four control cases already described today's
behaviour.

Green, with the fix:

```
6 passed, 32 deselected in 9.61s
38 passed in 124.07s   (the whole module, including the supervisor loop cases)
```

## Gates

| Gate | Where | Exit |
|------|-------|------|
| `pytest tests/test_harp_connect_supervisor.py` (38 cases) | Linux container | 0 |
| `bash -n docker/harp_connect.sh` | Linux container | 0 |
| `shellcheck docker/harp_connect.sh docker/init.sh` | Linux container | 0 |
| `uv run ruff check .` | host, backend/ | 0 |
| `uv run ruff format --check .` | host, backend/ | 0 |
| `uv run pytest tests` (whole suite) | host | not run, see below |

WSL carries only the `docker-desktop` distribution on this machine, so the
Linux-only module was driven through a throwaway container
(`python:3.13-slim-bookworm` plus `pytest` and `shellcheck`) with the repository
mounted read only and the test file symlinked, which keeps `SCRIPT` pointing at
the real `backend/docker/harp_connect.sh`.

The whole backend suite was started on the host and was stopped by the session
at 34 percent because the machine was critically low on memory; everything up to
that point passed and nothing failed. It was deliberately not started again. The
full suite is therefore owed to the gates job of python.yml.

## Deviations from Plan

None in substance. One line of the new test code exceeded the 120 character
limit of ruff and was shortened (the needle no longer repeats the
`harp_connect: ` prefix, which the line it matches still carries).

## Commits

- `c94eebbe` fix(261207-1rk): wait for the client certificates at startup
- `b6241f04` docs(261207-1rk): the bounded startup wait in the HaRP page

Both on `fix/261207-harp-cert-race`, nothing pushed, no PR, no GitHub comment.
