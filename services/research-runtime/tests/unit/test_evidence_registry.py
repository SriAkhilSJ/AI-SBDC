"""Unit tests for EvidenceRegistry provenance, dedup, independence, conflicts, and claim links (BR4.2, BR4.5)."""

from __future__ import annotations

import pytest

from app.adapters.u3_skeleton import EvidenceRegistry, stable_id
from app.domain.cursor import generate_capability
from app.domain.entities import EvidenceRecord, ResearchRun
from app.observability.errors import AppError
from tests.support.harness import Harness, create_run_token


async def _registry_with_run(harness: Harness) -> tuple[str, EvidenceRegistry]:
    token = await create_run_token(harness.client)
    return token, harness.runtime.u3.registry


async def test_register_evidence_builds_deterministic_provenance_and_dedups_duplicate_urls(
    harness: Harness,
) -> None:
    """BR4.2: evidence gets stable ID, source URL/title/retrieval date/excerpt/raw metadata, dedup/independence keys."""
    token, registry = await _registry_with_run(harness)
    first = await registry.register_evidence(
        run_id=token,
        source_url="https://news.example.org/story",
        source_title="Story",
        excerpt="Short preview",
        raw_excerpt="Full raw content " * 10,
        source_type="primary",
        metadata={"publisher": "Example"},
    )
    assert first.evidence_id == stable_id("ev", token, first.dedup_key)
    assert first.run_id == token
    assert first.source_url == "https://news.example.org/story"
    assert first.source_title == "Story"
    assert first.source_type == "primary"
    assert first.retrieved_at == harness.clock.now_utc()
    assert first.excerpt == "Short preview"
    assert first.raw_excerpt and len(first.raw_excerpt) <= 4000
    assert first.metadata == {"publisher": "Example"}
    assert first.conflict_status == "none"
    assert len(first.dedup_key) == 32
    assert first.independence_key == "news.example.org"

    duplicate = await registry.register_evidence(
        run_id=token,
        source_url="https://news.example.org/story?utm_source=copy",
        source_title="Copy",
        excerpt="Copy preview",
    )
    assert duplicate.evidence_id == first.evidence_id
    assert await harness.runtime.repos.evidence.get_evidence_by_run(token) == [first]
    assert await harness.runtime.repos.evidence.count_distinct_sources(token) == 1

    with pytest.raises(AppError) as excinfo:
        await registry.register_evidence(
            run_id=token,
            source_url="file:///local/raw.txt",
            source_title="Bad",
            excerpt="Bad",
        )
    assert excinfo.value.status_code == 422
    assert excinfo.value.code == "validation_error"


async def test_same_publisher_pages_share_independence_key_but_distinct_dedup_keys(
    harness: Harness,
) -> None:
    """BR4.2: dedup prevents repeated copies; independence groups same original publisher."""
    token, registry = await _registry_with_run(harness)
    a = await registry.register_evidence(
        run_id=token,
        source_url="https://publisher.example.org/a",
        source_title="A",
        excerpt="A",
        independence_key="custom-shared-group",
    )
    b = await registry.register_evidence(
        run_id=token,
        source_url="https://publisher.example.org/b",
        source_title="B",
        excerpt="B",
        independence_key="custom-shared-group",
    )
    c = await registry.register_evidence(
        run_id=token,
        source_url="https://other.example.com/c",
        source_title="C",
        excerpt="C",
    )
    assert a.dedup_key != b.dedup_key != c.dedup_key
    assert a.independence_key == b.independence_key == "custom-shared-group"
    assert c.independence_key == "other.example.com"
    assert await harness.runtime.repos.evidence.count_distinct_sources(token) == 3
    assert (
        await harness.runtime.repos.evidence.get_evidence_by_id(a.evidence_id)
        is not None
    )


async def test_propose_claim_marks_independent_and_corroborating_copy_supports(
    harness: Harness,
) -> None:
    """BR4.2/BR4.5: first independent source corroborates; repeated publisher copy is not independent."""
    token, registry = await _registry_with_run(harness)
    first = await registry.register_evidence(
        run_id=token,
        source_url="https://source.example.org/a",
        source_title="A",
        excerpt="A",
    )
    copy = await registry.register_evidence(
        run_id=token,
        source_url="https://source.example.org/b",
        source_title="B",
        excerpt="B",
    )
    claim = await registry.propose_claim(
        run_id=token,
        claim_id="cl_1",
        text="Verified supported claim.",
        classification="verified",
        supporting_evidence_ids=[first.evidence_id, copy.evidence_id],
    )
    assert claim.verification_status == "verified"
    links = await harness.runtime.repos.evidence.get_links_for_claim("cl_1")
    assessments = {link.evidence_id: link.independence_assessment for link in links}
    assert assessments == {
        first.evidence_id: "independent",
        copy.evidence_id: "corroborating_copy",
    }
    # Re-proposing the same claim is idempotent for links and claim row.
    again = await registry.propose_claim(
        run_id=token,
        claim_id="cl_1",
        text="Verified supported claim.",
        classification="verified",
        supporting_evidence_ids=[first.evidence_id, copy.evidence_id],
    )
    assert again.verification_status == "verified"
    assert len(await harness.runtime.repos.evidence.get_links_for_claim("cl_1")) == 2


