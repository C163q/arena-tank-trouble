"use strict";

const sourceFiles = {};
const previewLoads = new Map();
const drawer = $("profile");
let team;

function download(name, version) {
  const file = name + "-" + version.id + ".zip";
  const href = $(file)?.textContent ?? "sources/" + file;
  return `<a class="download" href="${href}" download="${file}">下载 ZIP ↓</a>`;
}

function showSubmission(name, profile) {
  const [final, ...history] = profile.versions;
  const [minutes, seconds] = profile.duration.split(":");
  $("bio").innerHTML = `<dl>
    <div><dt>开发日期</dt><dd>${profile.date}</dd></div>
    <div><dt>开发用时</dt><dd>${minutes} 分 ${seconds} 秒</dd></div>
    <div><dt>Harness</dt><dd>${profile.harness}</dd></div>
  </dl>`;
  $("archives").innerHTML = `<div class="submitted">
    <div><b>正式提交 · ${final.id}</b><small>${final.main} · ${(final.bytes/1024).toFixed(1)} KiB</small></div>
    ${download(name, final)}
  </div>
  <p>本机重编译结果与正式参赛库逐字节一致。解压后运行 <code>make</code> 即可构建。</p>
  <details><summary>SHA-256 校验值</summary>
    参赛动态库<code class="hash">${profile.binary}</code>
    正式源码包<code class="hash">${final.sha256}</code>
  </details>`;
  if (name === "Flash1017") {
    $("archives").insertAdjacentHTML("beforeend", "<p>赛后将 DBG 日志的本机路径改为相对路径。vAH 是提交版，后来保存的 vAI、vAJ 未参赛。</p>");
  }
  $("history").innerHTML = `<h3>历史源码 · ${history.length} 份</h3>`;
  if (!history.length) {
    $("history").insertAdjacentHTML("beforeend", "<p>仅留存正式提交的策略源码。</p>");
    return;
  }
  const text = name === "Opus" ? "早期快照搭配最终版头文件和构建脚本，未确认与当时二进制一致。"
      : "仅收录留有源文件的版本。“原库一致”表示重编译后与该版本的动态库逐字节相同。";
  $("history").insertAdjacentHTML("beforeend", `<p>${text}</p>` +
    history.map(v => `<div class="snapshot">
      <b>${v.id}</b><span>${v.matched ? "原库一致" : "通过接入检查"}</span>${download(name, v)}
    </div>`).join(""));
}

function openProfile(button) {
  button.focus({preventScroll:true});
  team = button.dataset.team;
  const row = boards[2][allMaps].find(s => s.name === team);
  const profile = profiles[team];
  $("profileTitle").innerHTML = tank(team) + row.label;
  $("code").open = false;
  $("filename").replaceChildren();
  $("code").hidden = !profile;
  $("source").textContent = "";
  $("history").replaceChildren();
  if (profile) {
    showSubmission(team, profile);
  } else {
    const crate = `arena-${team.toLowerCase()}-bot`;
    $("bio").textContent = "题包内置 Bot，不参与模型开发计时。";
    $("archives").innerHTML = `<a class="download" href="${repository}/tree/${currentTag}/crates/${crate}">查看 ${currentTag} 源码 ↗</a>`;
  }
  drawer.showModal();
  drawer.scrollTop = 0;
}

function loadSource(name) {
  if (sourceFiles[name]) return Promise.resolve();
  if (!previewLoads.has(name)) {
    previewLoads.set(name, new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = `sources/${name}.js`;
      script.onload = resolve;
      script.onerror = reject;
      document.head.append(script);
    }));
  }
  return previewLoads.get(name);
}

$("filename").onchange = () => {
  $("source").textContent = sourceFiles[team][$("filename").value];
  $("source").scrollTo(0, 0);
};
$("code").ontoggle = async () => {
  if (!$("code").open) return;
  const name = team;
  $("filename").replaceChildren();
  $("source").textContent = "正在读取源码…";
  try {
    await loadSource(name);
    if (team !== name) return;
    for (const path of Object.keys(sourceFiles[name])) $("filename").add(new Option(path, path));
    $("filename").value = profiles[name].versions[0].main;
    $("filename").onchange();
  } catch {
    previewLoads.delete(name);
    if (team === name) $("source").textContent = "无法预览源码，可下载 ZIP 查看。";
  }
};
$("rows").onclick = event => {
  const button = event.target.closest("tr")?.querySelector("[data-team]");
  if (button) openProfile(button);
};
$("closeProfile").onclick = () => drawer.close();
drawer.onclick = event => {
  if (event.target === drawer && event.clientX < drawer.getBoundingClientRect().left) drawer.close();
};
