/* TacitCast demonstration: plays the recorded run from data.js.
   Every number and message comes from window.TACITCAST, built by build_site.py. */
(() => {
  "use strict";

  const D = window.TACITCAST;
  // The explicit return links work even in an in-app browser with no page cache.
  const resume = new URLSearchParams(location.search).get("run");
  if (!D) {
    if (resume && /^\d+$/.test(resume)) {
      document.querySelectorAll('a[href="index.html"]').forEach((a) => a.href = `index.html?run=${resume}`);
    }
    return;
  }
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
  const STEP = Object.fromEntries(D.steps.map((s, i) => [s.id, i]));
  const RING = { after: "check", next: "weigh" };
  const TITLES = { after: "After the run", next: "The next bid" };
  const PEOPLE_STEPS = new Set(["listen", "ask"]);
  const FAST = 1300;
  const PACE = 0.7; // Scene animations play at this fraction of their drawn timings.
  const demo = $("#demo");
  const intro = $("#intro");

  const esc = (value) =>
    String(value).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const pct = (p) => `${Math.round(p * 100)}%`;
  const units = (hundredths, sign = true) => {
    const value = hundredths / 100;
    const places = value !== 0 && Math.abs(value) < 0.1 ? 4 : 2;
    const text = Math.abs(value).toFixed(places);
    if (!sign) return text;
    return (value > 0 ? "+" : value < 0 ? "−" : "") + text;
  };
  // The agent is drawn larger than the person, as in the figures (see .icon.agent).
  const icon = (name, cls = "icon") =>
    `<svg class="${cls}${name === "model" ? " agent" : ""}" viewBox="0 0 24 24" aria-hidden="true"><path d="${D.icons[name]}"/></svg>`;
  const person = (key) => D.people[key];
  const avatar = (key) => `<span class="avatar" aria-hidden="true">${esc(person(key).initials)}</span>`;
  const sysAvatar = (name) => `<span class="avatar system" aria-hidden="true">${icon(name)}</span>`;
  const withMark = (text, quote, t) => {
    const safe = esc(text);
    if (!quote) return safe;
    const q = esc(quote);
    const at = safe.indexOf(q);
    if (at < 0) return safe;
    return `${safe.slice(0, at)}<mark data-m="${t}">${q}</mark>${safe.slice(at + q.length)}`;
  };
  const kind = (filing) =>
    filing.amount ? `${esc(filing.kind)} · ${esc(filing.amount)}` : esc(filing.kind);
  const owner = D.directory.owner;
  const rep = person(owner);

  // Only the company scene has timed reveals. The question in the loop
  // stays still while the reader follows the recorded action.
  const scenes = {
    gap(b) {
      const total = b.firm + b.extra;
      const w = (n) => `${((n / total) * 100).toFixed(3)}%`;
      const planner = b.plan.from;
      return {
        scene: `
          <div class="msg" data-t="1">
            <div class="msg-head">${avatar(planner)}<b>${esc(person(planner).name)}</b><span>${esc(person(planner).role)}</span><span class="t">${b.at}</span></div>
            <p class="msg-text">${esc(b.plan.text)}</p>
          </div>
          <div class="panel" data-t="2">
            <p class="panel-title"><b>${esc(b.delivery)} · Juice J01 for shop S01</b> · up to ${b.extra} more</p>
            <div class="stack" aria-hidden="true">
              <span class="firm" style="width:${w(b.firm)}"></span><span class="sched" style="width:${w(b.scheduled - b.firm)}"></span><span class="open" style="width:${w(b.uncovered)}" data-t="3"></span>
            </div>
            <ul class="stack-key">
              <li><span class="k firm"></span>${b.firm} firm</li>
              <li><span class="k sched"></span>${b.scheduled - b.firm} more scheduled</li>
              <li data-t="3"><span class="k open"></span><b>${b.uncovered} not covered</b> if S01 adds ${b.extra}</li>
            </ul>
          </div>`,
        times: [0, 250, 1500, 3000],
      };
    },

    owner(b) {
      const rows = D.directory.stages;
      const scene = `
        <p class="lookup" data-t="1">The loop looks in the company’s directory: which stage reports <code>${esc(b.field)}</code>, and who owns it for the ${esc(b.region)} region?</p>
        <ol class="dir" data-t="1">
          ${rows
            .map(
              (r) => `<li data-stage="${esc(r.stage)}"><span class="stage-name">${esc(r.stage)}</span><span>${esc(person(r.owner).name)}</span><span class="figs">${r.figures.map((f) => `<code>${esc(f)}</code>`).join(", ")}</span></li>`,
            )
            .join("")}
        </ol>`;
      const step = 330;
      const start = 900;
      const actions = rows.map((r, i) => [
        start + i * step,
        (root) => {
          $$("[data-stage]", root).forEach((el) => el.classList.toggle("scan", el.dataset.stage === r.stage));
          if (r.match) $$(`[data-stage="${r.stage}"]`, root).forEach((el) => el.classList.add("hit"));
        },
      ]);
      const end = start + rows.length * step;
      actions.push([
        end,
        (root) => {
          $$("[data-stage]", root).forEach((el) => el.classList.remove("scan"));
          $$(".dir", root).forEach((el) => el.classList.add("done"));
        },
      ]);
      return { scene, times: [0, 180], actions };
    },

    listen(b) {
      const m = b.message;
      const f = m.filing;
      return {
        scene: `
          <div class="msg" data-t="1">
            <div class="msg-head">${avatar(m.from)}<b>${esc(person(m.from).name)}</b><span>${esc(person(m.from).role)}</span><span class="t">${m.received}</span></div>
            <p class="msg-text">${withMark(m.text, f && f.quote, 2)}</p>
          </div>
          <div class="filed" data-t="2">${sysAvatar("model")}<span><b>${esc(rep.first)}’s AI assistant</b> files it: <span class="chip mark">${kind(f)}</span> quoting “${esc(f.quote)}”</span></div>
          <div class="filed" data-t="3">${sysAvatar("record")}<span>The record keeps it, dated ${m.received}. With a lead, the loop takes the chance set with the bid: <b class="num">${pct(b.chance)}</b></span></div>`,
        times: [0, 300, 2300, 3600],
      };
    },

    weigh(b) {
      const values = b.values;
      const low = Math.min(...values.map((v) => v.value));
      const high = Math.max(0, ...values.map((v) => v.value));
      const span = high - low || 1;
      const zero = ((0 - low) / span) * 100;
      const rows = values
        .map((v) => {
          const left = v.value < 0 ? ((v.value - low) / span) * 100 : zero;
          const width = Math.max(Math.abs(v.value / span) * 100, v.value ? 0.8 : 0);
          return `<li class="${v.move === b.move ? "chosen" : ""}" ${v.move === b.move ? 'data-m="3"' : ""}><span>${esc(v.label)}</span><span class="bar-track"><span class="bar-fill" style="left:${left.toFixed(2)}%;width:${width.toFixed(2)}%"></span><span class="zero" style="left:${zero.toFixed(2)}%"></span></span><span class="v">${v.value ? units(v.value) : "0"}</span></li>`;
        })
        .join("");
      return {
        scene: `
          <div class="panel" data-t="1">
            <p class="inputs"><span>Chance <b>${pct(b.chance)}</b></span><span>Trust in ${esc(rep.first)} <b>${pct(b.trust)}</b></span><span>A call costs <b>${units(b.fee + b.attention, false)}</b></span></p>
            <p class="panel-title">What each move is worth against keeping the plan, in units of one case’s sale price</p>
            <ol class="moves" data-t="2">${rows}</ol>
          </div>`,
        times: [0, 250, 1200, 3000],
      };
    },

    ask(b) {
      const replies = b.replies;
      let t = 3;
      const bubbles = replies
        .map((r) => {
          const html = `<div class="bubble out" data-t="${t}">${withMark(r.text, r.filing && r.filing.quote, t + 1)}<small>${r.received}</small></div>`;
          t += 2;
          return html;
        })
        .join("");
      const filings = replies.length
        ? `<div class="filed" data-t="4">${sysAvatar("model")}<span><b>${esc(rep.first)}’s AI assistant</b> files ${replies
            .map(
              (r, i) =>
                `<span data-t="${4 + i * 2}">${r.version?.replaces ? " → " : ""}<span class="chip mark">${kind(r.filing)}</span></span>`,
            )
            .join("")}</span></div>`
        : "";
      const silence = replies.length
        ? ""
        : `<p class="status" data-t="3">No reply by the ${b.deadline} deadline</p>`;
      const times = [0, 250, 1500, 3800, 5000, 6600, 7800];
      const last = replies.length ? 2 + replies.length * 2 : 3;
      times.length = last + 1;
      const actions = [[times[3], (root) => {
        $(".typing", root)?.classList.add("done");
        if (!replies.length) when.textContent = `${b.day} · ${b.deadline}`;
      }]];
      replies.forEach((r, i) => {
        actions.push([times[3 + i * 2], () => { when.textContent = `${b.day} · ${r.received}`; }]);
        const prior = replies.findIndex((a) => a.id === r.version?.replaces);
        if (prior >= 0) {
          actions.push([times[4 + i * 2], (root) => $$(".chip", root)[prior].classList.add("superseded")]);
        }
      });
      return {
        scene: `
          <div class="ask-row">
            <div class="phone" data-t="1" role="group" aria-label="${esc(rep.name)}’s phone">
              <div class="phone-head">${avatar(b.to)}<b>${esc(person(b.to).name)}</b><span>${esc(person(b.to).role)}</span></div>
              <div class="thread">
                <div class="bubble in" data-t="1">${esc(b.question)}<small>TacitCast · ${b.at}</small></div>
                ${replies.length ? `<div class="typing" data-t="2" aria-hidden="true"><i></i><i></i><i></i></div>` : ""}
                ${bubbles}${silence}
              </div>
            </div>
          </div>
          ${filings}`,
        times,
        actions,
      };
    },

    decide(b) {
      const bought = b.cases > b.scheduled;
      const basis = b.basis
        ? `${esc(rep.first)}’s reply at ${b.basis.received}`
        : "the lead alone";
      const late = b.late
        .map(
          (r) => `<div class="msg late" data-t="7"><div class="msg-head">${avatar(r.from)}<b>${esc(person(r.from).name)}</b><span>arrives after the release</span><span class="t">${r.received}</span></div><p class="msg-text">${esc(r.text)}</p></div>`,
        )
        .join("");
      return {
        scene: `
          <div class="panel report" data-t="1">
            <p class="panel-title"><b>Forecast report</b> · ${esc(D.delivery)} · J01 for S01</p>
            <dl>
              <dt data-t="2">Firm</dt><dd data-t="2">${b.firm}</dd>
              <dt data-t="3">Extra if S01 orders</dt><dd data-t="3">${b.extra}</dd>
              <dt data-t="4">Chance it orders</dt><dd data-t="4">${pct(b.chance)}</dd>
              <dt data-t="5" class="total">Expected cases</dt><dd data-t="5" class="total">${b.expected}</dd>
              <dt data-t="6" class="total">Release</dt><dd data-t="6" class="total">${b.cases}</dd>
            </dl>
            <p class="src" data-t="6">${bought ? `${b.scheduled} scheduled + ${b.spare} bought` : `${b.scheduled} scheduled, nothing bought`} · buying pays above ${pct(b.threshold)} · based on ${basis}</p>
          </div>
          ${late}`,
        times: [0, 250, 900, 1600, 2300, 3100, 4100, ...(late ? [5600] : [])],
        actions: late ? [[5600, () => { when.textContent = `${b.day} · ${b.late[0].received}`; }]] : [],
      };
    },

    check(b) {
      const post = b.posting;
      const report = b.report;
      const verdict =
        b.agrees === null
          ? `<p class="filed" data-t="2">No report from ${esc(rep.first)} to check.</p>`
          : `<div class="verdict" data-t="2">
              <div class="side"><small>${esc(rep.first)}’s report, ${report.received}</small>${kind(report.filing)}</div>
              <div class="sign ${b.agrees ? "" : "no"}">${b.agrees ? "agrees" : "disagrees"}</div>
              <div class="side"><small>Order book</small>${post.posted} posted</div>
            </div>`;
      return {
        scene: `
          <div class="msg" data-t="1">
            <div class="msg-head">${sysAvatar("orders")}<b>Order book</b><span>ERP · ${esc(b.day)}</span><span class="t">${b.at}</span></div>
            <p class="msg-text">${esc(post.text)}</p>
          </div>
          ${verdict}
          <div class="trust" data-t="3">Trust in ${esc(rep.first)}’s reports <span class="meter" aria-hidden="true"><span style="transform:scaleX(${b.before})" data-to="${b.after}"></span></span><b>${pct(b.before)}${b.after !== b.before ? ` → ${pct(b.after)}` : ""}</b></div>`,
        times: [0, 250, 1700, 3100],
        actions: [
          [
            3500,
            (root) => {
              $$("[data-to]", root).forEach((el) => (el.style.transform = `scaleX(${el.dataset.to})`));
            },
          ],
        ],
      };
    },

    after(b) {
      return {
        scene: `
          <div class="eval" data-t="1">
            <p class="panel-title"><b>Scored after the run</b> · the loop never sees this</p>
            <div class="rows">
              <span>${esc(b.day)} delivery: demand was <b>${b.demand}</b> cases</span>
              <span>The loop released <b>${b.cases}</b></span>
              <span data-t="2">Against records alone, which reads the same messages but never asks: <b>${units(b.net)}</b></span>
            </div>
            <p class="note" data-t="2">The net counts the call’s cost, in units of one case’s sale price. Nothing here returns to the loop.</p>
          </div>`,
        times: [0, 250, 1800],
      };
    },

    next(b) {
      const reply = b.reply
        ? `<div class="msg" data-t="3"><div class="msg-head">${avatar(owner)}<b>${esc(rep.name)}</b><span>${esc(rep.role)}</span><span class="t">${b.reply.received}</span></div><p class="msg-text">${esc(b.reply.text)}</p></div>`
        : "";
      const fresh = b.without;
      const freshText =
        fresh.move === b.move && fresh.cases === b.cases
          ? `A desk without this history, at ${pct(fresh.accuracy)}, does the same.`
          : `A desk without this history, at ${pct(fresh.accuracy)}, ${fresh.move === "ask" ? "asks and releases" : "keeps"} ${fresh.cases}.`;
      const release = reply ? 4400 : 2900;
      const actions = [[release, () => { when.textContent = `${b.day} · ${b.release_at}`; }]];
      if (reply) actions.push([2900, () => { when.textContent = `${b.day} · ${b.reply.received}`; }]);
      return {
        scene: `
          <div class="panel" data-t="1">
            <p class="panel-title"><b>${esc(b.day)} · a new bid</b></p>
            <p class="inputs"><span>Chance <b>${pct(b.chance)}</b></span><span>Trust in ${esc(rep.first)}, carried over <b>${pct(b.trust)}</b></span></p>
            <p class="next-move" data-t="2">Asking is worth ${b.ask}. The loop ${b.move === "ask" ? "asks" : "does not ask"}. <span data-t="4">Release <b>${b.cases}</b></span></p>
          </div>
          ${reply}
          <div class="eval" data-t="5"><p>${freshText} Demand was ${b.demand}. The loop finished ${units(b.net)} against records alone. <span class="note">Scored after the run. The loop never sees this.</span></p></div>`,
        times: [0, 250, 1500, 2900, release, release + 1400],
        actions,
      };
    },
  };

  const questions = {
    gap: ["document", "How large is the gap?"],
    owner: ["directory", "Who knows the order?"],
    listen: ["model", `What has ${rep.first} already said?`],
    weigh: ["clock", "Is a call worth the cost?"],
    ask: ["phone", "How many cases are firm?"],
    decide: ["document", "Buy more or keep the plan?"],
    check: ["orders", "Does the order match the report?"],
    after: ["record", "How did the buyer fare?"],
    next: ["clock", "Does last week change the order?"],
  };

  // Frames: every beat of every example, in order.
  const frames = [];
  D.examples.forEach((ex, e) => ex.beats.forEach((beat, k) => frames.push({ e, k })));

  const scene = $("#scene");
  const stage = $("#stage");
  const caption = $("#caption");
  const announce = $("#announce");
  const bar = $(".bar");
  const when = $("#when");
  const exampleName = $("#example-name");
  const track = $("#track");
  const ringSvg = $("#ring");
  const stepsList = $("#steps");
  const loopBox = $("#loop");
  const playButton = $("#play");
  const playIcon = $("#play-icon");
  const exampleButtons = $$(".ex");

  let index = 0;
  let playing = false;
  const timers = new Set();
  let progress = null;
  let resumeRing = null;
  let hold = 0;
  let tokenAngle = null;
  let tokenFrame = null;
  let geometry = null;

  // The ring.

  const NS = "http://www.w3.org/2000/svg";
  const ringPath = document.createElementNS(NS, "path");
  ringPath.setAttribute("class", "path");
  const litPath = document.createElementNS(NS, "path");
  litPath.setAttribute("class", "lit");
  const token = document.createElementNS(NS, "circle");
  token.setAttribute("class", "token");
  token.setAttribute("r", "4.5");
  ringSvg.append(ringPath, litPath, token);

  const stepButtons = D.steps.map((s, i) => {
    const li = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.className = `step${PEOPLE_STEPS.has(s.id) ? " people" : ""}`;
    button.dataset.step = s.id;
    button.setAttribute("aria-label", `Step ${i + 1} of ${D.steps.length}: ${s.title}`);
    button.innerHTML = `<span class="n" aria-hidden="true">${i + 1}</span>${esc(s.short)}`;
    button.addEventListener("click", () => jumpToStep(s.id));
    li.append(button);
    stepsList.append(li);
    return button;
  });

  const angleOf = (i) => -Math.PI / 2 + (i * 2 * Math.PI) / D.steps.length;

  function layout() {
    const w = track.clientWidth;
    const h = track.clientHeight;
    if (!w || !h) return;
    const pw = Math.max(...stepButtons.map((b) => b.offsetWidth));
    const ph = Math.max(...stepButtons.map((b) => b.offsetHeight));
    const rx = Math.max(60, w / 2 - pw / 2 - 2);
    const ry = Math.max(50, h / 2 - ph / 2 - 2);
    const cx = w / 2;
    const cy = h / 2;
    geometry = { w, h, cx, cy, rx, ry, pw, ph };
    ringSvg.setAttribute("viewBox", `0 0 ${w} ${h}`);
    ringPath.setAttribute("d", `M ${cx - rx} ${cy} a ${rx} ${ry} 0 1 0 ${2 * rx} 0 a ${rx} ${ry} 0 1 0 ${-2 * rx} 0`);
    stepButtons.forEach((b, i) => {
      const a = angleOf(i);
      b.style.left = `${cx + rx * Math.cos(a)}px`;
      b.style.top = `${cy + ry * Math.sin(a)}px`;
    });
    const top = cy - ry + ph / 2 + 8;
    const bottom = cy + ry * Math.sin(angleOf(3)) - ph / 2 - 8;
    const half = Math.min(rx * Math.cos(angleOf(2)) - pw / 2 - 8, rx * 0.86);
    Object.assign(stage.style, {
      left: `${cx - half}px`,
      width: `${2 * half}px`,
      top: `${top}px`,
      height: `${Math.max(40, bottom - top)}px`,
    });
    const scale = Math.min(1.45, (2 * half) / 240, (bottom - top) / 124);
    stage.style.setProperty("--stage-scale", Math.max(1, scale).toFixed(3));
    if (tokenAngle !== null) drawToken(tokenAngle);
  }

  function point(a) {
    const g = geometry;
    return [g.cx + g.rx * Math.cos(a), g.cy + g.ry * Math.sin(a)];
  }

  function drawToken(a) {
    if (!geometry) return;
    const [x, y] = point(a);
    token.setAttribute("cx", x.toFixed(2));
    token.setAttribute("cy", y.toFixed(2));
    const start = angleOf(0);
    let end = a;
    while (end - start >= 2 * Math.PI) end -= 2 * Math.PI;
    const steps = Math.max(2, Math.ceil(((end - start) / (2 * Math.PI)) * 96));
    let d = "";
    for (let i = 0; i <= steps; i += 1) {
      const [px, py] = point(start + ((end - start) * i) / steps);
      d += `${i ? "L" : "M"} ${px.toFixed(2)} ${py.toFixed(2)} `;
    }
    litPath.setAttribute("d", end > start + 0.001 ? d : "");
  }

  function moveToken(target, instant, done) {
    if (tokenFrame) cancelAnimationFrame(tokenFrame);
    if (tokenAngle === null || instant || reduced.matches) {
      tokenAngle = target;
      drawToken(target);
      done();
      return;
    }
    const from = tokenAngle;
    let to = target;
    while (to < from - 0.0001) to += 2 * Math.PI;
    const duration = Math.min(760, 320 + (to - from) * 160);
    let began, elapsed = 0;
    const ease = (x) => 1 - Math.pow(1 - x, 3);
    const tick = (now) => {
      elapsed = Math.max(elapsed, now - began);
      const x = Math.min(1, elapsed / duration);
      tokenAngle = from + (to - from) * ease(x);
      drawToken(tokenAngle);
      if (x < 1) tokenFrame = requestAnimationFrame(tick);
      else {
        tokenFrame = null;
        resumeRing = null;
        tokenAngle = target;
        done();
      }
    };
    resumeRing = () => {
      began = performance.now() - elapsed;
      tokenFrame = requestAnimationFrame(tick);
    };
    resumeRing();
  }

  // A scene that needs more room than the phone gives it is scaled down to fit.
  // On a large screen it is scaled up to fill its column, never past 1.4.
  function fitScene() {
    const inner = scene.firstElementChild;
    if (!inner) return;
    const room = scene.clientHeight;
    const width = scene.clientWidth;
    if (!room || !width) return;
    const most = Math.min(1.4, Math.max(1, width / 470));
    // Line wraps change at each scale. Find the largest fit rather than
    // alternating between two sizes on opposite sides of a wrap.
    function at(scale) {
      inner.style.width = `${100 / scale}%`;
      return inner.scrollHeight * scale;
    }
    let s = most;
    if (at(most) > room) {
      let high = most;
      s = 0.8;
      for (let i = 0; i < 7; i += 1) {
        const mid = (s + high) / 2;
        if (at(mid) <= room) s = mid;
        else high = mid;
      }
      at(s);
    }
    const free = room - inner.scrollHeight * s;
    scene.classList.toggle("scrollable", free < -1);
    const moves = [];
    if (free > 2) moves.push(`translateY(${(free / 2).toFixed(1)}px)`);
    if (Math.abs(s - 1) >= 0.005) moves.push(`scale(${s.toFixed(3)})`);
    inner.style.transform = moves.join(" ");
  }

  // One owner for every pending action, including the ring's last paint.
  function cancel() {
    for (const t of timers) clearTimeout(t.id);
    timers.clear();
    if (tokenFrame !== null) cancelAnimationFrame(tokenFrame);
    tokenFrame = null;
    resumeRing = null;
    progress?.cancel();
    progress = null;
  }

  function arm(t) {
    t.due = performance.now() + t.ms;
    t.id = setTimeout(() => {
      timers.delete(t);
      t.fn();
    }, t.ms);
  }

  function later(ms, fn) {
    const timer = { ms, fn };
    timers.add(timer);
    arm(timer);
  }

  function setPlaying(value) {
    playing = value;
    playButton.setAttribute("aria-label", value ? "Pause" : "Play");
    playIcon.setAttribute("d", value ? "M9 5v14M15 5v14" : "M8 5l11 7-11 7z");
    demo.classList.toggle("paused", !value);
  }

  function waitForReader() {
    demo.dataset.phase = "hold";
    if (!playing) return;
    if (!reduced.matches && hold !== FAST) {
      progress = $(".reading-progress").animate?.(
        [{ transform: "scaleX(0)" }, { transform: "scaleX(1)" }], hold
      );
    }
    later(hold, () => {
      if (index + 1 < frames.length) show(index + 1, true);
      else {
        setPlaying(false);
        playButton.setAttribute("aria-label", "Replay");
      }
    });
  }

  function readingTime(text, actionTime) {
    // The caption is visible while the scene plays, so the action counts as
    // reading time. Keep each hold short enough that the outcome arrives in
    // about a minute; Pause stops the run for anyone reading the scene closely.
    const words = text.trim().split(/\s+/).length;
    return Math.min(9000, Math.max(4000, 1500 + words * 200 - actionTime));
  }

  function company(ex, beat, title, fast) {
    const plan = scenes[beat.step](beat);
    demo.dataset.phase = "company";
    scene.dataset.step = beat.step;
    scene.scrollTop = 0;
    scene.innerHTML = `<div class="scene-inner">${plan.scene}</div>`;
    when.textContent = `${beat.day} · ${beat.at}`;
    const prefix = `Example ${ex.rank} of ${D.examples.length}`;
    exampleName.innerHTML = `<span class="ex-of">${prefix} · </span>${fast ? `As in example ${ex.rank - 1}` : esc(ex.label)}`;
    caption.innerHTML = `<b>${esc(title)}.</b> ${esc(beat.caption)}`;
    caption.style.visibility = "";
    fitScene();

    const instant = !playing || fast;
    const actions = plan.times.map((t, n) => [t * PACE, (root) => {
      $$(`[data-t="${n}"], [data-m="${n}"]`, root).forEach((el) => el.classList.add("on"));
    }]).concat((plan.actions || []).map(([t, fn]) => [t * PACE, fn])).sort(([a], [b]) => a - b);
    const duration = actions[actions.length - 1][0] + 500;
    demo.classList.toggle("repeat", fast);
    for (const [t, fn] of actions) {
      if (instant) fn(scene);
      else later(t, () => fn(scene));
    }
    const finish = () => {
      caption.style.visibility = "";
      announce.textContent = `Example ${ex.rank} of ${D.examples.length}, ${ex.label}. ${title}. ${beat.caption}`;
      hold = readingTime(caption.textContent, instant ? 0 : duration);
      if (fast) hold = FAST;
      waitForReader();
    };
    if (instant) finish();
    else later(duration, finish);
  }

  function show(i, play = false) {
    cancel();
    index = i;
    const { e, k } = frames[i];
    const ex = D.examples[e];
    const beat = ex.beats[k];
    const fast = play && beat.same;
    const ringStep = RING[beat.step] || beat.step;
    const title = TITLES[beat.step] || D.steps[STEP[beat.step]].title;
    const [symbol, question] = questions[beat.step];
    const instant = !play || fast || reduced.matches;
    setPlaying(play);
    if (!play && index === frames.length - 1) playButton.setAttribute("aria-label", "Replay");
    demo.dataset.phase = "loop";
    demo.classList.toggle("repeat", fast);
    $("#prev").disabled = index === 0;
    $("#next").disabled = index === frames.length - 1;
    exampleButtons.forEach((b, n) => b.setAttribute("aria-pressed", String(n === e)));
    // Keep an entry-local bookmark even if the browser discards this document.
    if (history.state?.beat !== index) {
      try { history.replaceState({ beat: index }, ""); } catch { /* file viewers may forbid history changes */ }
    }
    $$('a[href^="findings.html"]').forEach((a) => a.setAttribute("href", `findings.html?run=${index}`));
    caption.style.visibility = "hidden";
    loopBox.classList.toggle("outside", beat.step === "after");
    stepButtons.forEach((b) => {
      if (b.dataset.step === ringStep && beat.step !== "after") b.setAttribute("aria-current", "step");
      else b.removeAttribute("aria-current");
    });
    stage.innerHTML = `<div class="stage-inner">${icon(symbol)}
      <span class="position">${esc(title)} · ${k + 1}/${ex.beats.length}</span>
      <strong>${esc(question)}</strong></div>`;
    // Leave the previous company scene alone until the cursor has arrived.
    // Wait for the active label to settle even when the cursor does not move.
    moveToken(angleOf(STEP[ringStep]), instant, () => {
      const start = () => company(ex, beat, title, fast);
      if (!play) start();
      else later(fast ? 120 : 320, start);
    });
  }

  function pause() {
    if (!playing) return;
    setPlaying(false);
    const now = performance.now();
    for (const t of timers) {
      clearTimeout(t.id);
      t.ms = Math.max(0, t.due - now);
    }
    if (tokenFrame !== null) cancelAnimationFrame(tokenFrame);
    tokenFrame = null;
    progress?.pause();
  }

  function openRun(i, play, focus = false) {
    intro.hidden = true;
    demo.hidden = false;
    fitBar();
    layout();
    show(i, play);
    if (focus) {
      window.scrollTo(0, 0);
      playButton.focus({ preventScroll: true });
    }
  }

  $("#start").addEventListener("click", () => openRun(0, true, true));
  $("#manual").addEventListener("click", () => openRun(0, false, true));
  playButton.addEventListener("click", () => {
    if (playing) pause();
    else if (timers.size || resumeRing) {
      setPlaying(true);
      for (const t of timers) arm(t);
      resumeRing?.();
      progress?.play();
    } else if (index === frames.length - 1) show(0, true);
    else {
      setPlaying(true);
      waitForReader();
    }
  });

  function jumpToStep(id) {
    const { e } = frames[index];
    show(frames.findIndex((f) => f.e === e && D.examples[e].beats[f.k].step === id));
  }

  demo.addEventListener("focusin", (event) => {
    if (event.target !== playButton && event.target.matches(":focus-visible")) pause();
  });
  $("#prev").addEventListener("click", () => show(index - 1));
  $("#next").addEventListener("click", () => show(index + 1));
  exampleButtons.forEach((b) => b.addEventListener("click", () =>
    show(frames.findIndex((f) => f.e === Number(b.dataset.example)))
  ));
  demo.addEventListener("keydown", (event) => {
    if (event.metaKey || event.altKey || event.ctrlKey) return;
    if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
      event.preventDefault();
      $(event.key === "ArrowRight" ? "#next" : "#prev").click();
    }
  });

  const fitBar = () => document.documentElement.style.setProperty("--bar-h", `${bar.offsetHeight}px`);
  function resize() {
    fitBar();
    if (!demo.hidden) {
      layout();
      fitScene();
    }
  }

  // A hidden tab, a scroll away or a navigation can only pause the run.
  // An observer firing later cannot independently restart it.
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) pause();
    else resize();
  });
  window.addEventListener("pagehide", pause);
  window.addEventListener("pageshow", (event) => {
    if (event.persisted && !demo.hidden) show(index);
    resize();
  });
  if ("IntersectionObserver" in window) {
    new IntersectionObserver((entries) => {
      const last = entries[entries.length - 1];
      if (last.boundingClientRect.height && last.intersectionRatio < 0.2) pause();
    }, { threshold: [0, 0.2] }).observe(demo);
  }
  if ("ResizeObserver" in window) {
    new ResizeObserver(layout).observe(track);
    new ResizeObserver(fitScene).observe(scene);
    new ResizeObserver(fitBar).observe(bar);
  } else window.addEventListener("resize", resize);

  // Scroll to the explanation without adding a history entry, so Back from a
  // page linked there returns to the run where it was left.
  $$('a[href="#about"]').forEach((link) => link.addEventListener("click", (event) => {
    event.preventDefault();
    $("#about").scrollIntoView({ behavior: reduced.matches ? "auto" : "smooth" });
  }));

  const saved = history.state?.beat ?? (resume === null ? -1 : Number(resume));
  if (Number.isInteger(saved) && frames[saved]) openRun(saved, false);
  resize();
  document.fonts?.ready.then(resize);
})();
