"""Static evidence-truth tests (PR-A, evidence/documentation drift).

The operator docs, demo scripts, and UI narration are judge-facing surfaces: a judge
follows them literally. Each test here pins a documented claim to the implemented
behavior (post PR #30) so a known-stale phrase cannot return:

* the E2E spec count and the demo-director spec are reported accurately,
* seeded/simulated impact customers are never called "real",
* ``demo-preflight`` is a stack-readiness gate, not a cold start (volumes survive it),
* item 1.5 has one operator path: one bad MQTT envelope beside uninterrupted valid
  traffic; the direct-database director shortcut and continuous-malformed mode stay gone.

These tests read repository files only; no stack, network, or database is involved.
"""

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

COVERAGE = REPO / "docs" / "demo-coverage.md"
RUNBOOK = REPO / "docs" / "demo-runbook.md"
E2E_README = REPO / "e2e" / "README.md"
E2E_TESTS = REPO / "e2e" / "tests"
MAKEFILE = REPO / "Makefile"
PREFLIGHT = REPO / "scripts" / "demo-preflight.sh"
PANEL = REPO / "web" / "src" / "features" / "twin" / "DemoScenarioPanel.tsx"
MTP_DOC = REPO / "docs" / "data" / "map-ta-phut-customer-profile.md"
PIPE_GIS_PROVENANCE = REPO / "docs" / "data" / "pipe-ry-provenance.md"
POC_SPEC = REPO / "POC_SPEC.md"
TOR_RECONCILIATION = REPO / "docs" / "tor-authoritative-reconciliation.md"

#: Judge-facing files whose prose may describe the seeded/affected customer list.
_CUSTOMER_CLAIM_FILES = (RUNBOOK, COVERAGE, E2E_README, PREFLIGHT, MTP_DOC)


def _read(path: Path) -> str:
    assert path.is_file(), f"expected repository file missing: {path}"
    return path.read_text(encoding="utf-8")


def _actual_spec_count() -> int:
    """Static count of Playwright test cases under the configured `testDir`.

    Approximates `playwright test --list`: recursive over the `*.spec.ts` / `*.test.ts`
    patterns Playwright discovers, counting `test(` at any indentation (describe-nested)
    plus annotated `test.skip/fixme/only/fail(` cases. Fixture calls like `test.beforeAll`
    do not match. If a spec style lands that this misses, the count comparison fails and
    this helper is the thing to fix.
    """
    specs = sorted(E2E_TESTS.rglob("*.spec.ts")) + sorted(E2E_TESTS.rglob("*.test.ts"))
    assert specs, f"no Playwright specs found under {E2E_TESTS}"
    case = re.compile(r"^\s*test(?:\.(?:skip|fixme|only|fail))?\(", re.MULTILINE)
    return sum(len(case.findall(_read(p))) for p in specs)


def test_original_tor_provenance_and_appendix_13_constraints_are_recorded() -> None:
    """The retained scan must replace recollection without inventing official-origin authority."""
    reconciliation = _read(TOR_RECONCILIATION)
    poc_spec = _read(POC_SPEC)
    coverage = _read(COVERAGE)

    for required in (
        "69069355199",
        "66435601337aa0dbda64b8addf255e950caf33ddc7da00809e9311f10789a3df",
        "33 pages",
        "page 31",
        "page 32",
        "page 33",
        "90 minutes",
        "20 + 20 + 20 + 30",
        "2/3",
        "5/10",
        "Network Monitor or DevTools",
        "item 2.3",
        "real data",
        "not cryptographically signed",
        "20% price",
        "80% technical",
        "technical floor of 70",
        "35 + 35 + 30 = 100",
        "10/10",
        "zero otherwise",
        "official origin is not proven",
    ):
        assert required.casefold() in reconciliation.casefold(), (
            f"docs/tor-authoritative-reconciliation.md omits {required!r}"
        )

    assert "docs/tor-authoritative-reconciliation.md" in poc_spec
    assert "controlled local scan" in poc_spec
    assert "official-origin and legal authenticity remain unproven" in poc_spec
    assert "simulated MQTT" in reconciliation
    assert "does not make simulated pump telemetry real" in reconciliation

    for forbidden in (
        "authoritative scanned TOR",
        "legal authenticity: PASS",
        "contractual sign-off: PASS",
        "official-origin: PASS",
        "current candidate conformance: PASS",
    ):
        assert forbidden.casefold() not in (poc_spec + reconciliation).casefold()

    item_13 = re.search(r"^\| 1\.3 \|.*$", coverage, re.M)
    item_23 = re.search(r"^\| 2\.3 \|.*$", coverage, re.M)
    assert item_13 is not None and "◑" in item_13.group(0)
    assert "exact-current-SHA" in item_13.group(0) and "pending" in item_13.group(0)
    assert item_23 is not None and "◑" in item_23.group(0)
    assert "SIMULATED" in item_23.group(0)
    assert "real-data authority is not proven" in item_23.group(0)


