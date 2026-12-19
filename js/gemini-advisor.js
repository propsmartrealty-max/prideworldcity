/**
 * Pride World City — Interactive Gemini AI Advisor Widget
 * Calls POST /api/ask (Cloudflare Pages Function grounded in /ai-facts.json).
 */
(function () {
  function initGeminiAdvisor() {
    const form = document.getElementById("pwcGeminiForm");
    const input = document.getElementById("pwcGeminiInput");
    const answerBox = document.getElementById("pwcGeminiAnswer");
    const submitBtn = document.getElementById("pwcGeminiSubmit");
    const quickBtns = document.querySelectorAll(".pwc-gemini-chip");
    if (!form || !input || !answerBox || !submitBtn) return;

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
          body: JSON.stringify({ question }),
        });
        const data = await res.json();
        if (res.ok && data && data.ok && data.answer) {
          answerBox.textContent = data.answer;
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
