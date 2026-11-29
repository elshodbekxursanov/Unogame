// Brauzer ichida ishlaydigan demo: Python serverning o'rniga.
// Qoidalar backend/uno/engine.py bilan bir xil.
const COLORS = ["R", "Y", "G", "B"];

export class GameError extends Error {}

const shuffle = (a) => {
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
};

function buildDeck() {
  const d = [];
  for (const c of COLORS) {
    d.push({ c, v: "0" });
    for (const v of ["1", "2", "3", "4", "5", "6", "7", "8", "9", "skip", "reverse", "+2"]) d.push({ c, v }, { c, v });
  }
  for (let i = 0; i < 4; i++) d.push({ c: "W", v: "wild" }, { c: "W", v: "+4" });
  return d;
}

export class Game {
  constructor(players) {
    this.players = players;
    this.drawPile = shuffle(buildDeck());
    this.hands = {};
    players.forEach((p) => (this.hands[p] = Array.from({ length: 7 }, () => this.take())));
    let top;
    for (;;) {
      top = this.take();
      if (/^\d$/.test(top.v)) break;
      this.drawPile.unshift(top);
    }
    this.discard = [top];
    this.color = top.c;
    this.turn = 0;
    this.direction = 1;
    this.winner = null;
    this.drawn = null;
    this.vulnerable = null;
    this.log = [];
    this.seq = 0;
  }
  get current() { return this.players[this.turn]; }
  get top() { return this.discard[this.discard.length - 1]; }
  _log(o) { this.seq++; this.log.push({ seq: this.seq, ...o }); if (this.log.length > 50) this.log.shift(); }
  take() {
    if (!this.drawPile.length) {
      if (this.discard.length <= 1) throw new GameError("karta qolmadi");
      const keep = this.discard.pop();
      this.drawPile = shuffle(this.discard);
      this.discard = [keep];
    }
    return this.drawPile.pop();
  }
  next(steps = 1) {
    const n = this.players.length;
    return (((this.turn + this.direction * steps) % n) + n) % n;
  }
  playable(card, hand) {
    if (card.c === "W") {
      if (card.v === "+4") {
        hand = hand ?? this.hands[this.current];
        return !hand.some((c) => c.c === this.color);
      }
      return true;
    }
    return card.c === this.color || card.v === this.top.v;
  }
  checkTurn(pid) {
    if (this.winner) throw new GameError("o'yin tugagan");
    if (pid !== this.current) throw new GameError("sizning yuringiz emas");
  }
  drawN(pid, n) {
    const got = [];
    for (let i = 0; i < n; i++) { try { got.push(this.take()); } catch { break; } }
    this.hands[pid].push(...got);
    return got;
  }
  play(pid, index, color = null, uno = false) {
    this.checkTurn(pid);
    const hand = this.hands[pid];
    if (!(index >= 0 && index < hand.length)) throw new GameError("noto'g'ri karta");
    const card = hand[index];
    if (this.drawn !== null && card !== this.drawn) throw new GameError("faqat tortilgan kartani o'ynash mumkin");
    if (!this.playable(card, hand)) {
      if (card.v === "+4") throw new GameError("+4 ni faqat hozirgi rangdagi karta bo'lmaganda o'ynash mumkin");
      throw new GameError("bu kartani o'ynab bo'lmaydi");
    }
    if (card.c === "W" && !COLORS.includes(color)) throw new GameError("rang tanlang");
    this.vulnerable = null;
    hand.splice(index, 1);
    this.discard.push(card);
    this.color = card.c === "W" ? color : card.c;
    this.drawn = null;
    if (!hand.length) { this.winner = pid; this._log({ p: pid, a: "play", card, color: this.color }); return; }
    if (hand.length === 1 && !uno) this.vulnerable = pid;
    const n = this.players.length;
    let extra = {};
    const v = card.v;
    if (v === "reverse") { this.direction *= -1; this.turn = this.next(n === 2 ? 2 : 1); }
    else if (v === "skip") { extra = { victim: this.players[this.next()], n: 0 }; this.turn = this.next(2); }
    else if (v === "+2" || v === "+4") {
      const k = v === "+2" ? 2 : 4;
      const victim = this.players[this.next()];
      this.drawN(victim, k);
      extra = { victim, n: k };
      this.turn = this.next(2);
    } else this.turn = this.next();
    this._log({ p: pid, a: "play", card, color: this.color, ...extra });
  }
  draw(pid) {
    this.checkTurn(pid);
    if (this.drawn !== null) throw new GameError("allaqachon karta oldingiz");
    this.vulnerable = null;
    const got = this.drawN(pid, 1);
    this._log({ p: pid, a: "draw" });
    if (got.length && this.playable(got[0], this.hands[pid])) this.drawn = got[0];
    else this.turn = this.next();
  }
  passTurn(pid) {
    this.checkTurn(pid);
    if (this.drawn === null) throw new GameError("avval karta oling");
    this.vulnerable = null;
    this.drawn = null;
    this.turn = this.next();
  }
  sayUno(pid) {
    if (this.vulnerable !== pid) throw new GameError("hozir buni aytish shart emas");
    this.vulnerable = null;
  }
  catchUno(pid) {
    const v = this.vulnerable;
    if (this.winner || v === null || v === pid) throw new GameError("hozir hech kimni ushlab bo'lmaydi");
    this.drawN(v, 2);
    this.vulnerable = null;
    this._log({ p: v, a: "caught", by: pid });
  }
  bestColor(hand, card) {
    const cnt = {};
    hand.forEach((c) => { if (c.c !== "W" && c !== card) cnt[c.c] = (cnt[c.c] || 0) + 1; });
    const top = Object.entries(cnt).sort((a, b) => b[1] - a[1])[0];
    return top ? top[0] : COLORS[Math.floor(Math.random() * 4)];
  }
  autoMove(pid, uno = true) {
    this.checkTurn(pid);
    const hand = this.hands[pid];
    const pick = () => {
      if (this.drawn !== null) return hand.indexOf(this.drawn);
      const ok = hand.map((c, i) => (this.playable(c, hand) ? i : -1)).filter((i) => i >= 0);
      const plain = ok.filter((i) => hand[i].c !== "W");
      return (plain.length ? plain : ok)[0] ?? null;
    };
    let i = pick();
    if (i === null) {
      this.draw(pid);
      if (this.drawn === null) return;
      i = pick();
    }
    const card = hand[i];
    this.play(pid, i, card.c === "W" ? this.bestColor(hand, card) : null, uno);
  }
  toJSON() {
    return {
      players: this.players, hands: this.hands, drawPile: this.drawPile, discard: this.discard,
      turn: this.turn, direction: this.direction, color: this.color, winner: this.winner,
      drawn: this.drawn === null ? null : this.hands[this.current].indexOf(this.drawn),
      vulnerable: this.vulnerable, log: this.log, seq: this.seq,
    };
  }
  static from(o) {
    const g = Object.create(Game.prototype);
    Object.assign(g, JSON.parse(JSON.stringify(o)));
    g.drawn = o.drawn === null || o.drawn === undefined ? null : g.hands[g.current][o.drawn];
    return g;
  }
  view(pid) {
    const hand = this.hands[pid] || [];
    return {
      hand,
      playable: hand.map((c) => this.playable(c, hand) && (this.drawn === null || c === this.drawn)),
      top: this.top,
      recent: this.discard.slice(-3),
      discard_n: this.discard.length,
      color: this.color,
      turn: this.current,
      direction: this.direction,
      counts: Object.fromEntries(Object.entries(this.hands).map(([p, h]) => [p, h.length])),
      drawn: this.drawn === null ? null : hand.indexOf(this.drawn),
      winner: this.winner,
      draw_left: this.drawPile.length,
      vulnerable: this.vulnerable,
      last: this.log.length ? this.log[this.log.length - 1] : null,
    };
  }
}


const BOT_NAMES = ["Ali", "Vali", "Sardor", "Bobur", "Jasur", "Dilnoza", "Aziz", "Madina", "Otabek", "Zilola", "Sherzod", "Nigora", "Javohir", "Malika", "Doston", "Shahzod", "Gulnora", "Behzod", "Kamola", "Rustam", "Nodira", "Umid", "Sevara", "Anvar", "Lola", "Farrux", "Muhlisa", "Temur", "Dildora", "Akmal", "Sitora", "Islom", "Mohira", "Jahongir", "Barno", "Eldor", "Zarina", "Sanjar", "Shahlo", "Abbos", "Laylo", "Ulug'bek", "Feruza", "Hamid", "Aziza", "Bekzod", "Munisa", "Nodir", "Ra'no", "Oybek"];
const ME = "me";
const NEED_ACCOUNT = "Xonalar uchun hisobingiz bilan kirgan bo'lishingiz kerak";
const code5 = () => Array.from({ length: 5 }, () => "ABCDEFGHJKLMNPQRSTUVWXYZ"[Math.floor(Math.random() * 24)]).join("");

// ---------- Jadval: o'yin + botlar + taymer (xona egasining brauzerida ishlaydi) ----------
export class Table {
  constructor({ ids, bots, onChange, turnSeconds = 40 }) {
    this.bots = bots;
    this.onChange = onChange;
    this.turnSeconds = turnSeconds;
    this.g = new Game(ids);
    this.away = new Set();
    this.timer = null;
    this.deadline = 0;
    this.total = 0;
  }
  stop() { clearTimeout(this.timer); this.timer = null; }
  isBot(id) { return id in this.bots; }
  later(ms, fn) {
    clearTimeout(this.timer);
    this.total = ms / 1000;
    this.deadline = Date.now() + ms;
    this.timer = setTimeout(fn, ms);
  }
  schedule() {
    clearTimeout(this.timer);
    const g = this.g;
    if (g.winner) { this.deadline = this.total = 0; return; }
    const cur = g.current;
    const ms = this.isBot(cur) ? 900 + Math.random() * 700 : this.away.has(cur) ? 2000 : this.turnSeconds * 1000;
    this.later(ms, () => this.fire());
  }
  act(pid, m) {
    const g = this.g;
    switch (m.type) {
      case "play": g.play(pid, Number(m.index), m.color, !!m.uno); break;
      case "draw": g.draw(pid); break;
      case "pass": g.passTurn(pid); break;
      case "uno": g.sayUno(pid); this.onChange(); return;
      case "catch": g.catchUno(pid); this.onChange(); return;
      default: throw new GameError("noma'lum buyruq");
    }
    this.away.delete(pid);
    this.schedule();
    this.onChange();
  }
  leave(pid) { this.away.add(pid); if (this.g.current === pid) this.schedule(); }
  fire() {
    const g = this.g;
    if (!g || g.winner) return;
    const pid = g.current;
    try {
      if (this.isBot(pid)) this.botMove(pid);
      else { this.away.add(pid); g.autoMove(pid); this.schedule(); this.onChange(); }
    } catch (e) { if (!(e instanceof GameError)) throw e; }
  }
  botMove(pid) {
    const g = this.g;
    const human = g.vulnerable && !this.isBot(g.vulnerable);
    if (human && Math.random() < 0.6) {  // botlar oxirgi kartani aytmagan odamni ushlab olishi mumkin
      g.catchUno(pid);
      this.later(700, () => this.fire());
      this.onChange();
      return;
    }
    const hand = g.hands[pid];
    const uno = Math.random() < 0.8;
    if (g.drawn === null && !hand.some((c) => g.playable(c, hand))) {
      g.draw(pid);
      if (g.drawn !== null) this.later(800, () => { g.autoMove(pid, uno); this.schedule(); this.onChange(); });
      else this.schedule();
      this.onChange();
      return;
    }
    g.autoMove(pid, uno);
    this.schedule();
    this.onChange();
  }
}

