"""
MCP server for testbed_micropython.

Uses the official MCP python sdk (mcp>=2), where 'FastMCP' was renamed to 'MCPServer'.

This server does NOT expose any tools: It only provides the instructions and the skills.
The agent calls the 'mpmcp' cli instead (see 'cli.py').
Rationale: Every cli call runs the current python code. A long running MCP server would
still run the old code after the code has been changed.
"""

from __future__ import annotations

import pathlib
import sys

from mcp.server.mcpserver import MCPServer

from testbed_micropython import __version__

from . import util_mcp_logging, util_mcp_skills

DIRECTORY_OF_THIS_FILE = pathlib.Path(__file__).parent
DIRECTORY_RESOURCES = DIRECTORY_OF_THIS_FILE / "resources"
SKILL_CATALOG = util_mcp_skills.SkillCatalog(DIRECTORY_RESOURCES / "skills")


def mpmcp_executable() -> pathlib.Path:
    """
    The 'mpmcp' cli in the same virtual environment as this server.
    Not resolved: '.venv/bin/python' is typically a symlink out of the venv.
    """
    return pathlib.Path(sys.executable).absolute().parent / "mpmcp"


def instructions() -> str:
    text = (DIRECTORY_RESOURCES / "instructions.md").read_text()
    return text.replace("{{MPMCP}}", str(mpmcp_executable())).replace(
        "{{VERSION}}", __version__
    )


mcp = MCPServer(
    name="testbed_micropython",
    version=__version__,
    instructions=instructions(),
    resources=list(SKILL_CATALOG.resources()),
    extensions=[SKILL_CATALOG.extension()],
)


def main() -> None:
    util_mcp_logging.mcp_init_logging(directory_logs=pathlib.Path.cwd())
    mcp.run()


if __name__ == "__main__":
    main()
