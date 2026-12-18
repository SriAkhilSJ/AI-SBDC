# CI Pipeline Questions — u7-security-qualification / V2

## Q1. [pipeline] Should CI remain three always-run, no-path-filter jobs with fail-closed TS gates?
A. Yes: always-run `python-runtime`, `typescript-checks`, and `shell-bundle-budget`; no path filters; no provider/application secrets; fail closed on missing TS scripts and reconcile package scripts separately. (Recommended)
B. Add path filters to skip jobs.
C. Weaken TS gates to skip missing scripts.
D. Add paid runners or AWS dependencies.

[Answer]: A. Always-run, no-filter, fail-closed CI with honest caveats for missing TS scripts.

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct