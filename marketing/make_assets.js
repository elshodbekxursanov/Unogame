// Reklama rasm va videolarini yaratadi (haqiqiy o'yindan olingan ekranlar asosida).
//   cd marketing && node make_assets.js
// Talab: Playwright, ffmpeg, backend uchun Python venv (VENV=/yo'l/venv, standart /tmp/venv).
// Natija: marketing/assets/*.png va reel-1.mp4
const { chromium } = require('playwright');
const { spawn, execSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const OUT = path.join(__dirname, 'assets');
const RAW = path.join(OUT, 'raw');
const VENV = process.env.VENV || '/tmp/venv';
const PORT = 8000;
fs.mkdirSync(RAW, { recursive: true });

// ---------- server (sinov rejimi, tez botlar) ----------
let srv;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let EV = null;   // video yozilayotganda: ovoz effektlari uchun voqealar
const logEv = (kind) => { if (EV) EV.push({ e: Date.now() / 1000, kind }); };
async function startServer() {
  try { execSync('pkill -f "uvicorn app:app"'); } catch {}
  await sleep(1000);
  try { fs.unlinkSync('/tmp/mk-assets.db'); } catch {}
  srv = spawn(`${VENV}/bin/uvicorn`, ['app:app', '--port', String(PORT)], {
    cwd: path.join(ROOT, 'backend'),
    env: { ...process.env, DEV: '1', DB_PATH: '/tmp/mk-assets.db', BOT_DELAY: '0.6,1.0', BACKUP_HOURS: '0', BOT_TOKEN: '' },
    stdio: 'ignore',
  });
  await sleep(3000);
}
const stopServer = () => { try { execSync('pkill -f "uvicorn app:app"'); } catch {} };

// ---------- o'yinda yurish (birinchi mos karta, bo'lmasa olish) ----------
async function myMove(p) {
  const info = (await p.textContent('.info').catch(() => '')) || '';
  if (!info.includes('Sizning') && !info.includes('Tortilgan')) return info;
  const ok = p.locator('.hand .hc .ucard.can');
  if (await ok.count()) {
    await ok.first().click({ timeout: 1500 }).then(() => logEv('card')).catch(() => {});
    if (await p.locator('.picker').count()) await p.locator('.pick').first().click().catch(() => {});
  } else if (info.includes('Tortilgan')) await p.click("text=O'tkazish", { timeout: 1500 }).then(() => logEv('card')).catch(() => {});
  else await p.click('.stack', { timeout: 1500, force: true }).then(() => logEv('card')).catch(() => {});
  if (await p.locator('.catch').count()) await p.click('.catch', { force: true, timeout: 800 }).catch(() => {});
  return info;
}
async function open(browser, id, name, opts = {}) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, ...opts });
  const p = await ctx.newPage();
  await p.goto(`http://localhost:${PORT}/?dev=1&id=${id}&name=${encodeURIComponent(name)}`);
  await p.waitForSelector('.home', { timeout: 10000 });
  return p;
}

// ---------- 1-bosqich: xom ekranlar ----------
async function captureScreens(browser) {
  let p = await open(browser, 101, 'Jasur');
  await p.waitForTimeout(500);
  await p.screenshot({ path: `${RAW}/home.png` });
  await p.click("text=Botlar bilan o'ynash"); await p.waitForSelector('.botrow');
  await p.click('.stepper button >> nth=1'); await p.click('.stepper button >> nth=1');   // 5 ta bot
  await p.waitForTimeout(300);
  await p.screenshot({ path: `${RAW}/bots.png` });
  await p.click('text=Boshlash'); await p.waitForSelector('.hand .hc');
  // hand serni to'ldirish: bir necha yurishdan keyin, navbat bizda bo'lganda
  let moves = 0;
  for (let i = 0; i < 200 && moves < 5; i++) { const info = await myMove(p); if (info.includes('Sizning')) moves++; await p.waitForTimeout(350); }
  for (let i = 0; i < 100; i++) { const info = (await p.textContent('.info')) || ''; if (info.includes('Sizning') && await p.locator('.hand .hc .ucard.can').count() > 1) break; await p.waitForTimeout(300); }
  await p.waitForTimeout(500);
  await p.screenshot({ path: `${RAW}/game.png` });
  await p.close();

  // g'alaba oynasi: 1 bot bilan, yutguncha
  p = await open(browser, 102, 'Dilnoza');
  for (let game = 0; game < 6; game++) {
    await p.click("text=Botlar bilan o'ynash"); await p.waitForSelector('.botrow');
    const minus = p.locator('.stepper button >> nth=0');
    for (let k = 0; k < 6 && (await minus.isEnabled()); k++) await minus.click();   // 1 bot
    await p.click('text=Boshlash'); await p.waitForSelector('.hand .hc');
    for (let i = 0; i < 1500; i++) { if (await p.locator('.win').count()) break; await myMove(p); await p.waitForTimeout(250); }
    await p.waitForSelector('.win');
    if (((await p.textContent('.ribbon')) || '').includes('YUTDINGIZ')) { await p.waitForTimeout(500); await p.screenshot({ path: `${RAW}/win.png` }); break; }
    await p.click('text=Bosh sahifa'); await p.waitForSelector('.home');
  }
  await p.close();
}

