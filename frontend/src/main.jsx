import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import "./styles.css";
import { BRAND } from "./brand.js";

document.title = BRAND.name;
document.documentElement.style.setProperty("--brand-word", JSON.stringify(BRAND.word));

createRoot(document.getElementById("root")).render(<App />);
