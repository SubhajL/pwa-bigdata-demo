"""Shared contracts (Codex #10: defined in S0, consumed by later slices)."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

DeviceKind = Literal["pump", "motor", "valve", "sensor"]
ProcessNodeKind = Literal["intake", "tank", "service-zone", "device", "junction"]
Signal = Literal["pressure_bar", "flow_m3h", "power_kw", "vibration", "bearing_temp_c"]


class Device(BaseModel):
    asset_id: str
    kind: DeviceKind
    branch: str
    province: str
    region: int
    dma: str | None = None


class Reading(BaseModel):
    """A validated telemetry point. Produced by S2 `validate()`.

    `message_id` and `run_id` are carried through from the wire envelope: the ledger
    keys idempotency on the former, and the conservation invariant is only meaningful
    when scoped by the latter (otherwise two demo runs against one volume contaminate
    each other's counts).
    """
    message_id: str
    run_id: str
    ts: datetime
    asset_id: str
    signal: Signal
    value: float


class DeadLetter(BaseModel):
    """A rejected message routed to the DLQ (S2)."""
    message_id: str
    run_id: str | None
    asset_id: str | None
    reason: str
    raw: dict[str, Any]


#: Twin status vocabulary. Named so callers and tests can annotate it without a cast —
#: CLAUDE.md forbids silencing the type checker to make code compile.
TwinStatus = Literal["normal", "warning", "critical", "nodata"]


class TwinEvent(BaseModel):
    """WS payload pushed to the digital twin (S3 transport, S6 emit).

    The health fields are declared here, in the slice that lands the transport, even
    though nothing populates them until S6 scores devices. Shipping a status-only frame
    first and widening it later would be a breaking change for any client already built
    against it — and `health` is already a `kind` this event advertises, so the shape has
    to be able to carry one. `event_version` exists so a client can tell the difference.

    All health values are SIMULATED, as is every telemetry value in this demo.
    """

    event_version: Literal[1] = 1
    kind: Literal["status", "health"]
    asset_id: str
    status: TwinStatus
    observed_at: datetime | None = None
    published_at: datetime | None = None

    #: Populated by S6's scoring pass; absent on a plain status frame.
    health_score: float | None = None
    pttf_hours: float | None = None
    model_version: str | None = None
    #: The reading that triggered a status frame, when there was one.
    signal: Signal | None = None
    value: float | None = None


#: The demo director's vocabulary (P0 scenario API). `anomaly`/`pressure_drop` steer the
#: target's feature window onto a WORN trajectory; `bearing_anomaly` rides the HEALTHY
#: trajectory with the bearing pinned above band (its one deviating signal IS the cause —
#: PR-E, item 3.6 discrimination); `normal` steers healthy. Item 1.5 is deliberately
#: outside this direct-database API: its one bad message must traverse MQTT ingestion.
DemoMode = Literal["anomaly", "pressure_drop", "normal", "bearing_anomaly"]


class DemoScenarioRequest(BaseModel):
    """`POST /api/demo/scenario` — deterministic, targeted demo trigger (P0).

    Environment-gated by `DEMO_CONTROLS=1`.
    """

    mode: DemoMode
    target: str = Field(
        default="P-2", max_length=64, description="Roster pump the scenario steers."
    )


class DemoScenarioResponse(BaseModel):
    """What one scenario application did. `run_id` labels every injected row."""

    run_id: str
    mode: DemoMode
    target: str
    injected_readings: int
    dead_letters: int
    removed_rows: int
    simulated: bool = True


class DemoStatusResponse(BaseModel):
    """Whether demo controls are on, and the newest TELEMETRY-injection run."""

    enabled: bool
    active_run_id: str | None = None
    simulated: bool = True


# ── predictive maintenance (slice S6, scored items 3.3–3.6) ────────────────────────────
#
# Every field below is SIMULATED, including the model's outputs: the estimator was fitted
# on generated lifecycles, so a health score is a statement about this demo's synthetic
# physics and nothing else. `simulated` is carried on the wire rather than added by the UI
# so the marker cannot be lost by a client that forgets it (CLAUDE.md §Honesty of data).

#: What a technician can say about a prediction. Mirrors the CHECK constraint in
#: `infra/db/004_feedback.sql`; the two must be changed together.
Verdict = Literal["confirmed", "false_alarm", "repaired", "deferred"]


class SignalContribution(BaseModel):
    """One signal's share of a health prediction, for THIS window (scored item 3.6)."""

    signal: Signal
    #: Positive means the signal is pushing health DOWN relative to a nominal device.
    contribution: float


class HealthResponse(BaseModel):
    """Health, PTTF and RCA for one asset (scored items 3.3/3.6)."""

    asset_id: str
    status: TwinStatus
    #: None together with `status == "nodata"`. A device without enough telemetry to score
    #: reports nothing rather than a default: a zero here would render as a failing pump.
    health_score: float | None = None
    pttf_hours: float | None = None
    pttf_out_of_range: bool | None = None
    model_version: str | None = None
    #: Timestamp of the newest reading in the scored window — what the score is *about*.
    observed_at: datetime | None = None
    #: When the score was computed. Both are reported because item 3.3 is a latency claim,
    #: and one timestamp cannot evidence the gap between observation and reaction.
    scored_at: datetime | None = None
    contributions: list[SignalContribution] = Field(default_factory=list)
    simulated: bool = True
    #: Why the asset is unscoreable, when it is. Absent on a successful score.
    detail: str | None = None


class WorklistItem(BaseModel):
    """One row of the risk-ranked worklist (scored item 3.5)."""

    rank: int
    asset_id: str
    branch: str | None = None
    health_score: float
    pttf_hours: float | None = None
    status: TwinStatus
    model_version: str
    scored_at: datetime
    simulated: bool = True


class FeedbackRequest(BaseModel):
    """A technician's verdict on a prediction (scored item 3.4)."""

    asset_id: str = Field(..., description="Device the feedback is about; must be on the roster.")
    verdict: Verdict = Field(..., description="confirmed | false_alarm | repaired | deferred")
    note: str | None = Field(default=None, max_length=2000)
    submitted_by: str | None = Field(default=None, max_length=200)
    #: What the model predicted when the technician looked. Optional so a judge can POST a
    #: minimal body straight from Swagger UI and still get a 200.
    predicted_health: float | None = None
    predicted_pttf_hours: float | None = None
    model_version: str | None = None


class FeedbackAck(BaseModel):
    """Proof the feedback was PERSISTED, not merely accepted (scored item 3.4).

    `id` is the database identity of the stored row. Returning it is what makes "200 and
    persisted" checkable by a judge in one step — without it, a route that dropped the
    payload on the floor would look identical from the browser.
    """

    id: int
    asset_id: str
    verdict: Verdict
    created_at: datetime
    stored: bool = True


class RcaResponse(BaseModel):
    """Top contributing signals behind an asset's current health (scored item 3.6)."""

    asset_id: str
    model_version: str | None = None
    observed_at: datetime | None = None
    #: Ranked by absolute contribution, largest first. Empty only when unscoreable.
    contributions: list[SignalContribution] = Field(default_factory=list)
    simulated: bool = True
    detail: str | None = None


# ── model card + two-dataset comparison (slice S9-A, scored items 3.1 / 3.2) ────────────
#
# `GET /api/model` is the on-screen source for item 3.1 (the trained model, its algorithm
# and parameters) and item 3.2 (Health/PTTF differ across ≥2 datasets). The card fields
# come from the `model_card.json` that shipped WITH the loaded artifact; the two datasets
# are scored through that same artifact. Every value is SIMULATED — the model was fitted on
# generated lifecycles.


class EstimatorCard(BaseModel):
    """One fitted estimator's public description (item 3.1)."""

    estimator_class: str
    #: Serialisable `get_params()` of the fitted estimator, as recorded in the card.
    hyperparameters: dict[str, Any]
    target: str
    units: str
    preprocessing: list[str] = Field(default_factory=list)


class MetricPair(BaseModel):
    """Held-out error of the model against a dummy baseline (item 3.1/3.2 evidence)."""

    model_mae: float
    baseline_mae: float


class DatasetScore(BaseModel):
    """Health and PTTF for one reserved demo lifecycle, scored through the shipped artifact.

    `name` is `healthy` or `degraded`. That these two differ materially is scored item 3.2.
    The two are scored at IN-DOMAIN windows: the healthy (censored) run at its first window,
    the failing run at its last window ending BEFORE failure — the model's honest view of a
    device about to fail, not a post-failure saturation the model was never trained on.
    """

    name: str
    lifecycle_id: str
    health_score: float
    pttf_hours: float
    #: True when PTTF sits at the top of the range the model was trained on, so it must be
    #: read as "at least this long" — surfaced (not dropped) so a large PTTF is not presented
    #: as an exact estimate. A healthy demo device is censored, so this is normally True for it.
    pttf_out_of_range: bool
    status: TwinStatus


class ModelCardResponse(BaseModel):
    """The trained-model card + the two-dataset comparison (scored items 3.1 and 3.2)."""

    model_version: str
    #: Keyed by target (`health`, `pttf`).
    pipelines: dict[str, EstimatorCard]
    metrics: dict[str, MetricPair]
    data_sha256: str
    #: SHA-256 of the loaded `model.pkl` bytes — provenance a judge can recompute with
    #: `sha256sum` against the running image (item 3.1). Distinct from `data_sha256`,
    #: which hashes the training corpus.
    artifact_sha256: str
    created_from: dict[str, int] = Field(default_factory=dict)
    censoring: dict[str, Any] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)
    #: [healthy, degraded], scored live through the loaded artifact (item 3.2).
    datasets: list[DatasetScore] = Field(default_factory=list)
    simulated: bool = True