// ---------- 2-bosqich: rasmlarni yig'ish (HTML shablon) ----------
const logoSvg = (w) => `<svg viewBox="0 0 300 190" width="${w}" style="display:block;filter:drop-shadow(0 8px 14px rgba(0,0,0,.45))">
  <g transform="translate(150 78)">${[['#d81b10', -24], ['#f7c600', 0], ['#0a63b8', 24]].map(([c, r]) => `<g transform="rotate(${r} 0 44)"><rect x="-34" y="-58" width="68" height="96" rx="9" fill="#fff"/><rect x="-29" y="-53" width="58" height="86" rx="6" fill="${c}"/><circle cx="0" cy="-10" r="19" fill="#fff"/><text x="0" y="-9" text-anchor="middle" dominant-baseline="central" font-size="22" font-weight="900" fill="${c}">★</text></g>`).join('')}</g>
  <text x="150" y="150" text-anchor="middle" font-size="58" font-weight="900" font-family="Inter,Arial Black,Arial" fill="#fff" stroke="#2a0f5e" stroke-width="11" paint-order="stroke" letter-spacing="3">KARTA</text>
  <text x="150" y="181" text-anchor="middle" font-size="26" font-weight="900" font-family="Inter,Arial Black,Arial" fill="#ffd84a" stroke="#2a0f5e" stroke-width="8" paint-order="stroke" letter-spacing="12">JANGI</text></svg>`;

const css = `*{box-sizing:border-box;margin:0;padding:0}body{font-family:Inter,'Segoe UI',Arial,sans-serif;color:#fff}
.bg{position:relative;overflow:hidden;background:radial-gradient(ellipse at 50% 12%,#6a2fc4 0%,#3a1578 38%,#12062b 100%)}
.card{position:absolute;width:150px;height:225px;border-radius:22px;border:8px solid #fff;box-shadow:0 18px 30px rgba(0,0,0,.4);opacity:.9}
.phone{position:absolute;border-radius:70px;border:16px solid #0b0618;background:#0b0618;box-shadow:0 0 0 3px #5b3aa8,0 40px 80px rgba(0,0,0,.65);overflow:hidden}
.phone img{display:block;width:100%}
h1{font-weight:900;line-height:1.14;text-shadow:0 6px 0 rgba(20,5,60,.55)}
.y{color:#ffd84a}.sub{font-weight:600;color:#e9defc}
.cta{position:absolute;left:50%;transform:translateX(-50%);background:linear-gradient(#ffd84a,#f5a300);color:#3a2400;font-weight:900;border-radius:999px;box-shadow:0 10px 0 #a96d00,0 22px 40px rgba(0,0,0,.5);white-space:nowrap}
.chip{display:inline-block;background:rgba(255,255,255,.12);border:3px solid rgba(190,120,255,.6);border-radius:999px;font-weight:800}`;

function deco(items) {
  return items.map(([c, x, y, r]) => `<div class="card" style="left:${x}px;top:${y}px;background:${c};transform:rotate(${r}deg)"></div>`).join('');
}

function page(w, h, body) {
  return `<!doctype html><html><head><meta charset="utf-8"><style>${css} body{width:${w}px;height:${h}px}</style></head><body><div class="bg" style="width:${w}px;height:${h}px">${body}</div></body></html>`;
}