def test_demo_docs_match_current_director() -> None:
    """Coverage doc and E2E README describe the PR #30 suite, not the pre-director one."""
    coverage = _read(COVERAGE)
    readme = _read(E2E_README)

    claimed = re.search(r"\((\d+) specs", coverage)
    assert claimed is not None, "docs/demo-coverage.md no longer states the E2E spec count"
    assert int(claimed.group(1)) == _actual_spec_count(), (
        f"docs/demo-coverage.md claims {claimed.group(1)} specs but e2e/tests defines "
        f"{_actual_spec_count()} — update the doc to the real count"
    )

    for doc, name in ((coverage, COVERAGE), (readme, E2E_README)):
        assert "scenario-transitions" in doc, (
            f"{name.relative_to(REPO)} omits scenario-transitions.spec.ts — the demo-director "
            "E2E landed in PR #30 and is part of the verified suite"
        )

    # The pre-PR-7 tuning caveat is retired: P-2 backfills critical and pressure_drop
    # drives pressure below the band; the timed transitions are observed live.
    for stale in ("health ≈ 64", "stays inside the twin's band"):
        assert stale not in readme, (
            f"e2e/README.md still carries the retired pre-PR-7 caveat ({stale!r})"
        )


def test_coverage_records_accepted_gates() -> None:
    """Gate A1 is a COMPLETE single-SHA acceptance; Gate A2's evidence is SPLIT across SHAs and its
    single-SHA acceptance is re-run at the closure candidate. The matrix must record THAT — and
    must not resurrect the pre-acceptance "Gate A1 pending" boundary.

    Closure PR (2026-08-08): this guard previously PINNED the pending state
    (``test_coverage_keeps_gate_a1_evidence_boundary``) — which is exactly why the doc went stale
    once Gate A1 was accepted (@ ``b596846``). A two-tier QCHECK then caught the opposite failure
    mode (HIGH): an earlier draft claimed "Gate A2 ACCEPTED @ c67bd54" as a complete single-SHA
    gate, but the warm three-run §7 acceptance (``c67bd54``) and the required judge-sequence
    rehearsal (``9a6c83c``, #46 — landed AFTER c67bd54) live at DIFFERENT SHAs, so no single SHA
    carries the complete Gate A2 bundle. This guard now pins the honest split-SHA framing plus the
    qualifiers that keep it from silently drifting back into an overclaim.
    """
    coverage = _read(COVERAGE)

    assert "16/16 built and wired" in coverage, (
        "docs/demo-coverage.md must still describe implementation coverage as built and wired"
    )
    assert "Gate A1 pending" not in coverage, (
        "docs/demo-coverage.md still claims 'Gate A1 pending' — Gate A1 is ACCEPTED @ b596846"
    )
    # Gate A1 — a COMPLETE single-SHA acceptance (it closed the five formerly-pending Topic-3 rows;
    # it does NOT reach the later PR-I/PR-J work — enforced by the negatives below).
    assert re.search(r"Gate A1[^\n]*ACCEPTED[^\n]*b596846", coverage), (
        "docs/demo-coverage.md must record Gate A1 ACCEPTED @ b596846"
    )
    # Gate A2 — its evidence is SPLIT across SHAs and must be disclosed as such: the warm §7 3x at
    # c67bd54 AND the rehearsal at 9a6c83c. Dropping either SHA would hide the split.
    for sha in ("c67bd54", "9a6c83c"):
        assert sha in coverage, (
            f"docs/demo-coverage.md must disclose the historical Gate A2 evidence SHA {sha}"
        )
    # Gate A2's single-SHA acceptance is recorded POSITIVELY as not-yet-certified / re-run at the
    # closure candidate, and NEGATIVELY may never be asserted as accepted/certified at a historical
    # SHA. The negatives close the QCHECK-HIGH loophole: a positive "not yet" sentence alone did NOT
    # stop a contradictory "Gate A2 ACCEPTED @ c67bd54" being added elsewhere in the doc.
    assert re.search(r"Gate A2[\s\S]{0,140}(?:not yet|re-run at)", coverage, re.I), (
        "docs/demo-coverage.md must record Gate A2's single-SHA acceptance as re-run at the "
        "closure candidate — not as a completed acceptance at one historical SHA"
    )
    # A positive overclaim is "Gate A2 … accepted/certified" where the verb is NOT LOCALLY negated.
    # Tempering by "any negation earlier on the line" was too broad (QCHECK R4): an unrelated word
    # ("Gate A2 has no retained manifest but is now ACCEPTED at deadbeef") suppressed detection, and
    # the SHA-negatives cover only c67bd54/9a6c83c. So the negation must sit just before the verb;
    # honest phrasings ("is NOT yet certified", "cannot be accepted") still pass.
    for verb_match in re.finditer(r"Gate A2[^\n]{0,120}?\b(accepted|certified)\b", coverage, re.I):
        local = coverage[max(0, verb_match.start(1) - 30):verb_match.start(1)]
        assert re.search(r"\b(?:not|never|cannot|can'?t|isn'?t)\b", local, re.I), (
            f"docs/demo-coverage.md asserts 'Gate A2 … {verb_match.group(1)}' without a local "
            "negation — Gate A2 is re-run at the closure SHA, not accepted at a historical one"
        )
    for sha in ("c67bd54", "9a6c83c"):
        assert not re.search(rf"(?:accepted|certified)\s+(?:at\s+|@\s*)`?{sha}", coverage, re.I), (
            f"docs/demo-coverage.md presents {sha} as a Gate-A2 acceptance — it is historical "
            "evidence only (the single-SHA gate is re-run at the closure candidate)"
        )
    # Gate-A1 EXCLUSIVITY (QCHECK R3): ONLY the five Topic-3 rows may cite Gate-A1 acceptance. Gate
    # A1 @ b596846 predates PR-I/PR-J, so tagging a later row (e.g. 2.4) "Gate A1" is the R2
    # over-promotion returning — it must fail here.
    gate_a1_rows = set(re.findall(r"^\| (\d\.\d+) \|[^\n]*\bGate A1\b", coverage, re.M))
    assert gate_a1_rows == {"3.1", "3.2", "3.4", "3.5", "3.6"}, (
        "exactly criteria 3.1/3.2/3.4/3.5/3.6 may cite Gate-A1 acceptance in the matrix; got "
        f"{sorted(gate_a1_rows)} — Gate A1 does not reach the later PR-I/PR-J rows"
    )
    # Honesty qualifiers, BOUND to the optional-gates section (QCHECK R2/R3) — a token surviving in
    # unrelated prose must not mask removal of the actual caveat.
    assert re.search(r"PIPE_GIS_ENABLED=0", coverage), (
        "docs/demo-coverage.md dropped the accepted-at PIPE_GIS_ENABLED=0 state"
    )
    assert re.search(r"changed candidate|candidate chang", coverage, re.I), (
        "docs/demo-coverage.md dropped the changed-candidate re-acceptance boundary"
    )
    gates = re.search(r"\*\*Still open, optional and gated[\s\S]*?(?=\n\n(?:---|## ))", coverage)
    assert gates, "docs/demo-coverage.md lost the 'Still open, optional and gated' section"
    section = gates.group(0)
    assert "PIPE_GIS_ENABLED=1" in section and re.search(r"permission", section), (
        "the optional-gates section must bind REAL-geometry activation to data-owner permission"
    )
    # The grant is LOCAL-only: the GIS section must say 'local' and must NOT claim public
    # redistribution/hosting (QCHECK R3 — else demo-coverage could overclaim independently).
    assert re.search(r"\blocal\b", section, re.I), (
        "the optional-gates GIS scope must record the LOCAL-only permission"
    )
    forbidden_scope = r"public|redistribut|hosted|portal|download|external"
    assert re.search(forbidden_scope, section, re.I) is None, (
        "docs/demo-coverage.md claims public/redistribution/hosted/portal GIS — grant is local-only"
    )
    # The stale "needs recorded … permission" phrase must not return ANYWHERE (QCHECK R5: it can
    # regress in the bottom-line bullet, outside the section above — permission IS recorded).
    assert "needs recorded data-owner permission" not in coverage, (
        "docs/demo-coverage.md reverted to 'needs recorded data-owner permission' — it is recorded"
    )
    has_reset = "CONFIRM_VOLUME_RESET" in section
    has_auth = re.search(r"authoriz|destructive", section, re.I) is not None
    assert has_reset and has_auth, (
        "the optional-gates section must bind true-cold to explicit destructive authorization"
    )
    # The five criteria that were partial-pending-Gate-A1 are now accepted (✅) at Gate A1, not ◑.
    # Positive check: [^|\n]* confines the match to the STATUS cell (first cell after the item), so
    # a ◑-status row with a LATER ✅ cell cannot pass. Negative check: [^\n]* scans the WHOLE row
    # line (pipes allowed) so a status like "✅ … pending Gate A1" is still caught (QCHECK R2).
    for criterion in ("3.1", "3.2", "3.4", "3.5", "3.6"):
        esc = re.escape(criterion)
        assert re.search(rf"^\| {esc} \|[^|\n]*\| ✅", coverage, re.M), (
            f"docs/demo-coverage.md must mark accepted criterion {criterion} done (✅), not ◑"
        )
        assert not re.search(rf"^\| {esc} \|[^\n]*pending Gate A1", coverage, re.M), (
            f"docs/demo-coverage.md still says criterion {criterion} is 'pending Gate A1'"
        )

    # Honesty rail retained: no lazy blanket end-to-end claim may stand in for the SHA record.
    forbidden = (
        r"16/16[^\n]{0,100}"
        r"(?:demonstrable|E2E[- ]?(?:verified|proven)|verified by `?make demo-e2e)",
        r"(?:every|all) scored (?:item|behavior)s?[^\n]{0,100}"
        r"(?:verified end-to-end|shown & verified)",
    )
    for pattern in forbidden:
        assert re.search(pattern, coverage, re.I) is None, (
            f"docs/demo-coverage.md made a blanket pre-SHA readiness claim: {pattern!r}"
        )


