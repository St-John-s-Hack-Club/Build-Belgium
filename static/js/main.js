const menuButton = document.querySelector(".menu-toggle");
const nav = document.querySelector(".nav-links");

if (menuButton && nav) {
  menuButton.addEventListener("click", () => {
    const isOpen = nav.classList.toggle("is-open");
    menuButton.setAttribute("aria-expanded", String(isOpen));
    menuButton.textContent = isOpen ? "✕" : "☰";
  });
}
/* ===== Moving ticker ===== */
(function () {
  const ticker = document.querySelector(".ticker");
  const track = ticker && ticker.querySelector(".ticker-track");
  const original = track && track.querySelector(".ticker-group");
  if (!original) return;                       // not on this page, do nothing

  const SPEED = 60;                            // pixels per second (bigger = faster)
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  let groupWidth = 0;                          // width of one group of words
  let offset = 0;                              // how far the band has moved left
  let last = null;                             // time of the previous frame
  let paused = false;
  let frame = null;

  // Make enough copies of the words to always fill the screen
  function build() {
    track.querySelectorAll(".ticker-group[data-clone]").forEach(function (el) { el.remove(); });

    groupWidth = original.getBoundingClientRect().width;
    if (!groupWidth) return;

    const copies = Math.ceil(ticker.clientWidth / groupWidth) + 1;
    for (let i = 0; i < copies; i++) {
      const clone = original.cloneNode(true);
      clone.setAttribute("data-clone", "");
      clone.setAttribute("aria-hidden", "true");   // screen readers read the words once
      track.appendChild(clone);
    }
    offset = offset % groupWidth;
  }

  // Runs about 60 times per second
  function step(now) {
    if (last === null) last = now;
    const dt = Math.min((now - last) / 1000, 0.1);   // seconds since last frame
    last = now;

    if (!paused && groupWidth) {
      offset = (offset + SPEED * dt) % groupWidth;   // back to 0 after one full group = seamless
      track.style.transform = "translate3d(" + (-offset) + "px, 0, 0)";
    }
    frame = requestAnimationFrame(step);
  }

  function start() {
    if (frame === null && !reduceMotion.matches) {
      last = null;
      frame = requestAnimationFrame(step);
    }
  }
  function stop() {
    if (frame !== null) { cancelAnimationFrame(frame); frame = null; }
    track.style.transform = "";
  }

  build();
  start();

  // Measure again once the fonts have loaded (they change the width)
  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(build);
  }

  // Rebuild when the window is resized
  let resizeTimer;
  window.addEventListener("resize", function () {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(build, 150);
  });

  // Pause while the mouse is on it
  ticker.addEventListener("mouseenter", function () { paused = true; });
  ticker.addEventListener("mouseleave", function () { paused = false; });

  // Respect "reduce motion" in the user's system settings
  reduceMotion.addEventListener("change", function () {
    if (reduceMotion.matches) { stop(); } else { start(); }
  });
})();