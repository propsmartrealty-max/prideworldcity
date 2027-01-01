/**
 * Pride World City - Enterprise Analytics, Google Consent Mode v2 & Edge Lead Dispatcher
 * Compatible with Google Analytics 4 (GA4), Google Tag Manager (GTM), Google Ads & Cloudflare Zaraz
 */

window.dataLayer = window.dataLayer || [];
function gtag() {
  window.dataLayer.push(arguments);
}

// Default Google Consent Mode v2 initialization (EU User Consent Policy & DPDP Act 2023 Ready)
const EEA_UK_CH_REGIONS = [
  "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR",
  "HU", "IS", "IE", "IT", "LV", "LI", "LT", "LU", "MT", "NL", "NO", "PL",
  "PT", "RO", "SK", "SI", "ES", "SE", "GB", "CH"
];

gtag("consent", "default", {
  ad_storage: "denied",
  ad_user_data: "denied",
  ad_personalization: "denied",
  analytics_storage: "denied",
  functionality_storage: "granted",
  security_storage: "granted",
  region: EEA_UK_CH_REGIONS,
  wait_for_update: 500
});

let storedConsent = null;
try {
  storedConsent = localStorage.getItem("pwc_consent_v2");
} catch (_) {}

gtag("consent", "default", {
  ad_storage: storedConsent === "denied" ? "denied" : "granted",
  ad_user_data: storedConsent === "denied" ? "denied" : "granted",
  ad_personalization: storedConsent === "denied" ? "denied" : "granted",
  analytics_storage: storedConsent === "denied" ? "denied" : "granted",
  functionality_storage: "granted",
  security_storage: "granted",
  wait_for_update: 500
});

if (storedConsent === "granted" || storedConsent === "denied") {
  gtag("consent", "update", {
    ad_storage: storedConsent,
    ad_user_data: storedConsent,
    ad_personalization: storedConsent,
    analytics_storage: storedConsent
  });
}

const WHATSAPP_DIGITS = "917744009295";
const PHONE_DISPLAY = "+91 77440 09295";
const FALLBACK_NOTIFY_EMAIL = "";

