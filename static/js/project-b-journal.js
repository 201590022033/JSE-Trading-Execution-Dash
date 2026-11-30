"use strict";
(() => {
  const journal = document.getElementById("journal");
  const status = document.getElementById("journal-status");
  const save = document.getElementById("save-paper");
  const prefix = "project-b:almi-dec26:paper:v1:";
  function render() {
    journal.replaceChildren();
    try {
      const keys = Object.keys(localStorage).filter(key => key.startsWith(prefix)).sort().reverse();
      for (const key of keys) {
        const trade = JSON.parse(localStorage.getItem(key));
        const details = document.createElement("details");
        const summary = document.createElement("summary");
        summary.textContent = trade.time + " | " + trade.side + " " + trade.quantity + " ALMI DEC-26";
        const values = document.createElement("p");
        values.textContent = "Paper entry " + trade.entry + ", close " + trade.exit + ", gross R" + trade.gross + ", provisional brokerage R" + trade.brokerage + " ex VAT.";
        details.append(summary, values);
        journal.append(details);
      }
      status.textContent = keys.length + " paper trades saved in this browser.";
    } catch {
      status.textContent = "Unable to read the paper journal in this browser.";
    }
  }
  save?.addEventListener("click", () => {
    try {
      const trade = JSON.parse(save.dataset.ticket);
      trade.time = new Date().toISOString();
      localStorage.setItem(prefix + trade.time + ":" + crypto.randomUUID(), JSON.stringify(trade));
      save.disabled = true;
      render();
    } catch {
      status.textContent = "The paper trade could not be saved. Check browser storage availability.";
    }
  });
  window.addEventListener("storage", render);
  render();
})();
