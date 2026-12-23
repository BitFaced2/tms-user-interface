"use strict";
// Apply the preference before styles load, without depending on the local API.
(() => {
    const key = "tms-theme";
    const system = window.matchMedia("(prefers-color-scheme: dark)");
    let preference = null;
    try {
        preference = localStorage.getItem(key);
    }
    catch { /* Storage may be disabled. */ }
    if (preference !== "light" && preference !== "dark")
        preference = null;
    let current = preference ?? (system.matches ? "dark" : "light");
    function apply() {
        document.documentElement.dataset.theme = current;
        const button = document.getElementById("theme-toggle");
        button?.setAttribute("aria-pressed", String(current === "dark"));
        if (button)
            button.title = `Switch to ${current === "dark" ? "light" : "dark"} theme`;
        const label = document.getElementById("theme-label");
        if (label)
            label.textContent = current === "dark" ? "Dark" : "Light";
        const icon = document.getElementById("theme-icon");
        if (icon)
            icon.textContent = current === "dark" ? "☾" : "☀";
        document.querySelector('meta[name="theme-color"]')?.setAttribute("content", current === "dark" ? "#11161e" : "#f3f5f7");
    }
    apply();
    document.addEventListener("DOMContentLoaded", () => {
        apply();
        document.getElementById("theme-toggle")?.addEventListener("click", () => {
            current = current === "dark" ? "light" : "dark";
            preference = current;
            try {
                localStorage.setItem(key, current);
            }
            catch { /* Keep the selection for this page. */ }
            apply();
        });
    });
    system.addEventListener("change", () => {
        if (!preference) {
            current = system.matches ? "dark" : "light";
            apply();
        }
    });
})();
