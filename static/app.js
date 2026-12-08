(() => {
  "use strict";

  const form = document.querySelector("#proposal-form");
  const clientNameInput = document.querySelector("#client-name");
  const serviceRows = Array.from(document.querySelectorAll(".service-row"));
  const calculateButton = document.querySelector("#calculate-button");
  const saveButton = document.querySelector("#save-button");
  const refreshButton = document.querySelector("#refresh-button");
  const statusMessage = document.querySelector("#status-message");
  const resultPanel = document.querySelector("#result-panel");
  const resultTitle = document.querySelector("#result-title");
  const resultContent = document.querySelector("#result-content");
  const proposalsList = document.querySelector("#proposals-list");

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function formatMinor(minor) {
    const value = Number(minor);
    const sign = value < 0 ? "-" : "";
    const absolute = Math.abs(Math.trunc(value));
    const rub = Math.floor(absolute / 100);
    const kop = String(absolute % 100).padStart(2, "0");
    return `${sign}${rub.toLocaleString("en-US")}.${kop} RUB`;
  }

  function setStatus(message, kind) {
    statusMessage.textContent = message;
    statusMessage.className = "status";
    if (kind) statusMessage.classList.add(`is-${kind}`);
  }

  function setBusy(isBusy) {
    calculateButton.disabled = isBusy;
    saveButton.disabled = isBusy;
    refreshButton.disabled = isBusy;
  }

  function selectedItems() {
    const items = [];
    for (const row of serviceRows) {
      const checkbox = row.querySelector(".service-checkbox");
      if (!checkbox.checked) continue;
      const quantityInput = row.querySelector(".quantity-input");
      items.push({
        service_id: Number(row.dataset.serviceId),
        quantity: Number(quantityInput.value),
      });
    }
    return items;
  }

  function validateItems(items) {
    if (items.length === 0) {
      return "Select at least one service.";
    }
    for (const item of items) {
      if (!Number.isInteger(item.quantity) || item.quantity < 1 || item.quantity > 100) {
        return "Each selected service must have a whole quantity from 1 to 100.";
      }
    }
    return null;
  }

  async function requestJson(url, options) {
    const response = await fetch(url, options);
    let data = null;
    try {
      data = await response.json();
    } catch (error) {
      data = null;
    }
    if (!response.ok) {
      const message = data && data.error ? data.error : `Request failed (${response.status}).`;
      throw new Error(message);
    }
    return data;
  }

  function addTotals(container, pricing) {
    const totals = element("dl", "totals");
    const rows = [
      ["Subtotal", formatMinor(pricing.subtotal_minor), ""],
      [`Discount (${pricing.discount_rate}%)`, formatMinor(pricing.discount_minor), ""],
      ["Total", formatMinor(pricing.total_minor), "total-row"],
    ];
    for (const [label, value, extraClass] of rows) {
      const row = element("div", extraClass ? `total-line ${extraClass}` : "total-line");
      row.append(element("dt", null, label), element("dd", null, value));
      totals.append(row);
    }
    container.append(totals);
  }

  function addItemList(container, items) {
    const list = element("ul", "item-list");
    for (const item of items) {
      const text =
        `${item.name} — ${item.quantity} × ${formatMinor(item.unit_price_minor)} ` +
        `= ${formatMinor(item.line_total_minor)}`;
      list.append(element("li", null, text));
    }
    container.append(list);
  }

  function renderPricing(pricing, title) {
    resultPanel.hidden = false;
    resultTitle.textContent = title;
    resultContent.replaceChildren();
    addItemList(resultContent, pricing.items);
    addTotals(resultContent, pricing);
  }

  function renderProposal(proposal) {
    const card = element("article", "proposal-card");
    const heading = element("h3", null, `Proposal #${proposal.id} · ${proposal.client_name}`);
    card.append(heading);
    addItemList(card, proposal.items);
    addTotals(card, proposal);

    const footer = element("div", "proposal-footer");
    const link = element("a", "button secondary", "Download PDF");
    link.href = `/api/proposals/${encodeURIComponent(String(proposal.id))}/pdf`;
    link.target = "_blank";
    link.rel = "noopener";
    footer.append(link);
    card.append(footer);
    return card;
  }

  async function loadProposals() {
    try {
      const proposals = await requestJson("/api/proposals");
      proposalsList.replaceChildren();
      if (proposals.length === 0) {
        proposalsList.append(element("p", "empty", "No proposals saved yet."));
        return;
      }
      for (const proposal of proposals) {
        proposalsList.append(renderProposal(proposal));
      }
    } catch (error) {
      proposalsList.replaceChildren(
        element("p", "empty is-error", `Could not load saved proposals: ${error.message}`)
      );
    }
  }

  async function calculate() {
    const items = selectedItems();
    const validationError = validateItems(items);
    if (validationError) {
      setStatus(validationError, "error");
      return;
    }

    setBusy(true);
    setStatus("Calculating…", "info");
    try {
      const pricing = await requestJson("/api/calculate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ items }),
      });
      renderPricing(pricing, "Calculation");
      setStatus("Calculated on the server using current catalog prices.", "success");
    } catch (error) {
      setStatus(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  async function saveProposal() {
    const items = selectedItems();
    const validationError = validateItems(items);
    if (validationError) {
      setStatus(validationError, "error");
      return;
    }
    const clientName = clientNameInput.value.trim();
    if (!clientName) {
      setStatus("Enter a client name.", "error");
      clientNameInput.focus();
      return;
    }

    setBusy(true);
    setStatus("Saving proposal…", "info");
    try {
      const saved = await requestJson("/api/proposals", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ client_name: clientName, items }),
      });
      renderPricing(saved, `Saved proposal #${saved.id} · ${saved.client_name}`);
      setStatus(`Proposal #${saved.id} saved.`, "success");
      await loadProposals();
    } catch (error) {
      setStatus(error.message, "error");
    } finally {
      setBusy(false);
    }
  }

  for (const row of serviceRows) {
    const checkbox = row.querySelector(".service-checkbox");
    const quantityInput = row.querySelector(".quantity-input");
    checkbox.addEventListener("change", () => {
      quantityInput.disabled = !checkbox.checked;
      row.classList.toggle("is-selected", checkbox.checked);
    });
  }

  calculateButton.addEventListener("click", calculate);
  refreshButton.addEventListener("click", loadProposals);
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    saveProposal();
  });

  loadProposals();
})();
