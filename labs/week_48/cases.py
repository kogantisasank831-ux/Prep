"""Six customer cases for the open-ended round. Everything in them is fictional.

Each prompt is vague on purpose, and each asks for a solution that is not
quite the problem. The facts come out only when you ask about them.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Topic = Literal["goal", "people", "money", "process", "data", "limits"]
TOPICS: tuple[Topic, ...] = ("goal", "people", "money", "process", "data", "limits")


@dataclass(frozen=True)
class Fact:
    topic: Topic
    text: str
    keywords: tuple[str, ...]


@dataclass(frozen=True)
class Case:
    id: str
    title: str
    prompt: str
    facts: tuple[Fact, ...]
    twists: tuple[str, ...]
    trap: str
    first_slice: str


CASES: tuple[Case, ...] = (
    Case(
        id="lift-visits",
        title="Engineers who keep going back to the same lift",
        prompt=(
            "Halden Lifts looks after 9,200 lifts. Its engineers often have to go "
            "back to a lift they have just visited. The operations director wants "
            "an AI assistant on every engineer's phone that says how to fix the "
            "fault. What would you build?"
        ),
        facts=(
            Fact(
                "goal",
                "Success means fewer second visits within 14 days. Today it is 1,500 of 6,000 call-outs a quarter.",
                ("goal", "success", "measure", "metric", "target", "why now", "better"),
            ),
            Fact(
                "people",
                "180 engineers do the visits. Eleven dispatchers choose who goes and what the van carries.",
                ("who", "user", "engineer", "dispatcher", "team", "people"),
            ),
            Fact(
                "money",
                "A second visit costs about 180 pounds. Hospitals also charge a penalty after 24 hours.",
                ("cost", "money", "pound", "worth", "value", "penalty", "budget"),
            ),
            Fact(
                "process",
                "The caller describes the fault, a dispatcher books a visit, and the engineer finds out what is wrong on site.",
                (
                    "process",
                    "today",
                    "walk me",
                    "happen",
                    "step",
                    "currently",
                    "last time",
                ),
            ),
            Fact(
                "data",
                "Each job has a reason code and a free-text note. The code is a dropdown, and its first entry is 'diagnosis'.",
                (
                    "data",
                    "record",
                    "log",
                    "system",
                    "note",
                    "code",
                    "reason",
                    "history",
                ),
            ),
            Fact(
                "limits",
                "Only a certified engineer may decide that a lift is safe. Lift shafts have no phone signal.",
                (
                    "safety",
                    "rule",
                    "regulat",
                    "limit",
                    "signal",
                    "offline",
                    "wrong",
                    "risk",
                    "constraint",
                    "allowed",
                ),
            ),
        ),
        twists=(
            "The chief executive has already announced the phone assistant to customers.",
            "The best depot for a pilot has a manager who thinks this is a waste of time.",
        ),
        trap="The assistant helps with diagnosis, and most second visits happen because the part was not on the van.",
        first_slice="Suggest likely parts to the dispatcher before the van leaves, at one depot, for four weeks.",
    ),
    Case(
        id="building-permits",
        title="A city that wants AI to approve permits",
        prompt=(
            "The city of Marlow Bay takes 14 weeks to decide a home extension "
            "permit. The mayor wants AI to approve the simple ones. Where do you "
            "start?"
        ),
        facts=(
            Fact(
                "goal",
                "The mayor promised eight weeks by next autumn. Nobody has defined a simple permit.",
                ("goal", "success", "measure", "metric", "target", "why now", "simple"),
            ),
            Fact(
                "people",
                "Nine planners decide. Four clerks check that each application is complete. Home owners apply.",
                ("who", "user", "planner", "clerk", "team", "people", "applicant"),
            ),
            Fact(
                "money",
                "Builders charge owners for delay. A refused permit that is appealed costs the city about 4,000 dollars.",
                ("cost", "money", "dollar", "worth", "value", "appeal", "budget"),
            ),
            Fact(
                "process",
                "Of the 14 weeks, nine are spent waiting for missing documents. A planner's own work takes about five hours.",
                (
                    "process",
                    "today",
                    "walk me",
                    "happen",
                    "step",
                    "currently",
                    "waiting",
                    "time",
                    "long",
                ),
            ),
            Fact(
                "data",
                "Six years of applications as PDFs, with dates for each status. 62 in 100 arrive incomplete.",
                (
                    "data",
                    "record",
                    "log",
                    "system",
                    "document",
                    "pdf",
                    "history",
                    "incomplete",
                ),
            ),
            Fact(
                "limits",
                "By law a named planner must sign each decision, and applicants can ask for the reason.",
                (
                    "law",
                    "legal",
                    "rule",
                    "regulat",
                    "limit",
                    "wrong",
                    "risk",
                    "constraint",
                    "allowed",
                ),
            ),
        ),
        twists=(
            "A newspaper asks whether a robot will decide who can extend their home.",
            "The clerks fear that the tool will replace them.",
        ),
        trap="The mayor asks for faster decisions, and the time is lost in waiting for documents.",
        first_slice="Check completeness while the owner applies, for one permit type, with a clerk confirming each request.",
    ),
    Case(
        id="chilled-waste",
        title="A food wholesaler that throws too much away",
        prompt=(
            "Brackwater Foods supplies restaurants. It throws away 6% of its "
            "chilled food and wants a better demand forecast. How would you "
            "approach it?"
        ),
        facts=(
            Fact(
                "goal",
                "The finance chief wants waste at 4%, without more missed deliveries. Those are 2% today.",
                ("goal", "success", "measure", "metric", "target", "why now"),
            ),
            Fact(
                "people",
                "Fourteen buyers place the orders. Warehouse staff choose which box leaves first.",
                ("who", "user", "buyer", "warehouse", "team", "people"),
            ),
            Fact(
                "money",
                "Chilled sales are 40 million euros a year, so 6% waste is 2.4 million.",
                ("cost", "money", "euro", "worth", "value", "budget", "sales"),
            ),
            Fact(
                "process",
                "Staff take the nearest box. In a walk-round, one in three boxes that left was not the oldest.",
                (
                    "process",
                    "today",
                    "walk me",
                    "happen",
                    "step",
                    "currently",
                    "oldest",
                    "pick",
                ),
            ),
            Fact(
                "data",
                "Orders are recorded per day. Expiry dates are printed on the box and not in any system.",
                ("data", "record", "log", "system", "expiry", "history", "forecast"),
            ),
            Fact(
                "limits",
                "Food past its date must never leave. The warehouse is at 3 degrees, and staff wear gloves.",
                (
                    "safety",
                    "rule",
                    "regulat",
                    "limit",
                    "wrong",
                    "risk",
                    "constraint",
                    "allowed",
                ),
            ),
        ),
        twists=(
            "A software seller offers a forecasting product that promises 50% less waste.",
            "After two weeks, waste is down and missed deliveries are up.",
        ),
        trap="A forecast changes what is bought. It does nothing about old boxes being left behind.",
        first_slice="Record expiry dates on arrival for 20 products, and show pickers which box to take first.",
    ),
    Case(
        id="claims-letters",
        title="An insurer that is late with complaint replies",
        prompt=(
            "Tern Mutual must answer each complaint within 20 working days, and it "
            "misses that for one in five. It wants an LLM to write the replies. "
            "What do you propose?"
        ),
        facts=(
            Fact(
                "goal",
                "The regulator wants 95% on time by the end of March. Today it is 80%.",
                ("goal", "success", "measure", "metric", "target", "why now"),
            ),
            Fact(
                "people",
                "Thirty case handlers write replies. Claims staff in another building hold the evidence.",
                ("who", "user", "handler", "team", "people"),
            ),
            Fact(
                "money",
                "Each late case can bring a fine of about 750 pounds. There are 900 complaints a month.",
                ("cost", "money", "pound", "fine", "worth", "value", "budget"),
            ),
            Fact(
                "process",
                "Writing takes 40 minutes. Late cases have waited 11 days on average for a claims file.",
                (
                    "process",
                    "today",
                    "walk me",
                    "happen",
                    "step",
                    "currently",
                    "waiting",
                    "time",
                    "long",
                ),
            ),
            Fact(
                "data",
                "Complaints are in one system and claims files in another. They share a policy number, and 8% are typed wrongly.",
                ("data", "record", "log", "system", "file", "history", "match"),
            ),
            Fact(
                "limits",
                "Letters contain health details. A person must approve each reply, and the data must stay in the country.",
                (
                    "privacy",
                    "rule",
                    "regulat",
                    "limit",
                    "wrong",
                    "risk",
                    "constraint",
                    "allowed",
                    "security",
                ),
            ),
        ),
        twists=(
            "The security lead will not give you real complaints for six weeks.",
            "A handler shows you a draft that promises money the insurer does not owe.",
        ),
        trap="Writing takes 40 minutes of a 20-day process. The delay is the wait for the file.",
        first_slice="On day one, find and request the claims file for each new complaint, for one team.",
    ),
    Case(
        id="three-ledgers",
        title="A manufacturer with three finance systems",
        prompt=(
            "Osprey Components bought two companies and now has three finance "
            "systems. Suppliers are sometimes paid twice. The finance director "
            "wants one chat window over all three. What would you do in the first "
            "90 days?"
        ),
        facts=(
            Fact(
                "goal",
                "Stop paying twice. An audit found 310 double payments last year. The chat was one manager's idea.",
                (
                    "goal",
                    "success",
                    "measure",
                    "metric",
                    "target",
                    "why now",
                    "chat",
                ),
            ),
            Fact(
                "people",
                "Six payment clerks approve a daily payment run at 3 pm. The director reads a monthly report.",
                ("who", "user", "clerk", "team", "people", "director"),
            ),
            Fact(
                "money",
                "The 310 payments came to 1.9 million dollars. Ten of them made up 1.2 million. Most was recovered, slowly.",
                (
                    "cost",
                    "money",
                    "dollar",
                    "worth",
                    "value",
                    "budget",
                    "large",
                    "big",
                ),
            ),
            Fact(
                "process",
                "Each system checks for doubles inside itself. Nobody checks across the three before the run.",
                (
                    "process",
                    "today",
                    "walk me",
                    "happen",
                    "step",
                    "currently",
                    "check",
                ),
            ),
            Fact(
                "data",
                "All three can export a daily file. Supplier names differ, and 85% of suppliers have a tax number in all three.",
                (
                    "data",
                    "record",
                    "log",
                    "system",
                    "export",
                    "supplier",
                    "match",
                    "tax",
                ),
            ),
            Fact(
                "limits",
                "Nobody may write to the finance systems before the audit in May. A held payment can stop a production line.",
                (
                    "rule",
                    "audit",
                    "limit",
                    "wrong",
                    "risk",
                    "constraint",
                    "allowed",
                    "write",
                ),
            ),
        ),
        twists=(
            "One of the bought companies will not send its file.",
            "The check holds back an urgent payment, and a factory waits for steel.",
        ),
        trap="A chat window answers questions. It does not stop a payment at 3 pm.",
        first_slice="Compare the three daily files before 3 pm, and give clerks a short list of likely doubles, largest first.",
    ),
    Case(
        id="night-ward",
        title="Nurses who write notes after the shift ends",
        prompt=(
            "St. Aldric Hospital's nurses stay 50 minutes late to finish their "
            "notes. The hospital wants AI to listen on the ward and write the "
            "notes for them. How would you begin?"
        ),
        facts=(
            Fact(
                "goal",
                "The chief nurse wants nurses home on time. 23 nurses left last year, and many named late finishes.",
                ("goal", "success", "measure", "metric", "target", "why now"),
            ),
            Fact(
                "people",
                "140 ward nurses write the notes. The next shift and the doctors read them.",
                ("who", "user", "nurse", "doctor", "team", "people", "read"),
            ),
            Fact(
                "money",
                "Replacing one nurse costs about 30,000 pounds. Overtime is mostly unpaid.",
                ("cost", "money", "pound", "worth", "value", "budget", "overtime"),
            ),
            Fact(
                "process",
                "Nurses copy the same readings into three forms. That copying takes 28 of the 50 minutes.",
                (
                    "process",
                    "today",
                    "walk me",
                    "happen",
                    "step",
                    "currently",
                    "form",
                    "time",
                    "long",
                ),
            ),
            Fact(
                "data",
                "The readings are already in the monitoring system, and it has a read-only interface.",
                (
                    "data",
                    "record",
                    "log",
                    "system",
                    "reading",
                    "interface",
                    "history",
                ),
            ),
            Fact(
                "limits",
                "Patients have not agreed to be recorded. A wrong dose in a note can harm someone.",
                (
                    "privacy",
                    "safety",
                    "rule",
                    "consent",
                    "record patients",
                    "limit",
                    "wrong",
                    "risk",
                    "constraint",
                    "allowed",
                ),
            ),
        ),
        twists=(
            "A senior doctor has seen a demo of the listening product and loves it.",
            "In week two, a reading is copied to the wrong patient.",
        ),
        trap="Most of the late time is copying numbers that a computer already has. Nobody needs to be recorded.",
        first_slice="Fill the readings into one form on one ward, and let the nurse confirm them.",
    ),
)

CASE_IDS: tuple[str, ...] = tuple(case.id for case in CASES)


def get_case(case_id: str) -> Case:
    for case in CASES:
        if case.id == case_id:
            return case
    raise KeyError(f"unknown case {case_id!r}; choose from {', '.join(CASE_IDS)}")