// ---------- Interfeysga yuboriladigan "state" xabari ----------
function buildState(meta, game, timing, pid, people) {
  const players = meta.players.map((id) => ({
    id,
    name: meta.bots?.[id] ?? people[id]?.name ?? "O'yinchi",
    photo: meta.bots?.[id] ? null : people[id]?.photo ?? null,
    bot: !!meta.bots?.[id],
  }));
  const m = {
    type: "state", code: meta.code, host: meta.hostId, me: pid, name: meta.name, size: meta.size,
    quick: false, listed: meta.listed, canBots: true, players, started: meta.status !== "lobby",
  };
  if (game) {
    const running = !game.winner;
    m.game = game.view(pid);
    m.turn_left = running ? Math.max(0, (timing.deadline - Date.now()) / 1000) : 0;
    m.turn_total = running ? timing.total : 0;
  }
  return m;
}

const STATS_KEY = "uno-demo-stats";
function loadStats() {
  const base = { games: 0, wins: 0, streak: 0, best_streak: 0, coins: 0, xp: 0, bot_games: 0, bot_wins: 0 };
  try { return { ...base, ...JSON.parse(localStorage.getItem(STATS_KEY) || "{}") }; } catch { return base; }
}

// ---------- Server o'rniga: yakka o'yin (botlar bilan) va umumiy xonalar (db orqali) ----------
export class DemoSocket {
  constructor() {
    this.readyState = 0;
    this.onopen = this.onmessage = this.onclose = null;
    this.stats = loadStats();
    this.cur = null;          // {kind: "local" | "net", ...}
    this.recKey = null;
    this.reward = null;
    this.q = Promise.resolve();   // xona egasi yozuvlari ketma-ket
    this.netReady = this.initNet();
    setTimeout(() => { this.readyState = 1; this.onopen?.(); }, 0);
  }
  close() { this.readyState = 3; this.dropCurrent().catch(() => {}); }
  emit(m) { setTimeout(() => this.onmessage?.({ data: JSON.stringify(m) }), 0); }
  err(e) { this.emit({ type: "error", message: e instanceof GameError ? e.message : "Xatolik: " + (e?.message || e?.code || e) }); }

