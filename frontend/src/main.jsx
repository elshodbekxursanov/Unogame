import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import { getPalette } from "./cosmetics.js";
import "./styles.css";
import "./theme.css";
import { BRAND } from "./brand.js";

document.documentElement.dataset.theme = "dark";
document.documentElement.dataset.pal = getPalette();
document.title = BRAND.name;
document.documentElement.style.setProperty("--brand-word", JSON.stringify(BRAND.word));

createRoot(document.getElementById("root")).render(<App />);
