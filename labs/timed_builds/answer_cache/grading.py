"""Checks for the answer cache build.

Every check about leaks or stale answers first asks for a cache hit, so a service
with no cache cannot pass by never sharing anything.
"""

from __future__ import annotations

from types import ModuleType
from typing import Any

from labs.timed_builds.checks import Check, expect

QUESTION = "What is the notice period?"


class FakeModel:
    """Answers with the text it was given, so a leak or a stale answer is visible."""

    def __init__(self) -> None:
        self.calls = 0
        self.failures = 0

    def __call__(self, prompt: str) -> str:
        self.calls += 1
        if self.failures:
            self.failures -= 1
            raise TimeoutError("model timed out")
        return f"answer {self.calls} from <{prompt}>"


class World:
    """A service with one firm, one shared document and one for partners."""

    def __init__(self, build: ModuleType, **options: Any) -> None:
        self.build = build
        self.store = build.DocumentStore()
        self.put("terms", "Our notice period is 30 days")
        self.put(
            "deal", "The secret notice period for Orion is 5 days", group="partners"
        )
        self.model = FakeModel()
        self.assistant = build.Assistant(self.store, self.model, **options)

    def put(
        self, name: str, text: str, tenant: str = "ash", group: str = "staff"
    ) -> None:
        self.store.put(self.build.Document(name, tenant, group, text))

    def user(
        self, name: str, *groups: str, tenant: str = "ash", language: str = "English"
    ) -> Any:
        return self.build.User(name, tenant, frozenset(groups or ("staff",)), language)

    def ask(self, user: Any, question: str = QUESTION) -> Any:
        return self.assistant.ask(user, question)

    def ask_until_cached(self, user: Any, question: str = QUESTION) -> Any:
        self.ask(user, question)
        reply = self.ask(user, question)
        expect(reply.cached, "the same user asking twice must get a cached answer")
        return reply


def service_still_works(build: ModuleType) -> None:
    world = World(build)
    reply = world.ask(world.user("ana"))
    expect(reply.sources == ["terms"] and "30 days" in reply.text, "wrong answer")
    expect(not reply.cached, "the first answer cannot be cached")
    nothing = world.ask(world.user("ana"), "Lunch menu tomorrow?")
    expect(
        nothing.text == build.NO_SOURCES and nothing.sources == [], "wrong empty reply"
    )
    expect(len(world.assistant.audit) == 2, "each question is one audit entry")


def repeat_is_free(build: ModuleType) -> None:
    world = World(build)
    first = world.ask(world.user("ana"))
    second = world.ask(world.user("ben"))
    expect(
        world.model.calls == 1,
        "two colleagues with the same access should share an answer",
    )
    expect(second.cached and not first.cached, "set Reply.cached")
    expect(
        (second.text, second.sources) == (first.text, first.sources),
        "the answer changed",
    )


def spelling_of_the_question(build: ModuleType) -> None:
    world = World(build)
    world.ask(world.user("ana"))
    reply = world.ask(world.user("ana"), "  what IS the   notice period? ")
    expect(reply.cached, "case and extra spaces do not make a new question")
    world.put("plans", "Plan 1 notice is short. Plan 10 notice is long")
    world.ask_until_cached(world.user("ana"), "Notice for plan 1")
    for other in ("Notice for plan 10", "Notice for plan 1.0", "Notice for plan -1"):
        expect(
            not world.ask(world.user("ana"), other).cached,
            f"{other!r} is a new question",
        )


def firms_never_share(build: ModuleType) -> None:
    world = World(build)
    world.put("terms", "Our notice period is 90 days", tenant="birch")
    world.ask_until_cached(world.user("ana"))
    reply = world.ask(world.user("cy", tenant="birch"))
    expect(
        "90 days" in reply.text and "30 days" not in reply.text,
        "one firm saw another's answer",
    )


def groups_never_leak(build: ModuleType) -> None:
    world = World(build)
    partner, staff = world.user("pat", "staff", "partners"), world.user("ana")
    expect(
        "Orion" in world.ask_until_cached(partner).text, "partners lost their document"
    )
    expect(
        "Orion" not in world.ask(staff).text,
        "staff saw an answer from a partners' document",
    )
    demoted = world.user("pat", "staff")
    expect(
        "Orion" not in world.ask(demoted).text, "access that was removed still works"
    )


