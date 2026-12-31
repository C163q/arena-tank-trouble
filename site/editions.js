"use strict";

// Each entry owns its own markup, results, replays and source archives.
const editions = [
  { tag: "contest-kit-v1", title: "题包 v1", date: "2026.12.31" },
];
const currentTag = document.body.dataset.kit;
const repository = "https://github.com/C163q/arena-tank-trouble";
if (!currentTag) {
  location.replace(`kits/${editions[0].tag}/index.html${location.hash}`);
} else {
  const menu = document.getElementById("editions");
  for (const {tag, title, date} of editions) {
    const selected = tag === currentTag;
    const link = document.createElement("a");
    link.textContent = `${title} · ${date}`;
    if (selected) {
      link.setAttribute("aria-current", "page");
      link.textContent += " ✓";
    } else {
      link.href = `../${tag}/index.html`;
    }
    menu.append(link);
  }
  const source = document.createElement("a");
  source.href = repository + "/tree/" + currentTag;
  source.textContent = currentTag + " ↗";
  menu.append(source);
}