  async initNet() {
    try {
      if (!window.claude?.use) return null;
      const [db, user] = await Promise.all([window.claude.use("db"), window.claude.use("user")]);
      if (!db || !user) return null;
      const uid = await user.id();
      if (!uid) return null;
      this._net = { db, user, uid, me: await user.me() };
      return this._net;
    } catch { return null; }
  }

  profile(net) {
    const st = this.stats;
    return {
      id: net?.uid ?? ME, name: net?.me?.name || "Siz", photo: net?.me?.avatarUrl ?? null, online: !!net, ...st,
      level: 1 + Math.floor(st.xp / 1000), xp_in: st.xp % 1000, xp_need: 1000, rank: 1,
    };
  }
  applyResult(won, vsBots) {
    const st = this.stats;
    let r;
    if (vsBots) {  // botlarga qarshi: kam mukofot, reytingga ta'sir qilmaydi
      st.bot_games += 1;
      if (won) st.bot_wins += 1;
      r = { coins: won ? 40 : 10, xp: won ? 60 : 20 };
    } else {
      st.games += 1;
      if (won) { st.wins += 1; st.streak += 1; st.best_streak = Math.max(st.best_streak, st.streak); } else st.streak = 0;
      r = { coins: won ? 100 : 20, xp: won ? 120 : 40 };
    }
    st.coins += r.coins; st.xp += r.xp;
    try { localStorage.setItem(STATS_KEY, JSON.stringify(st)); } catch { /* xotira yopiq */ }
    return r;
  }

  send(raw) {
    const m = JSON.parse(raw);
    this.handle(m).catch((e) => this.err(e));
  }

  async handle(m) {
    if (!m.type) { const net = await this.netReady; this.emit({ type: "hello", profile: this.profile(net) }); return; }
    const net = await this.netReady;
    const c = this.cur;
    switch (m.type) {
      case "profile": this.emit({ type: "profile", profile: this.profile(net) }); return;
      case "rank": this.emit({ type: "rank", rows: [], me: this.profile(net) }); return;
      case "quick": case "solo": await this.dropCurrent(); this.startLocal(Number(m.bots) || 3); return;
      case "rooms": await this.listRooms(net); return;
      case "create": await this.createRoom(net, m); return;
      case "join": await this.joinRoom(net, String(m.code || "")); return;
      case "leave": await this.dropCurrent(); this.emit({ type: "left" }); return;
      default: break;
    }
    if (!c) throw new GameError("avval xonaga kiring");
    if (c.kind === "local") return this.localAction(m);
    return c.host ? this.hostAction({ ...m, uid: c.uid }) : this.remoteAction(net, m);
  }