# ── curated real data (PR-6, ผนวก ๕/๖ role dashboards) ─────────────────────────────────
#
# These are the ONLY values in this API that are not simulated. They come from
# `data/curated/water_sold_by_branch.csv` — real PWA water-sold figures for 234 branches
# over 39 months — so none of them carries a `simulated` flag, and none of them may be
# rendered with a SIMULATED marker either. Mislabelling real data is the mirror image of
# the honesty rule and is just as wrong.
#
# Identity note: a branch IS its `branch_code`. Labels are not stable — code 5551014 is
# recorded as บ้านนาสาร in earlier months and เวียงสระ in later ones, which is why the
# dataset has 234 codes but 235 labels. See `simulator/app/roster.py`.


class RegionTotal(BaseModel):
    """One region's share of a month's national total."""

    region: int
    water_sold_m3: float
    #: COUNT DISTINCT branch_code reporting in that month.
    branch_count: int


class RegionRollup(BaseModel):
    """National roll-up for one month (ผนวก ๕ §2.1)."""

    month: str = Field(..., description="YYYY-MM")
    total_m3: float
    #: COUNT DISTINCT branch_code nationally. 234 for a complete month, never 235.
    branch_count: int
    #: Sorted by water_sold_m3 descending.
    regions: list[RegionTotal] = Field(default_factory=list)


