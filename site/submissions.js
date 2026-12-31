"use strict";

const sourceFiles = {};
const previewLoads = new Map();
const drawer = $("profile");
let team;

function download(name, version) {
  const file = name + "-" + version.id + ".zip";
  const href = $(file)?.textContent ?? "sources/" + file;
  const size = (version.bytes / 1024).toFixed(1);
  return `<div class="package">
    <a class="download" href="${href}" download="${file}" aria-label="下载 ${file}">下载 ZIP ↓</a>
    <small>${size} KiB</small>
  </div>`;
}

function buildStatus(id, matched, description) {
  const label = matched ? "可复现" : "通过接入检查";
  return `<span class="verification">
    <button class="status ${matched ? "verified" : ""}" type="button" aria-describedby="${id}">${label}</button>
    <span role="tooltip" id="${id}">${description}</span>
  </span>`;
}

function historyGroup(name, versions, matched) {
  if (name === "Seed") {
    return `<div class="history-group">
      <h3>中断时的源码 ${buildStatus("checked", false, "原样保留最后一次编辑，可编译并通过接入检查，生成的动态库与参赛库不同。")}</h3>
      <div class="snapshot"><b>未参赛</b>${download(name, versions[0])}</div>
    </div>`;
  }
  const description = matched
    ? "用 GCC 16.2.1 重新编译后，生成的动态库与对应版本的原文件逐字节一致。"
    : name === "Opus"
      ? "早期源码搭配最终版头文件和构建脚本，可编译、可加载，缺少当时的动态库供核对。"
      : "可以编译并由裁判加载，但生成的文件与留存的调试版动态库不同。";
  return `<div class="history-group">
    <h3>历史版本 <span class="quantity">${versions.length}</span>
      ${buildStatus(matched ? "reproduced" : "checked", matched, description)}
    </h3>
    ${versions.map(v => `<div class="snapshot"><b>${v.id}</b>${download(name, v)}</div>`).join("")}
  </div>`;
}

async function copyBuild(event) {
  const button = event.currentTarget;
  const command = $("command");
  try {
    await navigator.clipboard.writeText(command.textContent);
    button.textContent = "已复制";
  } catch {
    // Local files and some browsers may not have clipboard permission.
    if (!command.isConnected) return;
    const selection = window.getSelection();
    selection.selectAllChildren(command);
    button.textContent = "已选中，请手动复制";
  }
  setTimeout(() => { button.textContent = "复制"; }, 2400);
}

function showSubmission(name, profile) {
  const [final, ...history] = profile.versions;
  const [minutes, seconds] = profile.duration.split(":");
  const folder = name + "-" + final.id;
  const restored = name === "Seed" && final.id === "v10";
  $("bio").innerHTML = `<dl>
    <div><dt>开发日期</dt><dd>${profile.date}</dd></div>
    <div><dt>开发用时</dt><dd>${minutes} 分 ${seconds} 秒</dd></div>
    <div><dt>Harness</dt><dd>${profile.harness}</dd></div>
  </dl>`;
  if (restored) {
    $("bio").insertAdjacentHTML("beforeend", "<p>工具调用出错导致会话中断，恢复后同一错误再次出现。组织者提前收卷，采用已编译的 v10。</p>");
  }
  $("code").querySelector("summary").textContent = restored ? "查看 v10 复原源码" : "查看正式提交源码";
  $("archives").innerHTML = `<div class="submitted">
    <div>
      <h3>${restored ? "v10 赛后复原" : "正式提交"} ${buildStatus("verifiedFinal", true, "用 GCC 16.2.1 重新编译这份源码，生成的动态库与实际参赛文件逐字节一致。")}</h3>
      <code>${final.main}</code>
    </div>
    ${download(name, final)}
  </div>
  <div class="build">
    <div>在下载目录运行 <button id="copyBuild" aria-live="polite">复制</button></div>
    <pre><code id="command">unzip ${folder}.zip <span>-d ${folder} &amp;&amp;</span>
make -C ${folder}</code></pre>
  </div>
  <details><summary>SHA-256 校验值</summary>
    参赛动态库<code class="hash">${profile.binary}</code>
    ${restored ? "复原源码包" : "正式源码包"}<code class="hash">${final.sha256}</code>
  </details>`;
  $("copyBuild").onclick = copyBuild;
  if (restored) {
    $("archives").insertAdjacentHTML("beforeend", "<p>最后一次编译后，豆包又加了开火前的视线检查。赛后移除这项改动，重编译结果与参赛库逐字节一致。</p>");
  }
  if (name === "Flash1017") {
    $("archives").insertAdjacentHTML("beforeend", "<p>赛后将 DBG 日志的本机路径改为相对路径。vAH 是提交版，后来保存的 vAI、vAJ 未参赛。</p>");
  }
  $("history").innerHTML = [true, false].map(matched => {
    const group = history.filter(v => v.matched === matched);
    return group.length ? historyGroup(name, group, matched) : "";
  }).join("");
}

function openProfile(button) {
  button.focus({preventScroll:true});
  team = button.dataset.team;
  const row = boards[2][allMaps].find(s => s.name === team);
  const profile = profiles[team];
  $("profileTitle").innerHTML = teamLabel(row);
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
  showDialog(drawer);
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
  if (event.target.matches(".status")) event.target.focus({preventScroll:true});
  if (event.target === drawer && event.clientX < drawer.getBoundingClientRect().left) drawer.close();
};
