import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const source = readFileSync(new URL("../interview-room.js", import.meta.url), "utf8");
const deck = JSON.parse(readFileSync(new URL("../interview-room/questions.json", import.meta.url), "utf8"));
const STORAGE_KEY = "applied-genai-interview-room-v1";

function createStorage(savedValue = null) {
  const values = new Map();
  if (savedValue !== null) values.set(STORAGE_KEY, savedValue);
  return {
    getItem: (key) => values.get(key) ?? null,
    setItem: (key, value) => values.set(key, String(value)),
    values,
  };
}

function loadScript() {
  // No `document` global, so the browser UI never initialises under test.
  const context = vm.createContext({ console: { warn() {} }, Math, Date, JSON });
  vm.runInContext(source, context, { filename: "interview-room.js" });
  return context;
}

const context = loadScript();
const call = (expression, values = {}) => {
  Object.assign(context, values);
  return JSON.parse(vm.runInContext(`JSON.stringify(${expression})`, context));
};

test("inline formatting escapes HTML before allowing code and bold", () => {
  assert.equal(
    call('formatInline("Use `<None>` and **never** <script>x</script>")'),
    "Use <code>&lt;None&gt;</code> and <strong>never</strong> &lt;script&gt;x&lt;/script&gt;",
  );
});

test("model answers render paragraphs and fenced code safely", () => {
  assert.equal(
    call('formatAnswer("First <b>point</b> with `x`.\\n\\n```sql\\nSELECT 1 < 2;\\n```\\n\\nLast.")'),
    "<p>First &lt;b&gt;point&lt;/b&gt; with <code>x</code>.</p><pre><code>SELECT 1 &lt; 2;</code></pre><p>Last.</p>",
  );
});

test("every deck question carries a model answer and a follow-up answer", () => {
  for (const question of deck.questions) {
    assert.ok(question.answer.length > 200, question.id);
    assert.ok(question.follow_answer.length > 20, question.id);
  }
});

test("dates roll over months and years in local day keys", () => {
  assert.equal(call('addDays("2026-12-30", 3)'), "2027-01-02");
  assert.equal(call('addDays("2026-02-27", 2)'), "2026-03-01");
  assert.equal(call("formatClock(125)"), "2:05");
});

test("ratings schedule blank, shaky, and nailed answers further apart", () => {
  const today = "2026-12-05";
  assert.deepEqual(call(`scheduleCard(undefined, "blank", "${today}")`), {
    rating: "blank", interval: 1, streak: 0, due: "2026-12-06", last: today, reviews: 1,
  });
  assert.equal(call(`scheduleCard(undefined, "shaky", "${today}").due`), "2026-12-07");
  const first = call(`scheduleCard(undefined, "nailed", "${today}")`);
  assert.equal(first.interval, 3);
  const second = call(`scheduleCard(previous, "nailed", "2026-12-08")`, { previous: first });
  assert.equal(second.interval, 8);
  assert.equal(second.streak, 2);
  const reset = call(`scheduleCard(previous, "blank", "2026-12-16")`, { previous: second });
  assert.equal(reset.streak, 0);
  assert.equal(reset.reviews, 3);
  assert.throws(() => vm.runInContext('scheduleCard(undefined, "great", "2026-12-05")', context));
});

test("saved progress is validated before use", () => {
  const storage = createStorage(JSON.stringify({
    cards: {
      "AIE-B1-01": { rating: "nailed", interval: 3, streak: 1, due: "2026-12-08", last: "2026-12-05", reviews: 1 },
      "AIE-B1-02": { rating: "great", due: "2026-12-08", last: "2026-12-05" },
      "<img>": { rating: "blank", due: "2026-12-08", last: "2026-12-05" },
      "SDS-B2-03": { rating: "shaky", due: "tomorrow", last: "2026-12-05" },
    },
  }));
  assert.deepEqual(Object.keys(call("loadProgress(storage)", { storage })), ["AIE-B1-01"]);
  assert.deepEqual(call("loadProgress(storage)", { storage: createStorage("{not json") }), {});
  const target = createStorage();
  assert.equal(call('saveProgress({ "AIE-B1-01": { rating: "blank" } }, target)', { target }), true);
  assert.match(target.values.get(STORAGE_KEY), /"AIE-B1-01"/);
});

