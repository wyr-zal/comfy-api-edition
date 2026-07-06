(function () {
  const STYLE_ID = "comfy-api-edition-simplify-node-actions-style";

  const MENU_TRANSLATION_SOURCE = {
    "Pin": "固定",
    "Unpin": "取消固定",
    "Convert to Subgraph": "转换为子工作流",
    "Collapse": "折叠",
    "Resize": "调整大小",
    "Clone": "克隆",
    "Extensions": "扩展",
    "Convert to Group Node (Deprecated)": "转换为组节点（已废弃）",
    "Convert to Group Node": "转换为组节点",
    "Rename": "重命名",
    "Copy": "复制",
    "Bypass": "绕过",
    "Remove": "删除",
    "Node Info": "节点信息",
    "Shape": "形状",
    "Color": "颜色",
    "Open Image": "打开图像",
    "Copy Image": "复制图像",
    "Save Image": "保存图像",
    "Open in MaskEditor | Image Canvas": "用遮罩编辑器 / 图像画布打开",
    "Open in Mask Editor": "用遮罩编辑器打开",
    "Add Group For Selected Nodes": "为选中节点添加组",
    "Add Selected Nodes To Group": "将选中节点加入组",
    "Fit Group To Nodes": "让组适配节点",
    "Select Nodes": "选择组内节点",
    "Set Group Nodes to Never": "将组内节点设为不执行",
    "Set Group Nodes to Always": "将组内节点设为始终执行",
    "Bypass Group Nodes": "绕过组内节点",
    "Edit Group": "编辑组",
    "Group": "组",
    "Save Selected as Template": "将选定节点另存为模板",
    "Node Templates": "节点模板",
    "Open in new tab": "在新标签页打开",
    "Copy link": "复制链接",
    "Delete": "删除",
  };

  const MENU_TRANSLATIONS = new Map(
    Object.entries(MENU_TRANSLATION_SOURCE).map(([label, translated]) => [
      normalizeForLookup(label),
      translated,
    ])
  );

  const HIDDEN_MENU_LABELS = new Set([
    "pin",
    "unpin",
    "固定",
    "取消固定",
    "convert to subgraph",
    "转换为子工作流",
    "collapse",
    "折叠",
    "resize",
    "调整大小",
    "clone",
    "克隆",
    "convert to group node (deprecated)",
    "convert to group node",
    "转换为组节点（已废弃）",
    "转换为组节点",
    "转换为分组节点",
    "最小化节点",
    "node info",
    "节点信息",
    "shape",
    "形状",
    "color",
    "颜色",
    "extensions",
    "扩展",
  ].map(normalizeForLookup));

  const HIDDEN_ICON_MARKERS = [
    "lucide--info",
    "pi-info",
    "lucide--palette",
    "lucide--paintbrush",
    "lucide--fullscreen",
    "lucide--minimize",
    "lucide--minimize-2",
    "lucide--maximize",
    "lucide--maximize-2",
  ];

  const HIDDEN_BUTTON_LABELS = [
    "node info",
    "节点信息",
    "color",
    "颜色",
    "shape",
    "形状",
    "collapse",
    "折叠",
    "minimize",
    "最小化",
  ].map(normalizeForLookup);

  function normalizeText(text) {
    return String(text || "").replace(/\s+/g, " ").trim();
  }

  function normalizeForLookup(text) {
    return normalizeText(text)
      .replace(/\s+(ctrl|shift|alt|cmd|meta)\s*\+.*$/i, "")
      .replace(/\s+[⌘⇧⌥].*$/i, "")
      .replace(/\s+>$/i, "")
      .trim()
      .toLowerCase();
  }

  function getMenuChildren(menu) {
    return Array.from(menu.querySelectorAll?.(":scope > *, :scope > [role='menuitem'], :scope > [cmd], :scope > li") || menu.children || []).filter((child) => {
      if (!(child instanceof HTMLElement)) return false;
      if (child.matches?.(".litemenu-title")) return false;
      return child.classList.contains("litemenu-entry")
        || child.getAttribute("role") === "menuitem"
        || child.hasAttribute("cmd")
        || child.matches?.("li, button, .p-menuitem, .p-contextmenu-item, .context-menu-item, [data-testid*='menu']");
    });
  }

  function entryLabel(entry) {
    const clone = entry.cloneNode(true);
    clone.querySelectorAll("kbd, .shortcut, .keybinding, .p-badge").forEach((item) => item.remove());
    return normalizeForLookup(clone.textContent);
  }

  function getTranslation(label) {
    return MENU_TRANSLATIONS.get(normalizeForLookup(label)) || null;
  }

  function setElementLabel(el, translated) {
    const labelSelector = ".p-menuitem-label, .menu-label, .context-menu-label, [data-label], span, div";
    const directTextNode = Array.from(el.childNodes || []).find(
      (node) => node.nodeType === Node.TEXT_NODE && normalizeText(node.textContent)
    );

    if (directTextNode) {
      directTextNode.textContent = translated;
      return;
    }

    const labelChild = Array.from(el.querySelectorAll?.(labelSelector) || []).find((child) => {
      if (!(child instanceof HTMLElement)) return false;
      return Boolean(getTranslation(child.textContent || child.getAttribute("aria-label") || child.getAttribute("title")));
    });

    if (labelChild) {
      if (normalizeText(labelChild.textContent)) labelChild.textContent = translated;
      else labelChild.setAttribute("aria-label", translated);
      return;
    }

    el.textContent = translated;
  }

  function translateElementLabel(el) {
    if (!(el instanceof HTMLElement)) return;
    const translated = getTranslation(el.textContent || el.getAttribute("aria-label") || el.getAttribute("title"));
    if (!translated) return;
    if (normalizeText(el.textContent) === translated) return;
    setElementLabel(el, translated);
    el.setAttribute("data-comfy-api-edition-translated", "true");
  }

  function hideElement(el) {
    el.hidden = true;
    el.style.setProperty("display", "none", "important");
    el.setAttribute("data-comfy-api-edition-hidden", "true");
  }

  function shouldHideEntry(entry, originalLabel) {
    const currentLabel = entryLabel(entry);
    return HIDDEN_MENU_LABELS.has(originalLabel) || HIDDEN_MENU_LABELS.has(currentLabel);
  }

  function simplifyContextMenu(menu) {
    menu.querySelectorAll?.(":scope > .litemenu-title").forEach(translateElementLabel);

    const entries = getMenuChildren(menu);
    for (const entry of entries) {
      const originalLabel = entryLabel(entry);
      translateElementLabel(entry);
      if (shouldHideEntry(entry, originalLabel)) {
        hideElement(entry);
      }
    }
    cleanupSeparators(menu);
  }

  function cleanupSeparators(menu) {
    const entries = getMenuChildren(menu);
    let previousVisibleWasSeparator = true;
    for (const entry of entries) {
      if (entry.hidden || entry.style.display === "none") continue;
      const isSeparator = entry.classList.contains("separator") || !entryLabel(entry);
      if (isSeparator && previousVisibleWasSeparator) {
        hideElement(entry);
        continue;
      }
      previousVisibleWasSeparator = isSeparator;
    }

    for (let i = entries.length - 1; i >= 0; i -= 1) {
      const entry = entries[i];
      if (entry.hidden || entry.style.display === "none") continue;
      const isSeparator = entry.classList.contains("separator") || !entryLabel(entry);
      if (isSeparator) hideElement(entry);
      break;
    }
  }

  function simplifyAllContextMenus(root = document) {
    const selectors = [
      ".litecontextmenu",
      ".litemenubar-panel",
      ".p-contextmenu",
      ".p-menu",
      "[role='menu']",
      "[data-testid*='context-menu']",
      "[class*='contextMenu']",
      "[class*='context-menu']",
    ].join(",");
    if (root.matches?.(selectors)) simplifyContextMenu(root);
    root.querySelectorAll?.(selectors).forEach(simplifyContextMenu);
  }

  function hasHiddenIcon(button) {
    return Array.from(button.querySelectorAll("i, svg, span")).some((icon) => {
      const cls = icon.getAttribute("class") || "";
      const dataIcon = icon.getAttribute("data-icon") || "";
      return HIDDEN_ICON_MARKERS.some((marker) => cls.includes(marker) || dataIcon.includes(marker));
    });
  }

  function hasHiddenLabel(button) {
    const labels = [
      button.getAttribute("aria-label"),
      button.getAttribute("title"),
      button.textContent,
    ].map(normalizeForLookup);
    return labels.some((label) => HIDDEN_BUTTON_LABELS.includes(label));
  }

  function looksLikeNodeFloatingToolbar(button) {
    const bar = button.closest("div");
    if (!bar) return false;
    const rect = bar.getBoundingClientRect();
    if (rect.width < 120 || rect.width > 700 || rect.height < 28 || rect.height > 120) return false;
    const buttons = bar.querySelectorAll("button").length;
    if (buttons < 3 || buttons > 12) return false;
    const style = getComputedStyle(bar);
    return style.position === "absolute" || style.position === "fixed" || Number(style.zIndex) > 0;
  }

  function simplifyFloatingToolbar(root = document) {
    root.querySelectorAll?.("button").forEach((button) => {
      if (!looksLikeNodeFloatingToolbar(button)) return;
      if (hasHiddenIcon(button) || hasHiddenLabel(button)) hideElement(button);
    });
  }

  function ensureStyle() {
    if (document.getElementById(STYLE_ID)) return;
    const style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = `
      .litecontextmenu [data-comfy-api-edition-hidden="true"],
      .litemenubar-panel [data-comfy-api-edition-hidden="true"],
      button[data-comfy-api-edition-hidden="true"] {
        display: none !important;
      }
    `;
    document.head.appendChild(style);
  }

  function simplify(root = document) {
    ensureStyle();
    simplifyAllContextMenus(root);
    simplifyFloatingToolbar(root);
  }

  function safeSimplify(root = document) {
    try {
      simplify(root);
    } catch (error) {
      console.warn("[comfy-api-edition] failed to simplify menu", error);
    }
  }

  function install() {
    safeSimplify();
    const observer = new MutationObserver((mutations) => {
      for (const mutation of mutations) {
        for (const node of mutation.addedNodes) {
          if (!(node instanceof Element)) continue;
          safeSimplify(node);
        }
      }
    });
    observer.observe(document.documentElement, { childList: true, subtree: true });
    window.setInterval(() => safeSimplify(), 1200);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", install, { once: true });
  } else {
    install();
  }
})();