class BranchRow(BaseModel):
    """One row of a region's branch league table (ผนวก ๖ §2.1)."""

    #: 1-based over the DEFAULT sort (volume desc) and STORED, so a client-side re-sort
    #: does not renumber it — rank means "rank by volume", not "row position"
    #: (design/INTERACTIONS.md §Sorting).
    rank: int
    branch_code: str
    #: The label recorded in THIS month's row. A per-month table shows the name in use
    #: that month; no cross-month reconciliation is applied here.
    branch: str
    province: str
    region: int
    water_sold_m3: float
    #: None — never 0.0 — when the comparison month has no row for this branch_code, or
    #: when its baseline is 0 (a zero baseline has no defined percentage change).
    mom_pct: float | None = None
    yoy_pct: float | None = None


class SeriesPoint(BaseModel):
    """One month of one branch's history."""

    month: str
    water_sold_m3: float


class BranchSeries(BaseModel):
    """A single branch's monthly history (ผนวก ๗)."""

    branch_code: str
    #: Resolved AS-OF the latest month present for this code, so the header describes the
    #: current network rather than a union of history.
    branch: str
    province: str
    region: int
    #: Ascending by month. Gaps are NOT filled — a missing month is absent, not zero.
    points: list[SeriesPoint] = Field(default_factory=list)


