import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import { getPalette, setPalette } from "./cosmetics.js";
import "./styles.css";
import themeUrl from "./theme.css?url";
import { BRAND } from "./brand.js";

document.documentElement.dataset.theme = "dark";
{   // yangi dizayn fayli alohida ulanadi: "Klassik" (birinchi) dizaynda o'chirib qo'yiladi
  const link = document.createElement("link");
  link.id = "theme-css"; link.rel = "stylesheet"; link.href = themeUrl;
  document.head.appendChild(link);
  setPalette(getPalette());
}
document.title = BRAND.name;
document.documentElement.style.setProperty("--brand-word", JSON.stringify(BRAND.word));

createRoot(document.getElementById("root")).render(<App />);