async def test_conflicting_evidence_marks_conflict_status_and_prevents_verified_label(
    harness: Harness,
) -> None:
    """BR4.2/BR4.5: conflicting links are visible, mark conflict status, and never label the claim verified."""
    token, registry = await _registry_with_run(harness)
    support = await registry.register_evidence(
        run_id=token,
        source_url="https://a.example.org/one",
        source_title="One",
        excerpt="One",
    )
    conflict = await registry.register_evidence(
        run_id=token,
        source_url="https://b.example.com/two",
        source_title="Two",
        excerpt="Two",
    )
    claim = await registry.propose_claim(
        run_id=token,
        claim_id="cl_conflict",
        text="Claim with two sides.",
        classification="verified",
        supporting_evidence_ids=[support.evidence_id],
        contradicting_evidence_ids=[conflict.evidence_id],
    )
    assert claim.verification_status != "verified"
    assert claim.verification_status == "partially_supported"
    links = await harness.runtime.repos.evidence.get_links_for_claim("cl_conflict")
    assert {
        (link.relationship_type, link.independence_assessment) for link in links
    } == {
        ("supports", "independent"),
        ("contradicts", "conflicting"),
    }
    support_row = await harness.runtime.repos.evidence.get_evidence_by_id(
        support.evidence_id
    )
    conflict_row = await harness.runtime.repos.evidence.get_evidence_by_id(
        conflict.evidence_id
    )
    assert support_row is not None and support_row.conflict_status == "conflicting"
    assert conflict_row is not None and conflict_row.conflict_status == "conflicting"


async def test_unsupported_claim_is_never_persisted_as_verified_and_basis_is_stated(
    harness: Harness,
) -> None:
    """BR2.3/BR4.5: unsupported claims are never verified; non-verified classifications carry stated basis."""
    token, registry = await _registry_with_run(harness)
    unsupported = await registry.propose_claim(
        run_id=token,
        claim_id="cl_unsupported",
        text="A verified sounding fact with no evidence.",
        classification="verified",
        supporting_evidence_ids=[],
    )
    assert unsupported.verification_status == "unsupported"
    assert unsupported.classification == "verified"

    estimate = await registry.propose_claim(
        run_id=token,
        claim_id="cl_estimate",
        text="Growth will be moderate.",
        classification="estimate",
        supporting_evidence_ids=[],
        basis="Limited public data.",
    )
    assert estimate.classification == "estimate"
    assert estimate.verification_status == "unsupported"
    assert "[Basis: Limited public data.]" in estimate.text

    assumption = await registry.propose_claim(
        run_id=token,
        claim_id="cl_assumption",
        text="Assumption with no supplied source.",
        classification="assumption",
        supporting_evidence_ids=[],
    )
    assert (
        "[Basis:" in assumption.text and assumption.verification_status == "unsupported"
    )

    unknown = await registry.propose_claim(
        run_id=token,
        claim_id="cl_unknown",
        text="Unknown outcome.",
        classification="not-a-classification",
        supporting_evidence_ids=[],
    )
    assert unknown.classification == "unknown"
    assert unknown.verification_status == "unsupported"

    with pytest.raises(AppError) as excinfo:
        await registry.propose_claim(
            run_id=token,
            claim_id="cl_empty",
            text="   ",
            classification="unknown",
        )
    assert excinfo.value.status_code == 422


async def test_cross_run_evidence_cannot_be_linked_to_another_runs_claim(
    harness: Harness,
) -> None:
    """BR1.4: run-scoped evidence filtering prevents cross-run claim/evidence links."""
    token_a = await create_run_token(harness.client)
    registry = harness.runtime.u3.registry
    evidence_a = await registry.register_evidence(
        run_id=token_a,
        source_url="https://source-a.example.org/a",
        source_title="A",
        excerpt="A",
    )
    token_b = generate_capability()
    now = harness.clock.now_utc()
    await harness.runtime.repos.runs.create_run(
        ResearchRun(
            run_id=token_b,
            idea_text="other",
            objectives="",
            constraints="",
            place="Leeds",
            lifecycle_state="rejected",
            history_status="Rejected",
            created_at=now,
            updated_at=now,
        )
    )
    foreign_claim = await registry.propose_claim(
        run_id=token_b,
        claim_id="cl_foreign",
        text="Claim attempting to cite another run's evidence.",
        classification="verified",
        supporting_evidence_ids=[evidence_a.evidence_id],
    )
    assert foreign_claim.verification_status == "unsupported"
    assert await harness.runtime.repos.evidence.get_links_for_claim("cl_foreign") == []
    assert await harness.runtime.repos.evidence.get_evidence_by_run(token_b) == []


