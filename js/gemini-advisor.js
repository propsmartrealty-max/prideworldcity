/**
 * Pride World City — Interactive Gemini AI Advisor Widget
 * Supports multi-turn history, structured follow-up chips & clickable verified links via POST /api/ask.
 */
(function () {
  function initGeminiAdvisor() {
    const form = document.getElementById("pwcGeminiForm");
    const input = document.getElementById("pwcGeminiInput");
    const answerBox = document.getElementById("pwcGeminiAnswer");
    const submitBtn = document.getElementById("pwcGeminiSubmit");
    const quickBtns = document.querySelectorAll(".pwc-gemini-chip");
    if (!form || !input || !answerBox || !submitBtn) return;

    const history = [];

    function renderResponse(data) {
      answerBox.innerHTML = "";
      const p = document.createElement("p");
      p.style.margin = "0 0 0.65rem 0";
      p.textContent = data.answer;
      answerBox.appendChild(p);

      if (Array.isArray(data.matchedLinks) && data.matchedLinks.length > 0) {
        const linksWrap = document.createElement("div");
        linksWrap.style.cssText = "display:flex;flex-wrap:wrap;gap:0.45rem;margin-top:0.5rem;";
        data.matchedLinks.forEach(function (item) {
          const a = document.createElement("a");
          a.href = item.url;
          a.className = "silo-link-chip";
          a.textContent = item.title;
          linksWrap.appendChild(a);
        });
        answerBox.appendChild(linksWrap);
      }

      if (Array.isArray(data.webCitations) && data.webCitations.length > 0) {
        const citeWrap = document.createElement("div");
        citeWrap.style.cssText = "display:flex;flex-wrap:wrap;gap:0.4rem;align-items:center;margin-top:0.55rem;font-size:0.78rem;";
        const lbl = document.createElement("span");
        lbl.textContent = "Google Web Sources:";
        lbl.style.fontWeight = "600";
        citeWrap.appendChild(lbl);
        data.webCitations.forEach(function (c) {
          const a = document.createElement("a");
          a.href = c.url;
          a.target = "_blank";
          a.rel = "noopener noreferrer";
          a.className = "silo-link-chip";
          a.textContent = c.title;
          citeWrap.appendChild(a);
        });
        answerBox.appendChild(citeWrap);
      }

      if (Array.isArray(data.followUpQuestions) && data.followUpQuestions.length > 0) {
        const fuWrap = document.createElement("div");
        fuWrap.style.cssText = "display:flex;flex-wrap:wrap;gap:0.45rem;margin-top:0.65rem;";
        data.followUpQuestions.forEach(function (fq) {
          const b = document.createElement("button");
          b.type = "button";
          b.className = "silo-link-chip";
          b.textContent = fq;
          b.addEventListener("click", function () {
            input.value = fq;
            askQuestion(fq);
          });
          fuWrap.appendChild(b);
        });
        answerBox.appendChild(fuWrap);
      }

      const ctaBar = document.createElement("div");
      ctaBar.style.cssText = "display:flex;flex-wrap:wrap;gap:0.65rem;align-items:center;margin-top:0.8rem;padding-top:0.65rem;border-top:1px solid rgba(148,163,184,0.28);font-size:0.84rem;";
      const waLink = document.createElement("a");
      waLink.href = "https://wa.me/917744009295?text=" + encodeURIComponent("Hi Pride World City Desk, I would like a cost sheet & site visit.");
      waLink.target = "_blank";
      waLink.rel = "noopener noreferrer";
      waLink.className = "silo-link-chip";
      waLink.textContent = "WhatsApp Desk (+91 77440 09295)";
      const visitLink = document.createElement("a");
      visitLink.href = "/#enquire";
      visitLink.className = "silo-link-chip";
      visitLink.textContent = "Book VIP Site Visit";
      ctaBar.appendChild(waLink);
      ctaBar.appendChild(visitLink);
      answerBox.appendChild(ctaBar);
    }

    async function askQuestion(q) {
      const question = String(q || "").trim();
      if (question.length < 3) {
        answerBox.textContent = "Please enter at least 3 characters (e.g., Valencia 2 BHK price or MahaRERA ID).";
        return;
      }

      submitBtn.disabled = true;
      const origLabel = submitBtn.innerHTML;
      submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin" aria-hidden="true"></i> Asking Gemini…';
      answerBox.textContent = "Checking verified Pride World City Charholi records…";

      try {
        const res = await fetch("/api/ask", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question, history: history.slice(-4) }),
        });
        const data = await res.json();
        if (res.ok && data && data.ok && data.answer) {
          history.push({ role: "user", text: question });
          history.push({ role: "model", text: data.answer });
          if (window.PrideAnalytics && typeof window.PrideAnalytics.track === "function") {
            window.PrideAnalytics.track("gemini_advisor_ask", {
              model: data.model || "gemini",
              cached: Boolean(data.cached),
              web_grounded: Boolean(data.webGrounded)
            });
          }
          renderResponse(data);
        } else {
          answerBox.textContent =
            (data && data.error) ||
            "Please call or WhatsApp +91 77440 09295 for immediate assistance.";
        }
      } catch {
        answerBox.textContent =
          "Network error reaching Gemini AI. Please call +91 77440 09295 or visit /faq.";
      } finally {
        submitBtn.disabled = false;
        submitBtn.innerHTML = origLabel;
      }
    }

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      askQuestion(input.value);
    });

    quickBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        const q = btn.getAttribute("data-question") || btn.textContent || "";
        input.value = q;
        askQuestion(q);
      });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initGeminiAdvisor);
  } else {
    initGeminiAdvisor();
  }
})();
