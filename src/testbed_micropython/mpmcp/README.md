# MCP (Model Context Protocol) server for testbed_micropython.

The MCP server does NOT expose tools. It only provides the instructions and the skills.
All actions are done by the agent calling the `mpmcp` cli (see [cli.py](cli.py)):

* Every call runs the current python code. A long running MCP server would still run the old code after the code has been changed.
* Every command prints one JSON envelope `{"ok": ..., "result": ..., "error": ...}` to stdout.
* `mpmcp schema` prints the parameters of all commands as JSON Schema.
* `~/mpmcp_results/mpmcp.lock` prevents mpmcp commands from running in parallel.
* The server inserts the absolute path of `mpmcp` (same venv as the server) into the instructions.

Filename: `.mcp.json`

```json
{
    "mcpServers": {
        "mpmcp_server": {
            "command": "${HOME}/work_octoprobe/testbed_micropython/.venv/bin/python",
            "args": [
                "-m",
                "testbed_micropython.mpmcp.mpmcp_server"
            ]
        }
    }
}
```

Install with
```bash
pip install -e ".[mcp]"
```

```bash
python -m testbed_micropython.mpmcp.server
npx @modelcontextprotocol/inspector python -m testbed_micropython.mpmcp.server
```

## VSCode launch configuration for debugging

I added the configuration to [launch.json](.vscode/launch.json). I haven't run it yet.

- **Two entries**, after "mpmcp highlevel-list-tentacles":
  - **"mcp debug: listen"**: VS Code waits on port 5678 for the server to connect to it.
  - **"mcp debug: inspector"**: starts the Inspector with the server running under `debugpy --connect`. It uses `.venv/bin/python`, which already has debugpy.
- **A compound**, at the end of the file: **"mcp debug: inspector + debugger"** starts both together.

To use it, run the compound with F5, open the Inspector URL from the terminal and click **Connect**. Your breakpoints in the server code will then be hit.

The Inspector times out requests after about 10 s. If you'll pause on a breakpoint for longer, raise "Request Timeout" in the Inspector's **Configuration** panel.