  // ----- yakka o'yin (botlar bilan, bazasiz) -----
  startLocal(n = 3) {
    n = Math.max(1, Math.min(5, n));
    const bots = Object.fromEntries([...BOT_NAMES].sort(() => Math.random() - 0.5).slice(0, n).map((name, i) => [`b${i + 1}`, name]));
    const meta = { code: "DEMO", name: "Klassik", size: n + 1, listed: false, hostId: ME, status: "playing", players: [ME, ...Object.keys(bots)], bots, gameId: Date.now() };
    const table = new Table({ ids: meta.players, bots, onChange: () => this.render() });
    this.cur = { kind: "local", uid: ME, host: true, meta, table, tok: 0, nBots: n };
    table.schedule();
    this.render();
  }
  localAction(m) {
    const c = this.cur;
    if (m.type === "rematch") { const n = c.nBots; this.dropCurrent().then(() => this.startLocal(n)); return; }
    c.table.act(ME, m);
  }

  // ----- chiqarish -----
  async people(ids) {
    const c = this.cur;
    if (c.kind === "local") return { [ME]: { name: "Siz", photo: null } };
    const net = await this.netReady;
    const ps = await net.user.profiles(ids);
    return Object.fromEntries(ids.map((id) => [id, { name: ps[id]?.name || "", photo: ps[id]?.avatarUrl || null }]));
  }
  async render() {
    const c = this.cur;
    if (!c?.meta) return;
    const tok = ++c.tok;
    const meta = c.meta;
    let game = null, timing = null;
    if (meta.status !== "lobby") {
      if (c.table) { game = c.table.g; timing = c.table; }
      else if (c.st && c.st.gameId === meta.gameId) { game = Game.from(c.st.g); timing = c.st; }
      else return;  // o'yin holati hali kelmadi
    }
    let people = {};
    try { people = await this.people(meta.players.filter((id) => !meta.bots?.[id])); } catch { /* ismsiz davom etadi */ }
    if (c.tok !== tok || this.cur !== c) return;
    const msg = buildState(meta, game, timing, c.uid, people);
    if (game?.winner) {
      const key = `${meta.code}:${meta.gameId}`;
      if (this.recKey !== key) { this.recKey = key; this.reward = this.applyResult(game.winner === c.uid, Object.keys(meta.bots || {}).length > 0); }
      msg.reward = this.reward;
    }
    this.emit(msg);
  }

  // ----- ochiq xonalar ro'yxati -----
  async listRooms(net) {
    if (!net) { this.emit({ type: "rooms", rooms: [] }); return; }
    const snap = await net.db.collection("rooms").where("listed", "==", true).where("status", "==", "lobby").limit(50).get();
    const fresh = snap.docs.map((d) => d.data()).filter((r) => Date.now() - r.ts < 20 * 60 * 1000 && r.players.length < r.size);
    const ids = [...new Set(fresh.flatMap((r) => r.players.filter((id) => !r.bots?.[id]).slice(0, 4)))];
    const ps = ids.length ? await net.user.profiles(ids) : {};
    const rooms = fresh.map((r) => ({
      code: r.code, name: r.name, count: r.players.length, size: r.size, quick: false, host: "",
      players: r.players.slice(0, 4).map((id) => ({ id, name: r.bots?.[id] ?? (ps[id]?.name || "O'yinchi"), photo: r.bots?.[id] ? null : ps[id]?.avatarUrl || null })),
    })).sort((a, b) => b.count - a.count);
    this.emit({ type: "rooms", rooms });
  }

