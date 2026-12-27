"""TalentPath CLI.

    talentpath run --employee data/examples/employee_0001.json
"""
from __future__ import annotations

import json
from pathlib import Path

import typer
from rich import print as rprint

app = typer.Typer(help="TalentPath — grounded multi-agent HR career-pathing")


@app.command()
def run(employee: Path = typer.Option(..., help="Path to an employee profile JSON")):
    """Run the full agent workflow for one employee profile."""
    from .agents.orchestrator import run as run_graph

    profile = json.loads(employee.read_text())
    request = profile.get("request", "Suggest a career path and the top skill gaps.")
    final = run_graph(request=request, employee=profile)
    rprint({"result": final.get("result"), "guardrails": final.get("guardrail_report")})
    rprint("[dim]tool calls:[/dim]", final.get("tool_calls"))
    if final.get("memory_delta"):
        rprint("[dim]memory:[/dim]", final["memory_delta"])


@app.command()
def graph(mermaid: bool = typer.Option(False, help="Emit Mermaid instead of ASCII")):
    """Print the compiled LangGraph pipeline (ASCII by default; --mermaid for Mermaid)."""
    from .agents.orchestrator import build_graph

    g = build_graph().get_graph()
    if mermaid:
        print(g.draw_mermaid())
        return
    try:
        print(g.draw_ascii())
    except Exception:  # grandalf not installed → fall back to Mermaid
        rprint("[dim](install the 'graph' extra for ASCII; showing Mermaid)[/dim]")
        print(g.draw_mermaid())


if __name__ == "__main__":
    app()
