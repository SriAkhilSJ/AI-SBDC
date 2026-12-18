# Scalability Requirements - u7-security-qualification

Grounded in `functional-spec.md` (WF-1, WF-4), `rules.md` (BR8.1, BR8.2, BR8.7), `requirements.md` (NFR4, NFR5, NFR8), and `contract-summary.md` (C-22, one active run). U7 adds no runtime scaling feature, queue, cache, or infrastructure; scalability qualification verifies the existing single-owner single-active-run MVP envelope and bounded qualification workload.

## Requirement Summary

The MVP remains a single-owner, single-active-run Research Desk with no throughput or horizontal-scaling claim. U7 qualification uses bounded deterministic datasets (two sectors for AT-02, two sequential runs plus concurrent create denial for AT-05, bounded 12-source evidence per run) and verifies the existing one-active-run guard. No load benchmarks or production SLOs are claimed.

## Scalability Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR4.30 (cross-ref) | Bounded qualification workload under single-owner envelope | Qualification suite runs a bounded number of runs per test (at most two completed runs per isolation test; one active run globally) and never enables parallel-run features or removes the one-active-run guard; scalability claims remain absent. | AT-05 concurrency admission test (one 201/one 409 and one run row), AT-02 two-sector plan check, bounded source count (12) in AT-01/AT-06, static review of U7 source-manifest scope. |

## Scaling Assumptions and Non-Goals

- U7 consumes the existing U1 single-process runtime and PostgreSQL; no new queue, worker fleet, cache, read replica, or horizontal auto-scaling is added.
- Qualification does not benchmark throughput or concurrency beyond the existing one-active-run contract; no availability/throughput SLA is claimed.
- Long-term multi-user/parallel-run growth remains out of scope for MVP.

## Traceability

- NFR4 -> NFR4.30 (performance row in `performance-requirements.md` covers the bounded deterministic qualification run).
- Existing U1-U6 scalability behavior is verified by AT-05 and owning-Unit tests; U7 adds no scaling requirement.