def test_runbook_requires_full_artifact_digest_comparison() -> None:
    """The item-3.1 operator step must expose the complete digest comparison."""
    runbook = _read(RUNBOOK)
    row = re.search(r"^\| 3\.1 \(5\) \|.*$", runbook, re.M)
    assert row is not None, "the runbook lost its item-3.1 operator row"
    assert "Artifact SHA-256 · model.pkl" in row.group(0)
    assert "sha256sum" in row.group(0)
    assert "64" in row.group(0), "the runbook no longer requires all digest characters"


def test_runbook_has_a_complete_operator_playbook_for_every_scored_item() -> None:
    """Every rubric row must be independently executable and judge-verifiable.

    The quick-reference tables are useful during a rehearsed demo, but they are too terse to be
    the sole handoff to a second operator. Pin the detailed playbook contract so future edits cannot
    silently drop prerequisites, failure predicates, recovery, retained evidence, or hostile review.
    """
    runbook = _read(RUNBOOK)
    points = {
        "1.1": 5,
        "1.2": 5,
        "1.3": 5,
        "1.4": 10,
        "1.5": 10,
        "2.1": 5,
        "2.2": 5,
        "2.3": 10,
        "2.4": 10,
        "2.5": 5,
        "3.1": 5,
        "3.2": 5,
        "3.3": 5,
        "3.4": 5,
        "3.5": 5,
        "3.6": 5,
    }
    required_fields = (
        "Prerequisites",
        "Operator steps",
        "Narration",
        "Visible proof",
        "Pass",
        "Fail",
        "Reset / recovery",
        "Evidence to retain",
        "Common failure modes",
        "Hostile-judge challenge",
    )
    hostile_protocol_heading = "\n## Hostile second-operator rehearsal protocol"

    headings = re.findall(
        r"^### Playbook (\d\.\d) — .* \((\d+) pts\)$", runbook, re.M
    )
    assert headings == [(item, str(score)) for item, score in points.items()], (
        "docs/demo-runbook.md must contain one ordered detailed playbook heading for every "
        "criterion with the exact point value"
    )
    assert sum(int(score) for _, score in headings) == 100

    for index, item in enumerate(points):
        start = runbook.index(f"### Playbook {item} —")
        next_items = list(points)[index + 1 :]
        end = (
            runbook.index(f"### Playbook {next_items[0]} —", start)
            if next_items
            else runbook.index(hostile_protocol_heading, start)
        )
        section = runbook[start:end]
        for field in required_fields:
            assert f"**{field}**" in section, f"playbook {item} omits the {field!r} field"

    # Criterion-specific honesty rails that a generic template cannot guarantee.
    criterion_requirements = {
        "1.2": ("stop mosquitto", "corroboration only", "30.000"),
        "1.3": ("literal Chrome DevTools", "not a substitute", "Cookie"),
        "1.5": ("one bad MQTT", "normal simulator", "exactly 1"),
        "2.3": ("source='DEMO'", "do not traverse MQTT", "kWh/m³"),
        "2.4": ("SIMULATED IMPACT", "200", "source='DEMO'"),
        "3.1": ("all 64", "sha256sum", "model.pkl"),
        "3.3": ("30.000", "same loaded", "source='DEMO'"),
        "3.4": ("Swagger", "database", "marker", "preauthorized disposable"),
        "3.6": ("Vibration", "Bearing Temp", "different TOP"),
    }
    item_order = list(points)
    for item, phrases in criterion_requirements.items():
        index = item_order.index(item)
        start = runbook.index(f"### Playbook {item} —")
        end = (
            runbook.index(f"### Playbook {item_order[index + 1]} —", start)
            if index + 1 < len(item_order)
            else runbook.index(hostile_protocol_heading, start)
        )
        section = runbook[start:end]
        for phrase in phrases:
            assert phrase in section, f"playbook {item} omits honesty/proof phrase {phrase!r}"

    hostile_protocol = runbook[
        runbook.index(hostile_protocol_heading) : runbook.index(
            "\n---\n\n## Automated verification"
        )
    ]
    for phrase in (
        "must not be a developer",
        "Candidate developers must be absent and unreachable",
        "Execute every criterion 1.1–3.6",
        "developer_interventions: 0",
        "operator_name_and_signature",
        "observer_name_and_signature",
        "source_clean_and_same_sha_before_after",
        "overall_result: PASS/FAIL",
    ):
        assert phrase in hostile_protocol, f"hostile rehearsal protocol omits {phrase!r}"


