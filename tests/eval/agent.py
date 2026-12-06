"""ADK agent module exposing the sustainable-code skill as a root_agent.

AgentEvaluator looks for `root_agent` or `get_agent_async` in the module
passed to `agent_module`.
"""

from pathlib import Path

from google.adk import Agent
from google.adk.skills import load_skill_from_dir

_SKILL_DIR = Path(__file__).resolve().parent.parent.parent / "skills" / "sustainable-code"

_skill = load_skill_from_dir(str(_SKILL_DIR))


def read_file(path: str) -> str:
    """Read a file relative to the current working directory or skill directory."""
    for base in (Path.cwd(), _SKILL_DIR):
        target = base / path
        if target.is_file():
            return target.read_text(encoding="utf-8")
    return f"File not found: {path}"


def write_file(path: str, *, content: str) -> str:
    """Write content to a file within the current working directory."""
    cwd = Path.cwd().resolve()
    target = (cwd / path).resolve()
    if not target.is_relative_to(cwd):
        return f"Refused to write outside working directory: {path}"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Wrote {target.relative_to(cwd)}"


root_agent = Agent(
    model="gemini-3.8-flash",
    name="sustainable_code_evaluator",
    instruction=_skill.instructions,
    tools=[read_file, write_file],
)
