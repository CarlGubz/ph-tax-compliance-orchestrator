// PH Tax Compliance Orchestrator — frontend logic (vanilla JS, no build step)

const apiBaseInput = document.getElementById("api-base");
const connDot = document.getElementById("conn-dot");
const connLabel = document.getElementById("conn-label");

function apiBase() {
  return apiBaseInput.value.replace(/\/+$/, "");
}

function sessionId() {
  let id = localStorage.getItem("ph_tax_session_id");
  if (!id) {
    id = "web-" + Math.random().toString(36).slice(2) + Date.now();
    localStorage.setItem("ph_tax_session_id", id);
  }
  return id;
}

async function checkHealth() {
  try {
    const res = await fetch(`${apiBase()}/health`);
    if (!res.ok) throw new Error("bad status");
    connDot.classList.add("ok");
    connLabel.textContent = "backend connected";
  } catch (e) {
    connDot.classList.remove("ok");
    connLabel.textContent = "backend unreachable";
  }
}
checkHealth();
setInterval(checkHealth, 15000);
apiBaseInput.addEventListener("change", checkHealth);

// --- Navigation -------------------------------------------------------
document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".nav-item").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(`view-${btn.dataset.view}`).classList.add("active");
    if (btn.dataset.view === "calendar") loadCalendar();
  });
});

// --- Chat ---------------------------------------------------------------
const chatWindow = document.getElementById("chat-window");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");

function appendMessage(text, cls) {
  const div = document.createElement("div");
  div.className = `msg ${cls}`;
  div.textContent = text;
  chatWindow.appendChild(div);
  chatWindow.scrollTop = chatWindow.scrollHeight;
  return div;
}

appendMessage(
  "Hi! I'm the PH Tax Compliance Orchestrator. Ask me about VAT, income tax, withholding tax, penalties, or BIR deadlines.",
  "bot"
);