class CuratedMonths(BaseModel):
    """Months available in the curated dataset."""

    months: list[str] = Field(default_factory=list)
    count: int


class NationalSeriesPoint(BaseModel):
    """One month of the national roll-up: the numbers a trend line and MoM/YoY need."""

    month: str = Field(..., description="YYYY-MM")
    total_m3: float
    #: COUNT DISTINCT branch_code reporting that month.
    branch_count: int


class NationalSeries(BaseModel):
    """The whole national history in one call (PR-10).

    Powers the executive trend line and national MoM/YoY without the client making one request
    per month. Ascending by month; each point equals `national(month)` reduced to its totals.
    REAL data — never carries a `simulated` marker.
    """

    points: list[NationalSeriesPoint] = Field(default_factory=list)


class CuratedTrust(BaseModel):
    """Provenance & integrity of the REAL curated dataset (Path D, PR-D1).

    Every field is MEASURED from the loaded data, never synthesised — this is the honest
    counterpart to the SIMULATED marker: it certifies, on screen, which figures are real PWA
    data and how complete they are. `skipped_rows` surfaces any quarantined (non-finite /
    negative / unparseable) volume so integrity is visible rather than implied.
    """

    #: The source file the data was loaded from (basename, e.g. `water_sold_by_branch.csv`).
    source: str
    #: Distinct (branch_code, month) records loaded.
    record_count: int
    #: Distinct branch_code (234 for the committed dataset).
    branch_count: int
    #: Distinct regions present (10 for the committed dataset).
    region_count: int
    #: Number of months present.
    month_count: int
    first_month: str | None = None
    last_month: str | None = None
    #: Rows quarantined at load (0 for the committed dataset).
    skipped_rows: int


# ── digital twin topology (slice S4a, scored items 2.1 / 2.3 / 2.4) ────────────────────
#
# The topology, its coordinates and the 200 Map Ta Phut customer ids are SIMULATED —
# generated by `scripts/seed_db.py` (PR-I), with no real customer PII. Only `branch` comes
# from the real curated roster. Coordinates are SCHEMATIC (a process diagram), not GIS.


class TwinNode(BaseModel):
    """A junction in the process schematic."""

    node: str
    x: float
    y: float
    kind: ProcessNodeKind
    label: str


class TwinPipe(BaseModel):
    """One edge, with the geometry needed to draw it.

    `pipe_id` is NOT unique: the primary key is (pipe_id, from_node, to_node), so a single
    id can name several edges and every one of them matters to an impact query.
    """

    pipe_id: str
    from_node: str
    to_node: str
    dma: str | None = None
    x1: float
    y1: float
    x2: float
    y2: float


class TwinDeviceView(BaseModel):
    """A device placed on the schematic, with its latest known status."""

    asset_id: str
    kind: DeviceKind
    node: str
    x: float
    y: float
    dma: str | None = None
    status: TwinStatus = "nodata"
    simulated: bool = True


class TwinTopology(BaseModel):
    """Everything `ProcessSchematic` needs to draw itself — nothing hardcoded client-side."""

    nodes: list[TwinNode] = Field(default_factory=list)
    pipes: list[TwinPipe] = Field(default_factory=list)
    devices: list[TwinDeviceView] = Field(default_factory=list)
    simulated: bool = True


