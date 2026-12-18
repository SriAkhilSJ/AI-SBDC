# Entities - u7-security-qualification

Grounded in `unit-of-work.md` (U7 packaging), `unit-of-work-story-map.md` (US4.3, US4.6), `stories.md` (AC4.3.1-AC4.3.4, AC4.6.1-AC4.6.3), `requirements.md` (NFR1, NFR5, NFR8), `scope-document.md` (AT-01 through AT-10), `contract-summary.md` (C-22 and the C-01/C-10/C-11/C-12 boundaries), and `functional-design-questions.md` (Q1-Q2 = A). U7 owns no domain entity or database table; its qualification artifacts are evidence/configuration objects consumed by later Build and Test and release review.

```yaml
entities:
  QualificationEvidence:
    owner: U7 u7-security-qualification
    kind: technical
    description: One deterministic evidence record produced by running the U7 qualification suite against the integrated runtime (AT-01 through AT-10 plus security/isolation/restart/deletion checks).
    attributes:
      - name: evidence_id
        type: string
        required: true
        unique: true
        constraints:
          - Stable identifier combining the acceptance/security check name and the qualification test name.
      - name: check_ref
        type: string
        required: true
        constraints:
          - "One of AT-01..AT-10, repository-port isolation, auth negative, validation negative, log redaction, restart/resume, deletion, or static CI/env/secret check."
      - name: test_path
        type: string
        required: true
        constraints:
          - Workspace-relative path under services/research-runtime/tests/qualification/ or .github/workflows/ci.yml.
      - name: result
        type: string
        required: true
        allowed_values: [pass, fail]
        constraints:
          - Pass only when the real assertion ran and exited zero; skips/xfails are not accepted as pass evidence for required behaviour.
      - name: deterministic
        type: boolean
        required: true
        constraints:
          - True only when no provider/web API key, live network, or live Vercel endpoint is used and external boundaries are deterministic doubles.
    constraints:
      - U7 evidence references existing runtime contracts/ports; it never creates a runtime entity, table, API route, or migration.
      - Evidence targets are workspace-relative file paths validated by the traceability sensor.

  CIGateConfig:
    owner: U7 u7-security-qualification
    kind: technical
    description: Versioned GitHub Actions workflow configuration for the always-run required checks.
    attributes:
      - name: workflow_path
        type: string
        required: true
        unique: true
        constraints:
          - .github/workflows/ci.yml
      - name: required_jobs
        type: list
        required: true
        constraints:
          - Exactly [python-runtime, typescript-checks, shell-bundle-budget]; all always run with no path filters and report a pass/fail status.
      - name: secret_policy
        type: string
        required: true
        constraints:
          - No provider/application secrets, no GitHub secrets expressions, no live provider/Vercel tokens; only ephemeral PostgreSQL test credentials and a generated test-only cursor secret.
      - name: quality_thresholds
        type: map
        required: true
        constraints:
          - Python line coverage >=80%; Ruff/Black/mypy strict; changed TS package typecheck/test:coverage/format:check/lint fail closed if missing; u1-shell 150 KB gzip budget enforced by assert-bundle-budget.mjs.
    constraints:
      - Existing live-smoke.yml and live-proof.yml remain untouched and are not called by ci.yml.
      - Thresholds and gates may not be lowered or bypassed to pass a stage.

  EnvironmentTemplate:
    owner: U7 u7-security-qualification
    kind: technical
    description: Non-secret environment variable name/placeholder contract for runtime and existing API deployment.
    attributes:
      - name: template_path
        type: string
        required: true
        constraints:
          - services/research-runtime/.env.example and existing u2-research-api/.env.example.
      - name: names_only
        type: boolean
        required: true
        constraints:
          - True: values are empty placeholders except the reserved literal SBDC_WEB_TRANSPORT=unavailable; no real secret values.
      - name: ignore_rule
        type: string
        required: true
        constraints:
          - services/research-runtime/.gitignore ignores .env, .env.* (except .env.example), .venv/, __pycache__/, coverage/, .coverage; git check-ignore passes.
    constraints:
      - Real credentials remain in host environment/protected secret store only; no .env file or credential file is tracked.
      - U7 verifies names/placeholders statically; it does not provision secrets or change deployment configuration.

contract_extensions: {}

referenced_owned_contracts_consumed:
  - name: C-22 Qualification contract
    owner: U1-U6 each owning Unit
    usage: U7 consumes declared public interfaces/contracts, deterministic doubles, and CI gates without adding a runtime API or shadow contract.
  - name: C-01/S-01/S-02 HTTP/SSE gateway
    owner: U1
    usage: Qualification calls /api/v2 routes through the ASGI test client with bearer capabilities only in Authorization; SSE replay/cursor and safe error envelopes are asserted; no route accepts run IDs in paths.
  - name: C-10 PDF adapter boundary
    owner: U5
    usage: Qualification asserts the four-section V2 payload, eligibility, no V1 template fields, and secret non-exposure via the deterministic renderer double; live Vercel route is owned by U5.
  - name: C-11 ProviderGateway and C-12 ResearchTooling
    owner: U3
    usage: External LLM and public-web boundaries are replaced by deterministic doubles in qualification; unsafe URL schemes/private targets/redirects are blocked before transport.
  - name: C-13 to C-21 repositories and deletion ports
    owner: U1-U5
    usage: Qualification asserts run-scoped repository-port isolation and coordinated deletion through real PostgreSQL without writing cross-Unit tables.
```

## Human-Readable Entity Summary

| Artifact | Owner | Purpose | Key Constraints |
|---|---|---|---|
| `QualificationEvidence` | U7 | Deterministic evidence for AT-01..AT-10, security, isolation, restart, deletion, static CI/env checks | Real assertions only; no keys/network; workspace-relative test targets |
| `CIGateConfig` | U7 | Always-run required CI gates | `python-runtime`, `typescript-checks`, `shell-bundle-budget`; no path filters; no secrets; no threshold weakening |
| `EnvironmentTemplate` | U7 | Non-secret env names/placeholders + ignore hygiene | Names only; `.env` ignored/untracked; no real secret values |

## Key Structural Invariants

- **No product data model:** U7 creates no entity table, migration, API route, or runtime feature; it consumes the declared Unit contracts and deterministic doubles.
- **No shadow contract:** qualification tests exercise the real C-01/C-10/C-11/C-12/C-13..C-21 boundaries; they do not redefine runtime payloads or write cross-Unit tables.
- **Fail-closed evidence:** pass evidence requires an executed assertion; skipped/xfailed tests, weakened thresholds, or live network/key usage are not acceptable substitutes.
- **Packaging reproducibility:** CI applies migrations to fresh ephemeral PostgreSQL and invokes the same pinned tooling used locally; packaging notes keep environment names only.
