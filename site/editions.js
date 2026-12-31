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
    const group = document.createElement("div");
    group.className = "edition";

    const heading = document.createElement(selected ? "span" : "a");
    heading.className = "edition-title";
    if (selected) heading.setAttribute("aria-current", "page");
    else heading.href = `../${tag}/index.html`;
    const stamp = document.createElement("time");
    stamp.dateTime = date.replaceAll(".", "-");
    stamp.textContent = date;
    heading.append(title, stamp);

    const source = document.createElement("a");
    source.className = "edition-source";
    source.href = repository + "/tree/" + tag;
    source.textContent = tag + " ↗";
    group.append(heading, source);
    menu.append(group);
  }
}