class EquipmentStatusItem(BaseModel):
    """One real roster identity with its latest simulated demo-health status."""

    asset_id: str
    kind: DeviceKind
    status: TwinStatus = "nodata"
    simulated: bool = True


class EquipmentStatusResponse(BaseModel):
    """The fixed-size operator-demo roster rendered by the equipment bento."""

    total: int
    equipment: list[EquipmentStatusItem] = Field(default_factory=list)
    simulated: bool = True


class TypeBreakdown(BaseModel):
    """Distinct affected accounts per PWA top-level customer type (PR-I, item 2.4).

    1 = residential/other, 2 = government/small business, 3 = state enterprise/industry/large
    business. The three sum to `ImpactResponse.count`.
    """

    type_1: int = 0
    type_2: int = 0
    type_3: int = 0


class AffectedCustomer(BaseModel):
    """A service point downstream of a failed pipe. SIMULATED — a generated id, no PII.

    The enriched fields are populated only when the Map Ta Phut impact feature is on
    (`MTP_CUSTOMER_IMPACT_ENABLED`); otherwise they are `null` (PR-I contract "null when off").
    """

    customer_id: str
    node: str
    area: str
    branch: str
    type_code: int | None = None
    subtype_code: int | None = None
    account_no: str | None = None
    meter_no: str | None = None
    latest_usage_m3: int | None = None


class ImpactResponse(BaseModel):
    """Who loses water when `pipe_id` fails (scored item 2.4).

    `zone` and `type_breakdown` are populated only when the Map Ta Phut impact feature is on;
    otherwise `null`. The count is always the number of distinct affected service points.
    """

    pipe_id: str
    #: Every edge traversed, sorted. More than one edge can share `pipe_id`.
    affected_pipe_ids: list[str] = Field(default_factory=list)
    #: Deduplicated by customer_id and sorted by it, so the UI does not reshuffle.
    customers: list[AffectedCustomer] = Field(default_factory=list)
    count: int = 0
    simulated: bool = True
    #: The simulated low-pressure zone id (e.g. "MTP-LPZ-01"); null when the feature is off.
    zone: str | None = None
    #: Distinct accounts per top-level type; null when the feature is off.
    type_breakdown: TypeBreakdown | None = None


class DemoMeterReading(BaseModel):
    """One closed monthly meter period. Integer m³ so `usage = reading − previous` is exact."""

    period: str
    previous_reading_m3: int
    reading_m3: int
    usage_m3: int


class DemoCustomerDetail(BaseModel):
    """One SIMULATED Map Ta Phut account plus its 12-month reading history (PR-I).

    Served by `GET /api/twin/customers/{customer_id}` only when the impact feature is on. Every
    field is synthetic (`SIM-MTP-*`, `จำลอง` address); no real customer data exists here.
    """

    customer_id: str
    account_no: str
    meter_no: str
    type_code: int
    subtype_code: int
    meter_size: str
    pressure_zone_id: str
    address_label: str
    area: str
    branch: str
    profile_version: str
    readings: list[DemoMeterReading] = Field(default_factory=list)
    simulated: bool = True


class ImpactZoneFeature(BaseModel):
    """One GeoJSON feature of the simulated low-pressure footprint."""

    type: Literal["Feature"]
    properties: dict[str, Any]
    geometry: dict[str, Any]


class ImpactZoneCollection(BaseModel):
    """The simulated low-pressure footprint served by `GET /api/twin/gis/impact-zones`.

    A coarse polygon around the demo Map Ta Phut zone — a geographic AREA, never a customer
    point. `provenance` is pinned SIMULATED so this can never be mistaken for real GIS geometry.
    """

    type: Literal["FeatureCollection"]
    scenario_id: str
    zone_id: str
    provenance: Literal["SIMULATED_LOW_PRESSURE_FOOTPRINT"]
    features: list[ImpactZoneFeature] = Field(default_factory=list)
    simulated: bool = True