test("the review queue puts due questions first and caps new ones per day", () => {
  const today = "2026-12-05";
  const cards = {
    "AIE-B1-03": { rating: "blank", interval: 1, streak: 0, due: "2026-12-04", last: "2026-12-03", reviews: 1 },
    "AIE-B1-02": { rating: "shaky", interval: 2, streak: 0, due: "2026-12-05", last: "2026-12-03", reviews: 1 },
    "AIE-B1-04": { rating: "nailed", interval: 3, streak: 1, due: "2026-12-20", last: "2026-12-04", reviews: 1 },
  };
  const queue = call(`buildReviewQueue(deck.questions, cards, "${today}", 10).map((q) => q.id)`, { deck, cards });
  assert.deepEqual(queue.slice(0, 2), ["AIE-B1-03", "AIE-B1-02"]);
  assert.equal(queue.length, 12);
  assert.ok(!queue.includes("AIE-B1-04"));
  assert.deepEqual(
    call(`buildReviewQueue(deck.questions, cards, "${today}", 10).map((q) => q.id)`, { deck, cards }),
    queue,
    "the daily order is stable",
  );
  const introduced = { ...cards, "SDS-B1-01": { rating: "nailed", interval: 3, streak: 1, due: "2026-12-08", last: today, reviews: 1 } };
  assert.equal(call(`buildReviewQueue(deck.questions, introduced, "${today}", 10).length`, { deck, introduced }), 11);
});

test("filters combine role, topic, depth, search, and progress state", () => {
  const roleOnly = call('filterQuestions(deck.questions, { role: "DSTL", topic: "all", depth: "all" }).length', { deck });
  assert.equal(roleOnly, 200);
  const narrow = call('filterQuestions(deck.questions, { role: "AIE", topic: "python", depth: "all" })', { deck });
  assert.ok(narrow.length > 0);
  assert.ok(narrow.every((question) => question.role === "AIE" && question.topic === "python"));
  const search = call('filterQuestions(deck.questions, { role: "all", topic: "all", depth: "all", query: "  MUTABLE default " }).map((q) => q.id)', { deck });
  assert.ok(search.includes("AIE-B1-01"));
  const cards = { "AIE-B1-01": { rating: "nailed", interval: 3, streak: 1, due: "2026-12-20", last: "2026-12-05", reviews: 1 } };
  assert.deepEqual(
    call('filterQuestions(deck.questions, { role: "all", topic: "all", depth: "all", status: "nailed" }, cards, "2026-12-06").map((q) => q.id)', { deck, cards }),
    ["AIE-B1-01"],
  );
});

test("mock rounds prefer distinct topics and never repeat a question", () => {
  let seed = 7;
  const random = () => {
    seed = (seed * 16807) % 2147483647;
    return (seed - 1) / 2147483646;
  };
  const round = call("pickMockRound(deck.questions, 8, random)", { deck, random });
  assert.equal(round.length, 8);
  assert.equal(new Set(round.map((question) => question.id)).size, 8);
  assert.equal(new Set(round.map((question) => question.topic)).size, 8);
  const python = deck.questions.filter((question) => question.topic === "python").slice(0, 3);
  assert.equal(call("pickMockRound(python, 5, random).length", { python, random }), 3);
});

test("progress summary counts every status", () => {
  const cards = {
    "AIE-B1-01": { rating: "nailed", interval: 3, streak: 1, due: "2026-12-20", last: "2026-12-05", reviews: 1 },
    "AIE-B1-02": { rating: "blank", interval: 1, streak: 0, due: "2026-12-06", last: "2026-12-05", reviews: 1 },
    "AIE-B1-03": { rating: "shaky", interval: 2, streak: 0, due: "2026-12-09", last: "2026-12-07", reviews: 1 },
  };
  assert.deepEqual(call('summariseProgress(deck.questions, cards, "2026-12-07")', { deck, cards }), {
    total: 600, new: 597, due: 1, learning: 1, nailed: 1,
  });
});
