"use strict";

const $ = id => document.getElementById(id);
const colors = {
  Astra: "#52d5a0", Opus: "#ff8762", Helium: "#69aafa", Neon: "#bb93ee",
  Sol: "#fbc34c", Hydrogen: "#5ad5e1", Challenge: "#ed6578", Baseline: "#95a0b4",
  Seed: "#ff99bf", Flash1214: "#6489ef", Flash1017: "#8e9bf5"
};
if (results.tag !== currentTag) throw new Error("题包与榜单版本不一致");
const boards = results.boards;
const allMaps = (1 << results.maps.length) - 1;
let mask = allMaps;
const selected = index => Boolean(mask & (1 << index));
let mode = 2;

// Preserve the page width while the modal owns scrolling. Overlay scrollbars take no space.
function showDialog(dialog) {
  const gap = window.innerWidth - document.documentElement.clientWidth;
  document.documentElement.style.setProperty("--scrollbar-gap", gap + "px");
  dialog.showModal();
}

function tank(color) {
  return `<svg viewBox="0 0 24 16" shape-rendering="crispEdges" aria-hidden="true">
    <path fill="#17203b" d="M2 7h2V2h3V0h7v2h2v2h6V3h2v5h-6v1h2v5h-2v2H2v-2H0V9h2z"/>
    <path fill="${color}" d="M5 3h3V1h5v2h2v4H5zM3 8h14v2H3zM16 5h7v1h-7z"/>
    <path fill="white" opacity=".7" d="M8 1h5v1H8zM5 3h3v1H5zM3 8h8v1H3z"/>
    <path fill="#131c33" d="M10 3h3v2h-3z"/>
    <path fill="#8790a4" d="M2 11h16v3H2z"/>
    <path fill="#242e44" d="M4 12h2v2H4zm5 0h2v2H9zm5 0h2v2h-2z"/>
  </svg>`;
}

function teamLabel(row) {
  const effort = profiles[row.name]?.effort;
  const suffix = effort ? ` <small class="effort" aria-label="推理强度 ${effort}">(${effort})</small>` : "";
  return `${tank(colors[row.name])}<span><span class="team-title">${row.label}</span>${suffix}</span>`;
}

function rankBadge(rank) {
  if (rank > 3) return rank;
  const metal = ["", "#ffd14b", "#c5d5e4", "#ed9a65"][rank];
  return `<svg viewBox="0 0 22 26" class="medal" aria-label="第 ${rank} 名" role="img">
    <path fill="#e86550" stroke="#171f37" stroke-width="1.4" d="M6 15h10l3 10-5-2-3 2-3-2-5 2z"/>
    <path fill="${metal}" stroke="#171f37" stroke-width="1.4" d="M6 1h10v2h3v3h2v9h-2v2h-3v2H6v-2H3v-2H1V6h2V3h3z"/>
    <path d="M4 9V6h2V4h5" fill="none" stroke="#fff" stroke-width="1.6"/>
    <text x="11" y="15" font-size="13" fill="#171f37" font-weight="900" text-anchor="middle">${rank}</text>
  </svg>`;
}

function drawBoard() {
  const rows = boards[mode][mask];
  const maps = results.maps.filter((_, i) => selected(i)).length;
  const finite = rows[0].elo !== null;
  const scale = Math.max(2000, rows[0].elo);
  $("warning").hidden = finite;
  $("warning").textContent = finite ? "" : "所选地图中有选手全胜或全败，无法拟合有限的 Elo。当前按得分率排名。";
  const games = rows.reduce((sum, row) => sum + row.played, 0) / mode;
  const duel = mode === 2;
  const appearances = rows.map(row => row.played);
  $("context").textContent = duel
    ? `${maps} 张地图共 ${games} 局单挑，每队出场 ${Math.min(...appearances)} 至 ${Math.max(...appearances)} 局。`
    : `${maps} 张地图共 ${games} 局混战。${rows.length} 份模型提交的出场数不同，分数仅供本榜参考。`;
  $("rate").textContent = duel ? "得分率" : "获胜率";
  $("legend").textContent = duel
    ? "基准 Bot 固定为 1000 分。得分率按每胜 1 分、每平 0.5 分计算。"
    : "按同场积分两两比较估分，均分为 1500。获胜率按最终存活局数计算。";
  document.querySelectorAll("[data-mode]").forEach(button => {
    button.setAttribute("aria-pressed", Number(button.dataset.mode) === mode);
  });
  document.querySelector("th.record").textContent = duel ? "胜 / 平 / 负" : "获胜局数";
  $("rows").innerHTML = rows.map(s => {
    const record = duel
      ? [s.wins, s.draws, s.losses].join('<span class="slash">/</span>') : s.survived;
    const rate = (duel ? s.wins + s.draws / 2 : s.survived) / s.played;
    const isBot = s.name === "Baseline" || s.name === "Challenge";
    return `<tr class="${isBot ? "bot" : "model"}">
      <td>${rankBadge(s.rank)}</td>
      <td><button class="name" data-team="${s.name}" aria-haspopup="dialog">${teamLabel(s)}</button></td>
      <td class="rating"><div><strong>${finite ? Math.round(s.elo) : "—"}</strong>
        ${finite ? `<span class="track"><i style="width:${100 * s.elo / scale}%"></i></span>` : ""}</div></td>
      <td class="count">${s.played}</td><td class="record">${record}</td>
      <td>${(Math.round(rate * 1000) / 10).toFixed(1)}%</td>
      <td class="average">${(Math.round(s.avg * 1000) / 1000).toFixed(3)}</td>
    </tr>`;
  }).join("");
}