  // ----- xona yaratish (xona egasi = "server") -----
  async createRoom(net, m) {
    if (!net) throw new GameError(NEED_ACCOUNT);
    await this.dropCurrent();
    const { db, uid } = net;
    let code = code5();
    for (let i = 0; i < 5 && (await db.doc(`rooms/${code}`).get()).exists; i++) code = code5();
    const size = Math.max(2, Math.min(8, Number(m.size) || 4));
    const name = String(m.name || "").trim().slice(0, 24) || `${net.me.name || "Mening"} xonasi`;
    const meta = { code, name, size, listed: !!m.listed, hostId: uid, status: "lobby", players: [uid], bots: {}, gameId: 0, ts: Date.now() };
    await db.doc(`rooms/${code}`).set(meta);
    const c = this.cur = { kind: "net", host: true, uid, code, meta, table: null, tok: 0, done: new Set(), unsubs: [] };
    // boshqa o'yinchilarning amallarini tinglaymiz
    c.unsubs.push(db.collection(`rooms/${code}/actions`).orderBy("ts").onSnapshot((snap) => {
      const added = snap.docChanges().filter((ch) => ch.type === "added").map((ch) => ch.doc).sort((a, b) => a.data().ts - b.data().ts);
      for (const d of added) {
        if (c.done.has(d.id)) continue;
        c.done.add(d.id);
        this.hostAction(d.data()).catch(() => {});
        db.doc(`rooms/${code}/actions/${d.id}`).delete().catch(() => {});
      }
    }, () => {}));
    this.render();
  }

  hostPublish({ meta = false, state = false }) {
    const c = this.cur, db = this._net.db;
    const base = `rooms/${c.code}`;
    this.q = this.q.then(async () => {
      if (this.cur !== c) return;
      if (meta) await db.doc(base).set(c.meta);
      if (state && c.table) await db.doc(`${base}/game/state`).set({ gameId: c.meta.gameId, g: c.table.g.toJSON(), deadline: c.table.deadline, total: c.table.total });
    }).catch(() => {});
  }
  hostChanged() {
    const c = this.cur;
    let metaChanged = false;
    if (c.table.g.winner && c.meta.status !== "over") { c.meta.status = "over"; metaChanged = true; }
    this.hostPublish({ meta: metaChanged, state: true });
    this.render();
  }
  hostStart() {
    const c = this.cur, meta = c.meta;
    meta.status = "playing";
    meta.gameId += 1;
    meta.ts = Date.now();
    c.table?.stop();
    c.table = new Table({ ids: [...meta.players], bots: meta.bots, onChange: () => this.hostChanged() });
    c.table.schedule();
    this.hostPublish({ meta: true, state: true });
    this.render();
  }

  async hostAction(a) {
    const c = this.cur;
    if (!c || !c.host) return;
    const meta = c.meta, uid = a.uid;
    try {
      switch (a.type) {
        case "join":
          if (!meta.players.includes(uid)) {
            if (meta.status !== "lobby") throw new GameError("o'yin boshlangan");
            if (meta.players.length >= meta.size) throw new GameError("xona to'la");
            meta.players.push(uid);
            meta.ts = Date.now();
            this.hostPublish({ meta: true });
            this.render();
          }
          break;
        case "leave":
          if (meta.status === "lobby") { meta.players = meta.players.filter((p) => p !== uid); this.hostPublish({ meta: true }); this.render(); }
          else c.table?.leave(uid);
          break;
        case "start":
          if (uid !== meta.hostId) throw new GameError("faqat xona egasi boshlaydi");
          if (meta.status !== "lobby") throw new GameError("o'yin allaqachon boshlangan");
          if (meta.players.length < 2) throw new GameError("kamida 2 o'yinchi kerak");
          this.hostStart();
          break;
        case "addbot": {
          if (uid !== meta.hostId || meta.status !== "lobby") throw new GameError("bot qo'shib bo'lmaydi");
          if (meta.players.length >= meta.size) throw new GameError("xona to'la");
          const used = new Set(Object.values(meta.bots));
          const free = BOT_NAMES.filter((n) => !used.has(n));
          const name = free.length ? free[Math.floor(Math.random() * free.length)] : `Bot ${used.size + 1}`;
          const id = `bot-${Date.now().toString(36)}`;
          meta.bots[id] = name;
          meta.players.push(id);
          this.hostPublish({ meta: true });
          this.render();
          break;
        }
        case "rematch":
          if (uid !== meta.hostId) throw new GameError("faqat xona egasi boshlaydi");
          if (meta.status !== "over") throw new GameError("o'yin tugamagan");
          this.hostStart();
          break;
        default:
          if (!c.table) throw new GameError("o'yin boshlanmagan");
          c.table.act(uid, a);
      }
    } catch (e) {
      if (!(e instanceof GameError)) throw e;
      if (uid === c.uid) this.err(e);
      else this._net?.db.doc(`rooms/${c.code}/replies/${uid}`).set({ msg: e.message, n: Date.now() }).catch(() => {});
    }
  }

