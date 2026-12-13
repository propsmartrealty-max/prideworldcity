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
    const banner = document.createElement("aside");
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
});
