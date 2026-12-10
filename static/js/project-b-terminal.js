"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const els = {
    instrument: $("instrument"), timeframe: $("timeframe"), hypothesis: $("hypothesis"),
    replayMode: $("replay-mode"), decisionCutoff: $("decision-cutoff"),
    replayModeHelp: $("replay-mode-help"),
    nativeRefreshState: $("native-refresh-state"),
    openingRange: $("opening-range-bars"), confirm: $("confirm-alsi"), chart: $("price-chart"),
    rsiChart: $("rsi-chart"), tooltip: $("chart-tooltip"), dataState: $("data-state"),
    modeLabel: $("mode-label"), modeNote: $("mode-note"), fixtureBadge: $("fixture-badge"),
    chartNote: $("chart-note"), latestClock: $("latest-clock"),
    sourceReceiptClock: $("source-receipt-clock"), contractStateNote: $("contract-state-note"),
    signalStatus: $("signal-status"), signalDetails: $("signal-details"),
    signalLineage: $("signal-lineage"), simulate: $("simulate-trade"), tradeStatus: $("trade-status"),
    lifecycle: $("lifecycle"), approve: $("approve-paper"), copy: $("copy-ticket"),
    ticket: $("paper-ticket"), ticketStatus: $("ticket-status"), save: $("save-report"),
    reportStatus: $("report-status"), journal: $("replay-journal"), riskOutput: $("risk-output"),
    drawingStatus: $("drawing-status"), riskPercent: $("risk-percent"),
    riskAggression: $("risk-aggression"), riskAggressionValue: $("risk-aggression-value"),
    capital: $("capital"), pointValue: $("point-value"), marginPerContract: $("margin-per-contract"),
    stopPoints: $("stop-points"), roundTripCost: $("round-trip-cost"),
    assumptionLabel: $("assumption-label"), assumptionContract: $("assumption-contract"),
    assumptionExpiry: $("assumption-expiry"), tickSize: $("tick-size"),
    slippageTicks: $("slippage-ticks"), dailyRiskLimit: $("daily-risk-limit"),
    dailyRiskUsed: $("daily-risk-used"),
    matrixMode: $("matrix-replay-mode"), matrixInstrument: $("matrix-instrument"),
    matrixButton: $("load-matrix"), matrixStatus: $("matrix-status"),
    matrixCaption: $("matrix-caption"), matrixBody: $("matrix-body"),
    matrixDetail: $("matrix-detail"),
    alertStatus: $("alert-status"), alertJournal: $("replay-alerts"),
    manualEntryForm: $("manual-entry-form"), manualEntryStatus: $("manual-entry-status"),
    manualPositions: $("manual-positions"),
    portfolioReconciliationStatus: $("portfolio-reconciliation-status"),
    brokerOnlyPositions: $("broker-only-positions"),
    worksheetContext: $("worksheet-context"), contractReference: $("contract-reference"),
    worksheetEntry: $("worksheet-entry"), worksheetStop: $("worksheet-stop"),
    worksheetTarget: $("worksheet-target"), worksheetUseSignal: $("worksheet-use-signal"),
    worksheetUseRisk: $("worksheet-use-risk"), worksheetResult: $("worksheet-result"),
    worksheetStatus: $("worksheet-status"), entryConditionForm: $("entry-condition-form"),
  };
  let portfolioReconciliationRequest = null;

  function requestPortfolioReconciliation() {
    if (!portfolioReconciliationRequest) {
      portfolioReconciliationRequest = requestJson("/api/project-b/portfolio-reconciliation")
        .finally(() => {
          portfolioReconciliationRequest = null;
        });
    }
    return portfolioReconciliationRequest;
  }
  const PREFERENCES_KEY = "project-b:terminal-preferences:v1";
  const REPLAY_MODES = ["LATEST_RETAINED", "ACQUISITION_AS_OF", "LEGACY_RECOVERY_AS_OF"];
  let packet = null;
  let loadRequestId = 0;
  let persistedPosition = null;
  let reportReceipt = null;
  let drawMode = null;
  let anchors = [];
  let visibleCount = 23;
  let offset = 0;
  let riskRequestId = 0;
  let manualLoadId = 0;
  let manualPositionRows = [];
  let portfolioReconciliation = null;
  let portfolioReconciliationError = null;
  let contractReferenceData = null;
  let lastRiskResult = null;
  let referenceRequestId = 0;

  const escapeText = (value) => String(value).replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[c]));
  const money = (value) => "R" + Number(value).toFixed(2);
  const inSast = (value) => new Intl.DateTimeFormat("en-ZA", {
    timeZone: "Africa/Johannesburg", dateStyle: "medium", timeStyle: "medium"
  }).format(new Date(value));
  const isViewPointData = (state) =>
    state === "REPLAY_NATIVE_VIEWPOINT_CAPTURE" || state === "REPLAY_NATIVE_VIEWPOINT_TIMELINE";
  const replaySourceBars = (fixture) => Array.isArray(fixture?.bars_native)
    ? fixture.bars_native
    : fixture?.bars_5m;

  async function recordWorkflowCondition(condition) {
    return requestJson("/api/project-b/workflow-alerts", {
      method: "POST",
      body: JSON.stringify(condition),
    });
  }

  async function renderRiskBudget() {
    const riskPercent = Number(els.riskPercent.value);
    const minimumRiskPercent = Number(els.riskPercent.min);
    const maximumRiskPercent = Number(els.riskPercent.max);
    const validRiskPercent = Number.isFinite(riskPercent) && riskPercent >= minimumRiskPercent && riskPercent <= maximumRiskPercent;
    els.riskPercent.setAttribute("aria-invalid", String(!validRiskPercent));
    if (!validRiskPercent) {
      els.riskOutput.textContent = `Enter a risk percentage from ${minimumRiskPercent}% to ${maximumRiskPercent}%. No size was calculated.`;
      return;
    }
    const requestId = ++riskRequestId;
    els.riskOutput.textContent = "Calculating the explicitly labelled research scenario…";
    try {
      const result = await requestJson("/api/project-b/research-risk", {
        method: "POST",
        body: JSON.stringify({
          contract_id: els.assumptionContract.value,
          expiry_date: els.assumptionExpiry.value,
          assumption_label: els.assumptionLabel.value,
          currency: "ZAR",
          capital_zar: els.capital.value,
          risk_percent: els.riskPercent.value,
          point_value_zar_per_point: els.pointValue.value,
          tick_size_points: els.tickSize.value,
          margin_zar_per_contract: els.marginPerContract.value,
          stop_distance_points: els.stopPoints.value,
          round_trip_cost_zar_per_contract: els.roundTripCost.value,
          slippage_ticks: els.slippageTicks.value,
          daily_risk_limit_zar: els.dailyRiskLimit.value,
          daily_risk_used_zar: els.dailyRiskUsed.value,
        }),
      });
      if (requestId !== riskRequestId) return;
      if (result.status === "UNAVAILABLE") {
        lastRiskResult = null;
        els.riskOutput.textContent = `UNAVAILABLE · no size calculated. Missing: ${result.missing_inputs.join(", ")}.`;
        renderWorksheet();
        return;
      }
      lastRiskResult = result;
      els.riskOutput.textContent =
        `${result.status} · ${result.whole_contract_count} whole contract(s) · ` +
        `risk budget ${money(result.risk_budget_zar)} · tick-rounded stop ` +
        `${result.tick_rounded_stop_distance_points} points · risk/contract ` +
        `${money(result.risk_per_contract_zar)} · planned risk ${money(result.planned_risk_zar)} · ` +
        `daily risk remaining ${money(result.daily_risk_remaining_before_zar)} before / ` +
        `${money(result.daily_risk_remaining_after_zar)} after · assumed margin ` +
        `${money(result.margin_used_zar)} · remaining scenario capital ` +
        `${money(result.capital_remaining_after_margin_zar)} · binding limit(s): ` +
        `${result.binding_limits.join(", ")}. ${result.reason}`;
      renderWorksheet();
      const contractId = els.assumptionContract.value.trim();
      if (contractId) {
        try {
          await recordWorkflowCondition({
            condition_type: "RISK_LIMIT",
            state: result.whole_contract_count ? "WITHIN_LIMIT" : "BLOCKED",
            condition_id: `${contractId}:${els.assumptionLabel.value.trim() || "unnamed-scenario"}`,
            contract_id: contractId,
            instrument_id: packet?.fixture?.instrument_id || contractId,
            source_timestamp: new Date().toISOString(),
            source_label: "Owner-supplied research scenario",
            details: {
              whole_contract_count: result.whole_contract_count,
              planned_risk_zar: result.planned_risk_zar,
              binding_limits: result.binding_limits,
              research_scenario_only: true,
              broker_terms_verified: false,
            },
          });
          await renderAlerts();
        } catch (error) {
          els.worksheetStatus.textContent =
            "Risk scenario calculated, but its local risk-limit alert could not be saved: " + error.message;
        }
      }
    } catch (error) {
      if (requestId === riskRequestId) {
        lastRiskResult = null;
        els.riskOutput.textContent = "Research scenario was not calculated: " + error.message;
        renderWorksheet();
      }
    }
  }

  function markRiskScenarioDirty() {
    riskRequestId += 1;
    lastRiskResult = null;
    els.riskOutput.textContent = "Scenario inputs changed. Recalculate to obtain an updated research-only result.";
    renderWorksheet();
  }

  function appendCell(row, value, className = "") {
    const cell = document.createElement("td");
    if (className) cell.className = className;
    cell.textContent = value;
    row.appendChild(cell);
    return cell;
  }

  function hypothesisLabel(row) {
    const labels = {
      opening_range_breakout: "Opening-range breakout",
      vwap_trend_continuation: "VWAP trend continuation",
      impulse_long: "Impulse long",
      impulse_short: "Impulse short",
    };
    const base = labels[row.hypothesis_id] || row.hypothesis_id;
    return row.variant === "EXACT_TIME_ALSI_CONFIRMATION"
      ? `${base} · exact-time ALSI confirmation`
      : base;
  }

  function renderMatrixRows(payload) {
    els.matrixBody.replaceChildren();
    for (const summary of payload.summaries) {
      const row = document.createElement("tr");
      appendCell(row, `${summary.instrument_id} · ${summary.contract_id}`);
      appendCell(row, hypothesisLabel(summary));
      appendCell(row, `${summary.long_signals} / ${summary.short_signals}`, "count-pair");
      appendCell(row, String(summary.eligible_decisions));
      appendCell(row, String(summary.unavailable_evaluations));
      appendCell(row, String(summary.neutral_outcomes));
      appendCell(row,
        `${summary.available_observations} observations · ${summary.session_coverage_count} sessions · ` +
        `${summary.unique_missing_five_minute_slots ?? "n/a"} missing 5m slots`);
      const reasons = Object.entries(summary.rejection_reasons || {});
      const exclusions = Object.entries(summary.cutoff_exclusion_occurrences || {});
      appendCell(row,
        reasons.length
          ? reasons.map(([reason, count]) => `${reason}: ${count}`).join("; ")
          : exclusions.length
            ? `No rejection · cutoff exclusions: ${exclusions.map(([reason, count]) => `${reason}: ${count}`).join("; ")}`
            : "No recorded rejection",
        "reason-list");
      appendCell(row, summary.latest_decision_timestamp_utc || "No decision");
      const detailCell = appendCell(row, "");
      const detailButton = document.createElement("button");
      detailButton.type = "button";
      detailButton.className = "detail-button";
      detailButton.textContent = "Inspect latest";
      detailButton.disabled = !summary.latest_evaluation_id;
      detailButton.dataset.evaluationId = summary.latest_evaluation_id || "";
      detailCell.appendChild(detailButton);
      els.matrixBody.appendChild(row);
    }
    els.matrixCaption.textContent =
      `${payload.summaries.length} summary rows · ${payload.replay_mode} · ` +
      `source store SHA-256 ${payload.source_store_sha256}`;
  }

  function renderMatrixDetail(detail) {
    els.matrixDetail.replaceChildren();
    const title = document.createElement("strong");
    title.textContent = `${detail.contract_id} · ${hypothesisLabel(detail)} · ${detail.signal_side}`;
    els.matrixDetail.appendChild(title);
    const definition = document.createElement("dl");
    const fields = [
      ["Replay mode", detail.replay_mode],
      ["Decision timestamp (UTC)", detail.decision_timestamp_utc],
      ["Selection cutoff (UTC)", detail.selection_cutoff_utc],
      ["Decision availability", detail.signal_available ? "Eligible evaluation" : `Unavailable: ${detail.unavailable_reason}`],
      ["Counts", `eligible ${detail.eligible_decisions}; unavailable ${detail.unavailable_evaluations}; neutral ${detail.neutral_outcomes}`],
      ["Input observation IDs", detail.input_record_ids.join(", ") || "None"],
      ["Input provenance references", detail.input_observation_refs.join(", ") || "None"],
      ["Available context", `${detail.context_record_count} retained records; returned ${detail.context_record_ids.length}${detail.provenance_truncated ? " (detail capped)" : ""}`],
      ["Point-in-time claim", "None; recorded clocks do not establish provider publication time."],
    ];
    for (const [label, value] of fields) {
      const term = document.createElement("dt");
      term.textContent = label;
      const description = document.createElement("dd");
      description.textContent = value;
      definition.append(term, description);
    }
    els.matrixDetail.appendChild(definition);
    const provenanceHeading = document.createElement("p");
    provenanceHeading.textContent = "Selected and input source/revision provenance:";
    els.matrixDetail.appendChild(provenanceHeading);
    const list = document.createElement("ul");
    for (const item of detail.source_provenance) {
      const line = document.createElement("li");
      const clocks = item.source_provenance.map(receipt =>
        `${receipt.clock_basis}: eligible ${receipt.effective_eligibility_at_utc}; ` +
        `download ${receipt.download_completed_at_utc || "n/a"}; ` +
        `acquired ${receipt.acquired_at_utc || "n/a"}; ` +
        `legacy recovery ${receipt.legacy_recovery_at_utc || "n/a"}`
      ).join(" | ");
      line.textContent =
        `${item.role} · ${item.instrument_id} · ${item.contract_id} · ${item.interval_end_utc} · ` +
        `revision ${item.selected_revision || "ambiguous"} / ${item.retained_revision_count} · ` +
        `${item.revision_status} · ${item.source_version} · ${clocks || "No capture clock receipt"}`;
      list.appendChild(line);
    }
    els.matrixDetail.appendChild(list);
  }

  async function loadHypothesisMatrix() {
    els.matrixButton.disabled = true;
    els.matrixStatus.textContent = "Loading summary-level frozen evaluations…";
    const query = new URLSearchParams({
      replay_mode: els.matrixMode.value,
      instrument_id: els.matrixInstrument.value,
    });
    try {
      const payload = await requestJson("/api/project-b/hypothesis-matrix?" + query);
      if (payload.state !== "READ_ONLY_FROZEN_HYPOTHESIS_MATRIX" || !Array.isArray(payload.summaries)) {
        throw new Error("The frozen comparison response was incomplete.");
      }
      renderMatrixRows(payload);
      els.matrixStatus.textContent =
        `${payload.replay_mode_description} No performance or point-in-time claim is made.`;
    } catch (error) {
      els.matrixBody.replaceChildren();
      els.matrixCaption.textContent = "Frozen comparison unavailable.";
      els.matrixStatus.textContent = "Comparison was not loaded: " + error.message;
    } finally {
      els.matrixButton.disabled = false;
    }
  }

  function restorePreferences() {
    try {
      const preferences = JSON.parse(localStorage.getItem(PREFERENCES_KEY) || "{}");
      for (const id of ["instrument", "timeframe", "hypothesis"]) {
        if (preferences[id] && [...$(id).options].some(option => option.value === preferences[id])) $(id).value = preferences[id];
      }
      const range = Number(preferences.openingRange);
      if (Number.isInteger(range) && range >= 1 && range <= 10) els.openingRange.value = String(range);
      const riskPercent = Number(preferences.riskPercent);
      if (Number.isFinite(riskPercent) && riskPercent >= 0.01 && riskPercent <= 5) {
        els.riskPercent.value = String(riskPercent);
        els.riskAggression.value = String(riskPercent);
        els.riskAggressionValue.textContent = `${riskPercent.toFixed(2)}%`;
      }
      for (const id of ["confirm-alsi", "indicator-sma", "indicator-vwap", "indicator-rsi"]) {
        if (typeof preferences[id] === "boolean") $(id).checked = preferences[id];
      }
    } catch {
      // A damaged or disabled preference store leaves the safe page defaults in place.
    }
  }

  function savePreferences() {
    try {
      localStorage.setItem(PREFERENCES_KEY, JSON.stringify({
        instrument: els.instrument.value,
        timeframe: els.timeframe.value,
        hypothesis: els.hypothesis.value,
        openingRange: els.openingRange.value,
        riskPercent: els.riskPercent.value,
        "confirm-alsi": els.confirm.checked,
        "indicator-sma": $("indicator-sma").checked,
        "indicator-vwap": $("indicator-vwap").checked,
        "indicator-rsi": $("indicator-rsi").checked,
      }));
    } catch {
      // Preferences are optional; a denied localStorage write does not block research.
    }
  }

  function currentUrl() {
    const confirmAlsI = els.instrument.value === "ALMI_FIXTURE" && els.confirm.checked;
    const query = new URLSearchParams({
      instrument: els.instrument.value,
      timeframe: els.timeframe.value,
      hypothesis: els.hypothesis.value,
      opening_range_bars: els.openingRange.value,
      confirm_alsi: confirmAlsI ? "1" : "0",
    });
    query.set("replay_mode", els.replayMode.value);
    if (els.replayMode.value !== "LATEST_RETAINED" && els.decisionCutoff.value.trim()) {
      query.set("decision_cutoff_utc", els.decisionCutoff.value.trim());
    }
    return "/api/project-b/replay?" + query;
  }

  function restoreReplayModeFromUrl() {
    const query = new URLSearchParams(window.location.search);
    const mode = query.get("replay_mode");
    if (REPLAY_MODES.includes(mode)) els.replayMode.value = mode;
    els.decisionCutoff.value = query.get("decision_cutoff_utc") || "";
  }

  function syncReplayModeControls() {
    const retainedContract = ["ALSI-DEC26.EDM", "ALSIMN-DEC26.EDM"].includes(els.instrument.value);
    const requiresCutoff = els.replayMode.value !== "LATEST_RETAINED";
    els.replayMode.disabled = !retainedContract;
    els.decisionCutoff.disabled = !retainedContract || !requiresCutoff;
    els.replayModeHelp.textContent = retainedContract
      ? requiresCutoff
        ? "As-of selection is reconstructed at each requested cutoff. Enter an ISO-8601 UTC timestamp; capture clocks prove local receipt only, not provider publication."
        : "Latest retained is a diagnostic view, not point-in-time performance evidence. Select an as-of mode and UTC cutoff for acquisition-clock filtering."
      : "Historical replay modes apply only to the retained native ViewPoint contracts. This selected source does not use the revision timeline.";
  }

  function syncSourceTimeframeControl() {
    const nativeFutures = ["ALSI-DEC26.EDM", "ALSIMN-DEC26.EDM"].includes(els.instrument.value);
    const sourceContract = packet?.fixture?.contract_id || packet?.instrument_terms?.contract_id;
    const sourceInterval = Number(packet?.fixture?.source_interval_minutes || 0);
    const sourceVerifiedForSelection = nativeFutures && sourceContract === els.instrument.value && sourceInterval > 0;
    for (const option of els.timeframe.options) {
      const targetInterval = Number(option.value.replace("m", ""));
      option.disabled = sourceVerifiedForSelection && targetInterval < sourceInterval;
    }
    if (nativeFutures) {
      if (!sourceVerifiedForSelection) els.timeframe.value = "30m";
      else if (els.timeframe.selectedOptions[0]?.disabled) els.timeframe.value = "30m";
    }
  }

  function currentSelection() {
    return {
      replay_id: packet.replay_id,
      instrument: els.instrument.value,
      timeframe: els.timeframe.value,
      hypothesis: els.hypothesis.value,
      opening_range_bars: Number(els.openingRange.value),
      confirm_alsi: els.confirm.checked,
    };
  }

  async function requestJson(url, options = {}) {
    const response = await fetch(url, {
      ...options,
      headers: { Accept: "application/json", ...(options.body ? { "Content-Type": "application/json" } : {}), ...(options.headers || {}) },
    });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      const error = new Error(body.error || `Request failed (${response.status}).`);
      error.status = response.status;
      throw error;
    }
    return body;
  }

  function selectedContractId() {
    const identity = packet?.fixture?.contract_id || packet?.instrument_terms?.contract_id;
    return typeof identity === "string" && identity.length ? identity : null;
  }

  async function loadContractReference() {
    const requestId = ++referenceRequestId;
    contractReferenceData = null;
    const contractId = selectedContractId();
    if (!["ALSI-DEC26.EDM", "ALSIMN-DEC26.EDM"].includes(contractId)) {
      els.contractReference.textContent =
        "No exact dated public contract reference is available for this fixture or contract. Tick, margin, and cost values remain unknown; no account sizing is enabled.";
      renderWorksheet();
      return;
    }
    try {
      const query = new URLSearchParams({
        contract_id: contractId,
        contracts: "1",
        reference_price: "1",
      });
      const response = await requestJson("/api/project-b/contract-reference?" + query);
      if (requestId !== referenceRequestId) return;
      contractReferenceData = response;
      const terms = response.terms;
      const multiplier = terms.contract_multiplier_zar_per_index_point;
      const margin = terms.initial_margin_zar_per_contract;
      const costs = response.cost_estimate;
      els.contractReference.textContent =
        `PUBLIC REFERENCES ONLY · ${contractId} · ${multiplier.value} ZAR/point ` +
        `(${multiplier.status}) · public margin display R${margin.public_display_reference || "unknown"} ` +
        `(${margin.status}) · expiry ${terms.expiry_date.value} ` +
        `(${terms.expiry_date.status}) · tick size/value ${terms.tick_size_points.value ?? "unknown"} / ` +
        `${terms.tick_value_zar.value ?? "unknown"} · known brokerage+VAT round trip for 1 contract ` +
        `${money(costs.known_public_brokerage_vat_subtotal_zar)} · all-in cost unavailable ` +
        `(${costs.missing_components.join(", ")}). Checked ${terms.checked_at}. ` +
        "Values are not account-verified, are not inserted into risk assumptions, and cannot enable execution.";
      renderWorksheet();
    } catch (error) {
      if (requestId !== referenceRequestId) return;
      els.contractReference.textContent =
        "Exact public contract reference could not be loaded: " + error.message +
        " No reference value or account sizing is assumed.";
      els.worksheetStatus.textContent = "Contract reference lookup failed: " + error.message;
    }
  }

  function renderWorksheet() {
    if (!packet?.hypothesis?.signal) {
      els.worksheetContext.textContent =
        "Evaluate a hypothesis to populate its direction, rationale, entry conditions, contract identity, and source clock.";
      els.worksheetResult.textContent = "No entry, stop, or target calculation yet.";
      return;
    }
    const fixture = packet.fixture;
    const signal = packet.hypothesis.signal;
    const signalBar = (replaySourceBars(fixture) || []).find(bar => bar.event_time === signal.event_time);
    const contractId = selectedContractId() || `${fixture.instrument_id} · exact contract unavailable`;
    const rationale = {
      opening_range_breakout: "A completed close crossed the configured opening-range boundary.",
      vwap_trend_continuation: "The frozen continuation rule evaluated the supplied source VWAP and volume.",
      impulse_long: "The completed close exceeded the frozen prior-ATR long threshold.",
      impulse_short: "The completed close crossed below the frozen prior-ATR short threshold.",
    }[packet.hypothesis.id] || "See the displayed signal rule and lineage.";
    const conditions = {
      opening_range_breakout: "A completed close must cross the configured opening-range high or low.",
      vwap_trend_continuation: "A completed close must satisfy the source-VWAP continuation rule.",
      impulse_long: "A completed close must exceed the frozen prior-ATR threshold over the configured lookback.",
      impulse_short: "A completed close must cross below the frozen prior-ATR threshold over the configured lookback.",
    }[packet.hypothesis.id] || "See the displayed entry-condition rule.";
    const historical = fixture.data_state !== "SYNTHETIC_REPLAY_ONLY";
    const sourceTime = fixture.latest_completed_bar_end_utc || signal.event_time;
    const sourceLabel = fixture.source_id || fixture.data_state;
    const directionText = signal.side === "NO_SIGNAL" ? "No directional signal" : signal.side;
    els.worksheetContext.textContent =
      `${fixture.instrument_id} · ${contractId} · ${packet.hypothesis.name} · ${directionText}. ` +
      `Rationale: ${rationale} Entry conditions: ${conditions} ` +
      `Source: ${sourceLabel} at ${sourceTime}; ${historical ? "retained historical data, not live" : "invented synthetic fixture, not market data"}.`;

    const entry = Number(els.worksheetEntry.value);
    const stop = Number(els.worksheetStop.value);
    const target = Number(els.worksheetTarget.value);
    let rewardRisk = "Enter a proposed entry, stop, and target.";
    let stopDistance = null;
    if ([entry, stop, target].every(Number.isFinite) && entry > 0 && stop > 0 && target > 0) {
      const long = signal.side === "LONG";
      const risk = long ? entry - stop : stop - entry;
      const reward = long ? target - entry : entry - target;
      if (signal.side === "NO_SIGNAL") {
        rewardRisk = "No directional signal; reward/risk ratio is unavailable.";
      } else if (risk <= 0 || reward <= 0) {
        rewardRisk = "Stop and target must be on the correct side of the proposed entry for this direction.";
      } else {
        stopDistance = risk;
        rewardRisk = `Price-distance reward/risk ratio ${ (reward / risk).toFixed(2) }:1 ` +
          `(${reward.toFixed(3)} reward points / ${risk.toFixed(3)} risk points); excludes costs and slippage.`;
      }
    }
    const exactRisk = lastRiskResult?.contract?.contract_id === selectedContractId() &&
      stopDistance !== null &&
      Math.abs(Number(lastRiskResult.input_stop_distance_points) - stopDistance) < 1e-8;
    const riskText = exactRisk
      ? `${lastRiskResult.whole_contract_count} whole contract(s) · planned research risk ` +
        `${money(lastRiskResult.planned_risk_zar)} · assumed margin ${money(lastRiskResult.margin_used_zar)} ` +
        `· user assumptions only`
      : "Position size, monetary risk, and margin are unavailable until a matching research scenario is calculated.";
    const signalPrice = signalBar ? signalBar.close : null;
    els.worksheetResult.textContent =
      `Proposed entry ${Number.isFinite(entry) ? entry : "not entered"} · stop ${Number.isFinite(stop) ? stop : "not entered"} · ` +
      `target ${Number.isFinite(target) ? target : "not entered"}. ${rewardRisk} ${riskText} ` +
      `Signal-bar reference close ${signalPrice == null ? "unavailable" : signalPrice} at ${signal.event_time}; ` +
      "this is not a current quote, fill, stop execution, or order ticket.";
    els.worksheetUseSignal.disabled = signalPrice == null;
    els.worksheetUseRisk.disabled =
      stopDistance === null || signal.side === "NO_SIGNAL" || !selectedContractId();
    els.entryConditionForm.hidden = signal.side === "NO_SIGNAL";
    if (signal.side === "NO_SIGNAL") {
      els.worksheetStatus.textContent = "No directional signal; no entry condition alert can be recorded.";
    }
  }

  function validateReplayPacket(body) {
    if (!body || typeof body !== "object" || !body.fixture || !body.hypothesis?.signal || !body.instrument_terms) {
      throw new Error("Replay service returned an incomplete response.");
    }
    const fixture = body.fixture;
    const supportedStates = [
      "SYNTHETIC_REPLAY_ONLY", "REPLAY_HISTORICAL_SAMPLE",
      "REPLAY_NATIVE_VIEWPOINT_CAPTURE", "REPLAY_NATIVE_VIEWPOINT_TIMELINE",
    ];
    if (!supportedStates.includes(fixture.data_state)) {
      throw new Error("Replay service returned an unverified data state; no market chart can be shown.");
    }
    if (fixture.instrument_id !== els.instrument.value ||
        (isViewPointData(fixture.data_state) &&
         (fixture.contract_id !== els.instrument.value || body.instrument_terms.contract_id !== fixture.contract_id)) ||
        body.hypothesis.signal.instrument_id !== fixture.instrument_id) {
      throw new Error("Replay service returned a different instrument or contract identity.");
    }
    if (fixture.data_state === "REPLAY_NATIVE_VIEWPOINT_TIMELINE" &&
        fixture.revision_timeline?.replay_mode !== els.replayMode.value) {
      throw new Error("Replay service returned a different historical replay mode.");
    }
    const sourceBars = replaySourceBars(fixture);
    if (!Array.isArray(sourceBars) || !Array.isArray(fixture.display_bars)) {
      throw new Error("Replay service returned an invalid bar-series schema.");
    }
    if (!sourceBars.length || !fixture.display_bars.length) {
      const error = new Error("No completed bars are available for this selection.");
      error.dataState = "UNAVAILABLE";
      throw error;
    }
    const validBar = bar => bar && typeof bar === "object" &&
      Number.isFinite(Date.parse(bar.event_time)) &&
      [bar.open, bar.high, bar.low, bar.close].every(Number.isFinite) &&
      bar.high >= Math.max(bar.open, bar.close, bar.low) &&
      bar.low <= Math.min(bar.open, bar.close, bar.high);
    if (!sourceBars.every(validBar) || !fixture.display_bars.every(validBar)) {
      throw new Error("Replay service returned a malformed OHLC bar.");
    }
    return body;
  }

  function clearReplayView(message) {
    els.chart.onmousemove = null;
    els.chart.onmouseleave = null;
    els.chart.onclick = null;
    els.chart.replaceChildren();
    els.rsiChart.replaceChildren();
    els.rsiChart.hidden = true;
    els.tooltip.textContent = "";
    els.chartNote.textContent = message;
    els.signalDetails.replaceChildren();
    els.signalLineage.textContent = "No evaluation: replay data is unavailable.";
    els.lifecycle.replaceChildren();
    els.ticket.hidden = true;
  }

  async function loadReplay() {
    const requestId = ++loadRequestId;
    syncReplayModeControls();
    const historicalSample = ["ALSI2026M_SAMPLE", "ALSI-DEC26.EDM", "ALSIMN-DEC26.EDM"].includes(els.instrument.value);
    els.nativeRefreshState.textContent = "";
    els.confirm.disabled = historicalSample || els.instrument.value !== "ALMI_FIXTURE";
    if (historicalSample) els.confirm.checked = false;
    packet = null;
    persistedPosition = null;
    reportReceipt = null;
    lastRiskResult = null;
    contractReferenceData = null;
    els.worksheetEntry.value = "";
    els.worksheetStop.value = "";
    els.worksheetTarget.value = "";
    els.entryConditionForm.reset();
    els.worksheetStatus.textContent = "No order or external notification is available.";
    els.dataState.textContent = historicalSample
      ? "Loading the retained historical research sample…"
      : "Loading labelled synthetic fixture…";
    els.signalStatus.textContent = "Evaluating only when requested…";
    els.signalDetails.replaceChildren();
    els.signalLineage.textContent = "No evaluation yet.";
    els.simulate.disabled = true;
    els.approve.disabled = true;
    els.copy.disabled = true;
    els.save.disabled = true;
    els.lifecycle.replaceChildren();
    els.ticket.hidden = true;
    els.ticketStatus.textContent = "No simulated position has been saved for this replay.";
    els.reportStatus.textContent = "Nothing has been saved.";
    els.latestClock.textContent = "No replay clock available.";
    els.contractReference.textContent =
      "No exact public contract reference is loaded. Reference terms never enable actual-account sizing.";
    renderWorksheet();
    clearReplayView(historicalSample
      ? "Waiting for a valid historical replay series."
      : "Waiting for a valid synthetic replay series.");
    if (historicalSample &&
        ["ACQUISITION_AS_OF", "LEGACY_RECOVERY_AS_OF"].includes(els.replayMode.value) &&
        !els.decisionCutoff.value) {
      els.dataState.textContent = "CUTOFF_REQUIRED · Select a UTC decision cutoff before loading this as-of replay.";
      els.signalStatus.textContent = "No evaluation: a UTC decision cutoff is required.";
      clearReplayView("Select a UTC decision cutoff to load this historical replay.");
      await renderJournal();
      if (requestId !== loadRequestId) return;
      await renderAlerts();
      return;
    }
    try {
      const body = validateReplayPacket(await requestJson(currentUrl()));
      if (requestId !== loadRequestId) return;
      packet = body;
      syncSourceTimeframeControl();
      await loadContractReference();
      if (requestId !== loadRequestId) return;
      if (isViewPointData(body.fixture.data_state)) {
        els.nativeRefreshState.textContent = body.fixture.data_state === "REPLAY_NATIVE_VIEWPOINT_TIMELINE"
          ? "READ-ONLY RETAINED TIMELINE · provider publication time unknown"
          : `${body.fixture.freshness_state} · latest completed source bar ${inSast(body.fixture.latest_completed_bar_end_utc)} SAST · retained store checked each minute; this read does not request a CSV`;
      }
      visibleCount = body.fixture.display_bars.length;
      offset = 0;
      anchors = [];
      drawMode = null;
      const isViewPointCapture = isViewPointData(body.fixture.data_state);
      const isRevisionTimeline = body.fixture.data_state === "REPLAY_NATIVE_VIEWPOINT_TIMELINE";
      const sourceBars = replaySourceBars(body.fixture) || [];
      const sourceIntervalMinutes = body.fixture.source_interval_minutes ||
        (sourceBars[0]?.timeframe === "30m" ? 30 : 5);
      const isHistorical = body.fixture.data_state === "REPLAY_HISTORICAL_SAMPLE" || isViewPointCapture;
      els.modeLabel.textContent = isHistorical ? "HISTORICAL RESEARCH REPLAY" : "SIMULATED REPLAY ONLY";
      els.modeNote.textContent = isHistorical
        ? (isViewPointCapture
          ? (isRevisionTimeline
            ? "This read-only timeline selects retained native ViewPoint revisions using recorded capture clocks. Provider publication time and live-versus-delayed status are unknown; legacy recovery is not market-time evidence."
            : "This recovered native ViewPoint CSV is a historical capture. Live versus delayed status and original publication time are unknown; this is not an execution input.")
          : "This retained Portara/CQG sample is historical research data, not live ViewPoint data, a full licensed feed, a broker ticket or an execution input.")
        : "This page uses invented fixture prices. It is not a quote, live feed, historical market data, broker ticket or recommendation.";
      els.fixtureBadge.textContent = isHistorical ? "HISTORICAL · RESEARCH ONLY" : "SYNTHETIC · NOT LIVE";
      els.fixtureBadge.classList.toggle("warning", !isHistorical);
      els.fixtureBadge.classList.toggle("research", isHistorical);
      els.dataState.textContent = isHistorical
        ? (isViewPointCapture
          ? (isRevisionTimeline
            ? `${body.fixture.contract_id} · ${body.fixture.revision_timeline.replay_mode} · ${body.fixture.eligible_bars_count ?? sourceBars.length} selected ${sourceIntervalMinutes}-minute source bars · ${body.fixture.revision_timeline.ambiguous_candle_count} unresolved candle(s) · ${body.fixture.source_id} · provider publication unknown`
            : `${body.fixture.contract_id} · CAPTURED REPLAY · ${body.fixture.source_rows_count} CSV rows · ${body.fixture.eligible_bars_count ?? sourceBars.length} regular-session ${sourceIntervalMinutes}-minute source bars · ${body.fixture.outside_session_rows} outside-session row(s) excluded · ${body.fixture.source_id} · live/delayed unknown`)
          : `${body.fixture.contract_id} · REPLAY · ${body.fixture.bars_1m_count} source 1-minute rows → ${sourceBars.length} complete 5-minute bars · ${body.fixture.aggregate_warnings.length} incomplete intervals omitted · ${body.fixture.source_id}`)
        : body.fixture.instrument_id.replace("_FIXTURE", "") +
          " FIXTURE · SYNTHETIC REPLAY ONLY · " + sourceBars.length +
          " invented 5-minute bars · source " + body.fixture.source_id;
      $("fixture-session").textContent = body.fixture.session_date + (isHistorical ? " · historical exchange session" : " · invented session");
      $("signal-clock").textContent = inSast(body.hypothesis.signal.decision_time) +
        (isRevisionTimeline
          ? " · retained capture-clock cutoff (provider publication unknown)"
          : isHistorical ? " · historical completed-bar decision" : " · fixture clock");
      $("latest-clock").textContent = isViewPointCapture
        ? `${inSast(body.fixture.display_bars.at(-1).interval_start)} · UTC source row timestamp (bar start inferred)`
        : inSast(body.fixture.display_bars.at(-1).event_time) +
          (isHistorical ? " · historical bar end" : " · fixture clock");
      els.sourceReceiptClock.textContent = isHistorical
        ? (isRevisionTimeline
          ? `Mode ${body.fixture.revision_timeline.replay_mode} · decision cutoff ${inSast(body.fixture.revision_timeline.decision_cutoff_utc)} SAST · selected effective clock ${inSast(body.fixture.acquired_at)} SAST (${body.fixture.eligibility_clock_basis}) · ${body.fixture.revision_timeline.selected_observation_count} selected / ${body.fixture.revision_timeline.historical_conflict_count} historical conflict(s) · normalized OHLCV revalidated read-only · provider publication time unknown`
          : isViewPointCapture
            ? `Evidence recovered ${inSast(body.fixture.acquired_at)} SAST · replay cutoff ${inSast(body.fixture.eligibility_cutoff_utc)} SAST (${body.fixture.eligibility_clock_basis}) · source file last write ${inSast(body.fixture.source_file_last_write_at)} SAST · ${body.fixture.persistence_state === "PERSISTED_LOCAL_CAPTURE" ? `isolated SQLite receipt ${inSast(body.fixture.persisted_at_utc)} SAST${body.fixture.persistence_validation === "RAW_CSV_AND_NORMALIZED_ROWS_EQUAL" ? " · normalized OHLCV matches raw CSV" : ""}` : "original audit export; not yet stored in SQLite"} · original export/publication clock unavailable`
            : `Sample acquired ${inSast(body.fixture.acquired_at)} SAST · original publication clock unavailable`)
        : "Invented together · no market clocks";
      $("contract-state").textContent = body.instrument_terms.contract_id || "Unverified · fixture identity only";
      els.contractStateNote.textContent = isHistorical
        ? (isViewPointCapture
        ? `Native ViewPoint ${isRevisionTimeline ? "revision timeline" : "capture"} for ${body.fixture.contract_id}, displayed expiry ${body.fixture.expiry_date}. Raw source values remain index points; no share-cents conversion is applied. Account entitlement, live/delayed status, margin and broker costs remain unverified.`
          : "Historical ALSI2026M sample only. Raw sample prices are retained as index points; the equity share-cents conversion is not applied. Current contract, entitlement, margin and broker costs remain unverified.")
        : "ALMI and ALSI here are fixture identities, not current listed contracts. No market-price or entitlement state is inferred.";
      els.chartNote.textContent = isHistorical
        ? (isViewPointCapture
        ? `${isRevisionTimeline ? "Each chart candle uses the selected revision returned in the read-only timeline. " : `The UTC Date is retained as the ${sourceIntervalMinutes}-minute source interval start under the operator CSV convention. `}${body.fixture.display_bar_basis === "NATIVE" ? "The displayed candle is native at this interval. " : `The ${body.fixture.display_timeframe} display is aggregated from native ${sourceIntervalMinutes}m bars. `}${body.fixture.availability_semantics} The raw Volume column is shown without conversion, but its contract-count meaning is unverified. Prices remain raw futures index points.`
          : `Provider timestamps default to Chicago local and are converted to SAST. The source is 1-minute OHLCV; complete ${body.fixture.display_timeframe} bars are aggregated from it. Open/high/low/close are fields of each bar, and incomplete intervals are omitted rather than filled. Prices are raw futures index points, not share cents.`)
        : body.fixture.display_timeframe === "5m"
          ? "Five-minute fixture bars are invented. Source event, availability, decision and ingestion fields are fixture timestamps, not observed market clocks."
          : body.fixture.display_timeframe + " bars are complete aggregates of the invented five-minute fixture; partial final intervals are omitted.";
      if (isHistorical) {
        els.tradeStatus.textContent = "Position, notice and report writes are disabled for this read-only historical sample. Use the synthetic fixture for the isolated simulation journey.";
      }
      renderChart();
      if (!isHistorical) {
        try {
          persistedPosition = await requestJson(`/api/project-b/positions/${encodeURIComponent(body.replay_id)}`);
        } catch (error) {
          if (error.status !== 404) els.ticketStatus.textContent = "Saved position could not be checked: " + error.message;
        }
      }
      if (requestId !== loadRequestId) return;
      const reports = await renderJournal();
      if (requestId !== loadRequestId) return;
      await renderAlerts();
      if (requestId !== loadRequestId) return;
      reportReceipt = reports.find(report => report.replay_id === body.replay_id) || null;
      if (reportReceipt) els.reportStatus.textContent = `Replay report already retained by the isolated server at ${inSast(reportReceipt.recorded_at)} SAST.`;
      renderLifecycle();
      renderWorksheet();
    } catch (error) {
      if (requestId !== loadRequestId) return;
      packet = null;
      const dataState = error.dataState || (error.status === 404 ? "UNAVAILABLE" : "ERROR");
      els.dataState.textContent = `${dataState} · ${historicalSample ? "HISTORICAL REPLAY" : "SYNTHETIC REPLAY"} · ${error.message}`;
      els.signalStatus.textContent = "No signal: replay data is unavailable.";
      clearReplayView("No chart is shown because this replay returned no usable completed bars.");
      await renderJournal();
      if (requestId !== loadRequestId) return;
      await renderAlerts();
    }
  }

  function valuesForChart() {
    const bars = packet?.fixture.display_bars || [];
    const end = Math.max(0, bars.length - offset);
    return bars.slice(Math.max(0, end - visibleCount), end);
  }

  function rsi(values, period = 14) {
    if (values.length <= period) return values.map(() => null);
    const result = Array(values.length).fill(null);
    for (let i = period; i < values.length; i++) {
      let gains = 0, losses = 0;
      for (let j = i - period + 1; j <= i; j++) {
        const change = values[j] - values[j - 1];
        if (change > 0) gains += change; else losses -= change;
      }
      result[i] = losses === 0 ? 100 : 100 - (100 / (1 + gains / losses));
    }
    return result;
  }

  function renderChart() {
    if (!packet) return;
    const allBars = packet.fixture.display_bars;
    const bars = valuesForChart();
    if (!bars.length) {
      clearReplayView("No completed bars are available for this chart selection.");
      return;
    }
    const w = 900, h = 390, left = 54, right = 18, top = 20, bottom = 45;
    const priceBottom = 330, plotWidth = w - left - right, plotHeight = priceBottom - top;
    const low = Math.min(...bars.map(b => b.low));
    const high = Math.max(...bars.map(b => b.high));
    const pad = Math.max((high - low) * 0.12, 0.5);
    const lo = low - pad, hi = high + pad;
    const x = i => left + (i + 0.5) * plotWidth / bars.length;
    const y = price => top + (hi - price) * plotHeight / (hi - lo);
    const candleWidth = Math.max(3, Math.min(15, plotWidth / bars.length * 0.55));
    const pieces = ['<rect x="0" y="0" width="900" height="390" fill="#081722"/>'];
    for (let tick = 0; tick <= 4; tick++) {
      const price = hi - (hi - lo) * tick / 4;
      const yy = y(price);
      pieces.push(`<line class="axis" x1="${left}" x2="${w-right}" y1="${yy}" y2="${yy}"/><text x="${left-7}" y="${yy+4}" text-anchor="end">${price.toFixed(1)}</text>`);
    }
    bars.forEach((bar, i) => {
      const color = bar.close >= bar.open ? "#64dfa4" : "#ff7785";
      const bodyTop = y(Math.max(bar.open, bar.close));
      const bodyBottom = y(Math.min(bar.open, bar.close));
      pieces.push(`<g data-bar-index="${allBars.indexOf(bar)}"><line x1="${x(i)}" x2="${x(i)}" y1="${y(bar.high)}" y2="${y(bar.low)}" stroke="${color}" stroke-width="1.4"/><rect x="${x(i)-candleWidth/2}" y="${bodyTop}" width="${candleWidth}" height="${Math.max(1.5,bodyBottom-bodyTop)}" fill="${color}"/><title>${escapeText(inSast(bar.event_time))} O ${bar.open} H ${bar.high} L ${bar.low} C ${bar.close}</title></g>`);
    });
    const showSma = $("indicator-sma").checked;
    if (showSma) {
      const line = bars.map((bar, i) => i < 4 ? null : [x(i), y(bars.slice(i-4, i+1).reduce((s,b)=>s+b.close,0)/5)]).filter(Boolean);
      if (line.length) pieces.push(`<polyline points="${line.map(p=>p.join(",")).join(" ")}" fill="none" stroke="#79b7ff" stroke-width="2"/>`);
    }
    if ($("indicator-vwap").checked && packet.fixture.display_timeframe === "5m") {
      const line = bars.map((bar, i) => bar.vwap == null ? null : [x(i), y(bar.vwap)]).filter(Boolean);
      if (line.length > 1) pieces.push(`<polyline points="${line.map(p=>p.join(",")).join(" ")}" fill="none" stroke="#e8c36f" stroke-width="1.7" stroke-dasharray="6 3"/>`);
    }
    if (packet.hypothesis.signal.side_value !== 0 && packet.hypothesis.signal.decision_time) {
      const signalBar = allBars.findIndex(b => b.event_time === packet.hypothesis.signal.event_time);
      const visibleIndex = bars.findIndex(b => b.event_time === allBars[signalBar]?.event_time);
      if (visibleIndex >= 0) pieces.push(`<path d="M${x(visibleIndex)} ${y(bars[visibleIndex].close)-11} l-7 -12 h14 Z" fill="#ffd27a"><title>${packet.fixture.data_state !== "SYNTHETIC_REPLAY_ONLY" ? "Historical research signal" : "Synthetic research signal"}</title></path>`);
    }
    pieces.push('<g id="draw-overlay"></g><line id="chart-crosshair" class="crosshair" x1="0" x2="0" y1="18" y2="330" visibility="hidden"/>');
    bars.forEach((bar, i) => {
      if (i % Math.max(1, Math.ceil(bars.length / 8)) === 0 || i === bars.length - 1) {
        pieces.push(`<text x="${x(i)}" y="365" text-anchor="middle">${escapeText(inSast(bar.event_time).split(", ").at(-1))}</text>`);
      }
    });
    els.chart.innerHTML = pieces.join("");
    renderDrawings(bars, x, y);
    const rsiValues = rsi(bars.map(b => b.close));
    $("indicator-rsi").checked ? renderRsi(bars, rsiValues) : (els.rsiChart.hidden = true);
    els.chart.onmousemove = event => {
      const rect = els.chart.getBoundingClientRect();
      const svgX = (event.clientX - rect.left) * (900 / rect.width);
      const nearest = Math.max(0, Math.min(bars.length - 1, Math.round((svgX - left) / plotWidth * bars.length - 0.5)));
      const bar = bars[nearest];
      const crosshair = $("chart-crosshair");
      crosshair.setAttribute("x1", x(nearest)); crosshair.setAttribute("x2", x(nearest));
      crosshair.setAttribute("visibility", "visible");
      const sourceLabel = isViewPointData(packet.fixture.data_state) ? "ViewPoint capture replay" : packet.fixture.data_state === "REPLAY_HISTORICAL_SAMPLE" ? "historical replay" : "fixture";
      const displayedTime = isViewPointData(packet.fixture.data_state) ? bar.interval_start : bar.event_time;
      els.tooltip.textContent = `${inSast(displayedTime)} ${sourceLabel} · O ${bar.open} · H ${bar.high} · L ${bar.low} · C ${bar.close} · V ${bar.volume}`;
    };
    els.chart.onmouseleave = () => $("chart-crosshair").setAttribute("visibility", "hidden");
    els.chart.onclick = event => {
      if (!drawMode) return;
      const group = event.target.closest("[data-bar-index]");
      if (!group) return;
      const sourceIndex = Number(group.dataset.barIndex);
      const anchor = allBars[sourceIndex];
      anchors.push({ index: sourceIndex, price: anchor.close });
      if (anchors.length === 2) {
        const sourceLabel = isViewPointData(packet.fixture.data_state) ? "captured" : packet.fixture.data_state === "REPLAY_HISTORICAL_SAMPLE" ? "sample" : "fixture";
        els.drawingStatus.textContent = `${drawMode === "fibonacci" ? "Fibonacci" : "Trendline"} drawn between selected ${sourceLabel} candles.`;
        drawMode = null;
      } else {
        els.drawingStatus.textContent = "Select a second candle to finish the drawing.";
      }
      renderChart();
    };
  }

  function renderDrawings(bars, x, y) {
    const overlay = $("draw-overlay");
    if (!overlay || anchors.length < 2) return;
    const sourceBars = packet.fixture.display_bars;
    const firstIndex = sourceBars.findIndex(b => b.event_time === packet.fixture.display_bars[anchors[0].index]?.event_time);
    const secondIndex = sourceBars.findIndex(b => b.event_time === packet.fixture.display_bars[anchors[1].index]?.event_time);
    const visibleStart = Math.max(0, sourceBars.length - offset - visibleCount);
    const a = anchors[0], b = anchors[1];
    const localA = a.index - visibleStart, localB = b.index - visibleStart;
    if (localA < 0 || localB < 0 || localA >= bars.length || localB >= bars.length || firstIndex < 0 || secondIndex < 0) return;
    if (drawMode === "fibonacci" || els.drawingStatus.textContent.startsWith("Fibonacci")) {
      const levels = [0, .382, .5, .618, 1];
      const levelsMarkup = levels.map(level => {
        const price = a.price + (b.price - a.price) * level;
        return `<line x1="${x(Math.min(localA,localB))}" x2="${x(Math.max(localA,localB))}" y1="${y(price)}" y2="${y(price)}" stroke="#c594ff" stroke-dasharray="4 3"/><text x="${x(Math.max(localA,localB))+4}" y="${y(price)+3}">${(level*100).toFixed(1)}% ${price.toFixed(2)}</text>`;
      }).join("");
      overlay.innerHTML = levelsMarkup;
    } else {
      overlay.innerHTML = `<line x1="${x(localA)}" y1="${y(a.price)}" x2="${x(localB)}" y2="${y(b.price)}" stroke="#c594ff" stroke-width="2"/>`;
    }
  }

  function renderRsi(bars, values) {
    els.rsiChart.hidden = false;
    const pts = values.map((value, i) => value == null ? null : [54 + (i+.5)*(828/bars.length), 15 + (100-value)*.75]).filter(Boolean);
    const last = values.at(-1);
    const sourceLabel = isViewPointData(packet.fixture.data_state) ? "captured ViewPoint closes" : packet.fixture.data_state === "REPLAY_HISTORICAL_SAMPLE" ? "historical sample closes" : "synthetic closes";
    els.rsiChart.innerHTML = `<rect width="900" height="120" fill="#081722"/><line x1="54" x2="882" y1="45" y2="45" class="axis"/><line x1="54" x2="882" y1="75" y2="75" class="axis"/><text x="5" y="49">70</text><text x="5" y="79">30</text>${pts.length ? `<polyline points="${pts.map(p=>p.join(",")).join(" ")}" fill="none" stroke="#d68aff" stroke-width="2"/>` : ""}<text x="65" y="110">RSI(14) ${last == null ? "warming up" : last.toFixed(1)} · ${sourceLabel}</text>`;
  }

  function renderEvaluation() {
    if (!packet?.hypothesis?.signal) return;
    const signal = packet.hypothesis.signal;
    const reasons = {
      opening_range_breakout: "First configured completed bars define the range; a later completed close must cross its boundary.",
      vwap_trend_continuation: "Requires supplied source VWAP and volume; typical-price VWAP is not substituted.",
      impulse_long: "Compares the recent close move with the prior-bar ATR threshold.",
      impulse_short: "Compares the recent close move with the prior-bar ATR threshold.",
    };
    const entryConditions = {
      opening_range_breakout: "A completed close must cross the configured opening-range high or low. The signal is not a fill; any simulated entry must occur after this signal.",
      vwap_trend_continuation: "A completed close must satisfy the source-VWAP continuation rule. No source VWAP is substituted and no entry is available when it is missing.",
      impulse_long: "A completed close must exceed the frozen prior-ATR threshold over the configured lookback. No entry price is inferred from this signal.",
      impulse_short: "A completed close must cross below the frozen prior-ATR threshold over the configured lookback. No entry price is inferred from this signal.",
    };
    let line = signal.available ? `${signal.side} research result` : `Unavailable · ${signal.reason}`;
    if (signal.available && signal.side === "NO_SIGNAL") line = "Available evaluation · no signal";
    els.signalStatus.textContent = line + " · no order or recommendation";
    const valueRows = Object.entries(signal.values || {}).map(([key,value]) => `<div><dt>${escapeText(key.replaceAll("_"," "))}</dt><dd>${typeof value === "number" ? value.toFixed(3) : escapeText(value)}</dd></div>`).join("");
    els.signalDetails.innerHTML = `<strong>${escapeText(packet.hypothesis.name)}</strong><p><b>Rationale:</b> ${escapeText(reasons[packet.hypothesis.id])}</p><p><b>Entry conditions:</b> ${escapeText(entryConditions[packet.hypothesis.id])}</p><dl class="facts">${valueRows || "<div><dt>Signal values</dt><dd>No breakout at this bar</dd></div>"}</dl><p class="muted">Signal bar: ${escapeText(inSast(signal.event_time))} · ${signal.input_record_ids.length} input record IDs</p>`;
    const config = packet.hypothesis.config;
    els.signalLineage.textContent = `Engine ${packet.hypothesis.version}; ${packet.hypothesis.id}; settings ${JSON.stringify(config)}. Input record IDs: ${signal.input_record_ids.join(", ") || "none"}. ${packet.hypothesis.alsi_confirmation ? "Exact-time ALSI comparison: " + packet.hypothesis.alsi_confirmation.side + "." : "No ALSI confirmation requested."}`;
    const timeframePolicy = packet.hypothesis.timeframe_compatibility;
    if (timeframePolicy?.evaluation_timeframe_minutes) {
      els.signalStatus.textContent += `; rules evaluated on native ${timeframePolicy.evaluation_timeframe_minutes}m bars`;
    } else if (timeframePolicy) {
      els.signalStatus.textContent += "; no compatible frozen strategy timeframe";
    }
    if (timeframePolicy?.reason) {
      els.signalLineage.textContent += ` Timeframe: ${timeframePolicy.reason}`;
    }
    els.simulate.disabled = signal.side_value === 0 || !packet.lifecycle || !!persistedPosition ||
      packet.fixture.data_state !== "SYNTHETIC_REPLAY_ONLY";
    renderChart();
    renderWorksheet();
  }

  async function recordSelectedSignalWorkflowAlerts() {
    const signal = packet?.hypothesis?.signal;
    if (!signal) return;
    const fixture = packet.fixture;
    const contractId = selectedContractId() || fixture.instrument_id;
    const sourceLabel = fixture.source_id || fixture.data_state;
    const signalTime = signal.decision_time || signal.event_time ||
      fixture.latest_completed_bar_end_utc || replaySourceBars(fixture)?.at(-1)?.event_time ||
      new Date().toISOString();
    const common = {
      contract_id: contractId,
      instrument_id: fixture.instrument_id,
      hypothesis_id: packet.hypothesis.id,
      direction: signal.side,
      source_timestamp: signalTime,
      source_label: sourceLabel,
    };
    const historical = fixture.data_state !== "SYNTHETIC_REPLAY_ONLY";
    if (historical) {
      await recordWorkflowCondition({
        ...common,
        condition_type: "MARKET_DATA",
        state: "STALE",
        condition_id: `${packet.replay_id}:historical-market-data`,
        source_timestamp: fixture.latest_completed_bar_end_utc || signalTime,
        details: {
          data_state: fixture.data_state,
          freshness_state: fixture.freshness_state || "HISTORICAL_NOT_LIVE",
          message: "Retained historical source is not a current market observation.",
        },
      });
    }
    if (!signal.available || !["LONG", "SHORT"].includes(signal.side)) {
      await renderAlerts();
      return;
    }
    await recordWorkflowCondition({
      ...common,
      condition_type: "NEW_SIGNAL",
      state: "ACTIVE",
      condition_id: packet.replay_id,
      details: {
        data_state: fixture.data_state,
        hypothesis_name: packet.hypothesis.name,
        rationale: signal.reason,
        live_market_signal: false,
        input_record_ids: signal.input_record_ids || [],
      },
    });
    await recordWorkflowCondition({
      ...common,
      condition_type: "ENTRY",
      state: "SATISFIED",
      condition_id: `${packet.replay_id}:signal-rule`,
      condition_value: "signal-time-rule",
      details: {
        data_state: fixture.data_state,
        message: "The hypothesis emitted a directional signal at this historical or synthetic decision time.",
        live_market_observation: false,
      },
    });
    await renderAlerts();
  }

  function renderLifecycle() {
    const life = persistedPosition?.lifecycle;
    els.lifecycle.replaceChildren();
    if (!life) {
      els.tradeStatus.textContent = packet?.fixture?.trade_workflow_enabled === false
        ? "Historical sample is read-only. Position, notice and report writes remain disabled."
        : packet?.lifecycle
          ? "No synthetic position saved for this replay. Run the simulation to create an isolated record."
          : "No simulated position: this hypothesis did not produce a signal.";
      els.approve.disabled = true;
      els.copy.disabled = true;
      els.save.disabled = true;
      els.ticket.hidden = true;
      return;
    }
    els.tradeStatus.textContent = `Saved synthetic ${life.side.toLowerCase()} replay position · ${life.status} · recorded ${inSast(persistedPosition.recorded_at)} SAST · not a broker fill`;
    for (const event of life.events) {
      const item = document.createElement("article");
      const heading = document.createElement("strong");
      heading.textContent = event.event.replaceAll("_", " ") + (event.price == null ? "" : ` · ${event.price.toFixed(2)} points`);
      const time = document.createElement("small");
      time.textContent = inSast(event.time) + " · invented clock";
      const detail = document.createElement("small"); detail.textContent = event.detail;
      item.append(heading,time,detail); els.lifecycle.append(item);
    }
    const reviewed = !!persistedPosition.reviewed_at;
    els.approve.disabled = reviewed;
    els.copy.disabled = !reviewed;
    els.save.disabled = !reviewed || !!reportReceipt;
    const cost = packet.costs;
    const ticket = [
      "SIMULATION ONLY — DO NOT SEND TO A BROKER",
      `Instrument: ${packet.fixture.instrument_id} (fixture identity; current contract and expiry unverified)`,
      `Side: ${life.side}; quantity: 1 synthetic fixture unit`,
      `Entry: ${life.entry.toFixed(2)} points; initial stop: ${life.initial_stop.toFixed(2)} points; target: ${life.target.toFixed(2)} points`,
      `Simulated exit: ${life.exit == null ? "not reached" : life.exit.toFixed(2) + " points"} (${life.exit_reason || life.status})`,
      `Margin / monetary risk: unavailable; contract multiplier, tick and margin are unverified`,
      `Known provisional brokerage subtotal: ${cost ? money(cost.known_brokerage_subtotal) + " ex VAT" : "unavailable"}; full costs incomplete`,
      `Hypothesis: ${packet.hypothesis.name} (${packet.hypothesis.version})`,
    ].join("\n");
    els.ticket.value = ticket;
    els.ticket.hidden = !reviewed;
    els.ticketStatus.textContent = reviewed
      ? `Simulation-only review acknowledged at ${inSast(persistedPosition.reviewed_at)} SAST. This is not broker approval, an order, or a confirmed fill.`
      : "Review the saved synthetic scenario before revealing its simulation-only note. No broker approval or order is available.";
  }

  async function renderJournal() {
    try {
      const body = await requestJson("/api/project-b/reports");
      const entries = body.reports || [];
      els.journal.replaceChildren();
      if (!Array.isArray(entries) || !entries.length) {
        els.journal.textContent = "No replay reports have been saved to the isolated store.";
        return [];
      }
      for (const entry of entries) {
        const item = document.createElement("article");
        const heading = document.createElement("strong"); heading.textContent = `${entry.side} · ${entry.instrument_id} · ${entry.exit_reason || entry.status}`;
        const details = document.createElement("small"); details.textContent = `${inSast(entry.recorded_at)} SAST server receipt · ${entry.hypothesis} · synthetic replay only · SHA-256 ${entry.payload_sha256}`;
        item.append(heading,details); els.journal.append(item);
      }
      return entries;
    } catch {
      els.journal.textContent = "Isolated replay reports are unavailable; the chart and research view remain usable.";
      return [];
    }
  }

  let alertRenderQueue = Promise.resolve();

  function renderAlerts() {
    const operation = alertRenderQueue.then(() => renderAlertsOnce());
    alertRenderQueue = operation.then(() => undefined, () => undefined);
    return operation;
  }

  async function renderAlertsOnce() {
    let replayEntries = [];
    let workflowEntries = [];
    let workflowConditions = [];
    let reconciliationAlerts = [];
    let replayError = null;
    let workflowError = null;
    let reconciliationError = null;
    try {
      const body = await requestJson("/api/project-b/alerts");
      replayEntries = Array.isArray(body.alerts) ? body.alerts : [];
      workflowEntries = Array.isArray(body.workflow_alerts) ? body.workflow_alerts : [];
      workflowConditions = Array.isArray(body.conditions) ? body.conditions : [];
    } catch (error) {
      replayError = error.message;
      workflowError = error.message;
    }
    try {
      const body = await requestPortfolioReconciliation();
      reconciliationAlerts = Array.isArray(body.alerts) ? body.alerts : [];
    } catch (error) {
      reconciliationError = error.message;
    }
    els.alertJournal.replaceChildren();
    for (const entry of replayEntries) {
        const payload = entry.payload || {};
        const item = document.createElement("article");
        const heading = document.createElement("strong");
        heading.textContent = `${payload.signal_side || "?"} · ${payload.instrument_id || "Unknown fixture"} · ${payload.hypothesis_name || "Replay"}`;
        const details = document.createElement("small");
        details.textContent = `Stored ${inSast(entry.recorded_at)} SAST · fixture signal time ${payload.signal_event_time ? inSast(payload.signal_event_time) : "unknown"} · in-app only · SHA-256 ${entry.payload_sha256}`;
        item.append(heading, details);
        els.alertJournal.append(item);
    }
    for (const entry of workflowEntries) {
      const payload = entry.payload || {};
      const item = document.createElement("article");
      const heading = document.createElement("strong");
      heading.textContent =
        `${payload.category || "Local condition"} · ${payload.contract_id || "Unknown contract"}` +
        `${payload.direction ? ` · ${payload.direction}` : ""}`;
      const details = document.createElement("small");
      details.textContent =
        `${payload.source_label || "Source unavailable"} at ${payload.source_timestamp || "unknown"} · ` +
        `stored ${inSast(entry.recorded_at)} SAST · ${JSON.stringify(payload.details || {})} · ` +
        "in-app only; no order action or external notification";
      item.append(heading, details);
      els.alertJournal.append(item);
    }
    for (const entry of workflowConditions) {
      const payload = entry.payload || {};
      if (!["CLEAR", "FRESH", "WITHIN_LIMIT"].includes(payload.state)) continue;
      const item = document.createElement("article");
      const heading = document.createElement("strong");
      heading.textContent =
        `${payload.category || "Local condition"} · current state ${payload.state} · ` +
        `${payload.contract_id || "Unknown contract"}`;
      const details = document.createElement("small");
      details.textContent =
        `Updated ${inSast(entry.updated_at)} SAST · source ${payload.source_label || "unknown"} · local only`;
      item.append(heading, details);
      els.alertJournal.append(item);
    }
    for (const entry of reconciliationAlerts) {
      const payload = entry.payload || {};
      const item = document.createElement("article");
      const heading = document.createElement("strong");
      heading.textContent = `${payload.category || "Portfolio review"} · ${payload.subject_id || "Portfolio"}`;
      const details = document.createElement("small");
      details.textContent = `${payload.message || "Read-only broker snapshot discrepancy"} · stored ${inSast(entry.recorded_at)} SAST · local only · no broker action`;
      item.append(heading, details);
      els.alertJournal.append(item);
    }
    if (!replayEntries.length && !workflowEntries.length &&
        !workflowConditions.some(entry =>
          ["CLEAR", "FRESH", "WITHIN_LIMIT"].includes(entry.payload?.state)
        ) && !reconciliationAlerts.length) {
      els.alertJournal.textContent = replayError
        ? "Replay notice history is unavailable; chart and research controls remain usable."
        : "No local replay or portfolio reconciliation notices have been recorded.";
    }
    const errors = [];
    if (replayError) errors.push(`Replay notices unavailable: ${replayError}`);
    if (workflowError) errors.push(`Workflow alerts unavailable: ${workflowError}`);
    if (reconciliationError) errors.push(`Portfolio notices unavailable: ${reconciliationError}`);
    els.alertStatus.textContent = errors.length
      ? `${errors.join(" · ")} No external notification or broker action was sent.`
      : "Signal, entry-condition, risk, data-freshness and read-only portfolio notices are deduplicated in the isolated local store; no external notification or broker action is sent.";
    return [...replayEntries, ...workflowEntries, ...reconciliationAlerts];
  }

  function localTimestampToUtc(value) {
    const parsed = new Date(value);
    if (!value || !Number.isFinite(parsed.getTime())) {
      throw new Error("Enter a valid execution timestamp in your local timezone.");
    }
    return parsed.toISOString();
  }

  function riskScenarioInputs(contractId, expiryDate) {
    return {
      contract_id: contractId,
      expiry_date: expiryDate,
      assumption_label: els.assumptionLabel.value,
      currency: "ZAR",
      capital_zar: els.capital.value,
      risk_percent: els.riskPercent.value,
      point_value_zar_per_point: els.pointValue.value,
      tick_size_points: els.tickSize.value,
      margin_zar_per_contract: els.marginPerContract.value,
      round_trip_cost_zar_per_contract: els.roundTripCost.value,
      slippage_ticks: els.slippageTicks.value,
      daily_risk_limit_zar: els.dailyRiskLimit.value,
      daily_risk_used_zar: els.dailyRiskUsed.value,
    };
  }

  function manualPositionMarkup(position) {
    const value = item => escapeText(item == null || item === "" ? "Unavailable" : item);
    const price = position.latest_retained_price || {};
    const distances = position.distance_from_latest_retained_close || {};
    const risk = position.risk_estimate;
    const reconciliation = portfolioReconciliation?.owner_positions?.find(
      item => item.owner_position_id === position.position_id
    );
    const broker = reconciliation?.broker_reported;
    const snapshotTime = portfolioReconciliation?.retrieved_at;
    const protective = reconciliation?.protective_levels || {};
    const relatedAlerts = (portfolioReconciliation?.alerts || []).filter(
      item => [position.position_id, reconciliation?.broker_position_id].includes(
        item.payload?.subject_id
      )
    );
    const reviewReceipts = reconciliation?.review_receipts || [];
    const reconciliationMarkup = reconciliation
      ? `<section class="reconciliation-detail">
          <p><b>Portfolio reconciliation:</b> ${value(reconciliation.status)} · ${value(portfolioReconciliation.source)} · snapshot ${value(snapshotTime)} · positions ${value(portfolioReconciliation.positions_collection?.freshness)} · orders ${value(portfolioReconciliation.working_orders_collection?.freshness)}.</p>
          <p><b>Account association:</b> owner ${value(position.account_ref)} · broker ${value(broker?.account_id)} · ${value(reconciliation.account_scope_verified ? "exact account scope verified against snapshot" : "account scope not verified")}.</p>
          ${broker ? `<p><b>Broker-reported:</b> ${value(broker.contract_id || broker.instrument_id)} · ${value(broker.direction)} · ${value(broker.quantity)} contract(s) · entry ${value(broker.entry_price)} · current price ${value(broker.current_price)} · P&amp;L ${value(broker.unrealised_pnl)} · margin ${value(broker.margin_allocated)} · notional ${value(broker.notional_exposure)}. Source timestamp ${value(broker.valuation_at || broker.retrieved_at)} · ${value(broker.price_and_pnl_freshness)}; values are broker-reported, not recalculated.</p>` : `<p><b>Broker-reported position:</b> ${value(reconciliation.status)}. No broker confirmation changes the owner-entered ledger.</p>`}
          <p><b>Protective stop:</b> ${value(protective.stop?.status)} · intended ${value(protective.stop?.owner_intended_price)} · advisory ${value(protective.stop?.owner_advisory_price)} · broker price(s) ${value(protective.stop?.broker_reported_prices?.join(", "))} · broker quantity ${value(protective.stop?.broker_reported_quantities?.join(", "))} · quantity matches remaining ${value(protective.stop?.quantity_matches_remaining)} · broker matches advisory ${value(protective.stop?.matches_advisory)}. Advisory levels are not broker-order changes.</p>
          <p><b>Target order:</b> ${value(protective.target?.status)} · intended ${value(protective.target?.owner_intended_price)} · broker price(s) ${value(protective.target?.broker_reported_prices?.join(", "))} · broker quantity ${value(protective.target?.broker_reported_quantities?.join(", "))} · quantity matches remaining ${value(protective.target?.quantity_matches_remaining)}.</p>
          ${reconciliation.conflicting_fields && Object.keys(reconciliation.conflicting_fields).length ? `<p class="callout"><b>Discrepancies:</b> ${value(Object.entries(reconciliation.conflicting_fields).map(([key, status]) => `${key}: ${status}`).join("; "))}</p>` : ""}
          ${(reconciliation.working_orders || []).length ? `<details><summary>Broker-reported working orders (${reconciliation.working_orders.length})</summary><ul>${reconciliation.working_orders.map(order => `<li>${value(order.order_type)} · ${value(order.status)} · ${value(order.direction)} · quantity ${value(order.quantity)} · trigger ${value(order.trigger_price)} · limit ${value(order.limit_price)} · ID ${value(order.order_id)}</li>`).join("")}</ul></details>` : `<p>Working-order association: ${value(reconciliation.working_order_association)} · ${value(portfolioReconciliation.working_orders_collection?.reason)}.</p>`}
          ${reviewReceipts.length ? `<details><summary>Owner-entered local review receipts (${reviewReceipts.length})</summary><ul>${reviewReceipts.map(review => `<li>${value(review.recorded_at)} · ${value(review.payload.notes)} · acknowledgement only; discrepancy status unchanged</li>`).join("")}</ul></details>` : ""}
          ${relatedAlerts.length ? `<form class="manual-event-form" data-action="reconciliation-review" data-subject-type="OWNER_POSITION" data-subject-id="${value(position.position_id)}">
            <strong>Record a local review note · does not resolve or change the discrepancy</strong>
            <input type="hidden" name="alert_ids" value="${value(JSON.stringify(relatedAlerts.map(item => item.alert_id)))}">
            <label>Review note<textarea name="notes" maxlength="1200" rows="2" required></textarea></label>
            <button type="submit">Save review receipt only</button>
          </form>` : ""}
        </section>`
      : `<p class="muted">Portfolio reconciliation is unavailable; owner-entered information remains unchanged.</p>`;
    const riskMarkup = risk
      ? `<p><b>${value(risk.status)}</b> · Intended risk ${value(risk.intended_initial_risk_estimate_zar)} ZAR · Actual-fill risk ${value(risk.actual_initial_risk_estimate_zar)} ZAR · Entry slippage ${value(risk.entry_slippage_points)} points · Modeled exposure ${value(risk.modeled_notional_exposure_zar)} ZAR · Estimated margin ${value(risk.estimated_margin_usage_zar)} ZAR.</p><p class="muted">${value(risk.reason)}</p>`
      : `<p class="muted">Risk and financial terms are unavailable until an explicit research-assumption scenario is calculated.</p>`;
    const proximityMarkup = `<form class="manual-event-form" data-action="proximity-check" data-position-id="${value(position.position_id)}">
      <strong>Check level proximity against a fresh broker-reported price only</strong>
      <label>Owner-configured proximity threshold (points)<input name="threshold_points" type="number" min="0.000001" step="any" placeholder="Required; no default" required></label>
      <button type="submit">Check stop / target proximity</button>
    </form>`;
    const fills = (position.fills || []).map(fill =>
      `<li>${value(fill.fill_type)} · ${value(fill.quantity)} contract(s) · ${value(fill.price)} · ${value(fill.execution_timestamp)}${fill.exit_reason ? ` · ${value(fill.exit_reason)}` : ""} · owner-entered</li>`
    ).join("");
    const advisories = (position.advisory_stop_updates || []).map(stop =>
      `<li>${value(stop.stop_price)} · ${value(stop.recorded_at)} · advisory only</li>`
    ).join("");
    const marketMarkup = price.price != null
      ? `<p><b>Latest retained close:</b> ${value(price.price)} · ${value(price.event_timestamp)} · ${value(price.status)} · retrieved ${value(price.retrieved_timestamp)}. Not a current quote; unrealised P&amp;L is unavailable.</p><p><b>Stop / target distance from that retained close:</b> ${value(distances.to_stop)} / ${value(distances.to_target)} source-price units · stale reference only, not current distance.</p>`
      : `<p><b>Latest price:</b> ${value(price.reason || position.current_market_price_status)}. No current P&amp;L is shown.</p>`;
    const realizedMarkup = position.realised_gross_pnl_zar != null
      ? `<p><b>Realised gross P&amp;L:</b> ${value(position.realised_gross_pnl_zar)} ZAR · ${value(position.realised_pnl_basis)}. Net: ${value(position.realised_net_pnl_zar)} ZAR (${value(position.realised_net_pnl_status)}).</p>`
      : `<p><b>Realised P&amp;L:</b> ${value(position.realised_pnl_status || "No completed closing fills or point-value assumption.")}</p>`;
    const actions = position.status === "OPEN"
      ? `<form class="manual-event-form" data-action="closing" data-position-id="${value(position.position_id)}">
          <strong>Record a manual closing fill</strong>
          <div class="manual-form-grid">
            <label>Contracts closed<input name="quantity" type="number" min="1" max="${value(position.remaining_quantity)}" step="1" value="${value(position.remaining_quantity)}" required></label>
            <label>Actual exit price<input name="executed_exit_price" type="number" min="0.000001" step="any" required></label>
            <label>Execution time (your local timezone)<input name="execution_timestamp" type="datetime-local" required></label>
            <label>Broker fill reference (if available)<input name="broker_fill_reference" type="text" maxlength="160"></label>
            <label>Actual closing costs (ZAR, if known)<input name="actual_transaction_costs_zar" type="number" min="0" step="any"></label>
            <label>Exit reason<select name="exit_reason"><option value="MANUAL">Manual close</option><option value="STOP_EXECUTED_MANUALLY">Stop executed manually</option><option value="TARGET_EXECUTED_MANUALLY">Target executed manually</option><option value="OTHER">Other</option></select></label>
          </div>
          <label>Exit notes<textarea name="notes" maxlength="2000" rows="2"></textarea></label>
          <button type="submit">Record completed closing fill</button>
        </form>
        <form class="manual-event-form" data-action="advisory" data-position-id="${value(position.position_id)}">
          <strong>Append advisory trailing-stop update</strong>
          <div class="manual-form-grid"><label>Advisory stop price<input name="stop_price" type="number" min="0.000001" step="any" required></label><label>Reason / note<input name="notes" type="text" maxlength="1000"></label></div>
          <button type="submit">Save advisory only</button>
        </form>`
      : `<p class="callout">Position is closed. No further fills or stop updates can be recorded.</p>`;
    return `<article class="manual-position-item">
      <header><strong>${value(position.side)} · ${value(position.contract_id)} · ${value(position.status)}</strong><small>Owner-entered · NOT INDEPENDENTLY BROKER-VERIFIED · ${value(position.position_id)}</small></header>
      <dl class="manual-facts">
        <div><dt>Account reference</dt><dd>${value(position.account_ref)}</dd></div>
        <div><dt>Quantity</dt><dd>${value(position.remaining_quantity)} remaining / ${value(position.quantity)} entered</dd></div>
        <div><dt>Intended / actual entry</dt><dd>${value(position.intended_entry_price)} / ${value(position.executed_entry_price)}</dd></div>
        <div><dt>Execution time</dt><dd>${value(position.execution_timestamp)}</dd></div>
        <div><dt>Hypothesis / signal ref</dt><dd>${value(position.hypothesis_id)} / ${value(position.signal_reference)}</dd></div>
        <div><dt>Stop / target</dt><dd>${value(position.intended_stop_loss)} / ${value(position.target_price)}</dd></div>
        <div><dt>Latest advisory stop</dt><dd>${value(position.latest_advisory_stop)} · never sent to broker</dd></div>
        <div><dt>Duration</dt><dd>${value(position.duration_seconds)} seconds · based on entered timestamps</dd></div>
      </dl>
      ${marketMarkup}
      ${riskMarkup}
      ${proximityMarkup}
      ${reconciliationMarkup}
      ${realizedMarkup}
      ${position.final_journal_entry ? `<p><b>Final journal:</b> ${value(position.final_journal_entry.exit_reason)} · ${value(position.final_journal_entry.final_execution_timestamp)} · ${value(position.final_journal_entry.final_exit_notes)}</p>` : ""}
      <details><summary>Recorded fills and advisory history</summary><ul>${fills || "<li>No fills.</li>"}${advisories}</ul></details>
      <button type="button" data-action="risk" data-position-id="${value(position.position_id)}">Calculate / save research risk estimate</button>
      ${actions}
    </article>`;
  }

  function brokerOnlyPositionMarkup(item) {
    const broker = item.broker_position || {};
    const value = entry => escapeText(entry == null || entry === "" ? "Unavailable" : entry);
    const relatedAlerts = (portfolioReconciliation?.alerts || []).filter(
      alert => alert.payload?.subject_id === broker.position_id
    );
    const reviews = item.review_receipts || [];
    return `<article class="manual-position-item broker-only-position">
      <header><strong>Broker-reported position · ${value(item.status)}</strong><small>${value(broker.position_id)} · no owner-entered record linked · read-only</small></header>
      <p>${value(broker.account_id)} · ${value(broker.contract_id || broker.instrument_id)} · ${value(broker.direction)} · quantity ${value(broker.quantity)} · entry ${value(broker.entry_price)} · current ${value(broker.current_price)} · P&amp;L ${value(broker.unrealised_pnl)} · margin ${value(broker.margin_allocated)}.</p>
      <p>Source ${value(portfolioReconciliation?.source)} · retrieved ${value(broker.retrieved_at || portfolioReconciliation?.retrieved_at)} · ${value(portfolioReconciliation?.positions_collection?.freshness)}. No record was imported or created.</p>
      ${reviews.length ? `<details><summary>Owner-entered local review receipts (${reviews.length})</summary><ul>${reviews.map(review => `<li>${value(review.recorded_at)} · ${value(review.payload.notes)} · acknowledgement only</li>`).join("")}</ul></details>` : ""}
      ${relatedAlerts.length ? `<form class="manual-event-form" data-action="reconciliation-review" data-subject-type="BROKER_POSITION" data-subject-id="${value(broker.position_id)}">
        <strong>Record a local review note · no broker action</strong>
        <input type="hidden" name="alert_ids" value="${value(JSON.stringify(relatedAlerts.map(alert => alert.alert_id)))}">
        <label>Review note<textarea name="notes" maxlength="1200" rows="2" required></textarea></label>
        <button type="submit">Save review receipt only</button>
      </form>` : ""}
    </article>`;
  }

  function renderPortfolioSummary() {
    const result = portfolioReconciliation;
    if (!result) {
      els.portfolioReconciliationStatus.textContent =
        `Read-only broker snapshot unavailable${portfolioReconciliationError ? `: ${portfolioReconciliationError}` : ""}; no owner position was closed or changed.`;
      return;
    }
    const positions = result.positions_collection || {};
    const orders = result.working_orders_collection || {};
    els.portfolioReconciliationStatus.textContent =
      `Portfolio reconciliation · ${result.source || "source unavailable"} · retrieved ${result.retrieved_at || "unknown"} · positions ${positions.state || "UNAVAILABLE"}/${positions.freshness || "UNAVAILABLE"} · orders ${orders.state || "UNAVAILABLE"}/${orders.freshness || "UNAVAILABLE"} · read-only; no broker action.`;
    const brokerOnly = (result.broker_positions || []).filter(
      item => ["BROKER_ONLY", "BROKER_REPORTED_UNASSOCIATED", "STALE_BROKER_REPORTED_UNASSOCIATED"].includes(item.status)
    );
    els.brokerOnlyPositions.innerHTML = brokerOnly.length
      ? `<h3>Broker-reported positions without a linked manual record</h3>${brokerOnly.map(brokerOnlyPositionMarkup).join("")}`
      : "";
  }

  async function loadManualPositions(preserveStatus = false) {
    const requestId = ++manualLoadId;
    try {
      const body = await requestJson("/api/project-b/manual-positions");
      if (requestId !== manualLoadId) return;
      if (body.state !== "OWNER_ENTERED_MANUAL_ONLY" || !Array.isArray(body.positions)) {
        throw new Error("Manual position response was incomplete.");
      }
      try {
        portfolioReconciliation = await requestPortfolioReconciliation();
        portfolioReconciliationError = null;
      } catch (error) {
        portfolioReconciliation = null;
        portfolioReconciliationError = error.message;
      }
      manualPositionRows = body.positions;
      renderPortfolioSummary();
      els.manualPositions.innerHTML = manualPositionRows.length
        ? manualPositionRows.map(manualPositionMarkup).join("")
        : "No owner-entered fills have been recorded.";
      if (manualPositionRows.length) {
        try {
          await updatePortfolioFreshnessConditions();
        } catch (error) {
          els.alertStatus.textContent =
            "Portfolio freshness alert could not be saved: " + error.message;
        }
      }
      if (!preserveStatus) {
        els.manualEntryStatus.textContent = `${manualPositionRows.length} owner-entered position(s) · isolated persistent store · no broker action.`;
      }
    } catch (error) {
      if (requestId !== manualLoadId) return;
      els.manualPositions.textContent = "Owner-entered position history is unavailable: " + error.message;
      els.manualEntryStatus.textContent = "The isolated manual ledger could not be read; no broker action was taken.";
      els.portfolioReconciliationStatus.textContent =
        "Portfolio reconciliation could not be loaded: " + error.message;
    }
  }

  async function updatePortfolioFreshnessConditions() {
    const freshness = portfolioReconciliation?.positions_collection?.freshness || "UNAVAILABLE";
    const isFresh = freshness === "FRESH";
    const timestamp = portfolioReconciliation?.retrieved_at || new Date().toISOString();
    const source = portfolioReconciliation?.source || "Development PortfolioSnapshotStore unavailable";
    for (const position of manualPositionRows) {
      await recordWorkflowCondition({
        condition_type: "PORTFOLIO_DATA",
        state: isFresh ? "FRESH" : "STALE",
        condition_id: `${position.position_id}:portfolio-freshness`,
        contract_id: position.contract_id,
        instrument_id: position.instrument_id || position.contract_id,
        position_id: position.position_id,
        source_timestamp: timestamp,
        source_label: source,
        details: {
          positions_freshness: freshness,
          snapshot_state: portfolioReconciliation?.state || "UNAVAILABLE",
          message: isFresh
            ? "Latest portfolio snapshot reports fresh collection."
            : "Portfolio position state is stale or unavailable; absence is not a confirmed close.",
        },
      });
    }
    await renderAlerts();
  }

  async function submitOwnerEntry(event) {
    event.preventDefault();
    const form = els.manualEntryForm;
    const submit = form.querySelector('[type="submit"]');
    submit.disabled = true;
    els.manualEntryStatus.textContent = "Saving a post-fill owner-entered record to isolated SQLite…";
    try {
      const values = Object.fromEntries(new FormData(form).entries());
      values.instrument_id = values.contract_id;
      values.execution_timestamp = localTimestampToUtc(values.execution_timestamp);
      if (!values.hypothesis_id) values.hypothesis_id = null;
      const receipt = await requestJson("/api/project-b/manual-positions", {
        method: "POST",
        body: JSON.stringify(values),
      });
      form.reset();
      els.manualEntryStatus.textContent =
        `${receipt.duplicate ? "Existing exact owner-entered fill confirmed" : "Completed fill recorded"} · ` +
        `not independently broker-verified · ${receipt.position_id} · no broker order or stop action.`;
      await loadManualPositions(true);
    } catch (error) {
      els.manualEntryStatus.textContent = "Fill was not confirmed as saved: " + error.message;
    } finally {
      submit.disabled = false;
    }
  }

  async function submitEntryCondition(event) {
    event.preventDefault();
    const state = event.submitter?.value;
    if (!packet || !["SATISFIED", "INVALIDATED"].includes(state)) {
      els.worksheetStatus.textContent = "Select a valid owner-observed entry-condition state.";
      return;
    }
    const submitter = event.submitter;
    if (submitter) submitter.disabled = true;
    try {
      const values = Object.fromEntries(new FormData(els.entryConditionForm).entries());
      const receipt = await recordWorkflowCondition({
        condition_type: "ENTRY",
        state,
        condition_id: `${packet.replay_id}:owner-entry-observation`,
        condition_value: values.observed_price,
        contract_id: selectedContractId() || packet.fixture.instrument_id,
        instrument_id: packet.fixture.instrument_id,
        hypothesis_id: packet.hypothesis.id,
        direction: packet.hypothesis.signal.side,
        source_timestamp: localTimestampToUtc(values.observed_at),
        source_label: "Owner-entered manual observation; not collected by the dashboard",
        details: {
          observed_price: values.observed_price,
          notes: values.notes || "",
          data_state: packet.fixture.data_state,
          external_market_query: false,
          broker_action: false,
        },
      });
      els.worksheetStatus.textContent =
        `${receipt.duplicate ? "Existing" : "Owner-observed"} entry conditions ${state.toLowerCase()} recorded ` +
        "with the supplied source time. This is not a feed observation or broker action.";
      await renderAlerts();
    } catch (error) {
      els.worksheetStatus.textContent =
        "Owner-observed entry condition was not confirmed as saved: " + error.message;
    } finally {
      if (submitter) submitter.disabled = false;
    }
  }

  async function submitManualEvent(event) {
    const form = event.target instanceof Element
      ? event.target.closest("form.manual-event-form")
      : null;
    if (!form) return;
    event.preventDefault();
    const positionId = form.dataset.positionId;
    const action = form.dataset.action;
    const submit = form.querySelector('[type="submit"]');
    if (submit) submit.disabled = true;
    const statusLine = els.manualEntryStatus;
    try {
      if (action === "reconciliation-review") {
        const values = Object.fromEntries(new FormData(form).entries());
        values.subject_type = form.dataset.subjectType;
        values.subject_id = form.dataset.subjectId;
        values.alert_ids = JSON.parse(values.alert_ids);
        const receipt = await requestJson("/api/project-b/reconciliation-reviews", {
          method: "POST",
          body: JSON.stringify(values),
        });
        statusLine.textContent =
          `${receipt.duplicate ? "Existing" : "Owner-entered local"} reconciliation review receipt saved · ` +
          `acknowledgement only · discrepancy status unchanged · no broker action.`;
      } else if (action === "closing") {
        const values = Object.fromEntries(new FormData(form).entries());
        values.execution_timestamp = localTimestampToUtc(values.execution_timestamp);
        const receipt = await requestJson(
          `/api/project-b/manual-positions/${encodeURIComponent(positionId)}/closing-fills`,
          { method: "POST", body: JSON.stringify(values) },
        );
        statusLine.textContent =
          `${receipt.duplicate ? "Existing closing fill confirmed" : "Owner-entered closing fill recorded"} · ` +
          `not independently broker-verified · no broker action.`;
      } else if (action === "advisory") {
        const values = Object.fromEntries(new FormData(form).entries());
        const receipt = await requestJson(
          `/api/project-b/manual-positions/${encodeURIComponent(positionId)}/advisory-stops`,
          { method: "POST", body: JSON.stringify(values) },
        );
        const position = manualPositionRows.find(item => item.position_id === positionId);
        if (position) {
          await recordWorkflowCondition({
            condition_type: "ADVISORY_STOP",
            state: "UPDATED",
            condition_id: `${positionId}:advisory-stop`,
            condition_value: values.stop_price,
            contract_id: position.contract_id,
            instrument_id: position.instrument_id || position.contract_id,
            position_id: positionId,
            source_timestamp: new Date().toISOString(),
            source_label: "Owner-entered advisory stop",
            details: {
              stop_price: values.stop_price,
              notes: values.notes || "",
              broker_order_changed: false,
              advisory_only: true,
            },
          });
        }
        statusLine.textContent = `Advisory stop saved · ${receipt.broker_order_changed ? "unexpected broker mutation" : "broker order unchanged"}.`;
      } else if (action === "proximity-check") {
        await checkManualPositionProximity(positionId, form);
      } else {
        throw new Error("Unknown manual position action.");
      }
      await loadManualPositions(true);
      await renderAlerts();
    } catch (error) {
      statusLine.textContent = "Manual position event was not confirmed: " + error.message;
    } finally {
      if (submit) submit.disabled = false;
    }
  }

  async function checkManualPositionProximity(positionId, form) {
    const position = manualPositionRows.find(item => item.position_id === positionId);
    if (!position) throw new Error("The selected owner-entered position is no longer available.");
    const reconciliation = portfolioReconciliation?.owner_positions?.find(
      item => item.owner_position_id === positionId
    );
    const broker = reconciliation?.broker_reported;
    const freshness = portfolioReconciliation?.positions_collection?.freshness || "UNAVAILABLE";
    const sourceTimestamp = broker?.valuation_at || broker?.retrieved_at ||
      portfolioReconciliation?.retrieved_at || new Date().toISOString();
    const sourceLabel = portfolioReconciliation?.source ||
      "Development PortfolioSnapshotStore unavailable";
    if (freshness !== "FRESH") {
      await recordWorkflowCondition({
        condition_type: "PORTFOLIO_DATA",
        state: "STALE",
        condition_id: `${positionId}:portfolio-freshness`,
        contract_id: position.contract_id,
        instrument_id: position.instrument_id || position.contract_id,
        position_id: positionId,
        source_timestamp: sourceTimestamp,
        source_label: sourceLabel,
        details: {
          positions_freshness: freshness,
          message: "No proximity calculation was made from stale or unavailable portfolio data.",
        },
      });
      els.manualEntryStatus.textContent =
        "No level proximity calculated: portfolio position information is stale or unavailable.";
      return;
    }
    if (!broker || broker.current_price == null || !Number.isFinite(Number(broker.current_price))) {
      els.manualEntryStatus.textContent =
        "No level proximity calculated: a fresh, associated broker-reported current price is unavailable.";
      return;
    }
    const values = Object.fromEntries(new FormData(form).entries());
    const threshold = Number(values.threshold_points);
    if (!Number.isFinite(threshold) || threshold <= 0) {
      throw new Error("Enter a positive owner-configured proximity threshold.");
    }
    const currentPrice = Number(broker.current_price);
    const long = position.side === "LONG";
    const stopPrice = position.latest_advisory_stop || position.intended_stop_loss;
    const targetPrice = position.target_price;
    const outcomes = [];
    for (const [type, level, distance] of [
      ["STOP_PROXIMITY", stopPrice, long ? currentPrice - Number(stopPrice) : Number(stopPrice) - currentPrice],
      ["TARGET_PROXIMITY", targetPrice, long ? Number(targetPrice) - currentPrice : currentPrice - Number(targetPrice)],
    ]) {
      if (level == null || level === "" || !Number.isFinite(Number(level))) continue;
      const near = distance <= threshold;
      outcomes.push({
        condition_type: type,
        state: near ? "NEAR" : "CLEAR",
        condition_id: `${positionId}:${type.toLowerCase()}`,
        condition_value: `${near ? "within" : "outside"}-${threshold}`,
        contract_id: position.contract_id,
        instrument_id: position.instrument_id || position.contract_id,
        position_id: positionId,
        direction: position.side,
        source_timestamp: sourceTimestamp,
        source_label: "PortfolioSnapshotStore broker-reported price",
        details: {
          broker_reported_price: currentPrice,
          level_price: level,
          level_source: type === "STOP_PROXIMITY" && position.latest_advisory_stop
            ? "owner advisory"
            : type === "STOP_PROXIMITY" ? "owner intended stop" : "owner intended target",
          distance_points: distance,
          owner_configured_threshold_points: threshold,
          positions_freshness: freshness,
          stop_execution_confirmed: false,
          message: distance <= 0
            ? "Price is at or through the level; this does not establish that an order or stop executed."
            : "Advisory proximity only; no stop or target execution is implied, and no order is prepared or changed.",
        },
      });
    }
    if (!outcomes.length) {
      els.manualEntryStatus.textContent =
        "No stop or target level is available for this position; no proximity condition was recorded.";
      return;
    }
    for (const outcome of outcomes) await recordWorkflowCondition(outcome);
    els.manualEntryStatus.textContent =
      `Checked ${outcomes.length} owner level(s) against fresh broker-reported price ${currentPrice}. ` +
      "Proximity is advisory only and does not indicate stop or target execution.";
  }

  async function calculateManualPositionRisk(positionId) {
    const position = manualPositionRows.find(row => row.position_id === positionId);
    if (!position) return;
    els.assumptionContract.value = position.contract_id;
    els.assumptionExpiry.value = position.contract_expiry;
    const data = riskScenarioInputs(position.contract_id, position.contract_expiry);
    els.manualEntryStatus.textContent = "Calculating with explicitly unverified research assumptions…";
    try {
      const receipt = await requestJson(
        `/api/project-b/manual-positions/${encodeURIComponent(positionId)}/risk`,
        { method: "POST", body: JSON.stringify(data) },
      );
      if (!receipt.saved) {
        els.manualEntryStatus.textContent =
          `Risk unavailable; missing: ${(receipt.result.missing_inputs || []).join(", ") || receipt.result.reason}.`;
        return;
      }
      els.manualEntryStatus.textContent =
        `${receipt.duplicate ? "Existing" : "Research-only"} risk scenario saved · terms unverified · ` +
        `intended ${receipt.result.intended_initial_risk_estimate_zar} ZAR / actual-fill ` +
        `${receipt.result.actual_initial_risk_estimate_zar} ZAR · no account-risk claim.`;
      await loadManualPositions(true);
    } catch (error) {
      els.manualEntryStatus.textContent = "Risk scenario was not calculated or saved: " + error.message;
    }
  }

  async function recordReplayAlert() {
    if (packet?.fixture?.data_state !== "SYNTHETIC_REPLAY_ONLY") {
      els.alertStatus.textContent = "Historical research samples are read-only; no candidate notice was recorded.";
      return;
    }
    const signal = packet?.hypothesis?.signal;
    if (!signal || !["LONG", "SHORT"].includes(signal.side)) {
      els.alertStatus.textContent = "No directional candidate in this replay; no notice was recorded.";
      return;
    }
    try {
      const receipt = await requestJson("/api/project-b/alerts", {
        method: "POST", body: JSON.stringify(currentSelection()),
      });
      await renderAlerts();
      els.alertStatus.textContent = `${receipt.duplicate ? "Existing replay notice confirmed" : "Synthetic replay notice recorded"} in isolated SQLite at ${inSast(receipt.recorded_at)} SAST. No external notification or broker action was sent.`;
    } catch (error) {
      els.alertStatus.textContent = "Replay notice was not confirmed as saved: " + error.message;
    }
  }

  $("evaluate").addEventListener("click", async () => {
    await loadReplay();
    if (packet) {
      renderEvaluation();
      await recordSelectedSignalWorkflowAlerts();
      await recordReplayAlert();
    }
  });
  els.manualEntryForm.addEventListener("submit", submitOwnerEntry);
  els.entryConditionForm.addEventListener("submit", submitEntryCondition);
  els.worksheetUseSignal.addEventListener("click", () => {
    const signal = packet?.hypothesis?.signal;
    const bar = signal && (replaySourceBars(packet.fixture) || []).find(
      item => item.event_time === signal.event_time);
    if (!bar) {
      els.worksheetStatus.textContent = "No exact signal bar is available as a reference.";
      return;
    }
    els.worksheetEntry.value = String(bar.close);
    renderWorksheet();
    els.worksheetStatus.textContent =
      "Signal-bar close copied as a retained historical/synthetic reference; it is not a current quote.";
  });
  els.worksheetUseRisk.addEventListener("click", () => {
    const contractId = selectedContractId();
    const entry = Number(els.worksheetEntry.value);
    const stop = Number(els.worksheetStop.value);
    const side = packet?.hypothesis?.signal?.side;
    if (!contractId || !Number.isFinite(entry) || !Number.isFinite(stop) || entry <= 0 || stop <= 0) {
      els.worksheetStatus.textContent = "Enter a valid worksheet stop and exact contract before copying the stop distance.";
      return;
    }
    els.assumptionContract.value = contractId;
    const expiry = contractReferenceData?.terms?.expiry_date?.value;
    if (expiry) els.assumptionExpiry.value = expiry;
    els.stopPoints.value = String(side === "LONG" ? entry - stop : stop - entry);
    markRiskScenarioDirty();
    els.worksheetStatus.textContent =
      "Exact contract and worksheet stop distance copied to the research calculator; all contract terms remain owner-supplied assumptions.";
  });
  for (const input of [els.worksheetEntry, els.worksheetStop, els.worksheetTarget]) {
    input.addEventListener("input", () => {
      lastRiskResult = null;
      renderWorksheet();
    });
  }
  els.manualPositions.addEventListener("submit", submitManualEvent);
  els.brokerOnlyPositions.addEventListener("submit", submitManualEvent);
  els.manualPositions.addEventListener("click", event => {
    const target = event.target instanceof Element
      ? event.target.closest('button[data-action="risk"]')
      : null;
    if (target) calculateManualPositionRisk(target.dataset.positionId);
  });
  $("use-selected-signal").addEventListener("click", () => {
    const signal = packet?.hypothesis?.signal;
    const hypothesisId = packet?.hypothesis?.id;
    if (!signal || !hypothesisId) {
      els.manualEntryStatus.textContent = "No displayed hypothesis is available to reference.";
      return;
    }
    els.manualEntryForm.elements.hypothesis_id.value = hypothesisId;
    const refs = (signal.input_record_ids || []).slice(0, 2).join(",");
    els.manualEntryForm.elements.signal_reference.value =
      `replay:${packet.replay_id}${refs ? `; inputs:${refs}` : ""}`.slice(0, 160);
    els.manualEntryStatus.textContent =
      "Reference copied from the displayed research evaluation only; this does not verify a broker fill or signal-to-trade link.";
  });
  for (const id of ["timeframe", "hypothesis", "confirm-alsi", "opening-range-bars"]) {
    $(id).addEventListener("change", () => { savePreferences(); loadReplay(); });
  }
  els.instrument.addEventListener("change", () => {
    syncSourceTimeframeControl();
    syncReplayModeControls();
    savePreferences();
    loadReplay();
  });
  els.replayMode.addEventListener("change", () => {
    syncReplayModeControls();
    loadReplay();
  });
  els.decisionCutoff.addEventListener("change", loadReplay);
  $("simulate-trade").addEventListener("click", async () => {
    if (!packet?.lifecycle || !packet?.replay_id) return;
    els.simulate.disabled = true;
    els.tradeStatus.textContent = "Saving the explicitly synthetic replay position…";
    try {
      persistedPosition = await requestJson("/api/project-b/positions", {
        method: "POST", body: JSON.stringify(currentSelection()),
      });
      renderLifecycle();
    } catch (error) {
      els.tradeStatus.textContent = "Synthetic position was not confirmed as saved: " + error.message;
      els.simulate.disabled = false;
    }
  });
  els.approve.addEventListener("click", async () => {
    if (!persistedPosition || !packet) return;
    els.approve.disabled = true;
    try {
      const receipt = await requestJson(`/api/project-b/positions/${encodeURIComponent(packet.replay_id)}/review`, {
        method: "POST", body: JSON.stringify({ replay_id: packet.replay_id, review_acknowledged: true }),
      });
      persistedPosition.reviewed_at = receipt.reviewed_at;
      renderLifecycle();
    } catch (error) {
      els.approve.disabled = false;
      els.ticketStatus.textContent = "Review acknowledgement was not recorded: " + error.message;
    }
  });
  els.copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(els.ticket.value);
      els.ticketStatus.textContent = "Simulation-only note copied. It contains no broker-ready order; do not submit it.";
    } catch {
      els.ticket.focus(); els.ticket.select();
      els.ticketStatus.textContent = "Clipboard is unavailable. The simulation-only note is selected for manual review; it is not broker-ready.";
    }
  });
  $("save-report").addEventListener("click", async () => {
    if (!packet?.lifecycle || !persistedPosition?.reviewed_at) return;
    els.save.disabled = true;
    try {
      reportReceipt = await requestJson("/api/project-b/reports", {
        method: "POST", body: JSON.stringify(currentSelection()),
      });
      els.reportStatus.textContent = `${reportReceipt.duplicate ? "Existing exact replay report confirmed" : "Replay report saved"} in isolated SQLite at ${inSast(reportReceipt.recorded_at)} SAST; no broker receipt exists.`;
      renderLifecycle();
      await renderJournal();
    } catch (error) {
      els.save.disabled = false;
      els.reportStatus.textContent = "Replay report was not confirmed as saved: " + error.message;
    }
  });
  $("calculate-risk").addEventListener("click", renderRiskBudget);
  [
    els.capital, els.assumptionLabel, els.assumptionContract, els.assumptionExpiry,
    els.pointValue, els.tickSize, els.marginPerContract, els.stopPoints,
    els.roundTripCost, els.slippageTicks, els.dailyRiskLimit, els.dailyRiskUsed,
  ].forEach(input => input.addEventListener("input", markRiskScenarioDirty));
  els.riskPercent.addEventListener("input", () => {
    const value = Number(els.riskPercent.value);
    if (Number.isFinite(value) && value >= Number(els.riskAggression.min) && value <= Number(els.riskAggression.max)) {
      els.riskAggression.value = String(value);
      els.riskAggressionValue.textContent = `${value.toFixed(2)}%`;
      savePreferences();
    }
    markRiskScenarioDirty();
  });
  els.riskAggression.addEventListener("input", () => {
    const value = Number(els.riskAggression.value);
    els.riskPercent.value = String(value);
    els.riskAggressionValue.textContent = `${value.toFixed(2)}%`;
    savePreferences();
    markRiskScenarioDirty();
  });
  els.matrixButton.addEventListener("click", loadHypothesisMatrix);
  els.matrixBody.addEventListener("click", async event => {
    const target = event.target instanceof Element
      ? event.target.closest("[data-evaluation-id]")
      : null;
    const evaluationId = target?.dataset.evaluationId;
    if (!evaluationId) return;
    target.disabled = true;
    els.matrixDetail.textContent = "Loading bounded decision and source provenance…";
    try {
      const detail = await requestJson(
        `/api/project-b/hypothesis-matrix/${encodeURIComponent(evaluationId)}`,
      );
      if (detail.state !== "READ_ONLY_FROZEN_EVALUATION_DETAIL" ||
          !Array.isArray(detail.source_provenance) ||
          !Array.isArray(detail.input_record_ids)) {
        throw new Error("The frozen evaluation detail response was incomplete.");
      }
      renderMatrixDetail(detail);
    } catch (error) {
      els.matrixDetail.textContent = "Evaluation detail was not loaded: " + error.message;
    } finally {
      target.disabled = false;
    }
  });
  $("indicator-sma").addEventListener("change", () => { savePreferences(); renderChart(); });
  $("indicator-vwap").addEventListener("change", () => { savePreferences(); renderChart(); });
  $("indicator-rsi").addEventListener("change", () => { savePreferences(); renderChart(); });
  $("zoom-in").addEventListener("click", () => { if (!packet?.fixture.display_bars.length) return; visibleCount = Math.max(6, visibleCount - 4); renderChart(); });
  $("zoom-out").addEventListener("click", () => { if (!packet?.fixture.display_bars.length) return; visibleCount = Math.min(packet.fixture.display_bars.length, visibleCount + 4); offset = 0; renderChart(); });
  $("older-bars").addEventListener("click", () => { if (!packet?.fixture.display_bars.length) return; offset = Math.min(packet.fixture.display_bars.length - visibleCount, offset + Math.max(1, Math.floor(visibleCount/2))); renderChart(); });
  $("newer-bars").addEventListener("click", () => { if (!packet?.fixture.display_bars.length) return; offset = Math.max(0, offset - Math.max(1, Math.floor(visibleCount/2))); renderChart(); });
  document.querySelectorAll("[data-draw]").forEach(button => button.addEventListener("click", () => {
    drawMode = button.dataset.draw; anchors = []; els.drawingStatus.textContent = `Select two candles for ${drawMode}.`;
    document.querySelectorAll("[data-draw]").forEach(item => item.setAttribute("aria-pressed", item === button ? "true" : "false"));
  }));
  $("clear-drawings").addEventListener("click", () => { anchors=[]; drawMode=null; els.drawingStatus.textContent="Drawings cleared."; renderChart(); });

  restorePreferences();
  restoreReplayModeFromUrl();
  syncSourceTimeframeControl();
  syncReplayModeControls();
  loadManualPositions();
  loadReplay().then(() => { if (packet) renderEvaluation(); });
  let nativeRefreshPending = false;
  async function refreshNativeCapture() {
    if (nativeRefreshPending || packet?.fixture.data_state !== "REPLAY_NATIVE_VIEWPOINT_CAPTURE") return;
    nativeRefreshPending = true;
    const selected = els.instrument.value;
    try {
      const latest = validateReplayPacket(await requestJson(currentUrl()));
      if (selected !== els.instrument.value) return;
      if (latest.fixture.sha256 !== packet.fixture.sha256) {
        await loadReplay();
        if (packet) renderEvaluation();
      } else {
        els.nativeRefreshState.textContent = `${latest.fixture.freshness_state} · latest completed source bar ${inSast(latest.fixture.latest_completed_bar_end_utc)} SAST · retained store read ${inSast(new Date().toISOString())} SAST (no CSV request)`;
      }
    } catch (error) {
      // Keep the last valid chart, with a visible instrument-local refresh error.
      els.nativeRefreshState.textContent = `STALE · latest refresh unavailable (${error.message})`;
    } finally {
      nativeRefreshPending = false;
    }
  }
  setInterval(refreshNativeCapture, 60000);
})();
