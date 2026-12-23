"""Six customer conversations, each with three turns and three replies a turn.

A reply is worth 0, 1 or 2 points. The points are this course's opinion about
what a customer needs to hear. They are not any company's scoring sheet.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Choice:
    text: str
    points: int
    reaction: str
    coach: str


@dataclass(frozen=True)
class Turn:
    says: str
    choices: tuple[Choice, Choice, Choice]


@dataclass(frozen=True)
class Scenario:
    id: str
    title: str
    setting: str
    persona: str
    hidden: tuple[str, ...]
    headline: tuple[str, ...]
    technical_listener: bool
    turns: tuple[Turn, Turn, Turn]


@dataclass(frozen=True)
class Outcome:
    points: int
    best_possible: int
    ending: str
    coaching: tuple[str, ...]


SCENARIOS: tuple[Scenario, ...] = (
    Scenario(
        id="late-launch",
        title="Tell a customer that Monday's launch is off",
        setting=(
            "Friday, 4 pm. The lift pilot starts on Monday. Your last test found that "
            "engineers can see door codes for buildings that are not theirs."
        ),
        persona="Operations director. Busy, direct, and has told the board about Monday.",
        hidden=(
            "The board meets on Wednesday.",
            "A one-depot start would be enough to show the board.",
        ),
        headline=("monday", "launch", "delay", "not go live"),
        technical_listener=False,
        turns=(
            Turn(
                "Hi. All set for Monday?",
                (
                    Choice(
                        "Mostly. We've had a few small issues in testing, and the team is looking into them.",
                        0,
                        "Small issues? So we're fine for Monday, then.",
                        "You hid the news. Now you must break it twice.",
                    ),
                    Choice(
                        "No. We should not go live on Monday. A test today showed engineers could see door codes for other buildings. Nobody outside the test saw them.",
                        2,
                        "That's bad. I've told the board Monday.",
                        "The news, the reason and the extent, in three sentences.",
                    ),
                    Choice(
                        "I'm so sorry, this is awful, I feel terrible. We have to delay.",
                        1,
                        "Delay? Why? What happened?",
                        "Honest, but the customer has to pull the facts out of you.",
                    ),
                ),
            ),
            Turn(
                "How did you find this only now, on a Friday afternoon?",
                (
                    Choice(
                        "Your team sent us the building list late, so we couldn't test sooner.",
                        0,
                        "So it's our fault. I see.",
                        "Even if it is true, blame ends the conversation.",
                    ),
                    Choice(
                        "These things happen in software projects.",
                        0,
                        "Not on my projects.",
                        "This sounds as if you don't care.",
                    ),
                    Choice(
                        "I tested access too late. It should have been in week one. It now runs on every change.",
                        2,
                        "All right. So what do we do?",
                        "You own it, and you say what changed.",
                    ),
                ),
            ),
            Turn(
                "I need something to tell the board.",
                (
                    Choice(
                        "Two options. Northgate alone starts on Tuesday, with door codes switched off. Or all six depots start on the following Monday. I'd choose Northgate. Which fits your board meeting?",
                        2,
                        "The board is on Wednesday. Northgate on Tuesday works.",
                        "Two real options, a recommendation and a question. It also uncovers the board date.",
                    ),
                    Choice(
                        "We'll work all weekend and it will definitely be ready on Monday.",
                        0,
                        "You said it wasn't safe a minute ago.",
                        "Never repair trust with a promise that you can't check.",
                    ),
                    Choice(
                        "Tell them we need another week to do it properly.",
                        1,
                        "They'll ask what they get for that week.",
                        "True, but the customer leaves with nothing to show.",
                    ),
                ),
            ),
        ),
    ),
    Scenario(
        id="unsafe-shortcut",
        title="Say no to an unsafe request",
        setting=(
            "Your assistant drafts quotes for a building supplier. A person checks each "
            "one. In last week's check, 7 of 100 drafts had a wrong price."
        ),
        persona="Head of sales. Friendly, under pressure, and used to getting a yes.",
        hidden=(
            "The real problem is that quotes wait two days for a check.",
            "Four in five quotes are for less than 1,000 dollars.",
        ),
        headline=("can't", "cannot", "not send", "shouldn't", "no,"),
        technical_listener=False,
        turns=(
            Turn(
                "Great tool! From Friday, let's have it send quotes straight to customers.",
                (
                    Choice(
                        "Sure, we can switch that on.",
                        0,
                        "Perfect. I'll tell the team.",
                        "You agreed to send seven wrong prices in every hundred.",
                    ),
                    Choice(
                        "That's against our policy.",
                        0,
                        "Whose policy? I'm the customer.",
                        "A rule without a reason invites a fight.",
                    ),
                    Choice(
                        "I'm glad it helps. I wouldn't send them unchecked yet: 7 in 100 drafts had a wrong price last week. What's making you want to skip the check?",
                        2,
                        "Quotes wait two days for a check. We lose orders.",
                        "A clear no, the evidence, and a question that finds the real problem.",
                    ),
                ),
            ),
            Turn(
                "My people make mistakes too. Seven percent is fine.",
                (
                    Choice(
                        "It may be, for small quotes. What would a wrong price on a 40,000 dollar quote cost you?",
                        2,
                        "Hmm. That one would hurt. But most are under a thousand.",
                        "You take the point seriously, and let the customer find the limit.",
                    ),
                    Choice(
                        "Machine errors are different, trust me.",
                        0,
                        "I don't see how.",
                        "'Trust me' asks for trust and gives no reason for it.",
                    ),
                    Choice(
                        "We could look at improving the accuracy first.",
                        1,
                        "How long will that take?",
                        "Reasonable, but it does nothing about the two-day wait.",
                    ),
                ),
            ),
            Turn(
                "So what can I have by Friday?",
                (
                    Choice(
                        "Nothing by Friday, I'm afraid. We need to be careful.",
                        0,
                        "Then I'll ask someone else.",
                        "A no without an alternative is only half an answer.",
                    ),
                    Choice(
                        "By Friday, a queue that shows small quotes first, each checked in one click. I'll count the errors for two weeks. If small quotes stay under 1 in 100, we can talk about sending those directly.",
                        2,
                        "That would clear most of the wait. Do it.",
                        "It solves the wait, and says what evidence would change your answer.",
                    ),
                    Choice(
                        "Maybe we can send only the small quotes without a check.",
                        1,
                        "Good, let's do that.",
                        "A smaller risk, but you still have no evidence for small quotes.",
                    ),
                ),
            ),
        ),
    ),
    Scenario(
        id="why-not-perfect",
        title="Explain the limits to a finance chief",
        setting=(
            "Your tool reads supplier invoices. On 400 checked invoices it was right on "
            "372. The finance chief has ten minutes."
        ),
        persona="Finance chief. Sharp, not technical, and dislikes long answers.",
        hidden=(
            "The current manual process gets about 4 in 100 wrong.",
            "What matters most is that no large payment is wrong.",
        ),
        headline=("93", "7 in 100", "seven in", "wrong"),
        technical_listener=False,
        turns=(
            Turn(
                "I hear that it makes mistakes. Why can't it be 100%?",
                (
                    Choice(
                        "The model is probabilistic, so token sampling and retrieval recall limit the F1.",
                        0,
                        "I didn't understand any of that.",
                        "Correct words for the wrong listener.",
                    ),
                    Choice(
                        "It reads like a fast new clerk. It was right on 93 of 100 invoices, and some scans can't be read by anyone. So we plan for the other 7.",
                        2,
                        "And where do those seven go?",
                        "A picture, a number, and the plan for what goes wrong.",
                    ),
                    Choice(
                        "It will be 100% once it has learned enough.",
                        0,
                        "When? Give me the date.",
                        "You have just promised something that nobody can deliver.",
                    ),
                ),
            ),
            Turn(
                "Seven in a hundred sounds terrible. We pay 50,000 invoices a year.",
                (
                    Choice(
                        "You're right to do that sum: that would be 3,500 a year. So it doesn't pay anything. A clerk confirms, and unclear ones are marked. How many do your clerks get wrong today?",
                        2,
                        "About four in a hundred, I think.",
                        "You accept the sum, show the safeguard, and ask for today's level.",
                    ),
                    Choice(
                        "Seven percent is good for this kind of system.",
                        0,
                        "Good for you, perhaps.",
                        "The customer's comparison is their own process, not other systems.",
                    ),
                    Choice(
                        "We can add more checks.",
                        1,
                        "What checks? At what cost?",
                        "The right direction, with nothing that the customer can picture.",
                    ),
                ),
            ),
            Turn(
                "What do you need from me?",
                (
                    Choice(
                        "Nothing, just your patience.",
                        0,
                        "I'm not known for that.",
                        "You wasted the one moment when the customer offered help.",
                    ),
                    Choice(
                        "Your support for the project.",
                        1,
                        "You have it. Is that all?",
                        "Too vague for anyone to act on.",
                    ),
                    Choice(
                        "One decision: above what amount should two people always check? I suggest 10,000. I'll show you the errors by amount on Thursday.",
                        2,
                        "Make it 5,000. See you on Thursday.",
                        "One clear decision, with a suggestion and a date.",
                    ),
                ),
            ),
        ),
    ),
    Scenario(
        id="nobody-uses-it",
        title="Listen to a user who says it's useless",
        setting=(
            "Week three of the permit pilot. The clerks have stopped opening your tool. "
            "You sit down with the lead clerk."
        ),
        persona="Lead clerk. Tired, polite, and sure that nobody will listen.",
        hidden=(
            "The tool asks for a second login on every use.",
            "The clerks were told that it would replace two of them.",
        ),
        headline=("listen", "show me", "tell me", "understand"),
        technical_listener=False,
        turns=(
            Turn(
                "Honestly? It's useless. We've gone back to the old way.",
                (
                    Choice(
                        "That's strange. It scored 91% in our tests.",
                        0,
                        "Then use it on your tests.",
                        "You defended the tool and learned nothing.",
                    ),
                    Choice(
                        "Thank you for saying so. Could you show me the last time you tried it?",
                        2,
                        "Fine. Look: login. Then login again. Every time.",
                        "One real example teaches more than any opinion.",
                    ),
                    Choice(
                        "I'm sorry. What features would you like?",
                        1,
                        "I don't know. One that works?",
                        "Kind, but users describe trouble better than they design features.",
                    ),
                ),
            ),
            Turn(
                "And anyway, why should we help to train our replacement?",
                (
                    Choice(
                        "I can't comment on staffing.",
                        1,
                        "That's what I thought.",
                        "Honest, but cold. The fear is now confirmed.",
                    ),
                    Choice(
                        "Nobody will lose a job, I promise.",
                        0,
                        "And who are you to promise that?",
                        "It isn't yours to promise.",
                    ),
                    Choice(
                        "That's a fair worry, and it isn't my decision. What I can say is what the pilot measures: missing documents, not people. I'll ask your manager to answer you directly this week.",
                        2,
                        "Nobody has told us that before.",
                        "You say what you know, what you don't, and who can answer.",
                    ),
                ),
            ),
            Turn(
                "So what happens now?",
                (
                    Choice(
                        "I'll fix the double login by Wednesday. Then may I sit with you for an hour on Thursday, and watch?",
                        2,
                        "Thursday at ten. Bring coffee.",
                        "A quick fix that shows you listened, then more watching.",
                    ),
                    Choice(
                        "I'll pass your feedback on to the team.",
                        0,
                        "Sure you will.",
                        "Nobody believes this sentence.",
                    ),
                    Choice(
                        "We'll run a training session for everyone.",
                        1,
                        "We know how it works. That's the problem.",
                        "Training is the answer to a different problem.",
                    ),
                ),
            ),
        ),
    ),
    Scenario(
        id="no-data-access",
        title="Get unstuck when security says no",
        setting=(
            "You need complaint letters to test your tool. The insurer's security lead "
            "has refused, and the pilot starts in three weeks."
        ),
        persona="Security lead. Careful, technical, and blamed for a leak last year.",
        hidden=(
            "Data may be used if it stays on the insurer's own machines.",
            "A review takes six weeks, but a small exception takes three days.",
        ),
        headline=("need", "letters", "test"),
        technical_listener=True,
        turns=(
            Turn(
                "The answer is no. You can't have customer letters.",
                (
                    Choice(
                        "Your director has already approved this project.",
                        0,
                        "Then your director can sign for the leak.",
                        "Going over someone's head makes an enemy whom you'll need later.",
                    ),
                    Choice(
                        "Could you make an exception, just this once?",
                        1,
                        "Everyone asks me that.",
                        "You ask for a favour, and offer nothing that lowers the risk.",
                    ),
                    Choice(
                        "Understood. They hold health details, so I'd be careful too. What would have to be true for a test to be safe?",
                        2,
                        "The data would have to stay on our machines.",
                        "You share the goal, and ask for the conditions.",
                    ),
                ),
            ),
            Turn(
                "And a full review takes six weeks.",
                (
                    Choice(
                        "I don't need everything. I need 200 letters with names removed, on your machine, deleted after 14 days. Does a smaller request go faster?",
                        2,
                        "A small one like that? Three days, on our form.",
                        "A smaller request with its own limits is easier to approve.",
                    ),
                    Choice(
                        "Six weeks will kill the project.",
                        0,
                        "That isn't my problem.",
                        "Pressure is not a reason.",
                    ),
                    Choice(
                        "All right, we'll wait for the review.",
                        1,
                        "I'll put you in the queue.",
                        "Polite, and the pilot has now lost its date.",
                    ),
                ),
            ),
            Turn(
                "What will you do until then?",
                (
                    Choice(
                        "We'll start with letters from another insurer that we worked with.",
                        0,
                        "You'd share ours too, then?",
                        "You have just shown how you treat a customer's data.",
                    ),
                    Choice(
                        "I'll write 40 invented letters with your handlers and build against those. I'll send you the form today, and the plan for deleting the data.",
                        2,
                        "Good. Copy me on the plan.",
                        "Work continues without the data, and the form is moving.",
                    ),
                    Choice(
                        "We'll work on other parts of the project.",
                        1,
                        "Fine.",
                        "Probably right, but say which parts, or it sounds like waiting.",
                    ),
                ),
            ),
        ),
    ),
    Scenario(
        id="one-more-thing",
        title="Hold the scope two weeks before the end",
        setting=(
            "Your pilot finds double payments. It ends in two weeks. The finance director "
            "asks for a chat window as well."
        ),
        persona="Finance director. Enthusiastic, generous with ideas, and pays for the project.",
        hidden=(
            "The director must show progress to the owners on the 20th.",
            "A one-page report would do that job better than a chat window.",
        ),
        headline=("two weeks", "pilot", "chat", "double"),
        technical_listener=False,
        turns=(
            Turn(
                "This is going so well! Could you add the chat window before the end?",
                (
                    Choice(
                        "I'm glad it's going well. What would you use the chat for first?",
                        2,
                        "I need to show the owners something on the 20th.",
                        "Find the need behind the request before you talk about time.",
                    ),
                    Choice(
                        "Of course. We'll fit it in.",
                        0,
                        "Wonderful! And maybe a phone version?",
                        "Each easy yes invites the next request.",
                    ),
                    Choice(
                        "No, that's not in the contract.",
                        0,
                        "I didn't expect to be talking to a lawyer.",
                        "Correct, and it costs you a friend.",
                    ),
                ),
            ),
            Turn(
                "Surely a chat window is only a few days of work?",
                (
                    Choice(
                        "It's much harder than you think.",
                        0,
                        "Then explain it to me.",
                        "It sounds like an excuse, because it gives no facts.",
                    ),
                    Choice(
                        "A demo, yes. One that you could trust with payments, about four weeks. If we start now, the double-payment check won't be finished.",
                        2,
                        "I don't want to lose that.",
                        "You show what the request costs, in things that the customer cares about.",
                    ),
                    Choice(
                        "We could try, but it's risky.",
                        1,
                        "I like people who try.",
                        "The customer heard a yes.",
                    ),
                ),
            ),
            Turn(
                "So what do I show the owners?",
                (
                    Choice(
                        "You could show them the current screens.",
                        1,
                        "They'll fall asleep.",
                        "It helps a little, but owners want results.",
                    ),
                    Choice(
                        "I'm sure they'll understand.",
                        0,
                        "You haven't met them.",
                        "You leave the customer alone with the problem.",
                    ),
                    Choice(
                        "One page: payments stopped, money saved, and what comes next. I'll send you a draft on the 15th. Chat goes on the list for after the pilot, and we'll decide with these results.",
                        2,
                        "Yes. That's what they'll want to see.",
                        "It meets the real need, and the idea is kept, not killed.",
                    ),
                ),
            ),
        ),
    ),
)

SCENARIO_IDS: tuple[str, ...] = tuple(item.id for item in SCENARIOS)
LETTERS = "abc"


def get_scenario(scenario_id: str) -> Scenario:
    for scenario in SCENARIOS:
        if scenario.id == scenario_id:
            return scenario
    raise KeyError(
        f"unknown role-play {scenario_id!r}; choose from {', '.join(SCENARIO_IDS)}"
    )


def best_choices(scenario: Scenario) -> str:
    return "".join(
        LETTERS[max(range(3), key=lambda index: turn.choices[index].points)]
        for turn in scenario.turns
    )


def play(scenario: Scenario, choices: Sequence[str]) -> Outcome:
    """Score three chosen replies, given as letters."""
    if len(choices) != len(scenario.turns) or any(
        len(letter) != 1 or letter not in LETTERS for letter in choices
    ):
        raise ValueError("choose a, b or c for each of the three turns")
    picked = [
        turn.choices[LETTERS.index(letter)]
        for turn, letter in zip(scenario.turns, choices)
    ]
    points = sum(choice.points for choice in picked)
    if points >= 5 and all(choice.points > 0 for choice in picked):
        ending = "The customer trusts you and has a plan."
    elif points >= 3:
        ending = "The customer is still talking to you, but is not sure."
    else:
        ending = "The customer will ask for someone else."
    return Outcome(
        points=points,
        best_possible=2 * len(scenario.turns),
        ending=ending,
        coaching=tuple(choice.coach for choice in picked),
    )
