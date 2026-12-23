interface Settings { role: "both" | "client" | "server"; dry_run: boolean; [key: string]: string | number | boolean; }
interface Activity { id: number; time: string; message: string; level: string; }
interface UpdateState { current_version: string; phase: string; message: string; available_version: string | null; notes: string; can_install: boolean; }
interface Status { version: string; role: Settings["role"]; dry_run: boolean; running: boolean; stopping: boolean; playout: string; receiver: string; client: string; vmix: string; playback: string | null; requested: string | null; active_input: string | null; active_title: string | null; waiting_for_ad: boolean; last_switch: { input: string; verified: boolean; simulated?: boolean } | null; warnings: Record<string, string>; events: Activity[]; updates: UpdateState; }

const element = <T extends HTMLElement = HTMLElement>(id: string): T => {
  const found = document.getElementById(id);
  if (!found) throw new Error(`Missing interface element: ${id}`);
  return found as T;
};
const text = (id: string, value: string) => { element(id).textContent = value; };
const show = (id: string, visible: boolean) => { element(id).hidden = !visible; };
const disable = (id: string, disabled: boolean) => { element<HTMLButtonElement>(id).disabled = disabled; };
let token = "";
let settings: Settings;
let appStatus: Status | undefined;
let connected = false;
let busy = false;
let dirty = false;
let lastEvent = -1;
let renderedWarnings = "";
let toastTimer: ReturnType<typeof setTimeout>;
let intentionallyClosed = false;
const form = element<HTMLFormElement>("settings-form");
const numericSettings = new Set(["listen_port", "poll_seconds", "delay_seconds", "resend_seconds", "frozen_polls", "connection_timeout", "grace_ms", "end_margin_ms"]);

async function api<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(path, { method: body === undefined ? "GET" : "POST", headers: { "X-TMS-Token": token, "Content-Type": "application/json" }, ...(body === undefined ? {} : { body: JSON.stringify(body) }) });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "The request could not be completed.");
  return result as T;
}

function toast(message: string) {
  clearTimeout(toastTimer);
  text("toast", message);
  show("toast", true);
  toastTimer = setTimeout(() => show("toast", false), 4500);
}

function setDirty(value: boolean) {
  dirty = value;
  show("unsaved-badge", value);
  updateControls();
}

function updateControls() {
  const running = !!appStatus?.running;
  disable("start-button", !connected || busy || dirty);
  disable("stop-button", !connected || busy || !!appStatus?.stopping);
  disable("save-button", !connected || busy || running || !dirty);
  disable("discard-button", !connected || busy || running || !dirty);
  element<HTMLFieldSetElement>("settings-fields").disabled = !connected || running || busy;
  disable("quit-button", !connected || running || busy);
  show("settings-locked", running);
  if (dirty && !running) text("automation-hint", "Save or discard settings before starting.");
  else text("automation-hint", "Output stays unchanged when stopped.");
}

function navigate(view: string) {
  document.querySelectorAll<HTMLElement>(".view").forEach(section => section.hidden = section.id !== `view-${view}`);
  document.querySelectorAll<HTMLButtonElement>("[data-view]").forEach(button => {
    const selected = button.dataset.view === view;
    button.classList.toggle("selected", selected);
    if (selected) button.setAttribute("aria-current", "page"); else button.removeAttribute("aria-current");
  });
  text("breadcrumb", view[0].toUpperCase() + view.slice(1));
  element("main").focus({ preventScroll: true });
}

function roleFields() {
  const role = (form.elements.namedItem("role") as HTMLSelectElement).value;
  show("sender-fields", role !== "server");
  show("receiver-fields", role !== "client");
}

function fillSettings() {
  for (const [name, value] of Object.entries(settings)) {
    const input = form.elements.namedItem(name) as HTMLInputElement | HTMLSelectElement | null;
    if (!input) continue;
    if (input instanceof HTMLInputElement && input.type === "checkbox") input.checked = Boolean(value);
    else input.value = String(value);
  }
  roleFields();
  setDirty(false);
}

function readSettings(): Settings {
  const values = { ...settings };
  for (const name of Object.keys(settings)) {
    const input = form.elements.namedItem(name) as HTMLInputElement | HTMLSelectElement;
    values[name] = input instanceof HTMLInputElement && input.type === "checkbox" ? input.checked : numericSettings.has(name) ? Number(input.value) : input.value.trim();
  }
  return values;
}

function connection(id: string, value: string) {
  const labels: Record<string, string> = { connected: "Connected", unavailable: "Unavailable", inactive: "Not running", checking: "Checking…", waiting: "Waiting for sender", unknown: "Unknown" };
  text(id, labels[value] || value);
  element(id).className = `connection-state ${value}`;
}

