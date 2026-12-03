# Security policy

## Supported versions

| Version | Supported |
|---|---|
| 1.x | Yes |

## Reporting a vulnerability

Please do not open a public issue for security problems. Report them privately to
the maintainer at `potenjr4@gmail.com` with:

- a description of the issue and its impact;
- steps to reproduce it;
- the affected version or commit;
- any suggested fix.

You should receive an acknowledgement within 5 working days. Once the issue is
confirmed, a fix and a coordinated disclosure date will be agreed.

## Security controls in this repository

- Dependencies are pinned in `requirements.txt`, `requirements-dev.txt` and
  `pyproject.toml`.
- CI runs `pip-audit` against the runtime requirements on every push.
- CI runs `detect-secrets` against the committed baseline.
- The container runs as a non-root user (UID/GID 999) and has a health check.
- Secrets are read from environment variables and are never committed; `.env`
  files are ignored by Git.
- The API exposes inference only and does not execute user-supplied code.
