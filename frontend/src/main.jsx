import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import "./styles.css";
import "./theme.css";
import { BRAND } from "./brand.js";
import { resolveTheme } from "./cosmetics.js";

document.documentElement.dataset.theme = resolveTheme();
window.Telegram?.WebApp?.onEvent?.("themeChanged", () => { if (!localStorage.getItem("kj-theme")) document.documentElement.dataset.theme = resolveTheme(); });   // Telegram mavzusi o'zgarsa, avto rejim ham o'zgaradi
document.title = BRAND.name;
document.documentElement.style.setProperty("--brand-word", JSON.stringify(BRAND.word));

createRoot(document.getElementById("root")).render(<App />);
