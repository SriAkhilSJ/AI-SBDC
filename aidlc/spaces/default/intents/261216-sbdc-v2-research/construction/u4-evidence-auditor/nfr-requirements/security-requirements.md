# Security Requirements — u4-evidence-auditor

Grounded in `functional-spec.md`, `rules.md` (BR1.1–BR3.3), `requirements.md` (FR8–FR10, FR19, FR20, NFR1, NFR7), `contract-summary.md` (C-05, C-07, C-08, C-16, C-20), and answered `nfr-requirements-questions.md` (Q1–Q2 = A).

## Security Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR1.18 | Evidence provenance and claim-integrity validation at the audit boundary | Every linked evidence record used by a claim must be a same-run record with valid http/https URL + host, non-empty dedup/independence keys, and no `provenance_failure` metadata; missing/foreign/non-traceable linked evidence is a critical `provenance_failure` finding. Verified claims require >=1 independent support and zero contradictions and persisted `verification_status=verified`; inconsistent or unsupported claims are critical findings and are never reported verified. Only distinct valid-provenance dedup keys count toward the 10-source criterion. U4 reads only via U3 ports and writes only U4 tables; cross-run isolation is enforced by run-scoped queries and ports. | Unit/BDD tests for missing/invalid/provenance-failed evidence, corroborating-copy support, conflicting verified/classified claims, verification_status mismatch, untraceable/duplicate source counting, run-scoped reads/deletion isolation; code review confirms no cross-Unit SQL writes. |
| NFR1.19 | Safe events, classifications, and errors without raw content or secrets | `auditor_started`/`auditor_rework`/`auditor_completed` payloads include only cycle, max_cycles=2, state, safe summaries, and findings `{finding_id, claim_id, issue_type, required_evidence}`; required_evidence is a fixed safe string. U4 logs, events, errors, and classification reasoning never expose raw claim text, evidence excerpts, prompts/completions, credentials, stack traces, internal paths, or full run capabilities; the contract-required `ClaimClassification.text` field in the C-08 read result returned by `get_outcome_classification` is permitted. Deletion errors are fixed safe strings; technical exceptions are mapped by U1 to safe failure envelopes. | Sentinel tests assert no seeded secret/raw excerpt/capability/exception string appears in events, errors, logs, or `DeletionResult.error`; event payload schema checks assert allowlisted fields only. |

## Traceability

- NFR1 → NFR1.18, NFR1.19. NFR7 observability rows are in `observability-requirements.md`.
