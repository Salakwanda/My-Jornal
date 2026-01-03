// Global UI interactions: steps, preview, micro-interactions

async function previewTrade(data) {
  try {
    const res = await fetch("/trades/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!res.ok) throw new Error("Preview failed");
    return await res.json();
  } catch (e) {
    console.error(e);
    return null;
  }
}

function renderAICard(ai) {
  const card = document.getElementById("ai-card");
  if (!card) return;
  card.innerHTML = `
    <div class="ai-header">
      <div><strong>🤖 AI Trade Review</strong></div>
      <div class="ai-meta">Compliance ${ai.compliance}%</div>
    </div>
    <div class="ai-meta">Historical: ${ai.historical.win_rate ?? "N/A"}% (n=${
    ai.historical.sample_size || 0
  }, ${ai.historical.confidence})</div>
    <div class="ai-meta">Confidence: ${ai.historical.confidence} — based on ${
    ai.historical.sample_size || 0
  } similar trades.</div>
    <div class="ai-meta">Risk Rating: <strong>${ai.risk_rating}</strong></div>
    <div class="ai-insight">${ai.insight}</div>
  `;
  card.classList.add("fade-in");
}

async function previewTrade(data) {
  try {
    const card = document.getElementById("ai-card");
    if (card)
      card.innerHTML = `<div class="ai-loading" role="status" aria-live="polite">🤖 Analysing trade…</div>`;
    const res = await fetch("/trades/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!res.ok) throw new Error("Preview failed");
    return await res.json();
  } catch (e) {
    console.error(e);
    const card = document.getElementById("ai-card");
    if (card)
      card.innerHTML = `<div class="ai-loading" role="status">Analysis unavailable</div>`;
    return null;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  // Steps handling
  const form = document.getElementById("trade-form");
  if (form) {
    let step = 1;
    const steps = Array.from(form.querySelectorAll(".step"));
    const progress = document.getElementById("progress");

    function showStep(n) {
      steps.forEach((s) =>
        s.classList.toggle("active", Number(s.dataset.step) === n)
      );
      if (progress) {
        progress.style.width = `${(n / steps.length) * 100}%`;
        progress.classList.add("glow");
        setTimeout(() => progress.classList.remove("glow"), 300);
      }
      step = n;
      window.scrollTo({ top: 0, behavior: "smooth" });
    }

    // Next and back
    form.addEventListener("click", async (e) => {
      if (e.target.matches(".step-next")) {
        if (step < steps.length) {
          // If moving to review, check soft rules and call preview
          if (step + 1 === steps.length) {
            // collect form data
            const fd = new FormData(form);
            const data = Object.fromEntries(fd.entries());

            // Soft rule checks
            const eVal = parseFloat(data.entry_price);
            const sVal = parseFloat(data.stop_loss);
            const tVal = parseFloat(data.take_profit);
            const riskPct = parseFloat(data.risk_pct);
            let rrVal = null;
            if (!isNaN(eVal) && !isNaN(sVal) && !isNaN(tVal)) {
              const riskAmt = Math.abs(eVal - sVal);
              const reward = Math.abs(tVal - eVal);
              rrVal = riskAmt > 0 ? reward / riskAmt : null;
            }

            const warnings = [];
            if (rrVal !== null && rrVal < 2)
              warnings.push("⚠️ R:R below your usual profitable range.");
            if (!isNaN(riskPct) && riskPct > 4)
              warnings.push(
                "⚠️ Risk % is high (consider lowering to improve edge)."
              );

            const warnEl = document.getElementById("soft-warning-placeholder");
            if (warnEl) {
              if (warnings.length) {
                warnEl.innerHTML = `<div class="soft-warning">${warnings.join(
                  " "
                )}</div>`;
              } else {
                warnEl.innerHTML = "";
              }
            }

            const ai = await previewTrade(data);
            if (ai) renderAICard(ai);
          }
          showStep(step + 1);
        }
      } else if (e.target.matches(".step-back")) {
        if (step > 1) showStep(step - 1);
      }
    });

    // Tag selection for emotions (single select)
    form.addEventListener("click", (e) => {
      if (e.target.classList.contains("tag")) {
        const btns = form.querySelectorAll(".tag");
        btns.forEach((b) => b.classList.remove("selected"));
        e.target.classList.add("selected");
        // set hidden input for emotion_before
        let inp = form.querySelector('input[name="emotion_before_id"]');
        if (!inp) {
          inp = document.createElement("input");
          inp.type = "hidden";
          inp.name = "emotion_before_id";
          form.appendChild(inp);
        }
        inp.value = e.target.dataset.emotion;
      }
    });

    // Optional: handle final submit to show micro animation
    form.addEventListener("submit", (e) => {
      // let it submit normally; you may add a spinner here
    });
  }

  // Micro interaction: button scale
  document.querySelectorAll(".btn").forEach((b) => {
    b.addEventListener("mousedown", () => (b.style.transform = "scale(0.98)"));
    b.addEventListener("mouseup", () => (b.style.transform = ""));
    b.addEventListener("mouseleave", () => (b.style.transform = ""));
  });
});