class SecResponse(BaseModel):
    """Specific Energy Consumption, kWh/m3 (scored item 2.3).

    A known asset with no usable pair returns 200 with `sec_kwh_per_m3 = None` and a
    `detail`, mirroring how `/api/health` reports `nodata`. 404 is reserved for an asset
    that is not on the roster at all. A confident number computed from two readings taken
    far apart is worse than an em dash.
    """

    asset_id: str
    sec_kwh_per_m3: float | None = None
    power_kw: float | None = None
    flow_m3h: float | None = None
    #: Each signal carries its OWN timestamp: telemetry stores one signal per row and the
    #: simulator cycles signals, so the two readings normally differ in time.
    power_observed_at: datetime | None = None
    flow_observed_at: datetime | None = None
    #: |power_observed_at - flow_observed_at| in seconds; None when either is missing.
    skew_s: float | None = None
    simulated: bool = True
    detail: str | None = None


class SignalBand(BaseModel):
    """One signal's plausible operating band, exposed so the twin can classify direction."""

    low: float
    high: float


class BandsResponse(BaseModel):
    """The physical operating bands, keyed by signal (scored item 2.4).

    Read-only static constants. The frontend uses them to distinguish a pressure DROP
    (value below `low`) from a spike (value above `high`) without hardcoding thresholds.
    """

    bands: dict[str, SignalBand]
    simulated: bool = True


# ── Rayong pipe-GIS bundle (PR-G, criterion 2 realism) ─────────────────────────────────
#
# These validate the manifest the offline builder wrote (scripts/build_pipe_gis.py — the
# two must change together; test_build_pipe_gis.py cross-checks a built manifest against
# this schema). Provenance fields are Literals and `extra="forbid"` on purpose: a bundle
# claiming anything stronger than the recorded evidence boundary — or smuggling fields
# this schema never reviewed — must FAIL validation, not be served.

#: A property value the builder's allowlist can emit.
GisPropertyValue = str | int | float | None

#: The EXACT public property keys the builder's allowlist emits (snake_case), and the
#: ONLY keys any served feature or the binding snapshot may carry. Cross-checked against
#: the builder's `PROPERTY_ALLOWLIST.values()` by test_build_pipe_gis.py so the two can
#: never drift. A re-signed bundle smuggling `remark`, `_createdBy`, mongo ids, or any
#: other KEY — in `properties`, on a feature, inside `geometry`, or on the collection
#: itself — is refused at serve time (docs/data/pipe-ry-provenance.md §3): the digest only
#: proves bytes are unchanged, not that they stayed inside the reviewed surface. (Values
#: within the allowlisted public columns ARE the public data, not a smuggle channel.)
GIS_PUBLIC_PROPERTY_KEYS: frozenset[str] = frozenset(
    {
        "pipe_id",
        "global_id",
        "project_name",
        "asset_code",
        "pipe_type",
        "grade",
        "size_mm",
        "pipe_class",
        "function_id",
        "laying_id",
        "product_id",
        "depth_m",
        "length_m",
        "year_installed",
        "location",
        "pwa_code",
    }
)

#: The one PWA branch code the audited Rayong source carries on every record
#: (docs/data/pipe-ry-provenance.md §Source). The builder enforces it before labelling a
#: bundle REAL; the manifest records that it did, and this schema refuses a bundle whose
#: audit claims any other branch — a different code is a different (wrong) shapefile.
AUDITED_BRANCH_CODE = "5531021"

#: Exact counts of the independently audited Rayong delivery. These are repeated in the
#: offline builder and cross-checked by tests because the API image deliberately does not
#: import build-time GIS tooling.
AUDITED_FULL_COUNT = 9273
AUDITED_FOCUS_COUNT = 19