function drawPair() {
  const a = $("left").value, b = $("right").value;
  const games = results.duels.filter(([map, x, y]) => selected(map-1) &&
    ((x === a && y === b) || (x === b && y === a)));
  $("duelCount").hidden = !games.length;
  $("noDuels").hidden = Boolean(games.length);
  document.querySelectorAll("#summary .tally").forEach(el => { el.hidden = !games.length; });
  if (!games.length) {
    $("games").replaceChildren();
    $("duelResult").textContent = `${a} 和 ${b} 尚未交手`;
    return;
  }
  let winsA = 0, winsB = 0;
  $("games").innerHTML = results.maps.map((_, i) => {
    if (!selected(i)) return "";
    const matches = games.filter(([map]) => map === i + 1).sort((x, y) => Number(x[1] !== a) - Number(y[1] !== a));
    const scores = matches.map(([, first, , p, q, w, l]) => {
      // Keep both players on the same side when the spawn positions rotate.
      const [seatA, seatB, pointsA, pointsB, winA, winB] =
        first === a ? [1, 2, p, q, w, l] : [2, 1, q, p, l, w];
      winsA += winA;
      winsB += winB;
      const outcome = winA ? "left" : winB ? "right" : "draw";
      const result = winA ? a + " 获胜" : winB ? b + " 获胜" : "全灭平局";
      const detail = `${a} 在 ${seatA} 号位得 ${pointsA} 分，${b} 在 ${seatB} 号位得 ${pointsB} 分，${result}`;
      return `<div class="bout ${outcome}" role="group" title="${detail}" aria-label="${detail}">
        <span>${seatA} 号位</span>
        <b>${winA ? "胜" : ""}</b>
        <strong>${pointsA}<small>${outcome === "draw" ? "平" : "∶"}</small>${pointsB}</strong>
        <b>${winB ? "胜" : ""}</b>
        <span>${seatB} 号位</span>
      </div>`;
    });
    return `<article>
      <h3><span>${a}</span>地图 ${i+1}<span>${b}</span></h3>
      ${scores.join("")}
    </article>`;
  }).join("");
  const draws = games.length - winsA - winsB;
  $("leftWins").textContent = winsA;
  $("rightWins").textContent = winsB;
  $("draws").textContent = draws;
  $("duelCount").textContent = `${games.length} 局`;
  $("leftWins").parentElement.title = `${a} 获胜 ${winsA} 局`;
  $("rightWins").parentElement.title = `${b} 获胜 ${winsB} 局`;
  $("draws").parentElement.title = `全灭平局 ${draws} 场`;
  $("duelResult").textContent = `${a} ${winsA} 胜，平局 ${draws} 场，${b} ${winsB} 胜`;
}

function updateMaps() {
  const total = results.maps.filter((_, i) => selected(i)).length;
  $("mapLabel").textContent = `地图 ${total} / ${results.maps.length}`;
  $("selection").textContent = total === 1 ? "至少保留一张地图" : `已选 ${total} 张`;
  $("resetMaps").disabled = mask === allMaps;
  document.querySelectorAll("[data-map]").forEach(button => {
    const i = Number(button.dataset.map);
    button.setAttribute("aria-pressed", selected(i));
    button.setAttribute("aria-disabled", selected(i) && total === 1);
  });
  drawBoard();
  drawPair();
}

for (const [i, maze] of results.maps.entries()) {
  const walls = maze.walls.map(([x, y, u, v]) => `M${x} ${y}L${u} ${v}`).join("");
  const button = document.createElement("button");
  button.dataset.map = i;
  button.innerHTML = `<svg aria-hidden="true" viewBox="-.15 -.15 ${maze.width+.3} ${maze.height+.3}">
    <path d="${walls}" stroke="currentColor" stroke-width=".18" stroke-linecap="square"/></svg>图 ${i+1}`;
  button.onclick = () => {
    const next = mask ^ (1 << i);
    if (!next) return;
    mask = next;
    updateMaps();
  };
  $("maps").append(button);
}
$("resetMaps").onclick = () => { mask = allMaps; updateMaps(); };
const limitButton = document.querySelector(".limit button");
if (limitButton) {
  const tip = $("limitTip");
  limitButton.onpointerenter = limitButton.onfocus = () => { tip.hidden = false; };
  limitButton.onclick = () => {
    tip.hidden = false;
    limitButton.focus({preventScroll:true});
  };
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && limitButton.parentElement.matches(":hover, :focus-within")) {
      tip.hidden = true;
    }
  });
}
for (const popup of document.querySelectorAll(".popover")) {
  document.addEventListener("click", event => {
    if (!popup.contains(event.target)) popup.open = false;
  });
  popup.addEventListener("keydown", event => {
    if (event.key === "Escape") {
      popup.open = false;
      popup.querySelector("summary").focus();
    }
  });
}
$("done").onclick = () => { $("mapMenu").open = false; $("mapLabel").focus(); };
document.querySelectorAll("[data-mode]").forEach(button => {
  button.onclick = () => { mode = Number(button.dataset.mode); drawBoard(); };
});
const selectors = [$("left"), $("right")];
selectors.forEach((select, i) => {
  select.insertAdjacentHTML("beforebegin", tank(i === 0 ? "#52d5a0" : "#ff8762"));
  boards[2][allMaps].forEach(s => select.add(new Option(s.name, s.name)));
  select.selectedIndex = i;
  select.onchange = () => {
    if (selectors[1-i].value === select.value) selectors[1-i].value = select.dataset.last;
    drawPair();
    selectors.forEach(s => { s.dataset.last = s.value; });
  };
  select.dataset.last = select.value;
});
$("swap").onclick = () => {
  const [a, b] = selectors;
  [a.value, b.value] = [b.value, a.value];
  a.onchange();
};
updateMaps();