function inputName(input: string | null) {
  if (!input) return "—";
  if (input === settings.ads_input) return `Ads · input ${input}`;
  if (input === settings.studio_input) return `Studio · input ${input}`;
  return `Input ${input}`;
}

function render(current: Status) {
  appStatus = current;
  const role = current.role;
  text("role-label", { both: "PlayoutONE + vMix", client: "PlayoutONE sender", server: "vMix receiver" }[role]);
  text("version-label", `Version ${current.version}`);
  text("mode-badge", current.dry_run ? "Test mode" : "Live mode");
  element("mode-badge").className = `badge ${current.dry_run ? "test" : "live"}`;
  show("test-banner", current.dry_run);
  text("automation-label", current.stopping ? "Stopping…" : current.running ? "Running" : "Stopped");
  element("automation-dot").classList.toggle("running", current.running && !current.stopping);
  text("automation-description", current.running ? current.waiting_for_ad ? "Waiting for the current ad to finish before returning to studio." : "Monitoring in the background. You can leave this browser open or close it." : "Ready when you are. Review your settings, then start monitoring.");
  show("start-button", !current.running);
  show("stop-button", current.running);
  const warnings = Object.values(current.warnings);
  const warningSignature = JSON.stringify(warnings);
  if (warningSignature !== renderedWarnings) {
    renderedWarnings = warningSignature;
    element("warning-list").replaceChildren(...warnings.map(message => { const item = document.createElement("li"); item.textContent = message; return item; }));
  }
  show("warning-banner", warnings.length > 0);
  connection("playout-state", role === "server" ? current.client : current.playout);
  text("playout-detail", role === "server" ? "Monitored on the sender computer" : current.playback === "playing" ? "Playback detected" : current.playback === "idle" ? "Player is idle" : current.running ? "Awaiting playback information" : "Waiting to start");
  connection("link-state", role === "server" ? current.client : current.receiver);
  text("link-title", role === "server" ? "PlayoutONE sender" : "Automation link");
  text("link-detail", current.running ? role === "server" ? "Listening for playback signals" : "Sending playback signals to receiver" : "Waiting to start");
  connection("vmix-state", current.vmix);
  text("vmix-detail", current.vmix === "connected" ? role === "client" ? "Connection reported by receiver" : "Web Controller is responding" : current.running ? "Awaiting vMix connection" : "Waiting to start");
  text("output-title", current.active_input ? inputName(current.active_input) : role === "client" ? "See the vMix computer" : "No live reading");
  text("output-detail", current.active_input ? current.active_title || "Current input reported by vMix." : role === "client" ? "This computer monitors PlayoutONE. Output details are available in the receiver’s interface." : current.running ? "The current output has not been verified." : "Start automation to see the current output.");
  text("requested-value", inputName(current.requested));
  text("switch-value", current.waiting_for_ad ? "Waiting for ad to finish" : current.last_switch?.simulated ? "Simulated · no command sent" : current.last_switch?.verified ? "Confirmed by vMix" : current.last_switch ? "Awaiting confirmation" : "No switch requested");
  const newest = current.events[0]?.id ?? 0;
  if (newest !== lastEvent) {
    lastEvent = newest;
    const list = element("activity-list");
    list.replaceChildren(...current.events.slice(0, 50).map(event => {
      const item = document.createElement("li"); item.className = event.level;
      const dot = document.createElement("span"); dot.className = "event-dot"; dot.setAttribute("aria-hidden", "true");
      const content = document.createElement("div"); const message = document.createElement("p"); message.textContent = event.message;
      const time = document.createElement("time"); time.dateTime = event.time; time.textContent = new Date(event.time).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
      content.append(message, time); item.append(dot, content); return item;
    }));
    show("activity-empty", current.events.length === 0);
  }
  text("refreshed-label", "Updated just now");
  renderUpdates(current.updates);
  updateControls();
}

function renderUpdates(update: UpdateState) {
  text("update-current", update.current_version);
  text("update-message", update.message);
  text("update-available", update.available_version ? `Version ${update.available_version} is available.` : "");
  show("update-available", !!update.available_version);
  show("update-dot", !!update.available_version);
  text("release-notes", update.notes);
  show("release-notes-panel", !!update.notes);
  const working = ["checking", "downloading", "installing"].includes(update.phase);
  disable("check-update", !connected || busy || working || update.phase === "unconfigured");
  show("download-update", update.phase === "available");
  disable("download-update", !connected || busy || !update.can_install);
  show("install-update", update.phase === "ready");
  disable("install-update", !connected || busy || !!appStatus?.running || !update.can_install);
  if (!update.can_install && update.phase === "available") text("update-message", "Updates can be installed from the packaged Windows app. This is a development copy.");
}