def test_runbook_describes_fail_closed_v2_acceptance() -> None:
    """Gate A1 instructions must match the source/compose/cold contract literally."""
    runbook = _read(RUNBOOK)
    section = re.search(r"^## Gate A1 acceptance.*?(?=^## |\Z)", runbook, re.M | re.S)
    assert section is not None, "runbook lost the Gate A1 section"
    text = section.group(0)
    for required in (
        "EVIDENCE_DIR=/absolute/path/outside/worktree",
        "HEAD == origin/main",
        "source_before",
        "source_after",
        "compose",
        "/usr/bin/make",
        "refreshes `origin/main`",
        "canonical GitHub HTTPS/SSH `origin`",
        "verified origin URL",
        "non-canonical API/web endpoints",
        "GIT_DIR",
        "same execution",
        "demo-acceptance/v2-test",
    ):
        assert required in text, f"Gate A1 runbook omits {required!r}"
    for stale in ("single-use cold capability", "atomically claims", "evidence/"):
        assert stale not in text, f"Gate A1 runbook retains stale receipt-era claim {stale!r}"


def test_no_real_customer_claim() -> None:
    """Seeded/simulated impact customers are never presented as real ones."""
    sources = [(p, _read(p)) for p in _CUSTOMER_CLAIM_FILES]
    sources += [(p, _read(p)) for p in sorted(E2E_TESTS.glob("*.spec.ts"))]
    for path, text in sources:
        # Honest negations ("no real customer PII") are allowed; claims are not.
        cleaned = re.sub(r"\b(?:no|not|never)\s+real\s+customer\w*", "", text, flags=re.I)
        claim = re.search(r"\breal\b[^.\n]{0,40}?\bcustomers?\b", cleaned, re.I)
        assert claim is None, (
            f"{path.relative_to(REPO)} calls seeded impact data real: {claim.group(0)!r}"
        )