const img = (n) => `file://${RAW}/${n}.png`;
const phone = (n, w, top, left, rot = 0) => `<div class="phone" style="width:${w}px;top:${top}px;left:${left}px;transform:rotate(${rot}deg)"><img src="${img(n)}"></div>`;

// Telefon kengligi: ichki ekran 390x844 (nisbat 2.164) + 2x16px hoshiya
const STORY_HEAD = (headline, sub, cta) => `
    <div style="position:absolute;top:60px;left:0;right:0;display:flex;justify-content:center">${logoSvg(330)}</div>
    <h1 style="position:absolute;top:300px;left:50px;right:50px;text-align:center;font-size:92px">${headline}</h1>
    <p class="sub" style="position:absolute;top:545px;left:0;right:0;text-align:center;font-size:40px">${sub}</p>
    <div class="cta" style="top:640px;font-size:54px;padding:26px 66px">${cta}</div>`;

const DESIGNS = {
  // 1080x1920 story: do'stlar bilan
  'story-1-oyna': () => page(1080, 1920, `${deco([['#d81b10', -40, 900, -18], ['#0a63b8', 940, 840, 16], ['#2a9c3f', 950, 1330, 12]])}
    ${STORY_HEAD("Do'stlaring bilan<br><span class='y'>karta jangi</span> qil!", "Telegram ichida, ilovasiz va bepul", "Havola bio'da 👆")}
    ${phone('game', 520, 800, 280)}`),
  // story: botlarga qarshi
  'story-2-botlar': () => page(1080, 1920, `${deco([['#f7c600', -50, 880, -20], ['#d81b10', 945, 860, 18]])}
    ${STORY_HEAD("Botlarni<br><span class='y'>yuta olasanmi?</span> 🤖", "1 dan 5 tagacha raqib · mashq qil", "O'ynash: havola bio'da 👆")}
    ${phone('bots', 520, 800, 280)}`),
  // story: g'alaba
  'story-3-galaba': () => page(1080, 1920, `${deco([['#2a9c3f', -50, 900, -16], ['#0a63b8', 945, 850, 18], ['#f7c600', 940, 1380, -10]])}
    ${STORY_HEAD("Birinchi bo'l,<br><span class='y'>tanga yig'!</span> 🪙", "Daraja, reyting va do'st taklifi bonusi", "Bepul o'yna 👆")}
    ${phone(fs.existsSync(`${RAW}/win.png`) ? 'win' : 'game', 520, 800, 280)}`),
  // 1080x1350 feed post: telefon chapda, matn o'ngda
  'post-1-1080x1350': () => page(1080, 1350, `${deco([['#d81b10', 760, 1020, -16], ['#0a63b8', 900, 880, 14]])}
    ${phone('game', 470, 340, 50)}
    <div style="position:absolute;top:50px;left:60px">${logoSvg(250)}</div>
    <h1 style="position:absolute;top:80px;left:570px;right:40px;font-size:66px">Telegram'da <span class="y">bepul</span> karta o'yini</h1>
    <div style="position:absolute;top:420px;left:570px;right:40px;display:flex;flex-direction:column;gap:18px;align-items:flex-start">
      <span class="chip" style="font-size:32px;padding:14px 28px">👥 Do'stlar bilan xona</span>
      <span class="chip" style="font-size:32px;padding:14px 28px">🤖 Botlarga qarshi</span>
      <span class="chip" style="font-size:32px;padding:14px 28px">🪙 Daraja va reyting</span></div>
    <div class="cta" style="top:760px;left:570px;transform:none;font-size:42px;padding:24px 44px">Havola bio'da 👆</div>`),
  // 1080x1080 kvadrat
  'post-2-1080x1080': () => page(1080, 1080, `${deco([['#f7c600', 30, 800, -16], ['#2a9c3f', 905, 800, 14], ['#d81b10', 860, 890, 8]])}
    <div style="position:absolute;top:70px;left:0;right:0;display:flex;justify-content:center">${logoSvg(520)}</div>
    <div style="position:absolute;top:470px;left:0;right:0;text-align:center;font-size:62px;font-weight:900;line-height:1.35">✅ Bepul · ilovasiz<br>✅ Do'stlar bilan xona<br>✅ Botlarga qarshi mashq<br>✅ Daraja, tanga, reyting</div>
    <div class="cta" style="bottom:60px;font-size:48px;padding:26px 64px">Havola bio'da 👆</div>`),
  // reel muqovasi
  'reel-cover': () => page(1080, 1920, `${deco([['#d81b10', -40, 760, -18], ['#0a63b8', 930, 700, 16]])}
    <div style="position:absolute;top:180px;left:0;right:0;display:flex;justify-content:center">${logoSvg(620)}</div>
    <h1 style="position:absolute;top:640px;left:50px;right:50px;text-align:center;font-size:118px">Botni yeng!<br><span class="y">Oxirgi karta</span></h1>
    ${phone('game', 560, 1060, 260)}`),
  // YouTube muqovasi (uzun video uchun) 1280x720
  'youtube-thumb-1280x720': () => page(1280, 720, `${deco([['#d81b10', 40, 470, -14], ['#f7c600', 560, 520, 10]])}
    <div style="position:absolute;top:34px;left:48px">${logoSvg(250)}</div>
    <h1 style="position:absolute;top:250px;left:48px;width:700px;font-size:112px;line-height:1.02">BEPUL<br><span class="y">karta o'yini</span></h1>
    <div class="chip" style="position:absolute;left:52px;top:585px;font-size:40px;padding:12px 30px">Telegram ichida · Do'stlar bilan</div>
    ${phone('game', 330, 22, 890, 4)}`),
  // YouTube kanal banneri 2560x1440 (xavfsiz zona: markazdagi 1546x423)
  'youtube-banner-2560x1440': () => page(2560, 1440, `${deco([['#d81b10', 120, 120, -16], ['#0a63b8', 2290, 90, 14], ['#2a9c3f', 150, 1040, 12], ['#f7c600', 2270, 1060, -12]])}
    <div style="position:absolute;top:500px;left:760px">${logoSvg(380)}</div>
    <div style="position:absolute;top:545px;left:1180px;width:640px"><div style="font-size:64px;font-weight:900;line-height:1.1">Telegram'da <span class="y">bepul</span><br>karta o'yini</div><div class="sub" style="font-size:36px;margin-top:14px">Do'stlar bilan yoki botlarga qarshi</div></div>`),
  // bot profil rasmi 640x640 (Telegram doira qiladi: logotip markazda)
  'avatar-640': () => page(640, 640, `<div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;padding-top:20px">${logoSvg(470)}</div>`),
};