async def test_apply_rework_decision_supports_classifies_and_recomputes_verification(
    harness: Harness,
) -> None:
    """BR4.5: bounded rework decisions update the same claim identity and links deterministically."""
    token, registry = await _registry_with_run(harness)
    evidence = await registry.register_evidence(
        run_id=token,
        source_url="https://rework.example.org/a",
        source_title="A",
        excerpt="A",
    )
    claim = await registry.propose_claim(
        run_id=token,
        claim_id="cl_rework",
        text="Verified claim needing support.",
        classification="verified",
        supporting_evidence_ids=[],
    )
    assert claim.verification_status == "unsupported"

    supported = await registry.apply_rework_decision(
        run_id=token,
        claim_id="cl_rework",
        action="support",
        classification="verified",
        supporting_evidence_ids=[evidence.evidence_id],
    )
    assert supported is not None
    assert supported.verification_status == "verified"
    assert supported.classification == "verified"
    links = await harness.runtime.repos.evidence.get_links_for_claim("cl_rework")
    assert [
        (link.evidence_id, link.relationship_type, link.independence_assessment)
        for link in links
    ] == [(evidence.evidence_id, "supports", "independent")]

    classified = await registry.apply_rework_decision(
        run_id=token,
        claim_id="cl_rework",
        action="classify",
        classification="estimate",
        basis="Only one weak source exists.",
    )
    assert classified is not None
    assert classified.classification == "estimate"
    assert classified.verification_status == "partially_supported"
    assert "[Basis: Only one weak source exists.]" in classified.text

    noop = await registry.apply_rework_decision(
        run_id=token, claim_id="cl_rework", action="keep"
    )
    assert noop is not None and noop.classification == "estimate"
    assert (
        await registry.apply_rework_decision(
            run_id="other-run", claim_id="cl_rework", action="keep"
        )
        is None
    )
    assert (
        await registry.apply_rework_decision(
            run_id=token, claim_id="cl_missing", action="keep"
        )
        is None
    )


async def test_evidence_views_and_summary_include_provenance_gaps_and_supported_claims(
    harness: Harness,
) -> None:
    """C-05/C-06: evidence read port returns items with supported claim IDs, gaps, and worker summary defaults."""
    token, registry = await _registry_with_run(harness)
    evidence = await registry.register_evidence(
        run_id=token,
        source_url="https://view.example.org/a",
        source_title="View A",
        excerpt="Excerpt A",
        metadata={"k": "v"},
    )
    await registry.propose_claim(
        run_id=token,
        claim_id="cl_view",
        text="Supported claim.",
        classification="verified",
        supporting_evidence_ids=[evidence.evidence_id],
    )
    items = await harness.runtime.u3.get_evidence_items(token)
    assert len(items) == 1
    assert items[0]["evidence_id"] == evidence.evidence_id
    assert items[0]["source_url"] == "https://view.example.org/a"
    assert items[0]["raw_excerpt"]
    assert items[0]["metadata"] == {"k": "v"}
    assert items[0]["supported_claim_ids"] == ["cl_view"]
    data = await harness.runtime.u3.get_report_evidence(token)
    assert (
        len(data["claims"]) == 1
        and len(data["evidence"]) == 1
        and len(data["links"]) == 1
    )
    summary = await harness.runtime.u3.get_evidence_summary(token)
    assert summary["distinct_source_count"] == 1
    assert summary["usable_capabilities"] == []
    worker_summary = await harness.runtime.u3.read_worker_summary(token)
    assert worker_summary.market.status == "queued"
    assert worker_summary.competitor.usable_evidence is False

    # Provenance-failed evidence can be stored explicitly and remains flagged in its metadata.
    bad = EvidenceRecord(
        evidence_id="ev_bad",
        run_id=token,
        source_url="not-a-url",
        source_title="Bad provenance",
        retrieved_at=harness.clock.now_utc(),
        excerpt="bad",
        dedup_key="",
        independence_key="",
        metadata={"provenance_failure": True},
    )
    saved = await registry.save_evidence(bad)
    assert saved.metadata == {"provenance_failure": True}
    assert len(await harness.runtime.u3.get_evidence_items(token)) == 2