def test_preflight_verifies_served_artifact_provenance() -> None:
    """The provenance probe (PR-D, item 3.1) lives in an extracted, behaviorally-tested
    script since PR-F: this test pins the load-bearing constructions of THAT script on
    non-comment lines, and that the preflight actually delegates to it — a deleted probe
    with its comment left behind must fail here (review-workflow HIGH, 2026-08-05). The
    five behavioral cases run in `test_acceptance_harness.py`."""
    probe_path = REPO / "scripts" / "lib" / "artifact-provenance-probe.sh"
    code = "\n".join(
        line for line in _read(probe_path).splitlines() if not line.lstrip().startswith("#")
    )
    # (1) the served hash is extracted from /api/model json…
    assert re.search(r"api_sha=\$\([\s\S]{0,200}artifact_sha256", code), (
        "the probe no longer extracts artifact_sha256 from /api/model"
    )
    # (2) …a failing producer clears the value instead of keeping its stdout…
    assert re.search(r"\|\|\s*api_sha=\"\"", code) and re.search(r"\|\|\s*img_sha=\"\"", code), (
        "the probe must clear a digest whose producer exited non-zero (no `|| true` slop)"
    )
    # (3) …the in-container bytes are hashed (MODEL_PATH-aware, model.pkl fallback)…
    assert re.search(r"img_sha=\$\([\s\S]{0,400}hashlib\.sha256", code), (
        "the probe no longer hashes the artifact inside the running api container"
    )
    assert re.search(r"img_sha=\$\([\s\S]{0,400}model\.pkl", code), (
        "the in-container hash lost its /srv/artifacts/model.pkl fallback path"
    )
    assert "MODEL_PATH" in code, (
        "the in-container hash must honor the same MODEL_PATH override the API resolver does"
    )
    # (4) …both strings are validated as anchored whole-string 64-hex digests…
    assert code.count("=~ ^[0-9a-f]{64}$") >= 2, (
        "the probe must validate BOTH values as anchored whole-string 64-hex digests"
    )
    # (5) …and the verdict is a REAL equality between the two captured digests.
    assert re.search(r'\[ "\$api_sha" = "\$img_sha" \]', code), (
        "the match verdict must literally compare $api_sha to $img_sha"
    )
    # (6) The preflight delegates to the probe and fails the gate on ANY non-zero exit.
    preflight_code = "\n".join(
        line for line in _read(PREFLIGHT).splitlines() if not line.lstrip().startswith("#")
    )
    assert re.search(
        r"artifact-provenance-probe\.sh[\s\S]{0,80}\|\|\s*FAILED=1", preflight_code
    ), "the preflight must run the extracted probe and set FAILED=1 on failure"