async function compose(browser) {
  const ctx = await browser.newContext({ deviceScaleFactor: 1 });
  const p = await ctx.newPage();
  for (const [name, fn] of Object.entries(DESIGNS)) {
    const html = fn();
    const m = html.match(/body\{width:(\d+)px;height:(\d+)px\}/);
    const file = path.join(OUT, `_${name}.html`);
    fs.writeFileSync(file, html);
    await p.setViewportSize({ width: +m[1], height: +m[2] });
    await p.goto('file://' + file);
    await p.waitForTimeout(300);
    const outName = name.replace('ʻ', '').replace('gʻ', 'g');
    await p.screenshot({ path: path.join(OUT, `${outName}.png`) });
    fs.unlinkSync(file);
    console.log('  rasm:', `${outName}.png`);
  }
  await ctx.close();
}

// ---------- 3-bosqich: videolar (har biri: sarlavhalar jadvali + harakatlar) ----------
async function recordClip(browser, name, userId, captions, total, run) {
  // 405x720 CSS piksel x 2.667 = aniq 1080x1920. Playwright'ning o'z video yozuvi kadrni kattalashtirmaydi,
  // shuning uchun to'g'ridan-to'g'ri CDP screencast bilan to'liq o'lchamdagi kadrlar olinadi.
  const ctx = await browser.newContext({ viewport: { width: 405, height: 720 }, deviceScaleFactor: 1080 / 405 });
  const p = await ctx.newPage();
  const cdp = await ctx.newCDPSession(p);
  const fdir = path.join(RAW, 'frames', name);
  fs.rmSync(fdir, { recursive: true, force: true }); fs.mkdirSync(fdir, { recursive: true });
  const frames = [];
  cdp.on('Page.screencastFrame', (f) => {
    const t = f.metadata.timestamp;
    if (!frames.length || t - frames[frames.length - 1].t >= 0.033) {   // eng ko'pi 30 kadr/s
      const file = path.join(fdir, `f${String(frames.length).padStart(6, '0')}.jpg`);
      fs.writeFileSync(file, Buffer.from(f.data, 'base64'));
      frames.push({ t, file });
    }
    cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {});
  });
  EV = [];
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 88, maxWidth: 1080, maxHeight: 1920, everyNthFrame: 1 });
  const t0 = Date.now();
  await p.goto(`http://localhost:${PORT}/?dev=1&id=${userId}&name=Aziz`);
  await p.waitForSelector('.home', { timeout: 10000 });
  await p.evaluate(() => {   // sarlavha: yuqorida, videoning ichida
    const d = document.createElement('div');
    d.id = 'cap';
    d.style.cssText = 'position:fixed;top:6px;left:10px;right:10px;z-index:99999;text-align:center;font:900 19px Inter,Arial;color:#fff;background:rgba(18,6,43,.82);border:2px solid #b97bff;border-radius:14px;padding:8px 10px;text-shadow:0 2px 0 #000;pointer-events:none;white-space:nowrap;overflow:hidden';
    document.body.appendChild(d);
  });
  const now = () => (Date.now() - t0) / 1000;
  let lastCap = null;
  const setCap = async () => {
    const c = [...captions].reverse().find(([sec]) => now() >= sec);
    if (c && c[1] !== lastCap) { lastCap = c[1]; logEv('cap'); await p.evaluate((x) => (document.getElementById('cap').textContent = x), c[1]); }
  };
  const at = async (sec) => { while (now() < sec) { await setCap(); await sleep(100); } };
  await run(p, { at, now, setCap });
  await at(total);
  await cdp.send('Page.stopScreencast');
  await ctx.close();

  // kadrlar -> video (o'zgaruvchan kadr tezligi -> 30 fps)
  const base = frames[0].t;
  const lines = [];
  frames.forEach((f, i) => {
    const d = i + 1 < frames.length ? frames[i + 1].t - f.t : 0.2;
    lines.push(`file '${f.file}'`, `duration ${Math.max(d, 0.001).toFixed(4)}`);
  });
  lines.push(`file '${frames[frames.length - 1].file}'`);
  const list = path.join(fdir, 'list.txt'); fs.writeFileSync(list, lines.join('\n'));
  const silent = path.join(fdir, 'silent.mp4');
  execSync(`ffmpeg -y -loglevel error -f concat -safe 0 -i "${list}" -vf "fps=30,scale=1080:1920:flags=lanczos,format=yuv420p" -c:v libx264 -preset medium -crf 18 -an "${silent}"`);
  const dur = parseFloat(execSync(`ffprobe -v error -show_entries format=duration -of csv=p=0 "${silent}"`).toString());

  // ovoz: musiqa + voqealarga mos effektlar
  const evFile = path.join(fdir, 'events.json');
  fs.writeFileSync(evFile, JSON.stringify(EV.map((x) => ({ t: x.e - base, kind: x.kind }))));
  const wav = path.join(fdir, 'audio.wav');
  execSync(`python3 "${path.join(__dirname, 'make_audio.py')}" "${evFile}" ${dur.toFixed(2)} "${wav}"`);
  const mp4 = path.join(OUT, `${name}.mp4`);
  execSync(`ffmpeg -y -loglevel error -i "${silent}" -i "${wav}" -c:v libx264 -preset medium -crf 18 -movflags +faststart -af "loudnorm=I=-16:TP=-2.5:LRA=11" -c:a aac -b:a 160k -ar 44100 -shortest "${mp4}"`);
  EV = null;
  fs.rmSync(fdir, { recursive: true, force: true });
  console.log('  video:', `${name}.mp4 (${dur.toFixed(1)} s, ${frames.length} kadr, ovoz bilan)`);
}

