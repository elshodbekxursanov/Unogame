// MediaPipe wasm fayllarini public/ ga nusxalaydi (CDN'ga bog'liq bo'lmaslik uchun o'z serverimizdan beriladi)
import { cpSync, mkdirSync } from "node:fs";
mkdirSync("public/mediapipe", { recursive: true });
cpSync("node_modules/@mediapipe/tasks-vision/wasm", "public/mediapipe/wasm", { recursive: true });