def test_runbook_names_every_scenario_button_the_panel_renders() -> None:
    """The runbook is the second operator's authoritative script: every mode button the
    สาธิตเหตุการณ์ panel renders must appear in it, and the 3.6 row must walk the
    two-anomaly top-cause sequence (g-check MEDIUM, PR-E round 2 — the panel gained a
    button the runbook never mentioned)."""
    panel = _read(REPO / "web" / "src" / "features" / "twin" / "DemoScenarioPanel.tsx")
    runbook = _read(RUNBOOK)
    labels = re.findall(r'label:\s*"([^"]+)"', panel)
    assert len(labels) >= 4, "the scenario panel lost buttons — update this test's premise"
    for label in labels:
        assert label in runbook, f"runbook omits the panel button {label!r}"
    row = re.search(r"^\| 3\.6 \(5\) \|.*$", runbook, re.M)
    assert row is not None, "the runbook lost its 3.6 row"
    # ORDERED: the operator sequence is anomaly → bearing → normal; a reordered script
    # (e.g. reset before the second anomaly) would still contain all three labels, so
    # membership alone cannot pin it (g-check MEDIUM, round 3).
    sequence = ("จำลองอุปกรณ์เสื่อมสภาพ", "จำลองลูกปืนร้อนผิดปกติ", "คืนสู่สภาวะปกติ")
    positions = [row.group(0).find(needle) for needle in sequence]
    assert all(p >= 0 for p in positions), (
        f"the 3.6 operator sequence omits {sequence[positions.index(-1)]!r}"
    )
    assert positions == sorted(positions), (
        "the 3.6 operator sequence is out of order — it must read anomaly → bearing → normal"
    )


