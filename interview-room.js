"use strict";

/*
 * Interview Room: spaced review, timed mock rounds, rehearsal, and browsing
 * over Prep's own approved role banks (interview-room/questions.json, built by
 * scripts/build_interview_room.py). Progress stays in this browser only.
 */

const INTERVIEW_ROOM_STORAGE_KEY = "applied-genai-interview-room-v1";
const INTERVIEW_ROOM_RATINGS = ["blank", "shaky", "nailed"];
const INTERVIEW_ROOM_RATING_LABELS = { blank: "Blank", shaky: "Shaky", nailed: "Nailed" };
const INTERVIEW_ROOM_NEW_PER_DAY = 10;
const INTERVIEW_ROOM_ANSWER_TARGET = 90;
const INTERVIEW_ROOM_FOLLOW_TARGET = 45;
const INTERVIEW_ROOM_BROWSE_PAGE = 20;

/** @param {unknown} value @returns {string} */
function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

/** Escape first, then allow only inline code and bold from the role banks. @param {unknown} value @returns {string} */
function formatInline(value) {
  return escapeHtml(value)
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
}

/**
 * Render a model answer: blank-line paragraphs plus fenced code blocks, escaped first.
 * @param {unknown} value @returns {string}
 */
function formatAnswer(value) {
  const parts = String(value ?? "").split(/^```[a-z]*\n?/m);
  return parts.map((part, index) => {
    if (index % 2 === 1) return `<pre><code>${escapeHtml(part.replace(/\n$/, ""))}</code></pre>`;
    return part.split(/\n\s*\n/).map((para) => para.trim()).filter(Boolean)
      .map((para) => `<p>${formatInline(para)}</p>`).join("");
  }).join("");
}

/** @param {Date} date @returns {string} */
function dayKey(date) {
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${date.getFullYear()}-${month}-${day}`;
}

/** @param {string} key @param {number} days @returns {string} */
function addDays(key, days) {
  const [year, month, day] = key.split("-").map(Number);
  return dayKey(new Date(year, month - 1, day + days));
}

/** @param {number} seconds @returns {string} */
function formatClock(seconds) {
  const safe = Math.max(0, Math.floor(seconds));
  return `${Math.floor(safe / 60)}:${String(safe % 60).padStart(2, "0")}`;
}

/**
 * @typedef {{ rating: string, interval: number, streak: number, due: string, last: string, reviews: number }} CardProgress
 */

/** @param {unknown} entry @returns {CardProgress | null} */
function normaliseEntry(entry) {
  if (!entry || typeof entry !== "object") return null;
  const candidate = /** @type {Record<string, unknown>} */ (entry);
  const datePattern = /^\d{4}-\d{2}-\d{2}$/;
  if (!INTERVIEW_ROOM_RATINGS.includes(String(candidate.rating))) return null;
  if (typeof candidate.due !== "string" || !datePattern.test(candidate.due)) return null;
  if (typeof candidate.last !== "string" || !datePattern.test(candidate.last)) return null;
  const whole = (value, minimum) => (Number.isInteger(value) && Number(value) >= minimum ? Number(value) : minimum);
  return {
    rating: String(candidate.rating),
    interval: whole(candidate.interval, 1),
    streak: whole(candidate.streak, 0),
    due: candidate.due,
    last: candidate.last,
    reviews: whole(candidate.reviews, 1),
  };
}

/** @param {Storage} storage @returns {Record<string, CardProgress>} */
function loadProgress(storage) {
  /** @type {Record<string, CardProgress>} */
  const cards = {};
  try {
    const saved = JSON.parse(storage.getItem(INTERVIEW_ROOM_STORAGE_KEY) ?? "{}");
    if (!saved || typeof saved.cards !== "object" || saved.cards === null) return cards;
    for (const [id, entry] of Object.entries(saved.cards)) {
      const clean = normaliseEntry(entry);
      if (clean && /^[A-Z]+-B\d+-\d{2}$/.test(id)) cards[id] = clean;
    }
  } catch (error) {
    console.warn("Could not load Interview Room progress.", error);
  }
  return cards;
}

/** @param {Record<string, CardProgress>} cards @param {Storage} storage @returns {boolean} */
function saveProgress(cards, storage) {
  try {
    storage.setItem(INTERVIEW_ROOM_STORAGE_KEY, JSON.stringify({ version: 1, cards }));
    return true;
  } catch (error) {
    console.warn("Could not save Interview Room progress.", error);
    return false;
  }
}

/**
 * Blank returns tomorrow, Shaky in two days, Nailed in three days and then
 * roughly 2.5 times further apart each time it is nailed again.
 * @param {CardProgress | undefined} previous @param {string} rating @param {string} today
 * @returns {CardProgress}
 */
function scheduleCard(previous, rating, today) {
  if (!INTERVIEW_ROOM_RATINGS.includes(rating)) throw new Error(`Unknown rating: ${rating}`);
  const reviews = (previous?.reviews ?? 0) + 1;
  if (rating === "blank") return { rating, interval: 1, streak: 0, due: addDays(today, 1), last: today, reviews };
  if (rating === "shaky") return { rating, interval: 2, streak: 0, due: addDays(today, 2), last: today, reviews };
  const streak = (previous?.streak ?? 0) + 1;
  const interval = streak === 1 ? 3 : Math.min(180, Math.round(Math.max(previous?.interval ?? 3, 3) * 2.5));
  return { rating, interval, streak, due: addDays(today, interval), last: today, reviews };
}

/** @param {CardProgress | undefined} entry @param {string} today @returns {"new" | "due" | "learning" | "nailed"} */
function cardStatus(entry, today) {
  if (!entry) return "new";
  if (entry.due <= today) return "due";
  return entry.rating === "nailed" ? "nailed" : "learning";
}

/**
 * @typedef {{ id: string, role: string, topic: string, depth: string, section: string, round: string, question: string, signals: string[], answer: string, follow: string, follow_answer: string, links: {label: string, path: string}[] }} InterviewQuestion
 * @typedef {{ role: string, topic: string, depth: string, query?: string, status?: string }} InterviewFilters
 */

/** @param {string} value @returns {string} */
function normaliseSearch(value) {
  return String(value ?? "").trim().toLocaleLowerCase().replace(/\s+/g, " ");
}

/**
 * @param {InterviewQuestion[]} questions @param {InterviewFilters} filters
 * @param {Record<string, CardProgress>} [cards] @param {string} [today]
 * @returns {InterviewQuestion[]}
 */
function filterQuestions(questions, filters, cards = {}, today = "") {
  const query = normaliseSearch(filters.query ?? "");
  return questions.filter((question) => {
    if (filters.role && filters.role !== "all" && question.role !== filters.role) return false;
    if (filters.topic && filters.topic !== "all" && question.topic !== filters.topic) return false;
    if (filters.depth && filters.depth !== "all" && question.depth !== filters.depth) return false;
    if (filters.status && filters.status !== "all" && cardStatus(cards[question.id], today) !== filters.status) return false;
    if (!query) return true;
    const haystack = normaliseSearch([question.id, question.question, question.section, question.round, ...question.signals, question.answer ?? "", question.follow].join(" "));
    return haystack.includes(query);
  });
}

/** Deterministic 32-bit string hash (FNV-1a). @param {string} text @returns {number} */
function hashText(text) {
  let hash = 0x811c9dc5;
  for (let index = 0; index < text.length; index += 1) {
    hash ^= text.charCodeAt(index);
    hash = Math.imul(hash, 0x01000193) >>> 0;
  }
  return hash;
}

/**
 * Due cards first (oldest first), then up to `newLimit` unseen cards in a
 * daily order that is stable for the whole day.
 * @param {InterviewQuestion[]} questions @param {Record<string, CardProgress>} cards
 * @param {string} today @param {number} newLimit
 * @returns {InterviewQuestion[]}
 */
function buildReviewQueue(questions, cards, today, newLimit = INTERVIEW_ROOM_NEW_PER_DAY) {
  const due = questions
    .filter((question) => cards[question.id] && cards[question.id].due <= today)
    .sort((left, right) => cards[left.id].due.localeCompare(cards[right.id].due) || left.id.localeCompare(right.id));
  const introducedToday = Object.values(cards).filter((entry) => entry.reviews === 1 && entry.last === today).length;
  const remainingNew = Math.max(0, newLimit - introducedToday);
  const fresh = questions
    .filter((question) => !cards[question.id])
    .map((question) => ({ question, order: hashText(`${today}:${question.id}`) }))
    .sort((left, right) => left.order - right.order || left.question.id.localeCompare(right.question.id))
    .slice(0, remainingNew)
    .map((item) => item.question);
  return [...due, ...fresh];
}

/**
 * Draw a mock round, preferring a different topic for every question.
 * @param {InterviewQuestion[]} questions @param {number} count @param {() => number} random
 * @returns {InterviewQuestion[]}
 */
function pickMockRound(questions, count, random = Math.random) {
  const pool = [...questions];
  for (let index = pool.length - 1; index > 0; index -= 1) {
    const swap = Math.floor(random() * (index + 1));
    [pool[index], pool[swap]] = [pool[swap], pool[index]];
  }
  const picked = [];
  const topics = new Set();
  for (const question of pool) {
    if (picked.length >= count) break;
    if (!topics.has(question.topic)) {
      picked.push(question);
      topics.add(question.topic);
    }
  }
  for (const question of pool) {
    if (picked.length >= count) break;
    if (!picked.includes(question)) picked.push(question);
  }
  return picked;
}

/** @param {InterviewQuestion[]} questions @param {Record<string, CardProgress>} cards @param {string} today */
function summariseProgress(questions, cards, today) {
  const summary = { total: questions.length, new: 0, due: 0, learning: 0, nailed: 0 };
  for (const question of questions) summary[cardStatus(cards[question.id], today)] += 1;
  return summary;
}

/* ------------------------------------------------------------------ */
/* Browser UI                                                          */
/* ------------------------------------------------------------------ */

/** @param {string} tag @param {string} [className] @param {string} [text] @returns {HTMLElement} */
function createElement(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

/** @param {string} label @param {string} [className] @returns {HTMLButtonElement} */
function createButton(label, className = "cheat-sheet-button") {
  const button = /** @type {HTMLButtonElement} */ (createElement("button", className, label));
  button.type = "button";
  return button;
}

/** A count-up timer that marks itself once it passes its target. */
function createTimer(face, target) {
  const timer = { seconds: 0, target, handle: 0 };
  const paint = () => {
    face.textContent = formatClock(timer.seconds);
    face.classList.toggle("ir-timer-over", timer.seconds > timer.target);
    face.setAttribute("aria-label", `${formatClock(timer.seconds)} elapsed, target ${formatClock(timer.target)}`);
  };
  timer.start = () => {
    if (timer.handle) return;
    timer.handle = window.setInterval(() => {
      timer.seconds += 1;
      paint();
    }, 1000);
    face.classList.add("ir-timer-running");
  };
  timer.stop = () => {
    window.clearInterval(timer.handle);
    timer.handle = 0;
    face.classList.remove("ir-timer-running");
  };
  timer.reset = (nextTarget = timer.target) => {
    timer.stop();
    timer.seconds = 0;
    timer.target = nextTarget;
    paint();
  };
  paint();
  return timer;
}

function initialiseInterviewRoom() {
  const root = document.querySelector("[data-interview-room]");
  if (!(root instanceof HTMLElement)) return;
  const stage = root.querySelector("[data-ir-stage]");
  const status = root.querySelector("[data-ir-status]");
  const summaryText = root.querySelector("[data-ir-summary]");
  const roleFilter = root.querySelector("#ir-role");
  const topicFilter = root.querySelector("#ir-topic");
  const depthFilter = root.querySelector("#ir-depth");
  const resetButton = root.querySelector("#ir-reset");
  const modeButtons = [...root.querySelectorAll("[data-ir-mode]")];
  if (!(stage instanceof HTMLElement)
      || !(roleFilter instanceof HTMLSelectElement)
      || !(topicFilter instanceof HTMLSelectElement)
      || !(depthFilter instanceof HTMLSelectElement)) return;

  const baseUrl = root.dataset.baseUrl ?? "/";
  const storage = window.localStorage;
  let cards = loadProgress(storage);
  /** @type {InterviewQuestion[]} */
  let questions = [];
  let roleLabels = {};
  let topicLabels = {};
  let mode = "review";
  let cleanup = () => {};

  const today = () => dayKey(new Date());
  const filters = () => ({ role: roleFilter.value, topic: topicFilter.value, depth: depthFilter.value });
  const filtered = () => filterQuestions(questions, filters());

  function announce(message) {
    if (status) status.textContent = message;
  }

  function refreshSummary() {
    const pool = filtered();
    const summary = summariseProgress(pool, cards, today());
    if (summaryText) {
      summaryText.textContent = `${summary.total} questions in this selection · ${summary.due} due today · ${summary.new} new · ${summary.learning} learning · ${summary.nailed} nailed`;
    }
  }

  function rate(question, rating) {
    cards = { ...cards, [question.id]: scheduleCard(cards[question.id], rating, today()) };
    const saved = saveProgress(cards, storage);
    refreshSummary();
    const entry = cards[question.id];
    announce(saved
      ? `${question.id} rated ${INTERVIEW_ROOM_RATING_LABELS[rating]}. It comes back on ${entry.due}.`
      : "Your rating could not be saved in this browser.");
  }

  function metaLine(question) {
    return `${question.id} · ${roleLabels[question.role] ?? question.role} · ${topicLabels[question.topic] ?? question.topic} · ${question.depth}`;
  }

  function questionHeading(question, level = "h3") {
    const wrapper = createElement("div", "ir-question-head");
    wrapper.append(createElement("p", "cheat-sheet-tools-label", metaLine(question)));
    const heading = createElement(level, "ir-question");
    heading.innerHTML = formatInline(question.question);
    wrapper.append(heading);
    return wrapper;
  }

  function guidance(question, { includeFollow = true } = {}) {
    const block = createElement("div", "ir-guidance");
    block.append(createElement("p", "ir-guidance-label", "Strong answer signals"));
    const list = createElement("ul");
    for (const signal of question.signals) {
      const item = createElement("li");
      item.innerHTML = formatInline(signal);
      list.append(item);
    }
    block.append(list);
    if (question.answer) {
      block.append(createElement("p", "ir-guidance-label", "Model answer"));
      const answer = createElement("div", "ir-answer");
      answer.innerHTML = formatAnswer(question.answer);
      block.append(answer);
    }
    if (includeFollow) {
      const follow = createElement("p", "ir-follow");
      follow.innerHTML = `<strong>Follow-up probe:</strong> ${formatInline(question.follow)}`;
      block.append(follow);
    }
    if (question.follow_answer) {
      const reply = createElement("p", "ir-follow");
      reply.innerHTML = `<strong>Follow-up answer:</strong> ${formatInline(question.follow_answer)}`;
      block.append(reply);
    }
    const links = createElement("p", "ir-links");
    links.append("Revise: ");
    question.links.forEach((link, index) => {
      if (index) links.append(" · ");
      const anchor = /** @type {HTMLAnchorElement} */ (createElement("a", "", link.label));
      anchor.href = baseUrl.replace(/\/$/, "") + link.path;
      links.append(anchor);
    });
    block.append(links);
    return block;
  }

  function ratingRow(question, onRated) {
    const row = createElement("div", "ir-rating");
    row.setAttribute("role", "group");
    row.setAttribute("aria-label", `Rate your recall of ${question.id}`);
    row.append(createElement("span", "ir-rating-label", "How did it go?"));
    for (const rating of INTERVIEW_ROOM_RATINGS) {
      const button = createButton(INTERVIEW_ROOM_RATING_LABELS[rating], `cheat-sheet-button ir-rate ir-rate-${rating}`);
      button.addEventListener("click", () => {
        rate(question, rating);
        row.querySelectorAll("button").forEach((other) => other.setAttribute("aria-pressed", String(other === button)));
        onRated?.(rating);
      });
      button.setAttribute("aria-pressed", "false");
      row.append(button);
    }
    return row;
  }

  function emptyState(message) {
    const box = createElement("div", "cheat-sheet-empty", message);
    stage.replaceChildren(box);
  }

  function focusFirst(container) {
    const target = container.querySelector("h3, h4");
    if (target instanceof HTMLElement) {
      target.tabIndex = -1;
      target.focus({ preventScroll: false });
    }
  }

  /* ---------------- Today's review ---------------- */
  function renderReview() {
    const queue = buildReviewQueue(filtered(), cards, today());
    let index = 0;
    const tally = { blank: 0, shaky: 0, nailed: 0 };

    function show() {
      if (index >= queue.length) {
        const done = createElement("div", "ir-card");
        done.append(createElement("h3", "ir-question", queue.length ? "Review complete for today" : "Nothing due right now"));
        done.append(createElement("p", "", queue.length
          ? `You rated ${queue.length} questions: ${tally.nailed} nailed, ${tally.shaky} shaky, ${tally.blank} blank. Blank and shaky questions come back first next time.`
          : "No questions are due in this selection and today's new questions are done. Try a mock round or widen the filters."));
        const again = createButton("Try a mock round");
        again.addEventListener("click", () => setMode("mock"));
        done.append(again);
        stage.replaceChildren(done);
        focusFirst(stage);
        return;
      }
      const question = queue[index];
      const card = createElement("article", "ir-card");
      const progressLine = createElement("p", "ir-step", `Question ${index + 1} of ${queue.length} · ${cards[question.id] ? "due for review" : "new"}`);
      card.append(progressLine, questionHeading(question));
      card.append(createElement("p", "ir-hint", "Answer out loud first, then reveal the guidance and rate yourself honestly."));
      const reveal = createButton("Reveal guidance", "cheat-sheet-button ir-primary");
      reveal.addEventListener("click", () => {
        reveal.remove();
        card.append(guidance(question));
        card.append(ratingRow(question, (rating) => {
          tally[rating] += 1;
          index += 1;
          show();
        }));
        card.querySelector(".ir-rate")?.focus();
      });
      card.append(reveal);
      stage.replaceChildren(card);
      focusFirst(stage);
    }
    show();
  }

  /* ---------------- Mock round ---------------- */
  function renderMock() {
    const setup = createElement("div", "ir-card");
    setup.append(createElement("h3", "ir-question", "Set up a timed mock round"));
    setup.append(createElement("p", "", `Each question gets a ${formatClock(INTERVIEW_ROOM_ANSWER_TARGET)} answer target. When you finish, the panel asks its follow-up probe with a ${formatClock(INTERVIEW_ROOM_FOLLOW_TARGET)} target. Guidance and ratings come at the end of each question.`));
    const options = createElement("div", "ir-setup");
    const countLabel = createElement("label", "cheat-sheet-field");
    countLabel.append(createElement("span", "", "Questions"));
    const countSelect = /** @type {HTMLSelectElement} */ (createElement("select"));
    for (const count of [3, 5, 8]) {
      const option = /** @type {HTMLOptionElement} */ (createElement("option", "", `${count} questions`));
      option.value = String(count);
      option.selected = count === 5;
      countSelect.append(option);
    }
    countLabel.append(countSelect);
    const recordLabel = createElement("label", "cheat-sheet-progress-control ir-record-toggle");
    const recordInput = /** @type {HTMLInputElement} */ (createElement("input"));
    recordInput.type = "checkbox";
    recordLabel.append(recordInput, " Record my answers (audio stays in this tab)");
    const canRecord = Boolean(navigator.mediaDevices?.getUserMedia && window.MediaRecorder);
    if (!canRecord) {
      recordInput.disabled = true;
      recordLabel.title = "Recording is not supported in this browser";
    }
    options.append(countLabel, recordLabel);
    const start = createButton("Start the round", "cheat-sheet-button ir-primary");
    setup.append(options, start);
    stage.replaceChildren(setup);

    start.addEventListener("click", async () => {
      const round = pickMockRound(filtered(), Number(countSelect.value));
      if (!round.length) {
        emptyState("No questions match these filters. Widen the role, topic, or depth.");
        return;
      }
      let stream = null;
      let note = "";
      if (recordInput.checked) {
        try {
          stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        } catch {
          note = "Microphone access was not available, so this round is not recorded.";
        }
      }
      runMock(round, stream, note);
    });
  }

  function runMock(round, stream, note) {
    const results = [];
    let index = 0;
    let recorder = null;
    let timer = null;
    const recordings = [];
    cleanup = () => {
      timer?.stop();
      if (recorder && recorder.state !== "inactive") recorder.stop();
      stream?.getTracks().forEach((track) => track.stop());
      recordings.forEach((url) => URL.revokeObjectURL(url));
    };

    function startRecording(result) {
      if (!stream) return;
      const chunks = [];
      recorder = new MediaRecorder(stream);
      recorder.addEventListener("dataavailable", (event) => chunks.push(event.data));
      recorder.addEventListener("stop", () => {
        const url = URL.createObjectURL(new Blob(chunks, { type: recorder?.mimeType || "audio/webm" }));
        recordings.push(url);
        result.audio = url;
      });
      recorder.start();
    }

    function stopRecording() {
      if (recorder && recorder.state !== "inactive") recorder.stop();
      recorder = null;
    }

    function show() {
      if (index >= round.length) return finish();
      const question = round[index];
      const result = { question, main: 0, follow: 0, rating: "", audio: "" };
      results.push(result);
      const card = createElement("article", "ir-card");
      card.append(createElement("p", "ir-step", `Mock question ${index + 1} of ${round.length}${stream ? " · recording" : ""}`));
      if (note && index === 0) card.append(createElement("p", "cheat-sheet-empty", note));
      card.append(questionHeading(question));
      const face = createElement("p", "ir-timer");
      face.setAttribute("role", "timer");
      card.append(face);
      const followSlot = createElement("div");
      const controls = createElement("div", "ir-controls");
      card.append(followSlot, controls);
      stage.replaceChildren(card);
      focusFirst(stage);

      timer = createTimer(face, INTERVIEW_ROOM_ANSWER_TARGET);
      timer.start();
      startRecording(result);

      const doneMain = createButton("I've finished my answer", "cheat-sheet-button ir-primary");
      controls.replaceChildren(doneMain);
      doneMain.addEventListener("click", () => {
        result.main = timer.seconds;
        timer.reset(INTERVIEW_ROOM_FOLLOW_TARGET);
        const follow = createElement("div", "ir-follow-card");
        follow.append(createElement("p", "ir-guidance-label", "The panel follows up"));
        const probe = createElement("p", "ir-question");
        probe.innerHTML = formatInline(question.follow);
        follow.append(probe);
        followSlot.replaceChildren(follow);
        timer.start();
        const doneFollow = createButton("I've answered the follow-up", "cheat-sheet-button ir-primary");
        controls.replaceChildren(doneFollow);
        doneFollow.focus();
        doneFollow.addEventListener("click", () => {
          result.follow = timer.seconds;
          timer.stop();
          stopRecording();
          controls.before(guidance(question, { includeFollow: false }));
          controls.replaceChildren(ratingRow(question, (rating) => {
            result.rating = rating;
            index += 1;
            show();
          }));
          controls.querySelector(".ir-rate")?.focus();
        });
      });
    }

    function finish() {
      stream?.getTracks().forEach((track) => track.stop());
      const card = createElement("div", "ir-card");
      card.append(createElement("h3", "ir-question", "Mock round complete"));
      const totalMain = results.reduce((sum, result) => sum + result.main, 0);
      card.append(createElement("p", "", `Average first answer ${formatClock(totalMain / results.length)} against a ${formatClock(INTERVIEW_ROOM_ANSWER_TARGET)} target. Re-answer anything rated blank or shaky in 45 seconds.`));
      const table = createElement("table", "ir-summary-table");
      table.innerHTML = "<thead><tr><th scope=\"col\">Question</th><th scope=\"col\">Answer</th><th scope=\"col\">Follow-up</th><th scope=\"col\">Rating</th></tr></thead>";
      const body = createElement("tbody");
      for (const result of results) {
        const row = createElement("tr");
        const questionCell = createElement("td");
        questionCell.innerHTML = `<strong>${escapeHtml(result.question.id)}</strong> ${formatInline(result.question.question)}`;
        if (result.audio) {
          const audio = /** @type {HTMLAudioElement} */ (createElement("audio"));
          audio.controls = true;
          audio.src = result.audio;
          audio.setAttribute("aria-label", `Your recorded answer to ${result.question.id}`);
          questionCell.append(audio);
        }
        row.append(
          questionCell,
          createElement("td", result.main > INTERVIEW_ROOM_ANSWER_TARGET ? "ir-over" : "", formatClock(result.main)),
          createElement("td", result.follow > INTERVIEW_ROOM_FOLLOW_TARGET ? "ir-over" : "", formatClock(result.follow)),
          createElement("td", "", INTERVIEW_ROOM_RATING_LABELS[result.rating] ?? "—"),
        );
        body.append(row);
      }
      table.append(body);
      const again = createButton("Run another round", "cheat-sheet-button ir-primary");
      again.addEventListener("click", () => setMode("mock"));
      card.append(table, again);
      stage.replaceChildren(card);
      focusFirst(stage);
    }

    show();
  }

  /* ---------------- Rehearsal ---------------- */
  function renderRehearsal() {
    let timer = null;
    cleanup = () => timer?.stop();
    function draw() {
      timer?.stop();
      const pool = filtered();
      if (!pool.length) {
        emptyState("No questions match these filters. Widen the role, topic, or depth.");
        return;
      }
      const question = pool[Math.floor(Math.random() * pool.length)];
      const card = createElement("article", "ir-card");
      card.append(createElement("p", "ir-step", `Rehearsal · aim for ${formatClock(INTERVIEW_ROOM_ANSWER_TARGET)} without notes`));
      card.append(questionHeading(question));
      const face = createElement("p", "ir-timer");
      face.setAttribute("role", "timer");
      timer = createTimer(face, INTERVIEW_ROOM_ANSWER_TARGET);
      const controls = createElement("div", "ir-controls");
      const toggle = createButton("Start timer", "cheat-sheet-button ir-primary");
      toggle.setAttribute("aria-pressed", "false");
      toggle.addEventListener("click", () => {
        const running = toggle.getAttribute("aria-pressed") === "true";
        if (running) timer.stop(); else timer.start();
        toggle.setAttribute("aria-pressed", String(!running));
        toggle.textContent = running ? "Resume timer" : "Pause timer";
      });
      const reset = createButton("Reset timer");
      reset.addEventListener("click", () => {
        timer.reset();
        toggle.setAttribute("aria-pressed", "false");
        toggle.textContent = "Start timer";
      });
      const reveal = createButton("Reveal guidance");
      reveal.addEventListener("click", () => {
        reveal.remove();
        timer.stop();
        toggle.setAttribute("aria-pressed", "false");
        toggle.textContent = "Resume timer";
        card.append(guidance(question), ratingRow(question));
      });
      const next = createButton("Draw another question");
      next.addEventListener("click", draw);
      controls.append(toggle, reset, reveal, next);
      card.append(face, controls);
      stage.replaceChildren(card);
      focusFirst(stage);
    }
    draw();
  }

  /* ---------------- Browse ---------------- */
  function renderBrowse() {
    const wrapper = createElement("div", "ir-browse");
    const form = createElement("div", "ir-browse-filters");
    const searchLabel = createElement("label", "cheat-sheet-field");
    searchLabel.append(createElement("span", "", "Search questions and answer signals"));
    const search = /** @type {HTMLInputElement} */ (createElement("input"));
    search.type = "search";
    search.autocomplete = "off";
    search.placeholder = "Try retries, calibration, or LangGraph";
    searchLabel.append(search);
    const statusLabel = createElement("label", "cheat-sheet-field");
    statusLabel.append(createElement("span", "", "Your progress"));
    const statusSelect = /** @type {HTMLSelectElement} */ (createElement("select"));
    for (const [value, label] of [["all", "All questions"], ["new", "New"], ["due", "Due today"], ["learning", "Learning"], ["nailed", "Nailed"]]) {
      const option = /** @type {HTMLOptionElement} */ (createElement("option", "", label));
      option.value = value;
      statusSelect.append(option);
    }
    statusLabel.append(statusSelect);
    form.append(searchLabel, statusLabel);
    const count = createElement("p", "cheat-sheet-filter-status");
    count.setAttribute("aria-live", "polite");
    const list = createElement("div", "ir-browse-list");
    const more = createButton("Show more questions");
    wrapper.append(form, count, list, more);
    stage.replaceChildren(wrapper);

    let shown = INTERVIEW_ROOM_BROWSE_PAGE;
    function paint() {
      const matches = filterQuestions(questions, { ...filters(), query: search.value, status: statusSelect.value }, cards, today());
      count.textContent = `${matches.length} matching question${matches.length === 1 ? "" : "s"}`;
      list.replaceChildren(...matches.slice(0, shown).map((question) => {
        const details = createElement("details", "ir-browse-item");
        const summary = createElement("summary");
        const state = cardStatus(cards[question.id], today());
        summary.innerHTML = `<span class="ir-badge ir-badge-${state}">${state}</span> <strong>${escapeHtml(question.id)}</strong> ${formatInline(question.question)}`;
        details.append(summary);
        details.addEventListener("toggle", () => {
          if (details.open && details.childElementCount === 1) {
            details.append(createElement("p", "ir-step", metaLine(question)), guidance(question), ratingRow(question, () => {
              const badge = summary.querySelector(".ir-badge");
              const next = cardStatus(cards[question.id], today());
              if (badge) {
                badge.className = `ir-badge ir-badge-${next}`;
                badge.textContent = next;
              }
            }));
          }
        }, { once: false });
        return details;
      }));
      more.hidden = matches.length <= shown;
    }
    search.addEventListener("input", () => { shown = INTERVIEW_ROOM_BROWSE_PAGE; paint(); });
    statusSelect.addEventListener("change", () => { shown = INTERVIEW_ROOM_BROWSE_PAGE; paint(); });
    more.addEventListener("click", () => { shown += INTERVIEW_ROOM_BROWSE_PAGE; paint(); });
    cleanup = () => {};
    paint();
  }

  function setMode(nextMode) {
    cleanup();
    cleanup = () => {};
    mode = nextMode;
    for (const button of modeButtons) {
      button.setAttribute("aria-pressed", String(button.dataset.irMode === mode));
    }
    refreshSummary();
    if (!filtered().length) {
      emptyState("No questions match these filters. Widen the role, topic, or depth.");
      return;
    }
    if (mode === "mock") renderMock();
    else if (mode === "rehearsal") renderRehearsal();
    else if (mode === "browse") renderBrowse();
    else renderReview();
  }

  function fillSelect(select, items, allLabel) {
    const all = /** @type {HTMLOptionElement} */ (createElement("option", "", allLabel));
    all.value = "all";
    select.replaceChildren(all, ...items.map(([value, label]) => {
      const option = /** @type {HTMLOptionElement} */ (createElement("option", "", label));
      option.value = value;
      return option;
    }));
  }

  for (const button of modeButtons) {
    button.addEventListener("click", () => setMode(button.dataset.irMode ?? "review"));
  }
  for (const select of [roleFilter, topicFilter, depthFilter]) {
    select.addEventListener("change", () => setMode(mode));
  }
  resetButton?.addEventListener("click", () => {
    if (!window.confirm("Clear every Interview Room rating saved in this browser?")) return;
    cards = {};
    saveProgress(cards, storage);
    announce("Interview Room progress cleared.");
    setMode(mode);
  });

  fetch(root.dataset.deckUrl ?? "questions.json")
    .then((response) => {
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      return response.json();
    })
    .then((deck) => {
      questions = Array.isArray(deck.questions) ? deck.questions : [];
      roleLabels = Object.fromEntries(deck.roles.map((role) => [role.id, role.label]));
      topicLabels = Object.fromEntries(deck.topics.map((topic) => [topic.id, topic.label]));
      fillSelect(roleFilter, deck.roles.map((role) => [role.id, role.label]), "All roles");
      fillSelect(topicFilter, deck.topics.map((topic) => [topic.id, topic.label]), "All topics");
      const depths = [...new Set(questions.map((question) => question.depth))];
      const order = ["Foundation", "Applied", "Advanced", "Leadership"];
      depths.sort((left, right) => order.indexOf(left) - order.indexOf(right));
      fillSelect(depthFilter, depths.map((depth) => [depth, depth]), "All depths");
      root.hidden = false;
      root.querySelector("[data-ir-loading]")?.remove();
      setMode("review");
    })
    .catch((error) => {
      console.warn("Could not load the Interview Room questions.", error);
      root.hidden = false;
      stage.replaceChildren(createElement("div", "cheat-sheet-empty", "The practice questions could not be loaded. Refresh the page, or use the role banks in Interview prep."));
    });
}

if (typeof document !== "undefined" && typeof window !== "undefined" && window.document === document) {
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initialiseInterviewRoom);
  else initialiseInterviewRoom();
}