#: THE official figure (docs/data/pipe-ry-provenance.md). One constant, one source of
#: truth: `EnergyReference` refuses a manifest that deviates in ANY field, because a
#: different value/unit/year/operator/source would be an unsourced energy claim in a
#: judge-facing UI.
OFFICIAL_ENERGY_REFERENCE: dict[str, str | int | float | bool] = {
    "value_kwh_per_m3": 0.54,
    "unit": "kWh/m³",
    "year": 2025,
    "operator": "East Water",
    "source_url": (
        "https://www.eastwater.com/en/sustainability/sustainability-overview/"
        "environment-dimension/energy-management"
    ),
}


class GisFileDigest(BaseModel):
    """One source file's identity: content hash + size."""

    model_config = ConfigDict(extra="forbid")

    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    bytes: int = Field(gt=0)


class GisSourceAudit(BaseModel):
    """The source-identity contract the builder ENFORCED before labelling this bundle
    REAL (rayong-pipe-gis-sec-plan; PR-R3 finding 2).

    This is a BUILD-TIME assertion recorded in the manifest: the builder refused to emit
    the bundle unless every record carried the audited branch code and `globalId` was
    unique, and `_verify_source_audit_counts` cross-checks any pinned counts against the
    served datasets. It is NOT serve-time tamper-evidence — the manifest is not itself
    signed, so an adversary who controls both the bundle bytes and the manifest can
    re-assert these two literals (PR-R3 QCHECK round 2). Authenticity of such a bundle
    rests on the deployment trust boundary (permission-gated, operator-provisioned,
    git-ignored; docs/data/pipe-ry-provenance.md §Permission/§Non-claims), not on this
    schema. What this schema DOES guarantee: a bundle the honest builder produced cannot
    lose its identity record, and one claiming a different branch or
    `global_id_unique=false` is refused. `expected_full`/`expected_focus` record the
    non-overridable audited count contract (9,273/19)."""

    model_config = ConfigDict(extra="forbid")

    branch_code: str
    global_id_unique: Literal[True]
    expected_full: int = Field(gt=0)
    expected_focus: int = Field(gt=0)

    @model_validator(mode="after")
    def _branch_is_the_audited_one(self) -> GisSourceAudit:
        if self.branch_code != AUDITED_BRANCH_CODE:
            raise ValueError(
                f"source audit branch {self.branch_code!r} is not the audited Rayong "
                f"branch {AUDITED_BRANCH_CODE!r}"
            )
        if self.expected_full != AUDITED_FULL_COUNT:
            raise ValueError(
                f"source audit full count {self.expected_full} is not the audited "
                f"Rayong count {AUDITED_FULL_COUNT}"
            )
        if self.expected_focus != AUDITED_FOCUS_COUNT:
            raise ValueError(
                f"source audit focus count {self.expected_focus} is not the audited "
                f"Map Ta Phut count {AUDITED_FOCUS_COUNT}"
            )
        return self


class GisSource(BaseModel):
    """The audited source dataset the bundle was built from."""

    model_config = ConfigDict(extra="forbid")

    dataset: Literal["PIPE RY (Rayong pipe GIS)"]
    crs: Literal["EPSG:32647"]
    output_crs: Literal["EPSG:4326"]
    feature_count: int = Field(gt=0)
    fingerprint_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    files: dict[str, GisFileDigest]
    audit: GisSourceAudit

    @model_validator(mode="after")
    def _source_filenames_are_public_and_expected(self) -> GisSource:
        required = {"PIPE RY.shp", "PIPE RY.dbf", "PIPE RY.shx", "PIPE RY.prj"}
        allowed = required | {"PIPE RY.cpg", "PIPE RY.qmd"}
        actual = set(self.files)
        if not required.issubset(actual) or not actual.issubset(allowed):
            raise ValueError(
                "source file names differ from the reviewed PIPE RY sidecar set"
            )
        return self


class GisDatasetSummary(BaseModel):
    """One served GeoJSON file: name, counts, bounds, and its own digest."""

    model_config = ConfigDict(extra="forbid")

    file: str
    feature_count: int = Field(gt=0)
    #: [west, south, east, north] in WGS84 degrees.
    bounds_wgs84: list[float] = Field(min_length=4, max_length=4)
    length_m: float = Field(gt=0)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    bytes: int = Field(gt=0)