def test_preflight_is_not_called_cold_start() -> None:
    """`demo-preflight` preserves volumes; only `demo-down` produces a true cold start."""
    preflight = _read(PREFLIGHT)
    assert "cold" not in preflight.lower(), (
        "scripts/demo-preflight.sh describes itself with cold-start language, but it only "
        "runs `compose up -d --build` on existing volumes"
    )
    # Pin the behavior the wording rests on: preflight must never remove volumes. If it
    # ever gains a destructive step, the non-cold-start prose above becomes the lie.
    destructive = re.search(r"down\s+(?:-v|--volumes)|volume\s+(?:rm|prune)", preflight)
    assert destructive is None, (
        f"scripts/demo-preflight.sh gained a volume-destroying step ({destructive.group(0)!r}) "
        "— it is documented as preserving volumes"
    )

    makefile = _read(MAKEFILE)
    help_line = next(
        (line for line in makefile.splitlines() if line.startswith("demo-preflight:")), ""
    )
    assert help_line, "Makefile lost its demo-preflight target"
    assert "cold" not in help_line.lower(), (
        f"Makefile advertises demo-preflight as a cold start: {help_line!r}"
    )

    runbook = _read(RUNBOOK)
    assert re.search(r"^## 0\. Cold start", runbook, re.M) is None, (
        "docs/demo-runbook.md §0 labels the preflight step a cold start"
    )
    assert re.search(r"true\s+cold\s+start.{0,200}demo-down", runbook, re.S | re.I), (
        "docs/demo-runbook.md must document the true cold start as `make demo-down` "
        "(volume removal) followed by preflight"
    )


def test_bad_asset_has_one_shot_mqtt_operator_path() -> None:
    """Item 1.5 is one bad MQTT envelope beside a still-running normal simulator."""
    panel = _read(PANEL)
    assert 'mode: "bad_asset"' not in panel
    assert "จำลองข้อมูลเสีย (DLQ)" not in panel
    script = _read(REPO / "scripts" / "demo-scenario.sh")
    assert "python -m app.inject_bad_asset" in script
    assert re.search(r"run\s+--rm\s+--no-deps", script)
    assert "malformed" not in script.lower()
    assert "ps -q simulator" in script
    assert "FAULT_MODE=normal" in script
    runbook = _read(RUNBOOK)
    assert re.search(r"MODE=bad_asset", runbook)
    assert re.search(r"one-shot|หนึ่งข้อความ", runbook, re.I)
    assert "every simulated envelope is bad" not in runbook.lower()


def test_compose_forwards_the_mtp_customer_vars() -> None:
    """R19: the API container must forward BOTH MTP settings, or a deployed API silently loses the
    feature flag / profile that route tests set directly in the process env (g2-qcheck round 4)."""
    compose = _read(REPO / "infra" / "docker-compose.yml")
    assert "MTP_CUSTOMER_IMPACT_ENABLED:" in compose
    assert "MTP_CUSTOMER_PROFILE:" in compose


def test_provenance_doc_discloses_the_branch_and_device_seams() -> None:
    """R20: the 5531021 (Rayong GIS) vs 5531022 (Ban Chang service) mismatch AND the P-2/V-9
    device-roster seam must stay disclosed — deleting the disclosure must fail here, which the
    'no real customer' guard alone would not catch (g2-qcheck round 4, Codex)."""
    doc = _read(MTP_DOC)
    assert "5531021" in doc and "5531022" in doc, "branch-code mismatch disclosure missing"
    assert "P-2" in doc and "V-9" in doc, "device-roster seam disclosure missing"
    assert "SIMULATED" in doc, "the binding must be disclosed as simulated"