async function sendMessage(message) {
  appendMessage(message, "user");
  const pending = appendMessage("Thinking…", "system");
  try {
    const res = await fetch(`${apiBase()}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId(), message }),
    });
    const data = await res.json();
    pending.remove();
    if (!res.ok) {
      appendMessage(`Error: ${data.detail || res.statusText}`, "system");
      return;
    }
    appendMessage(data.reply, "bot");
  } catch (e) {
    pending.remove();
    appendMessage(
      `Could not reach the backend at ${apiBase()}. Is it running? (${e})`,
      "system"
    );
  }
}

chatForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const val = chatInput.value.trim();
  if (!val) return;
  chatInput.value = "";
  sendMessage(val);
});

document.querySelectorAll(".quick-prompts button").forEach((btn) => {
  btn.addEventListener("click", () => sendMessage(btn.dataset.prompt));
});

// --- Calculators ----------------------------------------------------------
const CALCULATORS = [
  {
    id: "vat",
    title: "VAT Calculator",
    hint: "Output VAT / net VAT payable (BIR Form 2550Q).",
    endpoint: "/tools/vat",
    fields: [
      { name: "gross_sales_or_receipts", label: "Gross sales/receipts (PHP)", type: "number" },
      { name: "input_vat", label: "Input VAT (PHP)", type: "number", value: 0 },
      { name: "vat_inclusive", label: "Amount is VAT-inclusive?", type: "checkbox" },
    ],
  },
  {
    id: "percentage-tax",
    title: "Percentage Tax (3%)",
    hint: "For non-VAT taxpayers (BIR Form 2551Q).",
    endpoint: "/tools/percentage-tax",
    fields: [{ name: "gross_sales_or_receipts", label: "Gross sales/receipts (PHP)", type: "number" }],
  },
  {
    id: "individual-income-tax",
    title: "Individual Income Tax",
    hint: "Graduated TRAIN-law rates (BIR Form 1701/1701Q).",
    endpoint: "/tools/individual-income-tax",
    fields: [{ name: "annual_taxable_income", label: "Annual taxable income (PHP)", type: "number" }],
  },
  {
    id: "eight-percent-tax",
    title: "Optional 8% Tax",
    hint: "Self-employed/professionals, in lieu of graduated tax + percentage tax.",
    endpoint: "/tools/eight-percent-tax",
    fields: [
      { name: "gross_sales_or_receipts", label: "Annual gross sales/receipts (PHP)", type: "number" },
      { name: "non_operating_income", label: "Non-operating income (PHP)", type: "number", value: 0 },
    ],
  },
  {
    id: "corporate-income-tax",
    title: "Corporate Income Tax",
    hint: "RCIT vs MCIT under the CREATE law (BIR Form 1702-RT/1702Q).",
    endpoint: "/tools/corporate-income-tax",
    fields: [
      { name: "net_taxable_income", label: "Net taxable income (PHP)", type: "number" },
      { name: "total_assets_excl_land", label: "Total assets excl. land (PHP)", type: "number" },
      { name: "gross_income", label: "Gross income (PHP)", type: "number" },
      { name: "years_in_operation", label: "Years in operation", type: "number", value: 1 },
    ],
  },
  {
    id: "ewt",
    title: "Expanded Withholding Tax",
    hint: "Creditable withholding on income payments (Form 2307).",
    endpoint: "/tools/expanded-withholding-tax",
    fields: [
      { name: "income_payment", label: "Gross income payment (PHP)", type: "number" },
      {
        name: "category",
        label: "Category",
        type: "select",
        options: [
          "professional_fees_individual", "professional_fees_individual_high",
          "professional_fees_corporate", "professional_fees_corporate_high",
          "rentals_real_property", "rentals_personal_property", "goods_purchases",
          "services_purchases", "commissions", "director_fees_non_employee",
          "income_payments_to_contractors", "income_from_top_withholding_agents_goods",
          "income_from_top_withholding_agents_services",
        ],
      },
    ],
  },
  {
    id: "fwt",
    title: "Final Withholding Tax",
    hint: "Full and final settlement of tax on the income item (Form 2306).",
    endpoint: "/tools/final-withholding-tax",
    fields: [
      { name: "income_payment", label: "Gross income payment (PHP)", type: "number" },
      {
        name: "category",
        label: "Category",
        type: "select",
        options: [
          "interest_bank_deposit", "royalties", "dividends_individual_citizen_resident",
          "dividends_nonresident_alien_etb", "prizes_over_10000",
        ],
      },
    ],
  },
  {
    id: "penalty",
    title: "Late Filing Penalty Estimator",
    hint: "Surcharge + interest + estimated compromise penalty.",
    endpoint: "/tools/late-filing-penalty",
    fields: [
      { name: "basic_tax_due", label: "Basic tax due (PHP)", type: "number" },
      { name: "days_late", label: "Days late", type: "number" },
      { name: "willful_neglect", label: "Willful neglect / fraud (50% surcharge)?", type: "checkbox" },
    ],
  },
];

const calcGrid = document.getElementById("calc-grid");

function buildCalcCard(cfg) {
  const card = document.createElement("div");
  card.className = "calc-card";

  const fieldsHtml = cfg.fields
    .map((f) => {
      if (f.type === "checkbox") {
        return `<label><input type="checkbox" name="${f.name}" style="width:auto;display:inline-block;margin-right:6px;" /> ${f.label}</label>`;
      }
      if (f.type === "select") {
        const opts = f.options.map((o) => `<option value="${o}">${o.replaceAll("_", " ")}</option>`).join("");
        return `<label>${f.label}<select name="${f.name}">${opts}</select></label>`;
      }
      return `<label>${f.label}<input type="number" step="any" name="${f.name}" value="${f.value ?? ""}" /></label>`;
    })
    .join("");

  card.innerHTML = `
    <h3>${cfg.title}</h3>
    <p class="hint">${cfg.hint}</p>
    <form data-endpoint="${cfg.endpoint}">
      ${fieldsHtml}
      <button type="submit">Compute</button>
    </form>
    <div class="calc-result"></div>
  `;

  const form = card.querySelector("form");
  const resultBox = card.querySelector(".calc-result");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {};
    cfg.fields.forEach((f) => {
      const el = form.elements[f.name];
      if (f.type === "checkbox") payload[f.name] = el.checked;
      else if (f.type === "number") payload[f.name] = parseFloat(el.value || "0");
      else payload[f.name] = el.value;
    });

    resultBox.classList.add("show");
    resultBox.textContent = "Computing…";
    try {
      const res = await fetch(`${apiBase()}${cfg.endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      resultBox.textContent = JSON.stringify(data, null, 2);
    } catch (err) {
      resultBox.textContent = `Error: ${err}`;
    }
  });

  return card;
}

CALCULATORS.forEach((cfg) => calcGrid.appendChild(buildCalcCard(cfg)));

// --- Calendar -----------------------------------------------------------
const calendarList = document.getElementById("calendar-list");
document.getElementById("refresh-calendar").addEventListener("click", loadCalendar);

async function loadCalendar() {
  calendarList.innerHTML = "Loading…";
  const horizon = document.getElementById("horizon-days").value || 60;
  try {
    const res = await fetch(`${apiBase()}/tools/deadlines?horizon_days=${horizon}`);
    const data = await res.json();
    if (!data.deadlines || data.deadlines.length === 0) {
      calendarList.innerHTML = `<p>No deadlines found in the next ${horizon} days.</p>`;
      return;
    }
    calendarList.innerHTML = "";
    data.deadlines.forEach((d) => {
      const row = document.createElement("div");
      row.className = "deadline-row";
      const soon = d.days_remaining <= 7 ? "soon" : "";
      row.innerHTML = `
        <div><span class="form-code">${d.form_code}</span>${d.title}<br/>
          <small style="color:var(--text-dim)">Period ending ${d.period_covered_end} — ${d.notes}</small>
        </div>
        <div class="days-left ${soon}">${d.deadline} · ${d.days_remaining}d</div>
      `;
      calendarList.appendChild(row);
    });
  } catch (e) {
    calendarList.innerHTML = `<p>Could not load deadlines: ${e}</p>`;
  }
}
