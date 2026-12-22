"use strict";

// The on-page clock for timed builds. Time comes from Date.now, not from counting
// ticks, because browsers slow timers down in a background tab.

function formatBuildClock(seconds) {
  const whole = Math.ceil(Math.abs(seconds));
  const minutes = String(Math.floor(whole / 60)).padStart(2, "0");
  const rest = String(whole % 60).padStart(2, "0");
  return `${seconds < 0 && whole > 0 ? "+" : ""}${minutes}:${rest}`;
}

/** The index of the stage you should be in, or -1 when the time is over. */
function currentBuildStage(endMinutes, elapsedSeconds) {
  return endMinutes.findIndex((minutes) => elapsedSeconds < minutes * 60);
}

function setUpBuildTimer(root) {
  const total = Number(root.dataset.minutes) * 60;
  const stages = [...root.querySelectorAll("[data-until]")];
  const ends = stages.map((stage) => Number(stage.dataset.until));
  const clock = root.querySelector("[data-timer-clock]");
  const status = root.querySelector("[data-timer-status]");
  const toggle = root.querySelector("[data-timer-toggle]");
  const reset = root.querySelector("[data-timer-reset]");
  let banked = 0;
  let startedAt = null;
  let interval = null;
  let announced = null;

  const elapsed = () => banked + (startedAt === null ? 0 : (Date.now() - startedAt) / 1000);

  function render() {
    const seconds = elapsed();
    const active = seconds > 0 || startedAt !== null;
    const stage = active ? currentBuildStage(ends, seconds) : null;
    clock.textContent = formatBuildClock(total - seconds);
    clock.classList.toggle("ir-timer-running", startedAt !== null);
    clock.classList.toggle("ir-timer-over", seconds > total);
    toggle.textContent = startedAt !== null ? "Pause" : active ? "Resume" : "Start the clock";
    stages.forEach((item, index) => {
      if (index === stage) item.setAttribute("aria-current", "step");
      else item.removeAttribute("aria-current");
    });
    // Screen readers hear each new stage once, not every second.
    if (stage !== announced) {
      announced = stage;
      if (stage === null) status.textContent = "";
      else if (stage === -1) status.textContent = "Time is up. Stop typing and grade what you have.";
      else status.textContent = `Now: ${stages[stage].querySelector("strong").textContent}`;
    }
  }

  function pause() {
    banked = elapsed();
    startedAt = null;
    clearInterval(interval);
  }

  toggle.addEventListener("click", () => {
    if (startedAt !== null) pause();
    else {
      startedAt = Date.now();
      interval = setInterval(render, 500);
    }
    render();
  });
  reset.addEventListener("click", () => {
    pause();
    banked = 0;
    render();
  });
  for (const item of root.querySelectorAll("[data-timer-controls]")) item.hidden = false;
  render();
}

if (typeof document !== "undefined") {
  for (const root of document.querySelectorAll("[data-build-timer]")) setUpBuildTimer(root);
}