def test_provenance_permission_is_recorded() -> None:
    """The code only activates REAL geometry against a RECORDED grant. Once permission is
    recorded, the Permission-status section must state the grant — grantor, date, and the
    local-only scope (display to evaluators; bundle not redistributed/committed) — and must NOT
    still mark it PENDING. The approval fingerprint / bundle hash must stay OUT of the committed
    doc (they identify a private delivery), and every non-claim + the fail-closed serve-time
    boundary must remain intact so a granted status cannot silently widen what is claimed."""
    doc = _read(PIPE_GIS_PROVENANCE)
    section = re.search(r"## Permission status[\s\S]*?(?=\n## )", doc)
    assert section is not None, "provenance.md lost its '## Permission status' section"
    perm = section.group(0)

    # The recorded grant: not PENDING; granted; named grantor; dated; transform + display scope.
    assert re.search(r"\bpending\b", perm, re.I) is None, (
        "provenance.md still marks GIS permission pending — record the grant before any judged run"
    )
    assert re.search(r"\bgranted\b", perm, re.I), "the section must record permission GRANTED"
    assert "Subhaj Limanond" in perm, "the grant must name the recorded grantor (dataset owner)"
    assert re.search(r"\b2026-08-09\b", perm), "the grant must record its date (2026-08-09)"
    assert re.search(r"\btransform\b", perm, re.I), "the grant scope must state 'transform'"
    assert re.search(r"\bdisplay\b", perm, re.I) and re.search(r"\bevaluator", perm, re.I), (
        "the grant scope must state display-to-evaluators"
    )
    # Local-only limit — the NEGATED clause (QCHECK MED: existence of "committed"/"hosted" is not
    # enough; they must be negated): "NOT redistributed, committed, or hosted" + stays local.
    assert re.search(r"not\s+redistributed,\s*committed,?\s*or\s+hosted", perm, re.I), (
        "the grant must record the exact negated limit 'NOT redistributed, committed, or hosted'"
    )
    assert re.search(r"\blocal\b", perm, re.I), "the grant must record the bundle stays local"
    assert re.search(r"widen[\s\S]{0,80}new recorded grant", perm, re.I), (
        "the grant must state that widening to redistribution needs a NEW recorded grant"
    )
    # …and that policy must not be INVERTED (QCHECK R5): "widening … does not require a new grant".
    invert = r"widen[\s\S]{0,40}(?:does\s+not|do\s+not|n't)\s+requir"
    assert re.search(invert, perm, re.I) is None, (
        "provenance.md inverts the widening policy ('does not require a new grant') — it must not"
    )
    # The ACTUAL absence of a 64-hex approval value in the committed doc (not merely a disclaimer,
    # QCHECK MED) — CASE-INSENSITIVE so an upper/mixed-case SHA-256 cannot leak past the guard.
    assert re.search(r"(?<![0-9a-fA-F])[0-9a-fA-F]{64}(?![0-9a-fA-F])", doc) is None, (
        "provenance.md contains a literal 64-hex value — approval hashes stay out of the doc"
    )
    disclaimer = re.search(r"NOT recorded in this[\s\S]{0,40}committed document", doc)
    assert disclaimer and re.search(r"supplied independently", doc), (
        "provenance.md must keep the fingerprint/bundle-hash out-of-committed-doc disclaimer"
    )
    # A granted status must not silently weaken the non-claims or fail-closed boundary — pin each.
    # The first three carry their own "No", so their presence IS the negation.
    for claim in (
        "No hydraulic network",
        "No customer↔pipe crosswalk",
        "No SCADA/DMAMA",
    ):
        assert claim in doc, f"provenance non-claim was dropped: {claim!r}"
    # The customer non-claim must keep its affected-customer SIMULATION disclosure (QCHECK R5:
    # trimming it to a bare "No customer↔pipe crosswalk." must fail — a global SIMULATED elsewhere
    # would otherwise satisfy the coarse check below).
    cust_sim = r"No customer↔pipe crosswalk[\s\S]{0,80}deterministic\s+simulation"
    assert re.search(cust_sim, doc), (
        "the customer non-claim must keep its 'deterministic simulation' disclosure"
    )
    # "integrated operational GIS" must stay NEGATED (QCHECK MED): a contradictory positive claim
    # ("this IS an integrated operational GIS") must fail here, not just its bare presence.
    assert re.search(r"(?:\bnot\b|\bno\b)[\s\S]{0,40}integrated operational GIS", doc, re.I), (
        "the 'no integrated operational GIS' non-claim must remain (negated)"
    )
    # …and no ADDED positive claim may coexist with the negation (QCHECK R3): "IS an integrated
    # operational GIS" is forbidden regardless of an unrelated negated sentence elsewhere.
    assert re.search(r"\bis\s+an?\s+integrated operational GIS", doc, re.I) is None, (
        "provenance.md positively claims an integrated operational GIS — it must not"
    )
    assert "SIMULATED" in doc, "the SIMULATED labelling must remain"
    assert "FAIL CLOSED" in doc and re.search(r"defaults to \*\*off\*\*", doc), (
        "the default-off / fail-closed serve-time boundary must remain"
    )
    # Pin the fail-closed SEMANTICS, not just the digits (QCHECK R5: "503 while off … 404 while on"
    # transposition must fail): 404 while OFF, 503 for a missing/drifted bundle while ON.
    assert re.search(r"404\s+while\s+off", doc, re.I), "the doc must keep '404 while off'"
    assert re.search(r"503[\s\S]{0,50}while\s+on", doc, re.I), (
        "the doc must keep '503 … while on' (missing/drifted bundle)"
    )