async function refresh() {
  if (intentionallyClosed) return;
  try {
    if (!token || !connected) {
      const session = await api<{ token: string }>("/api/session");
      token = session.token;
      if (!settings) { settings = await api<Settings>("/api/settings"); fillSettings(); }
    }
    const result = await api<Status>("/api/status");
    connected = true;
    show("offline-banner", false);
    render(result);
  } catch {
    connected = false;
    show("offline-banner", true);
    text("refreshed-label", "Connection lost · last known values");
    updateControls();
  }
}

async function action(operation: () => Promise<void>) {
  busy = true; show("error-banner", false); updateControls();
  try { await operation(); }
  catch (error) { text("error-banner", error instanceof Error ? error.message : "The operation failed."); show("error-banner", true); }
  finally { busy = false; await refresh(); updateControls(); }
}

function confirmAction(title: string, description: string, accept: string): Promise<boolean> {
  const dialog = element<HTMLDialogElement>("confirm-dialog");
  text("confirm-title", title); text("confirm-description", description); text("confirm-accept", accept);
  dialog.returnValue = "cancel";
  return new Promise(resolve => { dialog.addEventListener("close", () => resolve(dialog.returnValue === "accept"), { once: true }); dialog.showModal(); });
}

document.querySelectorAll<HTMLButtonElement>("[data-view]").forEach(button => button.addEventListener("click", () => navigate(button.dataset.view!)));
document.querySelectorAll<HTMLButtonElement>("[data-open-settings]").forEach(button => button.addEventListener("click", () => navigate("settings")));
element("start-button").addEventListener("click", () => action(async () => { await api("/api/start", {}); }));
element("stop-button").addEventListener("click", () => action(async () => { await api("/api/stop", {}); toast("Automation stopped. Output left unchanged."); }));
form.addEventListener("input", () => { setDirty(true); roleFields(); });
form.addEventListener("change", () => { setDirty(true); roleFields(); });
form.addEventListener("submit", event => {
  event.preventDefault();
  action(async () => { const next = readSettings(); await api("/api/settings", next); settings = next; fillSettings(); toast("Settings saved."); });
});
element("discard-button").addEventListener("click", () => { fillSettings(); toast("Unsaved changes discarded."); });
element("show-key").addEventListener("click", () => {
  const input = form.elements.namedItem("connection_key") as HTMLInputElement;
  input.type = input.type === "password" ? "text" : "password";
  text("show-key", input.type === "password" ? "Show" : "Hide");
  element("show-key").setAttribute("aria-pressed", String(input.type === "text"));
});
element("copy-key").addEventListener("click", () => action(async () => { await navigator.clipboard.writeText((form.elements.namedItem("connection_key") as HTMLInputElement).value); toast("Connection key copied."); }));
element("check-update").addEventListener("click", () => action(async () => { await api("/api/updates/check", {}); }));
element("download-update").addEventListener("click", () => action(async () => { await api("/api/updates/download", {}); }));
element("install-update").addEventListener("click", async () => {
  if (await confirmAction("Install the update?", "This will open the Windows installer and close this app. Keep automation stopped on both computers during the update. Reopen the app and review its connections afterward.", "Install update")) {
    action(async () => { await api("/api/updates/install", {}); intentionallyClosed = true; connected = false; show("offline-banner", true); element("offline-banner").textContent = "The installer is opening. Reopen TMS after installation."; });
  }
});
element("quit-button").addEventListener("click", async () => {
  if (await confirmAction("Exit TMS?", "The background app will close. Use the desktop shortcut to open it again.", "Exit application")) {
    action(async () => { await api("/api/quit", {}); intentionallyClosed = true; connected = false; show("offline-banner", true); element("offline-banner").textContent = "TMS has closed. You can close this tab. Use the desktop shortcut to reopen the app."; });
  }
});
element("confirm-cancel").addEventListener("click", () => element<HTMLDialogElement>("confirm-dialog").close("cancel"));
element("confirm-accept").addEventListener("click", () => element<HTMLDialogElement>("confirm-dialog").close("accept"));
window.addEventListener("beforeunload", event => { if (dirty) { event.preventDefault(); event.returnValue = ""; } });
async function poll() { await refresh(); if (!intentionallyClosed) setTimeout(poll, 1500); }
void poll();