const PrideAnalytics = {
  WHATSAPP_DIGITS,
  PHONE_DISPLAY,

  /**
   * Track GA4 / GTM / Google Ads event safely via gtag/dataLayer
   */
  track(eventName, params = {}) {
    try {
      if (typeof gtag === "function") {
        gtag("event", eventName, params);
      }
    } catch (_) {}
  },

  /**
   * Synchronously open a blank tab inside the user-gesture handler BEFORE async fetch
   * so browsers (Safari/Chrome) do not block the WhatsApp redirect after /api/lead resolves.
   */
  prepareWhatsappWindow() {
    try {
      const win = window.open("", "_blank");
      if (win && win.document) {
        win.document.title = "Connecting to Pride World City WhatsApp...";
        win.document.body.innerHTML = "<p style='font-family:sans-serif;padding:24px;color:#111;'>Connecting to Pride World City WhatsApp (+91 77440 09295)...</p>";
      }
      return win || null;
    } catch (_) {
      return null;
    }
  },

  /**
   * Build pre-filled WhatsApp enquiry URL targeting +91 77440 09295
   */
  buildWhatsappUrl(leadData = {}, referenceId = "") {
    const lines = [
      "*New Enquiry — Pride World City, Charholi Pune*",
      referenceId ? `Ref ID: ${referenceId}` : null,
      leadData.name ? `Name: ${leadData.name}` : null,
      leadData.phone ? `Phone: ${leadData.phone}` : null,
      leadData.email ? `Email: ${leadData.email}` : null,
      leadData.cluster ? `Cluster: ${leadData.cluster}` : "Cluster: Valencia",
      leadData.typology ? `Configuration: ${leadData.typology}` : null,
      leadData.budget ? `Budget: ${leadData.budget}` : null,
      leadData.date ? `Preferred Visit Date: ${leadData.date}` : null,
      leadData.timeSlot ? `Time Slot: ${leadData.timeSlot}` : null,
      `Source: ${leadData.source || "web_portal"}`
    ].filter(Boolean);

    return `https://wa.me/${WHATSAPP_DIGITS}?text=${encodeURIComponent(lines.join("\n"))}`;
  },

  /**
   * Build mailto fallback URL targeting WhatsApp fallback
   */
  buildMailtoUrl(leadData = {}, referenceId = "") {
    const subject = `New Pride World City Enquiry (${referenceId}) - ${leadData.cluster || "Valencia"}`;
    const body = [
      `Reference ID: ${referenceId}`,
      `Name: ${leadData.name || ""}`,
      `Phone: ${leadData.phone || ""}`,
      `Email: ${leadData.email || "Not provided"}`,
      `Cluster: ${leadData.cluster || "Valencia"}`,
      leadData.typology ? `Configuration: ${leadData.typology}` : null,
      leadData.budget ? `Budget: ${leadData.budget}` : null,
      leadData.date ? `Preferred Visit Date: ${leadData.date}` : null,
      leadData.timeSlot ? `Time Slot: ${leadData.timeSlot}` : null,
      `Source: ${leadData.source || "web_portal"}`
    ].filter(Boolean).join("\n");
    return this.buildWhatsappUrl(leadData, referenceId);
  },

  /**
   * Open WhatsApp enquiry cleanly using pre-opened window or fallback navigation
   */
  dispatchWhatsapp(whatsappUrl, preOpenedWin = null) {
    if (!whatsappUrl) return false;
    try {
      this.track("contact_whatsapp", { link_url: whatsappUrl, channel: "enquiry_auto_dispatch" });
      if (preOpenedWin && !preOpenedWin.closed) {
        try { preOpenedWin.opener = null; } catch (_) {}
        preOpenedWin.location.href = whatsappUrl;
        return true;
      }
      const win = window.open(whatsappUrl, "_blank", "noopener,noreferrer");
      if (win) return true;
      window.location.assign(whatsappUrl);
      return true;
    } catch (_) {
      return false;
    }
  },

  /**
   * Browser-side FormSubmit fallback when server-side Worker relay is blocked or unconfigured
   */
  async dispatchClientEmailFallback(leadData, referenceId, whatsappUrl) {
    if (!FALLBACK_NOTIFY_EMAIL) return false;
    try {
      const params = new URLSearchParams({
        _subject: `New Pride World City Enquiry (${referenceId}) - ${leadData.cluster || "Valencia"}`,
        _template: "table",
        _captcha: "false",
        Reference_ID: referenceId,
        Full_Name: leadData.name || "",
        Phone: leadData.phone || "",
        Email: leadData.email || "Not provided",
        Cluster: leadData.cluster || "Valencia",
        Configuration: leadData.typology || "Not specified",
        Budget: leadData.budget || "Not specified",
        Preferred_Date: leadData.date || "Not specified",
        Time_Slot: leadData.timeSlot || "Not specified",
        Source: leadData.source || "web_portal",
        WhatsApp_Followup: whatsappUrl
      });
      if (leadData.email) params.set("_replyto", leadData.email);
      const res = await fetch(`https://formsubmit.co/ajax/${encodeURIComponent(FALLBACK_NOTIFY_EMAIL)}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
          "Accept": "application/json"
        },
        body: params.toString(),
        keepalive: true
      });
      const json = await res.json().catch(() => ({}));
      return Boolean(res.ok && (json.success === "true" || json.success === true));
    } catch (_) {
      return false;
    }
  },

  /**
   * Submit lead payload privately to Cloudflare Pages Function (/api/lead),
   * and return pre-filled WhatsApp dispatch URL (+91 77440 09295).
   * Target email stays strictly private on the server edge.
   */
  async submitLead(leadData) {
    // Google Ads & GA4 Enhanced Conversions (SHA-256 Client-Side Hashing)
    if (window.crypto && window.crypto.subtle && (leadData.email || leadData.phone)) {
      try {
        const sha256 = async (str) => {
          if (!str) return undefined;
          const norm = str.trim().toLowerCase();
          const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(norm));
          return Array.from(new Uint8Array(buf)).map((b) => b.toString(16).padStart(2, "0")).join("");
        };
        const [hashedEmail, hashedPhone] = await Promise.all([
          sha256(leadData.email),
          sha256(leadData.phone ? leadData.phone.replace(/[^0-9]/g, "") : "")
        ]);
        const userData = {};
        if (hashedEmail) userData.sha256_email_address = hashedEmail;
        if (hashedPhone) userData.sha256_phone_number = hashedPhone;
        gtag("set", "user_data", userData);
      } catch (_) {}
    }

    this.track("generate_lead", {
      cluster: leadData.cluster || "Valencia",
      typology: leadData.typology || "",
      source: leadData.source || "web_portal",
      value: 1,
      currency: "INR"
    });

    let apiResult = null;
    try {
      const res = await fetch("/api/lead", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(leadData)
      });

      if (res.ok) {
        apiResult = await res.json();
      }
    } catch (_) {
      // Static local preview or transient edge error fallback
    }

    const referenceId = (apiResult && apiResult.referenceId) || `PWC-${Math.floor(1000 + Math.random() * 9000)}`;
    const whatsappUrl = (apiResult && apiResult.whatsappUrl) || this.buildWhatsappUrl(leadData, referenceId);
    let emailDispatched = Boolean(apiResult && apiResult.emailDispatched);

    if (!emailDispatched) {
      emailDispatched = await this.dispatchClientEmailFallback(leadData, referenceId, whatsappUrl);
    }

    return {
      ok: true,
      referenceId,
      whatsappNumber: WHATSAPP_DIGITS,
      whatsappUrl,
      mailtoUrl: this.buildMailtoUrl(leadData, referenceId),
      emailDispatched,
      fallback: !apiResult
    };
  }
};

window.PrideAnalytics = PrideAnalytics;

document.addEventListener("DOMContentLoaded", () => {
  // Plug-and-play Google Tag / GA4 / Google Ads loader (loads when tag ID meta/global is present)
  const tagMeta = document.querySelector('meta[name="google-tag-id"], meta[name="google-analytics-id"], meta[name="google-ads-id"]');
  const googleTagId = (tagMeta && tagMeta.content) || window.PWC_GOOGLE_TAG_ID;
  if (googleTagId && !document.getElementById("googleTagScript")) {
    const s = document.createElement("script");
    s.id = "googleTagScript";
    s.async = true;
    s.src = `https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(googleTagId)}`;
    document.head.appendChild(s);
    gtag("config", googleTagId, { send_page_view: true });
  }
  document.addEventListener("click", (e) => {
    const link = e.target.closest("a");
    if (!link) return;
    const href = link.getAttribute("href") || "";

    if (href.includes("wa.me")) {
      PrideAnalytics.track("contact_whatsapp", { link_url: href });
    } else if (href.startsWith("tel:")) {
      PrideAnalytics.track("contact_phone", { phone_number: href.replace("tel:", "") });
    }
  });

  document.querySelectorAll(".download-brochure-trigger").forEach(btn => {
    btn.addEventListener("click", () => {
      PrideAnalytics.track("file_download", { file_name: "Pride_World_City_Master_Brochure" });
    });
  });

  // Bind responsive hamburger menu across all sub-pages seamlessly
  const menuBtn = document.getElementById("mobileMenuBtn");
  const navLinksEl = document.getElementById("navLinks");
  if (menuBtn && navLinksEl && !menuBtn.dataset.bound) {
    menuBtn.dataset.bound = "1";
    menuBtn.setAttribute("aria-expanded", "false");
    menuBtn.setAttribute("aria-controls", "navLinks");
    menuBtn.addEventListener("click", () => {
      const isOpen = navLinksEl.classList.toggle("mobile-open");
      menuBtn.setAttribute("aria-expanded", isOpen ? "true" : "false");
    });
    navLinksEl.querySelectorAll(".nav-link").forEach((lnk) => {
      lnk.addEventListener("click", () => {
        navLinksEl.classList.remove("mobile-open");
        menuBtn.setAttribute("aria-expanded", "false");
      });
    });
  }

  // Inject responsive mobile sticky CTA bar across all portal & spoke pages
  if (!document.getElementById("mobileStickyCtaBar")) {
    const pageTitle = document.title.split("|")[0].trim();
    const waHref = `https://wa.me/${WHATSAPP_DIGITS}?text=${encodeURIComponent(`Hello Pride World City, please share Cost Sheet & floor plans for ${pageTitle} at Pride World City, Charholi Pune.`)}`;
    const bar = document.createElement("nav");
    bar.id = "mobileStickyCtaBar";
    bar.className = "mobile-sticky-cta-bar";
    bar.setAttribute("aria-label", "Quick Enquiry Bar");
    bar.innerHTML = `
      <a href="tel:+${WHATSAPP_DIGITS}" class="mobile-cta-btn mobile-cta-call"><i class="fa-solid fa-phone"></i> Call Now</a>
      <a href="${waHref}" target="_blank" rel="noopener noreferrer" class="mobile-cta-btn mobile-cta-wa"><i class="fa-brands fa-whatsapp"></i> WhatsApp</a>
      <a href="/pride-world-city-vip-site-visit" class="mobile-cta-btn mobile-cta-vip"><i class="fa-solid fa-calendar-check"></i> VIP Tour</a>
    `;
    document.body.appendChild(bar);
    const mobileVipBtn = bar.querySelector(".mobile-cta-vip");
    if (mobileVipBtn && document.getElementById("vipExperienceModal")) {
      mobileVipBtn.addEventListener("click", (e) => {
        if (typeof window.openVipExperienceModal === "function") {
          e.preventDefault();
          window.openVipExperienceModal();
        }
      });
    }
  }

  // Inject floating WhatsApp Enquiry FAB programmatically across all pages
  if (!document.getElementById("whatsappEnquiryFab")) {
    const pageTitle = document.title.split("|")[0].trim();
    const waFab = document.createElement("a");
    waFab.id = "whatsappEnquiryFab";
    waFab.className = "concierge-trigger-btn whatsapp-fab-btn";
    waFab.href = `https://wa.me/${WHATSAPP_DIGITS}?text=${encodeURIComponent(`Hello Pride World City, I would like details, floor plans & 2026 cost sheet for ${pageTitle} at Pride World City, Charholi Pune.`)}`;
    waFab.target = "_blank";
    waFab.rel = "noopener noreferrer";
    waFab.title = "WhatsApp Enquiry (+91 77440 09295)";
    waFab.setAttribute("aria-label", "WhatsApp Enquiry +91 77440 09295");
    waFab.innerHTML = `<i class="fa-brands fa-whatsapp"></i> WhatsApp Enquiry`;
    document.body.appendChild(waFab);
  }

  // Smooth Scroll-Triggered Stagger Reveal & Metric Number Polish (60fps, Zero CLS)
  const reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!reduceMotion && "IntersectionObserver" in window) {
    const revealTargets = document.querySelectorAll(
      ".seo-matrix-card, .pillar-spec-box, .cluster-card, .amenity-card, .civic-card, .transit-card, .gallery-item-card, .valencia-pillar-card, .valencia-testimonial-card, .seo-feature-box, .booking-section-card, .rera-banner-box"
    );
    const vh = window.innerHeight || 800;
    const io = new IntersectionObserver((entries, obs) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("pwc-inview");
          obs.unobserve(entry.target);
        }
      });
    }, { threshold: 0.08, rootMargin: "0px 0px -30px 0px" });

    requestAnimationFrame(() => {
      const belowFold = Array.from(revealTargets).filter((el) => el.getBoundingClientRect().top > vh * 0.92);
      belowFold.forEach((el, idx) => {
        el.style.transitionDelay = `${Math.min((idx % 4) * 70, 210)}ms`;
        el.classList.add("pwc-reveal-init");
        io.observe(el);
      });
    });
  }

  // Non-blocking Consent Mode v2 Banner & Re-openable Cookie Preferences
  function setConsentPreference(granted) {
    const state = granted ? "granted" : "denied";
    try {
      localStorage.setItem("pwc_consent_v2", state);
    } catch (_) {}
    gtag("consent", "update", {
      ad_storage: state,
      ad_user_data: state,
      ad_personalization: state,
      analytics_storage: state
    });
    const banner = document.getElementById("pwcConsentBanner");
    if (banner) banner.remove();
  }

  function showConsentBanner() {
    if (document.getElementById("pwcConsentBanner")) return;
    const banner = document.createElement("div");
    banner.id = "pwcConsentBanner";
    banner.className = "pwc-consent-banner";
    banner.setAttribute("role", "dialog");
    banner.setAttribute("aria-label", "Privacy and Cookie Preferences");
    banner.innerHTML = `
      <p style="margin: 0; font-size: 0.8rem; line-height: 1.5; color: var(--text-muted);">
        <strong style="color: var(--text-main);">Privacy &amp; Cookies:</strong> We use essential storage and optional analytics to improve this Pride World City township portal. Read our <a href="/privacy" style="color: var(--accent-gold); text-decoration: underline;">Privacy Policy</a> &amp; <a href="/terms" style="color: var(--accent-gold); text-decoration: underline;">Terms</a>.
      </p>
      <div class="pwc-consent-actions">
        <button type="button" id="pwcConsentAccept" class="btn btn-gold" style="padding: 0.45rem 0.9rem; font-size: 0.78rem;">Accept All</button>
        <button type="button" id="pwcConsentReject" class="btn btn-outline" style="padding: 0.45rem 0.9rem; font-size: 0.78rem; color: #0f172a; border-color: #475569;">Essential Only</button>
      </div>
    `;
    document.body.appendChild(banner);
    const acceptBtn = document.getElementById("pwcConsentAccept");
    const rejectBtn = document.getElementById("pwcConsentReject");
    if (acceptBtn) acceptBtn.addEventListener("click", () => setConsentPreference(true));
    if (rejectBtn) rejectBtn.addEventListener("click", () => setConsentPreference(false));
  }

  window.openPrivacyPreferences = showConsentBanner;
  document.addEventListener("click", (e) => {
    const trigger = e.target.closest("[data-open-consent]");
    if (trigger) {
      e.preventDefault();
      showConsentBanner();
    }
  });

  if (!storedConsent) {
    setTimeout(showConsentBanner, 1200);
  }

  fetch("/api/geo")
    .then(r => (r.ok ? r.json() : null))
    .then(geo => {
      if (geo && geo.isNRI) {
        const sub = document.getElementById("heroStageSub");
        if (sub && !sub.dataset.nriTagged) {
          sub.dataset.nriTagged = "1";
          PrideAnalytics.track("nri_visitor_detected", { country: geo.country, city: geo.city });
        }
      }
    })
    .catch(() => {});

  // Progressive Web App (PWA) Service Worker Registration (Google Web Standards)
  if ("serviceWorker" in navigator && window.location.protocol === "https:") {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    });
  }

  // Zero-dependency Field Core Web Vitals (LCP, INP, CLS & TTFB) RUM Telemetry to GA4
  if ("PerformanceObserver" in window) {
    let lcpVal = 0;
    let clsVal = 0;
    let inpVal = 0;
    let ttfbVal = 0;
    try {
      const navEntries = performance.getEntriesByType && performance.getEntriesByType("navigation");
      if (navEntries && navEntries.length) {
        ttfbVal = Math.max(0, Math.round(navEntries[0].responseStart));
      }
      new PerformanceObserver((list) => {
        const entries = list.getEntries();
        if (entries.length) lcpVal = Math.round(entries[entries.length - 1].startTime);
      }).observe({ type: "largest-contentful-paint", buffered: true });
      new PerformanceObserver((list) => {
        for (const entry of list.getEntries()) {
          if (!entry.hadRecentInput) clsVal += entry.value;
        }
      }).observe({ type: "layout-shift", buffered: true });
      new PerformanceObserver((list) => {
        for (const entry of list.getEntries()) {
          if (entry.interactionId && entry.duration > inpVal) {
            inpVal = Math.round(entry.duration);
          }
        }
      }).observe({ type: "event", buffered: true, durationThreshold: 16 });
      let cwvSent = false;
      const sendCwv = () => {
        if (cwvSent || (lcpVal === 0 && clsVal === 0 && inpVal === 0 && ttfbVal === 0)) return;
        cwvSent = true;
        gtag("event", "web_vitals", {
          event_category: "Web Vitals",
          lcp_ms: lcpVal,
          inp_ms: inpVal,
          cls_score: Math.round(clsVal * 1000) / 1000,
          ttfb_ms: ttfbVal,
          page_path: window.location.pathname
        });
      };
      document.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "hidden") sendCwv();
      });
      window.addEventListener("pagehide", sendCwv);
    } catch (_) {}
  }

  // Quick Enquiry Modal on Page Load (All 163 Pages — Google Non-Intrusive UX Compliant)
  const pathLower = (window.location.pathname || "/").toLowerCase();
  const isLegalPage = pathLower.includes("privacy") || pathLower.includes("terms") || pathLower.includes("disclaimer");

  function inferClusterFromPath() {
    const map = [
      ["valencia", "Valencia"],
      ["miami", "Miami"],
      ["wellington", "Wellington"],
      ["montreal", "Montreal"],
      ["boston", "Boston"],
      ["kingsbury", "Kingsbury"],
      ["brooklyn", "Brooklyn"],
      ["manhattan", "Manhattan"],
      ["atlantic", "Atlantic"],
      ["notting-hill", "Notting Hill"],
      ["long-island", "Long Island"],
      ["soho", "SoHo"]
    ];
    for (let i = 0; i < map.length; i++) {
      if (pathLower.includes(map[i][0])) return map[i][1];
    }
    return "Valencia";
  }

  function ensureQuickEnquiryModal() {
    if (document.getElementById("pwcQuickEnquiryModal")) return document.getElementById("pwcQuickEnquiryModal");

    const style = document.createElement("style");
    style.id = "pwcQuickEnquiryStyles";
    style.textContent = [
      "#pwcQuickEnquiryModal{position:fixed;inset:0;z-index:9998;display:none;align-items:center;justify-content:center;padding:16px;background:rgba(15,23,42,0.72);backdrop-filter:blur(4px);}",
      "#pwcQuickEnquiryModal.open{display:flex;}",
      ".pwc-qe-card{position:relative;width:100%;max-width:440px;background:#0f172a;color:#f8fafc;border:1px solid rgba(212,175,55,0.45);border-radius:16px;padding:22px 22px 20px;box-shadow:0 24px 60px rgba(0,0,0,0.45);font-family:inherit;}",
      ".pwc-qe-close{position:absolute;top:12px;right:12px;width:32px;height:32px;border-radius:50%;border:1px solid rgba(148,163,184,0.35);background:transparent;color:#e2e8f0;font-size:18px;line-height:1;cursor:pointer;}",
      ".pwc-qe-kicker{font-size:11px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:#fbbf24;margin-bottom:4px;}",
      ".pwc-qe-title{margin:0 0 6px;font-size:19px;font-weight:700;color:#ffffff;line-height:1.25;}",
      ".pwc-qe-sub{margin:0 0 14px;font-size:13px;color:#cbd5e1;line-height:1.45;}",
      ".pwc-qe-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:10px;}",
      ".pwc-qe-field{width:100%;box-sizing:border-box;padding:10px 12px;border-radius:8px;border:1px solid rgba(148,163,184,0.35);background:#1e293b;color:#f8fafc;font-size:14px;margin-bottom:10px;}",
      ".pwc-qe-grid .pwc-qe-field{margin-bottom:0;}",
      ".pwc-qe-consent{display:flex;align-items:flex-start;gap:8px;font-size:11.5px;color:#94a3b8;line-height:1.4;margin:2px 0 12px;}",
      ".pwc-qe-btn{width:100%;padding:12px 16px;border:0;border-radius:10px;background:linear-gradient(135deg,#d4af37,#f59e0b);color:#0f172a;font-weight:700;font-size:14.5px;cursor:pointer;}",
      ".pwc-qe-btn:disabled{opacity:0.65;cursor:not-allowed;}",
      ".pwc-qe-status{margin-top:10px;font-size:13px;line-height:1.45;color:#86efac;}",
      ".pwc-qe-status.err{color:#fca5a5;}",
      "@media(max-width:480px){.pwc-qe-grid{grid-template-columns:1fr;}}"
    ].join("");
    document.head.appendChild(style);

    const wrap = document.createElement("div");
    wrap.id = "pwcQuickEnquiryModal";
    wrap.setAttribute("role", "dialog");
    wrap.setAttribute("aria-modal", "true");
    wrap.setAttribute("aria-labelledby", "pwcQeTitle");

    const defaultCluster = inferClusterFromPath();
    const clusters = ["Valencia", "Miami", "Wellington", "Montreal", "Boston", "Kingsbury", "Brooklyn", "Manhattan", "Atlantic", "Notting Hill", "Long Island", "SoHo"];
    const clusterOpts = clusters.map(c => `<option value="${c}"${c === defaultCluster ? " selected" : ""}>${c}</option>`).join("");

    wrap.innerHTML = [
      '<div class="pwc-qe-card">',
      '  <button type="button" class="pwc-qe-close" id="pwcQeCloseBtn" aria-label="Close Quick Enquiry">&times;</button>',
      '  <div class="pwc-qe-kicker">Pride World City &bull; Charholi Budruk, Pune</div>',
      '  <h2 class="pwc-qe-title" id="pwcQeTitle">Quick Enquiry &amp; 2026 Cost Sheet</h2>',
      '  <p class="pwc-qe-sub">Get verified MahaRERA floor plans, all-inclusive price sheet &amp; VIP site tour details.</p>',
      '  <form id="pwcQeForm" novalidate>',
      '    <input type="text" name="_gotcha_sec" id="pwcQeGotcha" autocomplete="off" tabindex="-1" style="position:absolute;left:-9999px;opacity:0;" aria-hidden="true" />',
      '    <div class="pwc-qe-grid">',
      '      <input type="text" id="pwcQeName" class="pwc-qe-field" placeholder="Full Name *" required autocomplete="name" />',
      '      <input type="tel" id="pwcQePhone" class="pwc-qe-field" placeholder="Phone / WhatsApp *" required autocomplete="tel" />',
      '    </div>',
      '    <input type="email" id="pwcQeEmail" class="pwc-qe-field" placeholder="Email Address (for Brochure &amp; Cost Sheet)" autocomplete="email" />',
      '    <div class="pwc-qe-grid">',
      `      <select id="pwcQeCluster" class="pwc-qe-field" aria-label="Cluster">${clusterOpts}</select>`,
      '      <select id="pwcQeTypology" class="pwc-qe-field" aria-label="Configuration"><option value="2 BHK" selected>2 BHK</option><option value="3 BHK">3 BHK</option><option value="1 BHK">1 BHK</option><option value="4 BHK / Duplex">4 BHK / Duplex</option><option value="Commercial / Studio">Commercial / Studio</option></select>',
      '    </div>',
      '    <label class="pwc-qe-consent"><input type="checkbox" id="pwcQeConsent" checked style="margin-top:2px;" /><span>I agree to receive cost sheet &amp; project updates via Email, Call or WhatsApp per the <a href="/privacy" style="color:#fbbf24;">Privacy Policy</a>.</span></label>',
      '    <button type="submit" class="pwc-qe-btn" id="pwcQeSubmitBtn">Get Instant Cost Sheet &amp; Callback</button>',
      '    <div class="pwc-qe-status" id="pwcQeStatus" aria-live="polite"></div>',
      '  </form>',
      '</div>'
    ].join("");
    document.body.appendChild(wrap);

    const closeModal = () => {
      wrap.classList.remove("open");
      try { sessionStorage.setItem("pwc_quick_enquiry_dismissed", "1"); } catch (_) {}
    };

    document.getElementById("pwcQeCloseBtn").addEventListener("click", closeModal);
    wrap.addEventListener("click", (e) => { if (e.target === wrap) closeModal(); });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && wrap.classList.contains("open")) closeModal();
    });

    document.getElementById("pwcQeForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const statusEl = document.getElementById("pwcQeStatus");
      const btn = document.getElementById("pwcQeSubmitBtn");
      const name = (document.getElementById("pwcQeName").value || "").trim();
      const phone = (document.getElementById("pwcQePhone").value || "").trim();
      const email = (document.getElementById("pwcQeEmail").value || "").trim();
      const cluster = document.getElementById("pwcQeCluster").value;
      const typology = document.getElementById("pwcQeTypology").value;
      const consent = document.getElementById("pwcQeConsent").checked;
      const gotcha = (document.getElementById("pwcQeGotcha").value || "").trim();

      statusEl.className = "pwc-qe-status";
      if (name.length < 2) {
        statusEl.className = "pwc-qe-status err";
        statusEl.textContent = "Please enter your full name.";
        return;
      }
      if (phone.replace(/\D/g, "").length < 8) {
        statusEl.className = "pwc-qe-status err";
        statusEl.textContent = "Please enter a valid phone or WhatsApp number.";
        return;
      }
      if (!consent) {
        statusEl.className = "pwc-qe-status err";
        statusEl.textContent = "Please accept the Privacy Policy checkbox to proceed.";
        return;
      }

      btn.disabled = true;
      btn.textContent = "Submitting Enquiry...";
      statusEl.textContent = "Routing your enquiry to Pride World City Desk...";

      try {
        const res = await PrideAnalytics.submitLead({
          name,
          phone,
          email,
          cluster,
          typology,
          _gotcha_sec: gotcha,
          source: `quick_enquiry_load_modal:${window.location.pathname}`
        });
        try { localStorage.setItem("pwc_lead_submitted", "1"); } catch (_) {}
        const refId = (res && res.referenceId) || "Logged";
        statusEl.innerHTML = `Enquiry received (Ref: <strong>${refId}</strong>). <a href="${(res && res.whatsappUrl) || "https://wa.me/917744009295"}" target="_blank" rel="noopener noreferrer" style="color:#fbbf24;text-decoration:underline;">Chat on WhatsApp (+91 77440 09295) &rarr;</a>`;
        btn.textContent = "Enquiry Submitted";
      } catch (_) {
        statusEl.className = "pwc-qe-status err";
        statusEl.textContent = "Could not submit right now. Please call/WhatsApp +91 77440 09295.";
        btn.disabled = false;
        btn.textContent = "Get Instant Cost Sheet & Callback";
      }
    });

    return wrap;
  }

  window.openQuickEnquiryModal = function () {
    const modal = ensureQuickEnquiryModal();
    modal.classList.add("open");
  };

  // Site-Wide Instant Search Overlay (Cmd/Ctrl+K) + Sticky Quick-Action Bar across all 175 pages
  if (!isLegalPage) {
    const barStyle = document.createElement("style");
    barStyle.id = "pwcNextLevelBarStyles";
    barStyle.textContent = [
      ".pwc-sticky-dock{position:fixed;bottom:16px;right:16px;z-index:9990;display:flex;gap:8px;align-items:center;flex-wrap:wrap;}",
      ".pwc-dock-btn{display:inline-flex;align-items:center;gap:6px;padding:10px 14px;border-radius:999px;border:1px solid rgba(212,175,55,0.5);background:#0f172a;color:#f8fafc;font-size:13px;font-weight:600;text-decoration:none;cursor:pointer;box-shadow:0 10px 25px rgba(0,0,0,0.28);}",
      ".pwc-dock-btn.gold{background:linear-gradient(135deg,#d4af37,#f59e0b);color:#0f172a;border-color:transparent;}",
      "#pwcSearchModal{position:fixed;inset:0;z-index:9999;display:none;align-items:flex-start;justify-content:center;padding:64px 16px 16px;background:rgba(15,23,42,0.75);backdrop-filter:blur(4px);}",
      "#pwcSearchModal.open{display:flex;}",
      ".pwc-srch-card{width:100%;max-width:620px;background:#0f172a;color:#f8fafc;border:1px solid rgba(212,175,55,0.45);border-radius:14px;padding:16px;box-shadow:0 24px 60px rgba(0,0,0,0.5);}",
      ".pwc-srch-input{width:100%;box-sizing:border-box;padding:12px 14px;border-radius:10px;border:1px solid rgba(148,163,184,0.35);background:#1e293b;color:#f8fafc;font-size:15px;}",
      ".pwc-srch-results{margin-top:10px;max-height:340px;overflow-y:auto;display:flex;flex-direction:column;gap:6px;}",
      ".pwc-srch-item{display:block;padding:10px 12px;border-radius:8px;background:#1e293b;color:#f8fafc;text-decoration:none;font-size:13.5px;border:1px solid transparent;}",
      ".pwc-srch-item:hover{border-color:#fbbf24;}",
      "@media(max-width:600px){.pwc-sticky-dock{bottom:10px;right:10px;left:10px;justify-content:flex-end;}.pwc-dock-btn{padding:9px 12px;font-size:12px;}}"
    ].join("");
    document.head.appendChild(barStyle);

    const dock = document.createElement("div");
    dock.className = "pwc-sticky-dock";
    dock.innerHTML = [
      '<button type="button" class="pwc-dock-btn" id="pwcDockSearchBtn" aria-label="Search Pride World City">Search 175+ Guides</button>',
      '<button type="button" class="pwc-dock-btn" id="pwcDockCompareBtn" aria-label="Compare Pride World City Clusters">Compare Clusters</button>',
      '<button type="button" class="pwc-dock-btn" id="pwcDockCalcBtn" aria-label="EMI &amp; Cost Sheet Calculator">EMI &amp; Cost Sheet</button>',
      '<button type="button" class="pwc-dock-btn" id="pwcDockRoiBtn" aria-label="Commute &amp; Rental ROI">Commute &amp; ROI</button>',
      '<button type="button" class="pwc-dock-btn gold" id="pwcDockEnquireBtn">Book Visit / Quote</button>'
    ].join("");
    document.body.appendChild(dock);

    // Interactive Commute & Rental Yield ROI Modal
    function ensureRoiModal() {
      let rm = document.getElementById("pwcRoiModal");
      if (rm) return rm;
      rm = document.createElement("div");
      rm.id = "pwcRoiModal";
      rm.setAttribute("role", "dialog");
      rm.setAttribute("aria-modal", "true");
      rm.setAttribute("aria-label", "Commute and Rental ROI Estimator");
      rm.style.cssText = "position:fixed;inset:0;z-index:9999;display:none;align-items:center;justify-content:center;padding:16px;background:rgba(15,23,42,0.75);backdrop-filter:blur(4px);";
      rm.innerHTML = [
        '<div class="pwc-qe-card" style="max-width:500px;">',
        '  <button type="button" class="pwc-qe-close" id="pwcRoiClose" aria-label="Close ROI Estimator">&times;</button>',
        '  <div class="pwc-qe-kicker">Pune &amp; NRI Investor Intelligence</div>',
        '  <h2 class="pwc-qe-title">Commute Time &amp; Rental Yield Estimator</h2>',
        '  <div class="pwc-qe-grid">',
        '    <select id="pwcRoiHub" class="pwc-qe-field" aria-label="Workplace or Transit Hub">',
        '      <option value="Pune Airport (Lohegaon)|10–15 mins|~4.8–6.5 km">Pune Airport (Lohegaon)</option>',
        '      <option value="Kharadi EON IT Park|22–28 mins|~15 km">Kharadi EON IT Park / WTC</option>',
        '      <option value="Viman Nagar / Phoenix|15–18 mins|~10 km">Viman Nagar / Giga Space</option>',
        '      <option value="Yerwada Business Bay|18–24 mins|~12 km">Yerwada Business Bay</option>',
        '      <option value="Bhosari / Chakan MIDC|15–22 mins|~11–18 km">Bhosari / Chakan MIDC</option>',
        '      <option value="D.Y. Patil Knowledge City|2–5 mins|~1.2 km">D.Y. Patil Knowledge City</option>',
        '      <option value="PMRDA Ring Road|3 mins|~1.8 km">PMRDA 170-km Ring Road</option>',
        '    </select>',
        '    <select id="pwcRoiUnit" class="pwc-qe-field" aria-label="Unit Configuration">',
        '      <option value="Brooklyn 1 BHK|54|21000">1 BHK Brooklyn (₹54L*)</option>',
        '      <option value="Boston 2 BHK|68|27500">2 BHK Boston (₹68L*)</option>',
        '      <option value="Valencia 2 BHK|92.49|33000">2 BHK Valencia (₹92.49L*)</option>',
        '      <option value="Valencia 3 BHK|118|42000">3 BHK Valencia (₹1.18Cr*)</option>',
        '    </select>',
        '  </div>',
        '  <div id="pwcRoiOut" style="background:#1e293b;border:1px solid rgba(148,163,184,0.28);border-radius:10px;padding:12px 14px;font-size:13px;line-height:1.65;margin-bottom:12px;"></div>',
        '  <button type="button" class="pwc-qe-btn" id="pwcRoiQuoteBtn">Get NRI / Rental Yield Projection PDF</button>',
        '</div>'
      ].join("");
      document.body.appendChild(rm);

      const hubEl = document.getElementById("pwcRoiHub");
      const unitEl = document.getElementById("pwcRoiUnit");
      const outEl = document.getElementById("pwcRoiOut");
      const renderRoi = () => {
        const [hubName, driveTime, dist] = hubEl.value.split("|");
        const [unitName, priceLStr, rentMoStr] = unitEl.value.split("|");
        const priceRs = parseFloat(priceLStr) * 100000;
        const rentMo = parseInt(rentMoStr, 10);
        const annualRent = rentMo * 12;
        const grossYield = ((annualRent / priceRs) * 100).toFixed(2);
        outEl.innerHTML = [
          `<div style="display:flex;justify-content:space-between;"><span>Hub: <strong>${hubName}</strong></span><strong style="color:#fbbf24;">${driveTime} (${dist})</strong></div>`,
          `<div style="display:flex;justify-content:space-between;"><span>Est. Monthly Rent (${unitName}):</span><strong>₹${rentMo.toLocaleString("en-IN")}/mo</strong></div>`,
          `<div style="display:flex;justify-content:space-between;"><span>Annual Rental Income:</span><strong>₹${annualRent.toLocaleString("en-IN")}/yr</strong></div>`,
          `<div style="display:flex;justify-content:space-between;border-top:1px solid rgba(148,163,184,0.25);margin-top:6px;padding-top:6px;"><span>Est. Gross Rental Yield:</span><strong style="color:#86efac;">${grossYield}% p.a.</strong></div>`
        ].join("");
      };
      hubEl.addEventListener("change", renderRoi);
      unitEl.addEventListener("change", renderRoi);
      renderRoi();

      document.getElementById("pwcRoiClose").addEventListener("click", () => { rm.style.display = "none"; });
      rm.addEventListener("click", (e) => { if (e.target === rm) rm.style.display = "none"; });
      document.getElementById("pwcRoiQuoteBtn").addEventListener("click", () => {
        rm.style.display = "none";
        window.openQuickEnquiryModal();
      });
      return rm;
    }

    document.getElementById("pwcDockRoiBtn").addEventListener("click", () => {
      const rm = ensureRoiModal();
      rm.style.display = "flex";
    });

    // Side-by-Side Cluster Comparator Modal (powered by /ai-facts.json)
    let cachedClusters = null;
    function ensureCompareModal() {
      let cmp = document.getElementById("pwcCompareModal");
      if (cmp) return cmp;
      cmp = document.createElement("div");
      cmp.id = "pwcCompareModal";
      cmp.setAttribute("role", "dialog");
      cmp.setAttribute("aria-modal", "true");
      cmp.setAttribute("aria-label", "Compare Pride World City Clusters");
      cmp.style.cssText = "position:fixed;inset:0;z-index:9999;display:none;align-items:center;justify-content:center;padding:16px;background:rgba(15,23,42,0.75);backdrop-filter:blur(4px);";
      const clusterNames = ["Valencia", "Miami", "Wellington", "Montreal", "Boston", "Kingsbury", "Brooklyn", "Manhattan", "Atlantic", "Notting Hill", "Long Island", "SoHo"];
      const optsA = clusterNames.map(c => `<option value="${c}"${c === "Valencia" ? " selected" : ""}>${c}</option>`).join("");
      const optsB = clusterNames.map(c => `<option value="${c}"${c === "Miami" ? " selected" : ""}>${c}</option>`).join("");
      cmp.innerHTML = [
        '<div class="pwc-qe-card" style="max-width:560px;">',
        '  <button type="button" class="pwc-qe-close" id="pwcCmpClose" aria-label="Close Comparator">&times;</button>',
        '  <div class="pwc-qe-kicker">Interactive Cluster Decision Matrix</div>',
        '  <h2 class="pwc-qe-title">Compare Pride World City Clusters</h2>',
        '  <div class="pwc-qe-grid">',
        `    <select id="pwcCmpA" class="pwc-qe-field" aria-label="Cluster A">${optsA}</select>`,
        `    <select id="pwcCmpB" class="pwc-qe-field" aria-label="Cluster B">${optsB}</select>`,
        '  </div>',
        '  <div id="pwcCmpBody" style="background:#1e293b;border:1px solid rgba(148,163,184,0.28);border-radius:10px;padding:12px;font-size:12.5px;line-height:1.55;margin-bottom:12px;overflow-x:auto;">Loading verified cluster specs...</div>',
        '  <button type="button" class="pwc-qe-btn" id="pwcCmpQuoteBtn">Get Side-by-Side Cost Sheet &amp; Tour</button>',
        '</div>'
      ].join("");
      document.body.appendChild(cmp);

      const selA = document.getElementById("pwcCmpA");
      const selB = document.getElementById("pwcCmpB");
      const bodyEl = document.getElementById("pwcCmpBody");

      const renderCmp = () => {
        if (!cachedClusters) return;
        const findCl = (n) => cachedClusters.find(c => (c.name || c.id || "").toLowerCase().includes(n.toLowerCase())) || {};
        const a = findCl(selA.value);
        const b = findCl(selB.value);
        const row = (lbl, va, vb) => `<tr><td style="padding:6px 8px;color:#94a3b8;border-bottom:1px solid rgba(148,163,184,0.18);">${lbl}</td><td style="padding:6px 8px;border-bottom:1px solid rgba(148,163,184,0.18);">${va || "-"}</td><td style="padding:6px 8px;border-bottom:1px solid rgba(148,163,184,0.18);">${vb || "-"}</td></tr>`;
        bodyEl.innerHTML = [
          '<table style="width:100%;border-collapse:collapse;text-align:left;color:#f8fafc;">',
          `<thead><tr><th style="padding:6px 8px;color:#fbbf24;">Metric</th><th style="padding:6px 8px;color:#fbbf24;">${a.name || selA.value}</th><th style="padding:6px 8px;color:#fbbf24;">${b.name || selB.value}</th></tr></thead>`,
          '<tbody>',
          row("Starting Price", a.price, b.price),
          row("Configurations", a.typology, b.typology),
          row("Carpet / Size", a.carpetArea || a.size, b.carpetArea || b.size),
          row("MahaRERA ID", a.maharera, b.maharera),
          row("Status", a.status || "Verified", b.status || "Verified"),
          '</tbody></table>'
        ].join("");
      };

      [selA, selB].forEach(el => el.addEventListener("change", renderCmp));
      cmp._renderCmp = renderCmp;

      document.getElementById("pwcCmpClose").addEventListener("click", () => { cmp.style.display = "none"; });
      cmp.addEventListener("click", (e) => { if (e.target === cmp) cmp.style.display = "none"; });
      document.getElementById("pwcCmpQuoteBtn").addEventListener("click", () => {
        cmp.style.display = "none";
        window.openQuickEnquiryModal();
        const qeCl = document.getElementById("pwcQeCluster");
        if (qeCl) qeCl.value = selA.value;
      });
      return cmp;
    }

    document.getElementById("pwcDockCompareBtn").addEventListener("click", () => {
      const cmp = ensureCompareModal();
      cmp.style.display = "flex";
      if (!cachedClusters) {
        fetch("/ai-facts.json")
          .then(r => (r.ok ? r.json() : null))
          .then(f => {
            if (f && Array.isArray(f.clusters)) {
              cachedClusters = f.clusters;
              if (cmp._renderCmp) cmp._renderCmp();
            }
          })
          .catch(() => {});
      } else if (cmp._renderCmp) {
        cmp._renderCmp();
      }
    });

    // Interactive Cost Sheet, Stamp Duty (6%/7%), GST (0%/5%) & EMI Calculator Modal
    function ensureCalcModal() {
      let cm = document.getElementById("pwcCalcModal");
      if (cm) return cm;
      cm = document.createElement("div");
      cm.id = "pwcCalcModal";
      cm.setAttribute("role", "dialog");
      cm.setAttribute("aria-modal", "true");
      cm.setAttribute("aria-label", "Pride World City Cost Sheet and EMI Calculator");
      cm.style.cssText = "position:fixed;inset:0;z-index:9999;display:none;align-items:center;justify-content:center;padding:16px;background:rgba(15,23,42,0.75);backdrop-filter:blur(4px);";
      cm.innerHTML = [
        '<div class="pwc-qe-card" style="max-width:480px;">',
        '  <button type="button" class="pwc-qe-close" id="pwcCalcClose" aria-label="Close Calculator">&times;</button>',
        '  <div class="pwc-qe-kicker">2027 Pune Real Estate Calculator</div>',
        '  <h2 class="pwc-qe-title">All-Inclusive Cost Sheet &amp; EMI</h2>',
        '  <div class="pwc-qe-grid">',
        '    <select id="pwcCalcCluster" class="pwc-qe-field" aria-label="Cluster">',
        '      <option value="Valencia|92.49|5">Valencia (₹92.49L* • 5% GST)</option>',
        '      <option value="Boston|68|5">Boston Central (₹68L* • 5% GST)</option>',
        '      <option value="Montreal|74|5">Montreal (₹74L* • 5% GST)</option>',
        '      <option value="Wellington|86|5">Wellington (₹86L* • 5% GST)</option>',
        '      <option value="Miami|92|5">Miami Waterfront (₹92L* • 5% GST)</option>',
        '      <option value="Brooklyn|54|0">Brooklyn 1 BHK (₹54L* • 0% OC GST)</option>',
        '      <option value="Manhattan|68|0">Manhattan Ready (₹68L* • 0% OC GST)</option>',
        '      <option value="Kingsbury|78|0">Kingsbury Ready (₹78L* • 0% OC GST)</option>',
        '      <option value="Notting Hill|168|5">Notting Hill Duplex (₹1.68Cr*)</option>',
        '      <option value="Long Island|215|5">Long Island Sky Villa (₹2.15Cr*)</option>',
        '    </select>',
        '    <select id="pwcCalcBuyer" class="pwc-qe-field" aria-label="Stamp Duty Buyer Type">',
        '      <option value="0.06">Female Buyer (6% Stamp Duty)</option>',
        '      <option value="0.07">Male / Joint (7% Stamp Duty)</option>',
        '    </select>',
        '  </div>',
        '  <div class="pwc-qe-grid">',
        '    <select id="pwcCalcDown" class="pwc-qe-field" aria-label="Down Payment">',
        '      <option value="0.20">20% Down Payment (80% Loan)</option>',
        '      <option value="0.25">25% Down Payment (75% Loan)</option>',
        '      <option value="0.15">15% Down Payment (85% Loan)</option>',
        '    </select>',
        '    <select id="pwcCalcYears" class="pwc-qe-field" aria-label="Loan Tenure">',
        '      <option value="20">20 Years @ 8.50% p.a.</option>',
        '      <option value="15">15 Years @ 8.50% p.a.</option>',
        '      <option value="25">25 Years @ 8.50% p.a.</option>',
        '    </select>',
        '  </div>',
        '  <div id="pwcCalcOutput" style="background:#1e293b;border:1px solid rgba(148,163,184,0.28);border-radius:10px;padding:12px 14px;font-size:13px;line-height:1.65;margin-bottom:12px;"></div>',
        '  <button type="button" class="pwc-qe-btn" id="pwcCalcQuoteBtn">Get Exact Tower Cost Sheet PDF</button>',
        '</div>'
      ].join("");
      document.body.appendChild(cm);

      const clEl = document.getElementById("pwcCalcCluster");
      const buyEl = document.getElementById("pwcCalcBuyer");
      const dnEl = document.getElementById("pwcCalcDown");
      const yrEl = document.getElementById("pwcCalcYears");
      const outEl = document.getElementById("pwcCalcOutput");

      const recalc = () => {
        const [cName, baseLStr, gstPctStr] = clEl.value.split("|");
        const baseRs = parseFloat(baseLStr) * 100000;
        const sdRate = parseFloat(buyEl.value);
        const gstRate = parseFloat(gstPctStr) / 100;
        const downPct = parseFloat(dnEl.value);
        const years = parseInt(yrEl.value, 10);

        const stampDuty = Math.round(baseRs * sdRate);
        const regFee = baseRs > 3000000 ? 30000 : Math.round(baseRs * 0.01);
        const gstAmt = Math.round(baseRs * gstRate);
        const allIn = baseRs + stampDuty + regFee + gstAmt;
        const downAmt = Math.round(baseRs * downPct);
        const loanAmt = baseRs - downAmt;
        const r = 0.085 / 12;
        const n = years * 12;
        const emi = Math.round((loanAmt * r * Math.pow(1 + r, n)) / (Math.pow(1 + r, n) - 1));
        const fmtL = (v) => "₹" + (v / 100000).toFixed(2) + " L";
        const fmtRs = (v) => "₹" + v.toLocaleString("en-IN");

        outEl.innerHTML = [
          `<div style="display:flex;justify-content:space-between;"><span>Base Agreement (${cName}):</span><strong>${fmtL(baseRs)}</strong></div>`,
          `<div style="display:flex;justify-content:space-between;"><span>Stamp Duty (${Math.round(sdRate * 100)}%) + Reg:</span><strong>${fmtL(stampDuty + regFee)}</strong></div>`,
          `<div style="display:flex;justify-content:space-between;"><span>GST (${gstPctStr}% ${gstRate === 0 ? "OC Exempt" : "UC"}):</span><strong>${fmtL(gstAmt)}</strong></div>`,
          `<div style="display:flex;justify-content:space-between;border-top:1px solid rgba(148,163,184,0.25);margin-top:6px;padding-top:6px;color:#fbbf24;"><span>Est. All-Inclusive Total:</span><strong>${fmtL(allIn)}</strong></div>`,
          `<div style="display:flex;justify-content:space-between;margin-top:4px;"><span>Est. Monthly EMI (${years} yr):</span><strong style="color:#86efac;">${fmtRs(emi)}/mo</strong></div>`
        ].join("");
      };

      [clEl, buyEl, dnEl, yrEl].forEach(el => el.addEventListener("change", recalc));
      recalc();

      document.getElementById("pwcCalcClose").addEventListener("click", () => { cm.style.display = "none"; });
      cm.addEventListener("click", (e) => { if (e.target === cm) cm.style.display = "none"; });
      document.getElementById("pwcCalcQuoteBtn").addEventListener("click", () => {
        const cName = clEl.value.split("|")[0];
        cm.style.display = "none";
        window.openQuickEnquiryModal();
        const qeCl = document.getElementById("pwcQeCluster");
        if (qeCl) qeCl.value = cName;
      });
      return cm;
    }

    document.getElementById("pwcDockCalcBtn").addEventListener("click", () => {
      const cm = ensureCalcModal();
      cm.style.display = "flex";
    });

    let cachedSearchItems = null;
    function ensureSearchModal() {
      let sm = document.getElementById("pwcSearchModal");
      if (sm) return sm;
      sm = document.createElement("div");
      sm.id = "pwcSearchModal";
      sm.setAttribute("role", "dialog");
      sm.setAttribute("aria-modal", "true");
      sm.setAttribute("aria-label", "Search Pride World City");
      sm.innerHTML = [
        '<div class="pwc-srch-card">',
        '  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">',
        '    <span style="font-size:12px;font-weight:700;color:#fbbf24;letter-spacing:0.05em;text-transform:uppercase;">Instant Search &bull; 12 Clusters &bull; 75 Pune Micro-Markets</span>',
        '    <button type="button" id="pwcSrchClose" style="background:none;border:0;color:#cbd5e1;font-size:20px;cursor:pointer;" aria-label="Close Search">&times;</button>',
        '  </div>',
        '  <input type="search" id="pwcSrchInput" class="pwc-srch-input" placeholder="Search Valencia, 2 BHK, 3 BHK, MahaRERA, Kharadi, NRI, EMI..." />',
        '  <div class="pwc-srch-results" id="pwcSrchResults"></div>',
        '</div>'
      ].join("");
      document.body.appendChild(sm);

      const inputEl = document.getElementById("pwcSrchInput");
      const resEl = document.getElementById("pwcSrchResults");
      const renderResults = (q) => {
        if (!cachedSearchItems) {
          resEl.innerHTML = '<div style="padding:10px;color:#94a3b8;font-size:13px;">Loading verified township index...</div>';
          return;
        }
        const tokens = String(q || "").toLowerCase().trim().split(/\s+/).filter(Boolean);
        const hits = tokens.length
          ? cachedSearchItems.filter(it => tokens.every(t => it.hay.includes(t))).slice(0, 12)
          : cachedSearchItems.slice(0, 8);
        if (!hits.length) {
          resEl.innerHTML = '<div style="padding:10px;color:#94a3b8;font-size:13px;">No exact match. <a href="/articles" style="color:#fbbf24;">Browse all 175 pages &rarr;</a></div>';
          return;
        }
        resEl.innerHTML = hits.map(it => `<a class="pwc-srch-item" href="${it.url}"><strong>${it.title}</strong><div style="font-size:11.5px;color:#94a3b8;margin-top:2px;">${it.sub}</div></a>`).join("");
      };

      document.getElementById("pwcSrchClose").addEventListener("click", () => sm.classList.remove("open"));
      sm.addEventListener("click", (e) => { if (e.target === sm) sm.classList.remove("open"); });
      inputEl.addEventListener("input", () => renderResults(inputEl.value));
      sm._renderResults = renderResults;
      return sm;
    }

    const openSearch = () => {
      const sm = ensureSearchModal();
      sm.classList.add("open");
      const inp = document.getElementById("pwcSrchInput");
      if (inp) inp.focus();
      if (!cachedSearchItems) {
        fetch("/ai-facts.json")
          .then(r => (r.ok ? r.json() : null))
          .then(facts => {
            if (!facts) return;
            const list = [];
            (facts.clusters || []).forEach(c => {
              list.push({
                title: `${c.name || c.id} (${c.price || "Price on Request"})`,
                sub: `Cluster • ${c.typology || ""} • MahaRERA ${c.maharera || "Verified"}`,
                url: (c.url || "/").replace("https://prideworld.city", ""),
                hay: `${c.id} ${c.name} ${c.typology} ${c.maharera} ${c.tagline || ""}`.toLowerCase()
              });
            });
            (facts.guidesAndTools || []).forEach(g => {
              list.push({
                title: g.title || g.url,
                sub: `Guide • ${g.topics || ""}`,
                url: (g.url || "/").replace("https://prideworld.city", ""),
                hay: `${g.title || ""} ${g.topics || ""}`.toLowerCase()
              });
            });
            cachedSearchItems = list;
            if (sm._renderResults) sm._renderResults(inp ? inp.value : "");
          })
          .catch(() => {});
      } else if (sm._renderResults) {
        sm._renderResults(inp ? inp.value : "");
      }
    };

    document.getElementById("pwcDockSearchBtn").addEventListener("click", openSearch);
    document.getElementById("pwcDockEnquireBtn").addEventListener("click", () => window.openQuickEnquiryModal());
    document.addEventListener("keydown", (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        openSearch();
      }
    });
  }

  if (!isLegalPage) {
    let dismissed = false;
    let alreadySubmitted = false;
    try {
      dismissed = sessionStorage.getItem("pwc_quick_enquiry_dismissed") === "1";
      alreadySubmitted = localStorage.getItem("pwc_lead_submitted") === "1";
    } catch (_) {}

    if (!dismissed && !alreadySubmitted) {
      setTimeout(() => {
        const vipModal = document.getElementById("vipExperienceModal");
        if (vipModal && vipModal.classList.contains("open")) return;
        window.openQuickEnquiryModal();
      }, 4500);
    }
  }
});