  // ----- xonaga kirish (kod yoki ro'yxatdan) -----
  async joinRoom(net, codeIn) {
    if (!net) throw new GameError(NEED_ACCOUNT);
    const code = codeIn.trim().toUpperCase();
    const { db, uid } = net;
    const snap = await db.doc(`rooms/${code}`).get();
    if (!snap.exists) throw new GameError("xona topilmadi");
    const meta = snap.data();
    if (!meta.players.includes(uid)) {
      if (meta.status !== "lobby") throw new GameError("o'yin boshlangan");
      if (meta.players.length >= meta.size) throw new GameError("xona to'la");
    }
    if (meta.hostId === uid) {  // sahifa yangilangan: egasi qaytib o'yinni davom ettira olmaydi
      await this.closeRemote(db, meta);
      throw new GameError("Xona egasi sifatida sahifa yangilandi, xona yopildi. Yangisini yarating");
    }
    await this.dropCurrent();
    const base = `rooms/${code}`;
    const c = this.cur = { kind: "net", host: false, uid, code, meta, st: null, tok: 0, unsubs: [], seq: 0, joinedAt: Date.now() };
    c.unsubs.push(db.doc(base).onSnapshot((s) => {
      if (this.cur !== c) return;
      if (!s.exists) { this.cur = null; this.cleanup(c); this.emit({ type: "left" }); this.emit({ type: "error", message: "Xona yopildi" }); return; }
      c.meta = s.data();
      this.render();
    }, () => {}));
    c.unsubs.push(db.doc(`${base}/game/state`).onSnapshot((s) => { if (this.cur === c && s.exists) { c.st = s.data(); this.render(); } }, () => {}));
    c.unsubs.push(db.doc(`${base}/replies/${uid}`).onSnapshot((s) => {
      if (this.cur !== c || !s.exists) return;
      const r = s.data();
      if (r.n >= c.joinedAt) { this.emit({ type: "error", message: r.msg }); if (!c.meta.players.includes(uid)) { this.cur = null; this.cleanup(c); this.emit({ type: "left" }); } }
    }, () => {}));
    await this.remoteAction(net, { type: "join" });
    // egasi javob bermasa
    setTimeout(() => {
      if (this.cur === c && !c.meta.players.includes(uid)) { this.cur = null; this.cleanup(c); this.emit({ type: "left" }); this.emit({ type: "error", message: "Xona egasi javob bermadi" }); }
    }, 8000);
  }
  async remoteAction(net, m) {
    const c = this.cur;
    c.seq += 1;
    await net.db.doc(`rooms/${c.code}/actions/${c.uid}-${Date.now().toString(36)}-${c.seq}`).set({ ...m, uid: c.uid, ts: Date.now() });
  }

  // ----- chiqish va tozalash -----
  cleanup(c) { c.unsubs?.forEach((u) => { try { u(); } catch { /* allaqachon yopilgan */ } }); c.table?.stop(); }
  async closeRemote(db, meta) {
    const base = `rooms/${meta.code}`;
    await Promise.allSettled([db.doc(base).delete(), db.doc(`${base}/game/state`).delete(), ...meta.players.map((id) => db.doc(`${base}/replies/${id}`).delete())]);
  }
  async dropCurrent() {
    const c = this.cur;
    if (!c) return;
    this.cur = null;
    this.cleanup(c);
    if (c.kind !== "net") return;
    const net = await this.netReady;
    if (c.host) await this.closeRemote(net.db, c.meta);
    else await net.db.doc(`rooms/${c.code}/actions/${c.uid}-leave-${Date.now().toString(36)}`).set({ type: "leave", uid: c.uid, ts: Date.now() }).catch(() => {});
  }
}