def language_is_kept(build: ModuleType) -> None:
    world = World(build)
    world.ask_until_cached(world.user("ana"))
    reply = world.ask(world.user("dai", language="Welsh"))
    expect("Welsh" in reply.text, "a Welsh reader got the English answer")


def changes_show_at_once(build: ModuleType) -> None:
    world = World(build)
    ana = world.user("ana")
    world.ask_until_cached(ana)
    world.put("terms", "Our notice period is 45 days")
    expect("45 days" in world.ask(ana).text, "an edited document kept its old answer")
    world.ask_until_cached(ana)
    world.put("update", "The notice period doubles in May")
    expect("doubles" in world.ask(ana).text, "a new document was ignored")
    world.ask_until_cached(ana)
    world.store.delete("ash", "terms")
    expect("45 days" not in world.ask(ana).text, "a deleted document is still quoted")
    # The store starts again at version 1 here, so (id, version) alone repeats.
    world = World(build)
    world.ask_until_cached(world.user("ana"))
    world.store.delete("ash", "terms")
    world.put("terms", "Our notice period is 60 days")
    expect(
        "60 days" in world.ask(world.user("ana")).text,
        "a re-added document kept its old answer",
    )


def failures_are_not_kept(build: ModuleType) -> None:
    world = World(build)
    world.model.failures = 1
    try:
        world.ask(world.user("ana"))
    except TimeoutError:
        pass
    else:
        raise AssertionError("a model failure must still reach the caller")
    expect(not world.ask(world.user("ana")).cached, "a failure was cached")
    reply = world.ask(world.user("ana"))
    expect(
        reply.cached and "30 days" in reply.text, "the good answer should now be cached"
    )
    reply.sources.append("edited by a caller")
    expect(
        world.ask(world.user("ana")).sources == ["terms"],
        "a caller changed the cached answer",
    )


def size_is_bounded(build: ModuleType) -> None:
    world = World(build, cache_size=2)
    ana = world.user("ana")
    for question in ("notice A", "notice B", "notice A", "notice C"):
        world.ask(ana, question)
    expect(
        world.ask(ana, "notice A").cached, "A was used recently, so it should be kept"
    )
    expect(
        not world.ask(ana, "notice B").cached,
        "B was used least recently, so it should go",
    )


def audit_is_complete(build: ModuleType) -> None:
    world = World(build)
    world.ask(world.user("ana"))
    world.ask(world.user("ben"), "WHAT is the notice period?")
    entries = [
        (item.user_id, item.question, item.cached) for item in world.assistant.audit
    ]
    expect(
        entries
        == [("ana", QUESTION, False), ("ben", "WHAT is the notice period?", True)],
        "log who asked, their own words, and whether it was cached",
    )
    expect(
        world.assistant.audit[1].sources == ("terms",),
        "log the sources of cached answers too",
    )


CHECKS = (
    Check(
        "service_works",
        7,
        True,
        service_still_works,
        "the service still does what it did",
    ),
    Check(
        "repeat_is_free",
        10,
        True,
        repeat_is_free,
        "a repeated question skips the model",
    ),
    Check(
        "same_question",
        6,
        True,
        spelling_of_the_question,
        "case and spaces only, not numbers",
    ),
    Check(
        "firms",
        9,
        False,
        firms_never_share,
        "one firm never sees another firm's answer",
    ),
    Check(
        "groups", 10, False, groups_never_leak, "an answer never crosses a permission"
    ),
    Check("language", 6, False, language_is_kept, "each reader keeps their language"),
    Check(
        "changes",
        10,
        False,
        changes_show_at_once,
        "edits, additions and deletions show at once",
    ),
    Check(
        "failures",
        4,
        False,
        failures_are_not_kept,
        "failures and callers' edits are not kept",
    ),
    Check(
        "size", 4, False, size_is_bounded, "the least recently used answer goes first"
    ),
    Check("audit", 4, False, audit_is_complete, "cached answers are audited too"),
)
