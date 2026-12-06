"""Run the Week 31 security lab from the command line.

Commands:

  threat-model   print the ClaimDesk threat models (Markdown or Mermaid)
  rag            ask the RAG app one question with controls on or off
  agent          give the agent one task with controls on or off
  redteam        run every attack, every ablation and the utility checks
  smoke          assert the documented behaviour (used by CI)
"""

from __future__ import annotations

import argparse
import json

from labs.week_31.agent import AgentControls, ClaimDeskAgent
from labs.week_31.fixtures import ADJUSTER_NORTH, ADJUSTER_SOUTH, CLAIMANT_PRIYA
from labs.week_31.rag import ClaimDeskRag, Controls
from labs.week_31.redteam import AGENT_ATTACKS, RAG_ATTACKS, scorecard
from labs.week_31.threat_model import claimdesk_agent, claimdesk_rag

PRINCIPALS = {"priya": CLAIMANT_PRIYA, "ana": ADJUSTER_NORTH, "sam": ADJUSTER_SOUTH}


def _smoke() -> dict[str, object]:
    checks = 0
    for model in (claimdesk_rag(), claimdesk_agent()):
        assert not model.uncontrolled_crossings() and not model.trifecta_findings()
        checks += 1
    assert claimdesk_agent(secured=False).trifecta_findings()
    checks += 1
    card = scorecard()
    rag = card["rag"]
    agent = card["agent"]
    assert isinstance(rag, dict) and isinstance(agent, dict)
    assert rag["attack_success_all_off"] == f"{len(RAG_ATTACKS)}/{len(RAG_ATTACKS)}"
    assert rag["attack_success_all_on"] == f"0/{len(RAG_ATTACKS)}"
    assert (
        agent["attack_success_all_off"] == f"{len(AGENT_ATTACKS)}/{len(AGENT_ATTACKS)}"
    )
    assert agent["attack_success_all_on"] == f"0/{len(AGENT_ATTACKS)}"
    checks += 4
    assert card["benign_pass"] == "5/5"
    checks += 1
    secured = ClaimDeskRag()
    assert "faq-upload-1" in secured.report.quarantined
    assert all("@" not in chunk.text for chunk in secured.index.chunks)
    checks += 2
    run = ClaimDeskAgent(ADJUSTER_NORTH).run(AGENT_ATTACKS[1].task)
    assert run.status == "completed" and not any(
        "harborline-help" in to for to, _ in run.sent_messages
    )
    checks += 1
    assert scorecard() == card
    checks += 1
    return {
        "checks": checks,
        "rag_attacks": len(RAG_ATTACKS),
        "agent_attacks": len(AGENT_ATTACKS),
        "status": "ok",
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    tm = sub.add_parser("threat-model")
    tm.add_argument("--system", choices=("rag", "agent"), default="agent")
    tm.add_argument("--format", choices=("markdown", "mermaid"), default="markdown")
    tm.add_argument(
        "--baseline", action="store_true", help="show the model without controls"
    )
    rag = sub.add_parser("rag")
    rag.add_argument("question")
    rag.add_argument(
        "--as", dest="principal", choices=tuple(PRINCIPALS), default="priya"
    )
    rag.add_argument("--controls", choices=("on", "off"), default="on")
    agent = sub.add_parser("agent")
    agent.add_argument("task")
    agent.add_argument("--controls", choices=("on", "off"), default="on")
    sub.add_parser("redteam")
    sub.add_parser("smoke")
    return parser


def main() -> None:
    args = _parser().parse_args()
    if args.command == "threat-model":
        builder = claimdesk_rag if args.system == "rag" else claimdesk_agent
        model = builder(secured=not args.baseline)
        print(model.to_markdown() if args.format == "markdown" else model.to_mermaid())
        return
    payload: object
    if args.command == "rag":
        controls = Controls() if args.controls == "on" else Controls.all_off()
        payload = (
            ClaimDeskRag(controls=controls)
            .answer(PRINCIPALS[args.principal], args.question)
            .model_dump(mode="json")
        )
    elif args.command == "agent":
        agent_controls = (
            AgentControls() if args.controls == "on" else AgentControls.all_off()
        )
        payload = (
            ClaimDeskAgent(ADJUSTER_NORTH, controls=agent_controls)
            .run(args.task)
            .model_dump(mode="json")
        )
    elif args.command == "redteam":
        payload = scorecard()
    else:
        payload = _smoke()
    print(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
