(function () {
  const STYLE_ID = "company-remote-hide-apps-sidebar-style";
  const HIDDEN_ATTR = "data-company-remote-hidden-apps-module";

  const TEXT_MARKERS = [
    "应用构建器",
    "应用构建模式",
    "应用模式",
    "已保存的应用会显示在这里",
    "开始构建你的第一个应用",
    "构建应用",
    "App Builder",
    "Build App",
    "App Mode",
    "Saved apps",
  ];

  const BUTTON_LABEL_MARKERS = [
    "Toggle Apps Sidebar",
    "Apps Sidebar",
  ];

  const APP_ONLY_CLASSES = [
    "icon-[lucide--panels-top-left]",
  ];

  function ensureStyle() {
    if (document.getElementById(STYLE_ID)) return;
    const style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = `
      [${HIDDEN_ATTR}="true"] {
        display: none !important;
        visibility: hidden !important;
        pointer-events: none !important;
      }
    `;
    document.head.appendChild(style);
  }

  function normalizeText(value) {
    return String(value || "").replace(/\s+/g, " ").trim();
  }

  function hideElement(element) {
    if (!(element instanceof HTMLElement)) return;
    element.hidden = true;
    element.setAttribute(HIDDEN_ATTR, "true");
    element.style.setProperty("display", "none", "important");
    element.style.setProperty("visibility", "hidden", "important");
  }

  function hasAnyText(text, markers) {
    const normalized = normalizeText(text).toLowerCase();
    return markers.some((marker) => normalized.includes(marker.toLowerCase()));
  }

  function elementLabel(element) {
    return normalizeText([
      element.getAttribute("aria-label"),
      element.getAttribute("title"),
      element.getAttribute("data-testid"),
      element.getAttribute("data-pc-section"),
      element.textContent,
    ].filter(Boolean).join(" "));
  }

  function hasAppOnlyIcon(element) {
    return APP_ONLY_CLASSES.some((className) => {
      try {
        return element.classList.contains(className) || Boolean(element.querySelector(`.${CSS.escape(className)}`));
      } catch (_err) {
        return element.className?.includes?.(className) || element.innerHTML?.includes?.(className);
      }
    });
  }

  function findClickableContainer(element) {
    return element.closest("button, a, [role='button'], [data-pc-name='button'], .p-button") || element;
  }

  function hideAppsSidebarButton() {
    const candidates = new Set();

    document.querySelectorAll("button, a, [role='button'], [data-pc-name='button'], .p-button").forEach((element) => {
      const label = elementLabel(element);
      if (hasAppOnlyIcon(element) || hasAnyText(label, BUTTON_LABEL_MARKERS)) {
        candidates.add(element);
      }
    });

    document.querySelectorAll(APP_ONLY_CLASSES.map((className) => `.${CSS.escape(className)}`).join(",")).forEach((icon) => {
      candidates.add(findClickableContainer(icon));
    });

    candidates.forEach(hideElement);
  }

  function hideAppsSidebarPanel() {
    document.querySelectorAll('[data-testid="apps-sidebar"]').forEach(hideElement);

    document.querySelectorAll("aside, section, nav, [role='complementary'], [class*='sidebar'], [class*='Sidebar'], [class*='panel'], [class*='Panel']").forEach((element) => {
      const text = element.textContent || "";
      if (!hasAnyText(text, TEXT_MARKERS)) return;
      if (!hasAnyText(text, ["已保存的应用会显示在这里", "开始构建你的第一个应用", "构建应用", "App Builder", "Build App", "Saved apps"])) return;
      hideElement(element);
    });
  }

  function disableAppsCommand() {
    const api = window.comfyAPI;
    const stores = [
      api?.stores?.workspaceStore,
      api?.workspace?.store,
      window.app?.workspace,
    ].filter(Boolean);

    for (const store of stores) {
      try {
        const tabs = store.getSidebarTabs?.() || store.sidebarTab?.getSidebarTabs?.() || store.sidebarTab?.sidebarTabs?.value;
        const unregister = store.unregisterSidebarTab || store.sidebarTab?.unregisterSidebarTab;
        if (typeof unregister === "function" && Array.isArray(tabs) && tabs.some((tab) => tab?.id === "apps")) {
          unregister.call(store.sidebarTab || store, "apps");
        }
      } catch (_err) {
        // DOM hiding remains the compatibility fallback for bundled frontends.
      }
    }
  }

  function hideAppsModule() {
    ensureStyle();
    disableAppsCommand();
    hideAppsSidebarButton();
    hideAppsSidebarPanel();
  }

  function install() {
    hideAppsModule();
    const observer = new MutationObserver(() => hideAppsModule());
    observer.observe(document.documentElement, { childList: true, subtree: true });
    window.addEventListener("hashchange", hideAppsModule);
    window.addEventListener("popstate", hideAppsModule);
    setTimeout(hideAppsModule, 500);
    setTimeout(hideAppsModule, 1500);
    setTimeout(hideAppsModule, 3000);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", install, { once: true });
  } else {
    install();
  }
})();
