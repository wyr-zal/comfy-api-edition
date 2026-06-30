(function () {
  const API_BASE = "/api/your_remote_video";
  const STYLE_ID = "remote-video-api-style";

  function ensureStyle() {
    if (document.getElementById(STYLE_ID)) return;
    const style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = `
      .rvapi-backdrop {
        --rvapi-bg: #f3f4f6;
        --rvapi-panel: #ffffff;
        --rvapi-line: #e5e7eb;
        --rvapi-line2: #eef2f7;
        --rvapi-text: #111827;
        --rvapi-muted: #6b7280;
        --rvapi-muted2: #9ca3af;
        --rvapi-blue: #2563eb;
        --rvapi-blue2: #1d4ed8;
        --rvapi-blue-soft: #eff6ff;
        --rvapi-green: #16a34a;
        --rvapi-green-soft: #f0fdf4;
        --rvapi-red: #dc2626;
        --rvapi-red-soft: #fef2f2;
        --rvapi-shadow: 0 1px 2px rgba(15,23,42,.05), 0 18px 45px rgba(15,23,42,.14);
        --rvapi-radius: 12px;
        --rvapi-control-radius: 8px;
        --rvapi-ease: cubic-bezier(.2,.8,.2,1);
        position: fixed;
        inset: 0;
        z-index: 10000;
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 16px;
        background: rgba(15, 23, 42, .38);
        color: var(--rvapi-text);
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
      }
      .rvapi-panel {
        width: min(1040px, calc(100vw - 32px));
        max-height: calc(100vh - 32px);
        overflow: hidden;
        background: var(--rvapi-panel);
        border: 1px solid var(--rvapi-line2);
        border-radius: var(--rvapi-radius);
        box-shadow: var(--rvapi-shadow);
        font-size: 14px;
        line-height: 1.5;
      }
      .rvapi-head {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 16px;
        padding: 20px 24px;
        border-bottom: 1px solid var(--rvapi-line2);
        background: linear-gradient(180deg, #fff, #f9fafb);
      }
      .rvapi-title { display: grid; gap: 4px; }
      .rvapi-kicker {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        width: max-content;
        padding: 4px 10px;
        border: 1px solid #dbeafe;
        border-radius: 999px;
        background: var(--rvapi-blue-soft);
        color: var(--rvapi-blue);
        font-size: 12px;
        font-weight: 800;
      }
      .rvapi-dot { width: 7px; height: 7px; border-radius: 999px; background: currentColor; }
      .rvapi-head h2 { margin: 0; color: var(--rvapi-text); font-size: 20px; line-height: 1.2; font-weight: 760; letter-spacing: -.02em; }
      .rvapi-head p { margin: 0; color: var(--rvapi-muted); font-size: 13px; }
      .rvapi-body { display: grid; grid-template-columns: 248px 1fr; min-height: 560px; max-height: calc(100vh - 132px); background: var(--rvapi-bg); }
      .rvapi-list { border-right: 1px solid var(--rvapi-line2); padding: 16px; background: #fff; overflow: auto; }
      .rvapi-form { padding: 20px 24px 24px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px 18px; overflow: auto; }
      .rvapi-field { display: flex; flex-direction: column; gap: 7px; min-width: 0; }
      .rvapi-field.full { grid-column: 1 / -1; }
      .rvapi-field label { color: #1f2937; font-size: 13px; font-weight: 700; }
      .rvapi-field input, .rvapi-field select, .rvapi-field textarea {
        width: 100%;
        min-height: 40px;
        background: #fff;
        color: #374151;
        border: 1px solid var(--rvapi-line);
        border-radius: var(--rvapi-control-radius);
        padding: 9px 12px;
        font: inherit;
        transition: border-color .16s var(--rvapi-ease), box-shadow .16s var(--rvapi-ease), background .16s var(--rvapi-ease);
        min-width: 0;
      }
      .rvapi-field input:focus, .rvapi-field select:focus, .rvapi-field textarea:focus {
        border-color: var(--rvapi-blue);
        box-shadow: 0 0 0 3px rgba(37,99,235,.10);
        outline: 0;
      }
      .rvapi-field textarea { min-height: 108px; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 12px; }
      .rvapi-actions { grid-column: 1 / -1; display: flex; flex-wrap: wrap; gap: 10px; align-items: center; padding-top: 6px; }
      .rvapi-status { grid-column: 1 / -1; min-height: 22px; color: var(--rvapi-muted); white-space: pre-wrap; }
      .rvapi-list button, .rvapi-actions button, .rvapi-close, .rvapi-menu-button {
        min-height: 40px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 8px;
        cursor: pointer;
        border: 1px solid var(--rvapi-line);
        background: #fff;
        color: #4b5563;
        border-radius: var(--rvapi-control-radius);
        padding: 9px 14px;
        font: inherit;
        font-weight: 650;
        white-space: nowrap;
        transition: background .16s var(--rvapi-ease), border-color .16s var(--rvapi-ease), color .16s var(--rvapi-ease), transform .16s var(--rvapi-ease), box-shadow .16s var(--rvapi-ease);
      }
      .rvapi-list button:hover, .rvapi-actions button:hover, .rvapi-close:hover, .rvapi-menu-button:hover { background: #f9fafb; border-color: #d1d5db; transform: translateY(-1px); }
      .rvapi-close { width: 40px; height: 40px; padding: 0; border-radius: 10px; font-size: 20px; line-height: 1; color: var(--rvapi-muted); }
      .rvapi-item { width: 100%; justify-content: flex-start; text-align: left; margin: 6px 0; overflow: hidden; text-overflow: ellipsis; }
      .rvapi-item.active { border-color: #bfdbfe; background: var(--rvapi-blue-soft); color: var(--rvapi-blue); box-shadow: inset 3px 0 0 var(--rvapi-blue); }
      .rvapi-danger { border-color: #fecaca !important; background: var(--rvapi-red-soft) !important; color: var(--rvapi-red) !important; }
      .rvapi-danger:hover { border-color: #fca5a5 !important; background: #fee2e2 !important; }
      .rvapi-primary { border-color: var(--rvapi-blue) !important; background: var(--rvapi-blue) !important; color: #fff !important; box-shadow: 0 6px 14px rgba(37,99,235,.16); }
      .rvapi-primary:hover { background: var(--rvapi-blue2) !important; border-color: var(--rvapi-blue2) !important; }
      .rvapi-menu-button { margin: 4px; min-height: 36px; border-color: #dbeafe; background: var(--rvapi-blue-soft); color: var(--rvapi-blue); }
      @media (max-width: 760px) {
        .rvapi-backdrop { align-items: stretch; padding: 0; }
        .rvapi-panel { width: 100vw; max-height: 100vh; border-radius: 0; }
        .rvapi-head { padding: 16px; }
        .rvapi-body { grid-template-columns: 1fr; max-height: calc(100vh - 116px); }
        .rvapi-list { border-right: 0; border-bottom: 1px solid var(--rvapi-line2); }
        .rvapi-form { grid-template-columns: 1fr; padding: 16px; }
        .rvapi-actions button { flex: 1 1 120px; }
      }
    `;
    document.head.appendChild(style);
  }

  function emptyConfig() {
    return {
      name: "default",
      base_url: "https://your-api.example.com",
      submit_path: "/generate",
      method: "POST",
      auth_header: "Authorization",
      auth_prefix: "Bearer",
      api_key: "",
      api_key_env: "",
      timeout_seconds: 600,
      poll_enabled: true,
      poll_path_template: "/tasks/{task_id}",
      poll_interval_seconds: 5,
      max_poll_attempts: 120,
      test_path: "",
      request_template: {},
      image_field: "image",
      image_format: "png",
      response_video_url_path: "video_url",
      response_task_id_path: "task_id",
      response_status_path: "status",
      success_statuses: ["succeeded", "success", "completed", "done"],
      failure_statuses: ["failed", "error", "cancelled", "canceled"],
      extra_headers: {},
    };
  }

  async function api(path, options = {}) {
    const res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data?.error?.message || `HTTP ${res.status}`);
    }
    return data;
  }

  function field(form, key, label, type = "text", full = false) {
    const wrap = document.createElement("div");
    wrap.className = `rvapi-field${full ? " full" : ""}`;
    const labelEl = document.createElement("label");
    labelEl.textContent = label;
    let input;
    if (type === "textarea") {
      input = document.createElement("textarea");
    } else if (type === "select") {
      input = document.createElement("select");
      ["GET", "POST"].forEach((item) => {
        const opt = document.createElement("option");
        opt.value = item;
        opt.textContent = item;
        input.appendChild(opt);
      });
    } else {
      input = document.createElement("input");
      input.type = type;
    }
    input.dataset.key = key;
    wrap.append(labelEl, input);
    form.appendChild(wrap);
    return input;
  }

  function setFormValues(form, config) {
    for (const input of form.querySelectorAll("[data-key]")) {
      const key = input.dataset.key;
      let value = config[key];
      if (key === "api_key" && config.has_api_key && !value) value = "";
      if (input.type === "checkbox") {
        input.checked = Boolean(value);
      } else if (typeof value === "object" && value !== null) {
        input.value = JSON.stringify(value, null, 2);
      } else {
        input.value = value ?? "";
      }
    }
  }

  function readFormValues(form) {
    const cfg = emptyConfig();
    for (const input of form.querySelectorAll("[data-key]")) {
      const key = input.dataset.key;
      if (input.type === "checkbox") {
        cfg[key] = input.checked;
      } else if (["timeout_seconds", "max_poll_attempts"].includes(key)) {
        cfg[key] = Number.parseInt(input.value || "0", 10);
      } else if (["poll_interval_seconds"].includes(key)) {
        cfg[key] = Number.parseFloat(input.value || "0");
      } else if (["request_template", "extra_headers"].includes(key)) {
        cfg[key] = input.value.trim() ? JSON.parse(input.value) : {};
      } else if (["success_statuses", "failure_statuses"].includes(key)) {
        cfg[key] = input.value.split(",").map((v) => v.trim()).filter(Boolean);
      } else {
        cfg[key] = input.value;
      }
    }
    return cfg;
  }

  async function openPanel() {
    ensureStyle();
    const backdrop = document.createElement("div");
    backdrop.className = "rvapi-backdrop";
    const panel = document.createElement("div");
    panel.className = "rvapi-panel";
    panel.innerHTML = `
      <div class="rvapi-head"><div class="rvapi-title"><span class="rvapi-kicker"><span class="rvapi-dot"></span>远程视频接口</span><h2>Remote Video API 配置</h2><p>管理文生视频 / 图生视频 API，保存后刷新节点定义即可更新下拉选项。</p></div><button class="rvapi-close" title="关闭" aria-label="关闭">×</button></div>
      <div class="rvapi-body"><div class="rvapi-list"></div><form class="rvapi-form"></form></div>
    `;
    backdrop.appendChild(panel);
    document.body.appendChild(backdrop);

    const list = panel.querySelector(".rvapi-list");
    const form = panel.querySelector(".rvapi-form");
    const status = document.createElement("div");
    status.className = "rvapi-status";
    panel.querySelector(".rvapi-close").onclick = () => backdrop.remove();
    backdrop.addEventListener("click", (event) => { if (event.target === backdrop) backdrop.remove(); });

    field(form, "name", "配置名称");
    field(form, "base_url", "接口 Base URL");
    field(form, "submit_path", "提交路径");
    field(form, "method", "请求方法", "select");
    field(form, "auth_header", "鉴权 Header");
    field(form, "auth_prefix", "鉴权前缀");
    field(form, "api_key", "API Key");
    field(form, "api_key_env", "API Key 环境变量");
    field(form, "timeout_seconds", "超时时间（秒）", "number");
    const poll = field(form, "poll_enabled", "启用轮询", "checkbox");
    poll.style.width = "18px";
    field(form, "poll_path_template", "轮询路径模板");
    field(form, "poll_interval_seconds", "轮询间隔（秒）", "number");
    field(form, "max_poll_attempts", "最大轮询次数", "number");
    field(form, "test_path", "测试路径");
    field(form, "image_field", "图片字段名");
    field(form, "image_format", "图片格式");
    field(form, "response_video_url_path", "视频 URL JSON 路径");
    field(form, "response_task_id_path", "任务 ID JSON 路径");
    field(form, "response_status_path", "状态 JSON 路径");
    field(form, "success_statuses", "成功状态列表");
    field(form, "failure_statuses", "失败状态列表");
    field(form, "extra_headers", "额外 Header JSON", "textarea", true);
    field(form, "request_template", "请求模板 JSON", "textarea", true);

    const actions = document.createElement("div");
    actions.className = "rvapi-actions";
    const saveBtn = button("保存配置", "rvapi-primary");
    const newBtn = button("新建");
    const testBtn = button("测试连接");
    const deleteBtn = button("删除", "rvapi-danger");
    actions.append(saveBtn, newBtn, testBtn, deleteBtn);
    form.append(actions, status);

    let configs = [];
    let selectedName = "";

    async function refresh(selectName) {
      const data = await api("/configs");
      configs = data.configs || [];
      selectedName = selectName || selectedName || configs[0]?.name || "";
      renderList();
      const selected = configs.find((item) => item.name === selectedName) || emptyConfig();
      setFormValues(form, selected);
    }

    function renderList() {
      list.innerHTML = "";
      const add = button("＋ 新建配置", "rvapi-primary");
      add.style.width = "100%";
      add.onclick = () => setFormValues(form, { ...emptyConfig(), name: nextName() });
      list.appendChild(add);
      configs.forEach((cfg) => {
        const item = button(cfg.name, "rvapi-item" + (cfg.name === selectedName ? " active" : ""));
        item.onclick = () => { selectedName = cfg.name; setFormValues(form, cfg); renderList(); };
        list.appendChild(item);
      });
    }

    saveBtn.onclick = async (event) => {
      event.preventDefault();
      try {
        const cfg = readFormValues(form);
        const original = configs.some((item) => item.name === selectedName) ? `/${encodeURIComponent(selectedName)}` : "";
        const method = original ? "PUT" : "POST";
        const data = await api(`/configs${original}`, { method, body: JSON.stringify(cfg) });
        status.textContent = "已保存。请刷新节点定义以更新配置下拉选项。";
        await refresh(data.config.name);
      } catch (err) {
        status.textContent = `保存失败：${err.message}`;
      }
    };
    newBtn.onclick = (event) => { event.preventDefault(); setFormValues(form, { ...emptyConfig(), name: nextName() }); status.textContent = ""; };
    testBtn.onclick = async (event) => {
      event.preventDefault();
      try {
        const cfg = readFormValues(form);
        const data = await api("/test", { method: "POST", body: JSON.stringify(cfg) });
        status.textContent = `测试${data.ok ? "成功" : "完成"}：HTTP ${data.status}\n${data.body || ""}`;
      } catch (err) {
        status.textContent = `测试失败：${err.message}`;
      }
    };
    deleteBtn.onclick = async (event) => {
      event.preventDefault();
      const name = form.querySelector('[data-key="name"]').value;
      if (!name || !confirm(`删除远程视频配置“${name}”？`)) return;
      try {
        await api(`/configs/${encodeURIComponent(name)}`, { method: "DELETE" });
        status.textContent = "已删除。";
        selectedName = "";
        await refresh();
      } catch (err) {
        status.textContent = `删除失败：${err.message}`;
      }
    };

    function nextName() {
      let i = configs.length + 1;
      while (configs.some((item) => item.name === `config_${i}`)) i += 1;
      return `config_${i}`;
    }

    try {
      await refresh();
    } catch (err) {
      status.textContent = `加载失败：${err.message}`;
      setFormValues(form, emptyConfig());
    }
  }

  function button(text, className = "") {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = text;
    btn.className = className;
    return btn;
  }

  function installEntry() {
    const open = () => openPanel().catch((err) => alert(err.message));
    window.RemoteVideoAPISettings = { open };
    const attach = () => {
      const menu = document.querySelector(".comfy-menu, .comfyui-menu, nav, body");
      if (!menu || document.getElementById("rvapi-settings-button")) return;
      const btn = button("Remote Video API", "rvapi-menu-button");
      btn.id = "rvapi-settings-button";

      btn.onclick = open;
      menu.appendChild(btn);
    };
    attach();
    setTimeout(attach, 1000);
    setTimeout(attach, 3000);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", installEntry, { once: true });
  } else {
    installEntry();
  }
})();