class GisDemoBinding(BaseModel):
    """The explicit demo crosswalk: scenario asset -> one real source pipe.

    The attachment is a demo decision, not surveyed truth — `placement` can only ever
    say SIMULATED (rayong-pipe-gis-sec-plan decision 6).
    """

    model_config = ConfigDict(extra="forbid")

    scenario_asset_id: Literal["P-2"]
    pipe_id: int
    rule: str = Field(
        pattern=(
            r"^(?:longest Map Ta Phut focus pipe, ties broken by lowest pipe id|"
            r"configured pipe id [0-9]+)$"
        ),
        max_length=80,
    )
    midpoint_wgs84: list[float] = Field(min_length=2, max_length=2)
    placement: Literal["SIMULATED"]
    properties: dict[str, GisPropertyValue]

    @model_validator(mode="after")
    def _properties_within_allowlist(self) -> GisDemoBinding:
        extra = set(self.properties) - GIS_PUBLIC_PROPERTY_KEYS
        if extra:
            raise ValueError(
                f"demo binding exposes non-allowlisted properties: {sorted(extra)}"
            )
        return self


class GisProvenance(BaseModel):
    """The evidence boundary, field by field. Geometry/attributes come from the delivered
    shapefile (REAL); the asset binding and marker placement are demo decisions."""

    model_config = ConfigDict(extra="forbid")

    geometry: Literal["REAL"]
    attributes: Literal["REAL"]
    binding: Literal["SIMULATED"]
    placement: Literal["SIMULATED"]
    distribution: Literal[
        "Source-derived artifacts stay local and git-ignored until the data owner "
        "records redistribution permission (docs/data/pipe-ry-provenance.md)."
    ]


class EnergyReference(BaseModel):
    """East Water's official 2025 water-grid figure — system-wide CONTEXT only.

    Every field is pinned to `OFFICIAL_ENERGY_REFERENCE` (a float cannot be a `Literal`,
    hence the validator), and `station_specific` is `Literal[False]`: no verified public
    evidence gives any station's SEC, so a manifest claiming one — or claiming any other
    figure, year, unit, operator, or source — is refused at validation.
    """

    model_config = ConfigDict(extra="forbid")

    value_kwh_per_m3: float
    unit: str
    year: int
    scope: Literal["system-wide"]
    operator: str
    source_url: str
    station_specific: Literal[False]

    @model_validator(mode="after")
    def _pin_to_official(self) -> EnergyReference:
        actual = {field: getattr(self, field) for field in OFFICIAL_ENERGY_REFERENCE}
        if actual != OFFICIAL_ENERGY_REFERENCE:
            raise ValueError(
                f"energy reference deviates from the official figure: {actual!r} != "
                f"{OFFICIAL_ENERGY_REFERENCE!r}"
            )
        return self


class GisManifest(BaseModel):
    """The bundle manifest served verbatim at /api/twin/gis/manifest."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["pipe-ry-gis-1"]
    generated_at: datetime
    source: GisSource
    datasets: dict[str, GisDatasetSummary]
    demo_binding: GisDemoBinding
    provenance: GisProvenance
    energy_reference: EnergyReference

    @model_validator(mode="after")
    def _datasets_are_the_reviewed_fixed_bundle(self) -> GisManifest:
        if set(self.datasets) != {"full", "map-ta-phut"}:
            raise ValueError("manifest datasets must be exactly full and map-ta-phut")
        if self.datasets["full"].file != "network.geojson":
            raise ValueError("full dataset must be network.geojson")
        if self.datasets["map-ta-phut"].file != "map_ta_phut.geojson":
            raise ValueError("focus dataset must be map_ta_phut.geojson")
        if self.source.feature_count != self.datasets["full"].feature_count:
            raise ValueError("source feature count must equal the full dataset count")
        return self
