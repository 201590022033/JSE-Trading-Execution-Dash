"use strict";
(() => {
  const journal = document.getElementById("journal");
  const status = document.getElementById("journal-status");
  const estimate = document.getElementById("session-estimate");
  const alert = document.getElementById("risk-alert");
  const thresholdInput = document.getElementById("session-loss-limit");
  const saveButton = document.getElementById("save-paper");
  const tradePrefix = "project-b:almi-dec26:paper:v1:";
  const thresholdKey = "project-b:almi-dec26:paper-session-loss:v1";

  function johannesburgDate(value = new Date()) {
    const parts = new Intl.DateTimeFormat("en", {
      timeZone: "Africa/Johannesburg",
      year: "numeric",
      month: "2-digit",
      day: "2-digit"
    }).formatToParts(value);
    const values = Object.fromEntries(parts.map(part => [part.type, part.value]));
    return values.year + "-" + values.month + "-" + values.day;
  }

  function loadTrades() {
    const trades = [];
    for (const key of Object.keys(localStorage)) {
      if (!key.startsWith(tradePrefix)) continue;
      try {
        const trade = JSON.parse(localStorage.getItem(key));
        if (trade.time && Number.isFinite(Number(trade.gross)) &&
            Number.isFinite(Number(trade.brokerage))) trades.push(trade);
      } catch {
        // Ignore one damaged local journal entry while keeping other entries usable.
      }
    }
    return trades.sort((left, right) => right.time.localeCompare(left.time));
  }

  function render() {
    journal.replaceChildren();
    alert.hidden = true;
    try {
      const trades = loadTrades();
      const today = johannesburgDate();
      const todaysTrades = trades.filter(
        trade => johannesburgDate(new Date(trade.time)) === today
      );
      const sessionEstimate = todaysTrades.reduce(
        (total, trade) => total + Number(trade.gross) - Number(trade.brokerage), 0
      );
      status.textContent = trades.length + " paper trades saved in this browser.";
      estimate.textContent = "Today's estimated result after provisional brokerage is R" +
        sessionEstimate.toFixed(2) + " across " + todaysTrades.length + " saved trades.";

      const threshold = Number(localStorage.getItem(thresholdKey));
      if (Number.isFinite(threshold) && threshold > 0 && sessionEstimate <= -threshold) {
        alert.textContent = "Paper loss alert reached. The estimate is R" +
          sessionEstimate.toFixed(2) + " against your R" + threshold.toFixed(2) +
          " threshold. Review costs and decide manually whether to stop.";
        alert.hidden = false;
      }

      for (const trade of trades) {
        const details = document.createElement("details");
        const summary = document.createElement("summary");
        summary.textContent = trade.time + " | " + trade.side + " " +
          trade.quantity + " ALMI DEC-26";
        const values = document.createElement("p");
        values.textContent = "Paper entry " + trade.entry + ", close " + trade.exit +
          ", gross R" + Number(trade.gross).toFixed(2) +
          ", provisional brokerage R" + Number(trade.brokerage).toFixed(2) + " ex VAT.";
        details.append(summary, values);
        journal.append(details);
      }
    } catch {
      status.textContent = "Browser storage is unavailable. The paper journal and risk alert could not be read.";
      estimate.textContent = "";
    }
  }

  try {
    thresholdInput.value = localStorage.getItem(thresholdKey) || "";
    thresholdInput.addEventListener("change", () => {
      const value = Number(thresholdInput.value);
      try {
        if (Number.isFinite(value) && value > 0) localStorage.setItem(thresholdKey, value.toString());
        else localStorage.removeItem(thresholdKey);
        render();
      } catch {
        status.textContent = "The threshold could not be saved in this browser.";
      }
    });
  } catch {
    status.textContent = "Browser storage is unavailable.";
  }

  saveButton?.addEventListener("click", () => {
    try {
      const trade = JSON.parse(saveButton.dataset.ticket);
      trade.time = new Date().toISOString();
      localStorage.setItem(tradePrefix + trade.time + ":" + crypto.randomUUID(),
        JSON.stringify(trade));
      saveButton.disabled = true;
      render();
    } catch {
      status.textContent = "The paper trade could not be saved. Check browser storage availability.";
    }
  });

  window.addEventListener("storage", render);
  render();
})();
