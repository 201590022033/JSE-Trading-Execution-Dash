"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const els = {
    instrument: $("instrument"), timeframe: $("timeframe"), hypothesis: $("hypothesis"),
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
    alertStatus: $("alert-status"), alertJournal: $("replay-alerts"),
  };
  const PREFERENCES_KEY = "project-b:terminal-preferences:v1";
  let packet = null;
  let loadRequestId = 0;
  let persistedPosition = null;
  let reportReceipt = null;
  let drawMode = null;
  let anchors = [];
  let visibleCount = 23;
  let offset = 0;

  const escapeText = (value) => String(value).replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[c]));
  const money = (value) => "R" + Number(value).toFixed(2);
  const inSast = (value) => new Intl.DateTimeFormat("en-ZA", {
    timeZone: "Africa/Johannesburg", dateStyle: "medium", timeStyle: "medium"
  }).format(new Date(value));

  function renderRiskBudget() {
    const capital = Number(els.capital.value);
    const riskPercent = Number(els.riskPercent.value);
    const minimumRiskPercent = Number(els.riskPercent.min);
    const maximumRiskPercent = Number(els.riskPercent.max);
    const validRiskPercent = Number.isFinite(riskPercent) && riskPercent >= minimumRiskPercent && riskPercent <= maximumRiskPercent;
    els.riskPercent.setAttribute("aria-invalid", String(!validRiskPercent));
    if (!Number.isFinite(capital) || capital <= 0 || !validRiskPercent) {
      els.riskOutput.textContent = `Enter positive paper capital and a risk percentage from ${minimumRiskPercent}% to ${maximumRiskPercent}%. No contract sizing is available.`;
      return;
    }
    const budget = capital * riskPercent / 100;
    const required = [els.pointValue, els.marginPerContract, els.stopPoints, els.roundTripCost];
    if (required.some(input => input.value.trim() === "")) {
      els.riskOutput.textContent = `Illustrative risk budget ${money(budget)}. Enter point value, margin, stop distance and round-trip costs to estimate whole contracts. Broker terms remain unverified.`;
      return;
    }
    const [pointValue, margin, stopPoints, costs] = required.map(input => Number(input.value));
    const entry = Number(packet?.fixture.display_bars?.at(-1)?.close);
    if (![pointValue, margin, stopPoints, costs, entry].every(Number.isFinite) ||
        pointValue <= 0 || margin <= 0 || stopPoints <= 0 || costs < 0 || entry <= 0) {
      els.riskOutput.textContent = "Enter valid positive point value, margin, stop distance and chart price, plus nonnegative round-trip costs. No position size was calculated.";
      return;
    }
    const riskPerContract = stopPoints * pointValue + costs;
    const contracts = Math.min(Math.floor(budget / riskPerContract), Math.floor(capital / margin));
    const marginUsed = contracts * margin;
    const notional = contracts * entry * pointValue;
    const monetaryRisk = contracts * riskPerContract;
    els.riskOutput.textContent = `ILLUSTRATIVE ONLY · ${contracts} whole contract(s) · risk budget ${money(budget)} · estimated stop and cost risk ${money(monetaryRisk)} (${money(riskPerContract)} per contract) · margin ${money(marginUsed)} · remaining capital ${money(capital - marginUsed)} · notional ${money(notional)} · gearing ${(notional / capital).toFixed(2)}×. Inputs are user supplied and unverified; no broker-ready order is available.`;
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
    return "/api/project-b/replay?" + query;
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

  function validateReplayPacket(body) {
    if (!body || typeof body !== "object" || !body.fixture || !body.hypothesis?.signal || !body.instrument_terms) {
      throw new Error("Replay service returned an incomplete response.");
    }
    const fixture = body.fixture;
    const supportedStates = ["SYNTHETIC_REPLAY_ONLY", "REPLAY_HISTORICAL_SAMPLE", "REPLAY_NATIVE_VIEWPOINT_CAPTURE"];
    if (!supportedStates.includes(fixture.data_state)) {
      throw new Error("Replay service returned an unverified data state; no market chart can be shown.");
    }
    if (fixture.instrument_id !== els.instrument.value ||
        (fixture.data_state === "REPLAY_NATIVE_VIEWPOINT_CAPTURE" &&
         (fixture.contract_id !== els.instrument.value || body.instrument_terms.contract_id !== fixture.contract_id)) ||
        body.hypothesis.signal.instrument_id !== fixture.instrument_id) {
      throw new Error("Replay service returned a different instrument or contract identity.");
    }
    if (!Array.isArray(fixture.bars_5m) || !Array.isArray(fixture.display_bars)) {
      throw new Error("Replay service returned an invalid bar-series schema.");
    }
    if (!fixture.bars_5m.length || !fixture.display_bars.length) {
      const error = new Error("No completed bars are available for this selection.");
      error.dataState = "UNAVAILABLE";
      throw error;
    }
    const validBar = bar => bar && typeof bar === "object" &&
      Number.isFinite(Date.parse(bar.event_time)) &&
      [bar.open, bar.high, bar.low, bar.close].every(Number.isFinite) &&
      bar.high >= Math.max(bar.open, bar.close, bar.low) &&
      bar.low <= Math.min(bar.open, bar.close, bar.high);
    if (!fixture.bars_5m.every(validBar) || !fixture.display_bars.every(validBar)) {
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
    const historicalSample = ["ALSI2026M_SAMPLE", "ALSI-DEC26.EDM", "ALSIMN-DEC26.EDM"].includes(els.instrument.value);
    els.nativeRefreshState.textContent = "";
    els.confirm.disabled = historicalSample || els.instrument.value !== "ALMI_FIXTURE";
    if (historicalSample) els.confirm.checked = false;
    packet = null;
    persistedPosition = null;
    reportReceipt = null;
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
    clearReplayView(historicalSample
      ? "Waiting for a valid historical replay series."
      : "Waiting for a valid synthetic replay series.");
    try {
      const body = validateReplayPacket(await requestJson(currentUrl()));
      if (requestId !== loadRequestId) return;
      packet = body;
      renderRiskBudget();
      if (body.fixture.data_state === "REPLAY_NATIVE_VIEWPOINT_CAPTURE") {
        els.nativeRefreshState.textContent = `${body.fixture.freshness_state} · latest completed source bar ${inSast(body.fixture.latest_completed_bar_end_utc)} SAST · automatic API refresh every minute`;
      }
      visibleCount = body.fixture.display_bars.length;
      offset = 0;
      anchors = [];
      drawMode = null;
      const isViewPointCapture = body.fixture.data_state === "REPLAY_NATIVE_VIEWPOINT_CAPTURE";
      const isHistorical = body.fixture.data_state === "REPLAY_HISTORICAL_SAMPLE" || isViewPointCapture;
      els.modeLabel.textContent = isHistorical ? "HISTORICAL RESEARCH REPLAY" : "SIMULATED REPLAY ONLY";
      els.modeNote.textContent = isHistorical
        ? (isViewPointCapture
          ? "This recovered native ViewPoint CSV is a historical capture. Live versus delayed status and original publication time are unknown; this is not an execution input."
          : "This retained Portara/CQG sample is historical research data, not live ViewPoint data, a full licensed feed, a broker ticket or an execution input.")
        : "This page uses invented fixture prices. It is not a quote, live feed, historical market data, broker ticket or recommendation.";
      els.fixtureBadge.textContent = isHistorical ? "HISTORICAL · RESEARCH ONLY" : "SYNTHETIC · NOT LIVE";
      els.fixtureBadge.classList.toggle("warning", !isHistorical);
      els.fixtureBadge.classList.toggle("research", isHistorical);
      els.dataState.textContent = isHistorical
        ? (isViewPointCapture
          ? `${body.fixture.contract_id} · CAPTURED REPLAY · ${body.fixture.source_rows_count} CSV rows · ${body.fixture.eligible_bars_5m_count} regular-session 5-minute bars · ${body.fixture.outside_session_rows} outside-session row(s) excluded · ${body.fixture.source_id} · live/delayed unknown`
          : `${body.fixture.contract_id} · REPLAY · ${body.fixture.bars_1m_count} source 1-minute rows → ${body.fixture.bars_5m.length} complete 5-minute bars · ${body.fixture.aggregate_warnings.length} incomplete intervals omitted · ${body.fixture.source_id}`)
        : body.fixture.instrument_id.replace("_FIXTURE", "") +
          " FIXTURE · SYNTHETIC REPLAY ONLY · " + body.fixture.bars_5m.length +
          " invented 5-minute bars · source " + body.fixture.source_id;
      $("fixture-session").textContent = body.fixture.session_date + (isHistorical ? " · historical exchange session" : " · invented session");
      $("signal-clock").textContent = inSast(body.hypothesis.signal.decision_time) +
        (isHistorical ? " · historical completed-bar decision" : " · fixture clock");
      $("latest-clock").textContent = isViewPointCapture
        ? `${inSast(body.fixture.display_bars.at(-1).interval_start)} · UTC source row timestamp (bar start inferred)`
        : inSast(body.fixture.display_bars.at(-1).event_time) +
          (isHistorical ? " · historical bar end" : " · fixture clock");
      els.sourceReceiptClock.textContent = isHistorical
        ? (isViewPointCapture
          ? `Evidence recovered ${inSast(body.fixture.acquired_at)} SAST · source file last write ${inSast(body.fixture.source_file_last_write_at)} SAST · ${body.fixture.persistence_state === "PERSISTED_LOCAL_CAPTURE" ? `isolated SQLite receipt ${inSast(body.fixture.persisted_at_utc)} SAST${body.fixture.persistence_validation === "RAW_CSV_AND_NORMALIZED_ROWS_EQUAL" ? " · normalized OHLCV matches raw CSV" : ""}` : "original audit export; not yet stored in SQLite"} · original export/publication clock unavailable`
          : `Sample acquired ${inSast(body.fixture.acquired_at)} SAST · original publication clock unavailable`)
        : "Invented together · no market clocks";
      $("contract-state").textContent = body.instrument_terms.contract_id || "Unverified · fixture identity only";
      els.contractStateNote.textContent = isHistorical
        ? (isViewPointCapture
          ? `Native ViewPoint capture for ${body.fixture.contract_id}, displayed expiry ${body.fixture.expiry_date}. Raw source values remain index points; no share-cents conversion is applied. Account entitlement, live/delayed status, margin and broker costs remain unverified.`
          : "Historical ALSI2026M sample only. Raw sample prices are retained as index points; the equity share-cents conversion is not applied. Current contract, entitlement, margin and broker costs remain unverified.")
        : "ALMI and ALSI here are fixture identities, not current listed contracts. No market-price or entitlement state is inferred.";
      els.chartNote.textContent = isHistorical
        ? (isViewPointCapture
          ? `The source Date is UTC (Z) and is mapped to five-minute interval starts for display, based on the exact 12:45 SAST table-row match; IRESS boundary semantics are not independently documented. ${body.fixture.availability_semantics} The raw Volume column is shown without conversion, but its contract-count meaning is unverified. Prices remain raw futures index points.`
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
      const sourceLabel = packet.fixture.data_state === "REPLAY_NATIVE_VIEWPOINT_CAPTURE" ? "ViewPoint capture replay" : packet.fixture.data_state === "REPLAY_HISTORICAL_SAMPLE" ? "historical replay" : "fixture";
      const displayedTime = packet.fixture.data_state === "REPLAY_NATIVE_VIEWPOINT_CAPTURE" ? bar.interval_start : bar.event_time;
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
        const sourceLabel = packet.fixture.data_state === "REPLAY_NATIVE_VIEWPOINT_CAPTURE" ? "captured" : packet.fixture.data_state === "REPLAY_HISTORICAL_SAMPLE" ? "sample" : "fixture";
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
    const sourceLabel = packet.fixture.data_state === "REPLAY_NATIVE_VIEWPOINT_CAPTURE" ? "captured ViewPoint closes" : packet.fixture.data_state === "REPLAY_HISTORICAL_SAMPLE" ? "historical sample closes" : "synthetic closes";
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
    let line = signal.available ? `${signal.side} research result` : `Unavailable · ${signal.reason}`;
    if (signal.available && signal.side === "NO_SIGNAL") line = "Available evaluation · no signal";
    els.signalStatus.textContent = line + " · no order or recommendation";
    const valueRows = Object.entries(signal.values || {}).map(([key,value]) => `<div><dt>${escapeText(key.replaceAll("_"," "))}</dt><dd>${typeof value === "number" ? value.toFixed(3) : escapeText(value)}</dd></div>`).join("");
    els.signalDetails.innerHTML = `<strong>${escapeText(packet.hypothesis.name)}</strong><p>${escapeText(reasons[packet.hypothesis.id])}</p><dl class="facts">${valueRows || "<div><dt>Signal values</dt><dd>No breakout at this bar</dd></div>"}</dl><p class="muted">Signal bar: ${escapeText(inSast(signal.event_time))} · ${signal.input_record_ids.length} input record IDs</p>`;
    const config = packet.hypothesis.config;
    els.signalLineage.textContent = `Engine ${packet.hypothesis.version}; ${packet.hypothesis.id}; settings ${JSON.stringify(config)}. Input record IDs: ${signal.input_record_ids.join(", ") || "none"}. ${packet.hypothesis.alsi_confirmation ? "Exact-time ALSI comparison: " + packet.hypothesis.alsi_confirmation.side + "." : "No ALSI confirmation requested."}`;
    els.simulate.disabled = signal.side_value === 0 || !packet.lifecycle || !!persistedPosition ||
      packet.fixture.data_state !== "SYNTHETIC_REPLAY_ONLY";
    renderChart();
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

  async function renderAlerts() {
    try {
      const body = await requestJson("/api/project-b/alerts");
      const entries = Array.isArray(body.alerts) ? body.alerts : [];
      els.alertJournal.replaceChildren();
      if (!entries.length) {
        els.alertJournal.textContent = "No replay notices have been recorded.";
        els.alertStatus.textContent = "Replay-only notices stay in this isolated application; no external notification or broker action is sent.";
        return entries;
      }
      for (const entry of entries) {
        const payload = entry.payload || {};
        const item = document.createElement("article");
        const heading = document.createElement("strong");
        heading.textContent = `${payload.signal_side || "?"} · ${payload.instrument_id || "Unknown fixture"} · ${payload.hypothesis_name || "Replay"}`;
        const details = document.createElement("small");
        details.textContent = `Stored ${inSast(entry.recorded_at)} SAST · fixture signal time ${payload.signal_event_time ? inSast(payload.signal_event_time) : "unknown"} · in-app only · SHA-256 ${entry.payload_sha256}`;
        item.append(heading, details);
        els.alertJournal.append(item);
      }
      els.alertStatus.textContent = "These are persisted synthetic replay notices, not live market alerts, external messages, orders or confirmed trades.";
      return entries;
    } catch {
      els.alertJournal.textContent = "Replay notice history is unavailable; chart and research controls remain usable.";
      els.alertStatus.textContent = "Isolated notice storage is unavailable; no external notification was sent.";
      return [];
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
      await recordReplayAlert();
    }
  });
  for (const id of ["instrument", "timeframe", "hypothesis", "confirm-alsi", "opening-range-bars"]) {
    $(id).addEventListener("change", () => { savePreferences(); loadReplay(); });
  }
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
  els.capital.addEventListener("input", renderRiskBudget);
  els.riskPercent.addEventListener("input", () => {
    const value = Number(els.riskPercent.value);
    if (Number.isFinite(value) && value >= Number(els.riskAggression.min) && value <= Number(els.riskAggression.max)) {
      els.riskAggression.value = String(value);
      els.riskAggressionValue.textContent = `${value.toFixed(2)}%`;
      savePreferences();
    }
    renderRiskBudget();
  });
  els.riskAggression.addEventListener("input", () => {
    const value = Number(els.riskAggression.value);
    els.riskPercent.value = String(value);
    els.riskAggressionValue.textContent = `${value.toFixed(2)}%`;
    savePreferences();
    renderRiskBudget();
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
  renderRiskBudget();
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
        els.nativeRefreshState.textContent = `${latest.fixture.freshness_state} · latest completed source bar ${inSast(latest.fixture.latest_completed_bar_end_utc)} SAST · checked ${inSast(new Date().toISOString())} SAST`;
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