// o'yinni tugaguncha / vaqt tugaguncha o'ynash (odamning yurishlari)
async function playUntil(p, h, until, ...others) {
  while (h.now() < until) {
    await h.setCap();
    if (await p.locator('.win').count()) { logEv('win'); break; }
    await myMove(p);
    for (const o of others) await myMove(o);
    await sleep(450);
  }
}

const CLIPS = {
  // 1) botlarga qarshi o'yin (1-stsenariy)
  'reel-1': { user: 201, total: 22.5, captions: [
    [0, "Telegram'da bepul karta o'yini 🎴"], [3.2, "Botlarga qarshi mashq qil 🤖"], [6, "Mos rang yoki raqamni tashla"],
    [11, "+2 va +4 bilan hujum qil! ⚔️"], [16, "Oxirgi kartada «OXIRGI!» de"], [20, "Havola bio'da 👆"]],
    run: async (p, h) => {
      await h.at(2.6);
      await p.click("text=Botlar bilan o'ynash"); await p.waitForSelector('.botrow');
      await h.at(5);
      await p.click('.stepper button >> nth=1').catch(() => {});
      await h.at(5.8);
      await p.click('text=Boshlash'); await p.waitForSelector('.hand .hc');
      await playUntil(p, h, 21.5);
    } },
  // 2) "Ilova yo'q, o'rnatish yo'q" (5-stsenariy), qisqa
  'reel-2-ilovasiz': { user: 202, total: 15, captions: [
    [0, "Ilova yuklash shart emas 🙅"], [3, "Telegram ichida ochiladi 🎴"], [6, "Bepul · bir bosish"], [11, "Havola bio'da 👆"]],
    run: async (p, h) => {
      await h.at(2.2);
      await p.click("text=Botlar bilan o'ynash"); await p.waitForSelector('.botrow');
      await h.at(4.2);
      await p.click('text=Boshlash'); await p.waitForSelector('.hand .hc');
      await playUntil(p, h, 14);
    } },
  // 3) "Do'stingni xonaga chaqir" (6-stsenariy): haqiqiy xona, ikkinchi o'yinchi bilan
  'reel-3-xona': { user: 203, total: 28, captions: [
    [0, "Do'stlar bilan o'ynash: 10 soniya 🎴"], [2.4, "1. Xona yarat"], [6.2, "2. Kodni do'stingga yubor"],
    [10, "3. Do'sting kod bilan kiradi"], [14.5, "Birga o'ynang (6 kishigacha)"], [22, "Havola bio'da 👆"]],
    run: async (p, h) => {
      const guest = await open(p.context().browser(), 303, 'Madina');
      await h.at(2.5);
      await p.click("text=Xona yaratish"); await p.waitForSelector('#rname');
      await p.type('#rname', "Do'stlar kechasi", { delay: 70 });
      await h.at(6);
      await p.click('.btn.y.wide'); await p.waitForSelector('.waiting');
      const code = ((await p.textContent('.waiting .code')) || '').trim();
      await h.at(9);
      await guest.click("text=Xonaga kirish"); await guest.waitForSelector('#roomcode');
      await guest.fill('#roomcode', code); await guest.click('.codeRow .pill');   // do'st kod bilan kiradi
      await guest.waitForSelector('.waiting');
      await h.at(12);
      for (let k = 0; k < 2; k++) { await p.click("text=Bot qo'shish").catch(() => {}); await h.at(h.now() + 0.7); }
      await h.at(14);
      await p.click('text=Boshlash'); await p.waitForSelector('.hand .hc');
      await playUntil(p, h, 26, guest);
      await guest.context().close();
    } },
};

async function recordVideos(browser, only) {
  fs.rmSync(path.join(RAW, 'video'), { recursive: true, force: true });
  for (const [name, c] of Object.entries(CLIPS)) {
    if (only && !name.startsWith(only)) continue;
    console.log('  yozilmoqda:', name);
    await recordClip(browser, name, c.user, c.captions, c.total, c.run);
  }
}

(async () => {
  const only = process.argv[2];  // "images", "video" yoki "compose" (xom ekranlar tayyor bo'lsa, faqat yig'ish)
  if (only !== 'compose') await startServer();
  const browser = await chromium.launch();
  try {
    if (only !== 'video') { if (only !== 'compose') { console.log('Ekranlar olinmoqda…'); await captureScreens(browser); } console.log('Rasmlar yig\'ilmoqda…'); await compose(browser); }
    if (only !== 'images' && only !== 'compose') { console.log('Videolar yozilmoqda…'); await recordVideos(browser, process.argv[3]); }
  } finally { await browser.close(); stopServer(); }
  console.log('Tayyor:', OUT);
})().catch((e) => { console.error('XATO', e.message); stopServer(); process.exit(1); });
