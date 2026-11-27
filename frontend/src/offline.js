// Brauzer ichida ishlaydigan demo: Python serverning o'rniga (botlar bilan o'ynash).
// Qoidalar backend/uno/engine.py bilan bir xil.
const COLORS = ["R", "Y", "G", "B"];
const ME = "me";
const BOTS = [["b1", "Ali"], ["b2", "Vali"], ["b3", "Sardor"], ["b4", "Bobur"]];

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
    if (this.vulnerable !== pid) throw new GameError("hozir UNO deyish shart emas");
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

// WebSocket'ga o'xshash obyekt: App.jsx uni oddiy serverdek ishlatadi.
const STATS_KEY = "uno-demo-stats";
function loadStats() {
  const base = { games: 0, wins: 0, streak: 0, best_streak: 0, coins: 0, xp: 0 };
  try { return { ...base, ...JSON.parse(localStorage.getItem(STATS_KEY) || "{}") }; } catch { return base; }
}

export class LocalSocket {
  constructor() {
    this.readyState = 0;
    this.onopen = this.onmessage = this.onclose = null;
    this.g = null;
    this.timer = null;
    this.deadline = 0;
    this.total = 0;
    this.recorded = false;
    this.reward = null;
    this.stats = loadStats();
    setTimeout(() => { this.readyState = 1; this.onopen?.(); }, 0);
  }
  close() { this.stop(); this.readyState = 3; }
  stop() { clearTimeout(this.timer); this.timer = null; this.g = null; }
  emit(m) { setTimeout(() => this.onmessage?.({ data: JSON.stringify(m) }), 0); }
  later(fn, ms) { clearTimeout(this.timer); this.timer = setTimeout(fn, ms); }

  send(raw) {
    const m = JSON.parse(raw);
    if (!m.type) { this.emit({ type: "hello", profile: this.profile() }); return; }  // kirish xabari
    try {
      switch (m.type) {
        case "profile": this.emit({ type: "profile", profile: this.profile() }); break;
        case "rooms": this.emit({ type: "rooms", rooms: [] }); break;
        case "rank": this.emit({ type: "rank", rows: [], me: this.profile() }); break;
        case "quick": case "create": case "join": case "rematch": this.newGame(); break;
        case "leave": this.stop(); this.emit({ type: "left" }); break;
        case "play": this.need().play(ME, Number(m.index), m.color, !!m.uno); this.afterMove(); break;
        case "draw": this.need().draw(ME); this.afterMove(); break;
        case "pass": this.need().passTurn(ME); this.afterMove(); break;
        case "uno": this.need().sayUno(ME); this.push(); break;
        case "catch": this.need().catchUno(ME); this.push(); break;
        default: break;
      }
    } catch (e) {
      if (e instanceof GameError) this.emit({ type: "error", message: e.message });
      else throw e;
    }
  }
  need() { if (!this.g) throw new GameError("o'yin boshlanmagan"); return this.g; }
  profile() {
    const st = this.stats;
    return { id: ME, name: "Siz", photo: null, ...st, level: 1 + Math.floor(st.xp / 1000), xp_in: st.xp % 1000, xp_need: 1000, rank: 1 };
  }
  record() {
    const g = this.g;
    if (!g?.winner || this.recorded) return;
    this.recorded = true;
    const st = this.stats;
    const won = g.winner === ME;
    st.games += 1;
    if (won) { st.wins += 1; st.streak += 1; st.best_streak = Math.max(st.best_streak, st.streak); } else st.streak = 0;
    this.reward = { coins: won ? 100 : 20, xp: won ? 120 : 40 };
    st.coins += this.reward.coins;
    st.xp += this.reward.xp;
    try { localStorage.setItem(STATS_KEY, JSON.stringify(st)); } catch { /* xotira yopiq */ }
  }
  newGame() {
    this.stop();
    this.recorded = false;
    this.reward = null;
    this.g = new Game([ME, ...BOTS.map((b) => b[0])]);
    this.push();
    this.schedule();
  }
  push() {
    const g = this.g;
    if (!g) return;
    const running = !g.winner;
    this.record();
    this.emit({
      type: "state", code: "DEMO", host: ME, me: ME, name: "Botlar bilan", size: 5, quick: true, listed: false, started: true,
      players: [{ id: ME, name: "Siz", photo: null }, ...BOTS.map(([id, name]) => ({ id, name, photo: null }))],
      game: g.view(ME),
      reward: g.winner ? this.reward : undefined,
      turn_left: running ? Math.max(0, (this.deadline - Date.now()) / 1000) : 0,
      turn_total: running ? this.total : 0,
    });
  }
  afterMove() { this.push(); this.schedule(); }
  schedule() {
    const g = this.g;
    clearTimeout(this.timer);
    if (!g || g.winner) return;
    if (g.current === ME) {
      this.total = 40;
      this.deadline = Date.now() + 40000;
      this.push();
      this.later(() => { try { g.autoMove(ME); } catch { /* o'yin tugagan */ } this.afterMove(); }, 40000);
    } else {
      const ms = 900 + Math.random() * 700;
      this.total = ms / 1000;
      this.deadline = Date.now() + ms;
      this.push();
      this.later(() => this.botMove(), ms);
    }
  }
  botMove() {
    const g = this.g;
    if (!g || g.winner || g.current === ME) return;
    const pid = g.current;
    if (g.vulnerable === ME && Math.random() < 0.6) {  // botlar sizni ushlab olishi mumkin
      g.catchUno(pid);
      this.push();
      this.later(() => this.botMove(), 700);
      return;
    }
    const hand = g.hands[pid];
    const uno = Math.random() < 0.8;
    if (g.drawn === null && !hand.some((c) => g.playable(c, hand))) {
      g.draw(pid);
      this.push();
      if (g.drawn !== null) this.later(() => { g.autoMove(pid, uno); this.afterMove(); }, 800);
      else this.schedule();
      return;
    }
    g.autoMove(pid, uno);
    this.afterMove();
  }
}
