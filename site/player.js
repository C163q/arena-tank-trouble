"use strict";

// These short clips end before the first pickup. Positions are in map cells.
{
  const dialog = $("player");
  const ctx = dialog.querySelector("canvas").getContext("2d");
  const seek = $("seek"), play = $("play");
  const palette = ["#52eeba", "#ff796e", "#ffd05c", "#84baff"];
  let clip, frame, previous, animation;

  function draw() {
    const tick = Math.floor(frame), last = clip.frames.length - 1;
    const [tanks, shots] = clip.frames[tick];
    seek.value = tick;
    $("time").textContent = (tick / 60).toFixed(1) + " / " + (last / 60).toFixed(1) + " s";
    ctx.setTransform(78, 0, 0, 78, 12, 8);
    ctx.fillStyle = "#141d38";
    ctx.fillRect(-1, -1, 14, 10);
    ctx.beginPath();
    clip.walls.forEach(([x, y], i) => i % 2 ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
    ctx.lineWidth = .08;
    ctx.lineCap = "square";
    ctx.strokeStyle = "#8292b9";
    ctx.stroke();
    tanks.forEach((tank, i) => {
      if (!tank) return;
      const [x, y, angle] = tank;
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(angle);
      ctx.fillStyle = palette[i];
      ctx.fillRect(-.21, -.17, .42, .34);
      ctx.fillStyle = "#141d3899";
      ctx.fillRect(-.21, -.13, .42, .025);
      ctx.fillRect(-.21, .105, .42, .025);
      ctx.fillRect(-.09, -.08, .18, .16);
      ctx.fillStyle = "white";
      ctx.fillRect(0, -.035, .32, .07);
      ctx.restore();
    });
    for (const [owner, x, y] of shots) {
      ctx.beginPath();
      ctx.arc(x, y, .05, 0, 2 * Math.PI);
      ctx.fillStyle = palette[owner];
      ctx.fill();
    }
    $("score").innerHTML = clip.names.map((name, i) => {
      const status = tick === last ? " " + clip.scores[i] + " 分" : tanks[i] ? "" : " 出局";
      return `<span><i style="background:${palette[i]}"></i>${name}${status}</span>`;
    }).join("");
  }

  function pause() {
    cancelAnimationFrame(animation);
    animation = previous = 0;
    play.textContent = frame === clip.frames.length - 1 ? "重播" : "播放";
  }

  function advance(now) {
    if (previous) frame += (now - previous) * .06 * Number($("speed").value);
    previous = now;
    frame = Math.min(frame, clip.frames.length - 1);
    draw();
    if (frame === clip.frames.length - 1) pause();
    else animation = requestAnimationFrame(advance);
  }

  play.onclick = () => {
    if (animation) return pause();
    if (frame === clip.frames.length - 1) frame = 0;
    play.textContent = "暂停";
    animation = requestAnimationFrame(advance);
  };
  function start() {
    clip = clips[$("clip").selectedIndex];
    frame = 0;
    pause();
    seek.max = clip.frames.length - 1;
    draw();
    play.click();
  }

  clips.forEach((game, i) => {
    const title = ["单挑", "三人局", "四人局"][i];
    $("clip").add(new Option(`${title} · 图 ${game.map}　${game.names.join(" / ")}`, i));
  });
  $("clip").onchange = start;
  $("watch").onclick = () => {
    $("clip").selectedIndex = mode - 2;
    dialog.showModal();
    start();
  };
  $("watch").disabled = false;
  seek.oninput = () => {
    frame = Number(seek.value);
    previous = 0;
    if (!animation) pause();
    draw();
  };
  $("close").onclick = () => dialog.close();
  dialog.onclose = pause;
}
