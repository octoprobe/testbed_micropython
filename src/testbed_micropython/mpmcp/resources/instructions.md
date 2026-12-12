# Instructions for testbed_micropython MCP server

Octoprobe HIL (hardware in the loop) testbed for MicroPython. Documentation: https://www.octoprobe.org

A tentacle is a PCB which hosts a MicroPython board (the DUT: device under test).
The infrastructure side of the tentacle (PICO_INFRA, a RP2040) controls the switches of the tentacle:

* 'dut': USB power of the DUT. When powered, the DUT typically provides a serial port like /dev/ttyACM4.
* 'infra', 'infraboot': Power and boot button of PICO_INFRA.
* 'proberun', 'probeboot': Run and boot button of PICO_PROBE (tentacle >= v0.6).
* 'led_error', 'led_active': LEDs.
* 'relay1'..'relay7': Relays connecting the DUT to the octobus/gadgets.

A tentacle is identified by its serial, for example 'de6528b3cb38-5f33'. A unique suffix like '5f33' is accepted too.
Use 'mpmcp highlevel-list-tentacles' to find the connected tentacles and the serial port of their DUT.

## The 'mpmcp' command line tool

This MCP server does NOT provide tools. All actions are done by calling the command line tool 'mpmcp' using Bash.

* 'mpmcp' is: `{{MPMCP}}` (version {{VERSION}}). Always call it with this absolute path, it is not on the PATH.
  In these instructions and in the skills, 'mpmcp' stands for this absolute path.
* `mpmcp --help`: Lists the commands.
* `mpmcp schema`: The parameters of all commands as JSON Schema. `mpmcp schema <command>`: Only one command.
  The property 'cli' gives the command line syntax. Example: `"cli": "--log-folder VALUE"`.
* Command names use dashes: `mpmcp highlevel-build-flash --serial 4721 --firmware-build ./micropython --log-folder ...`
* Every command prints exactly one JSON envelope to stdout. Logging goes to stderr.

```json
{"ok": true, "result": {...}, "error": null}
{"ok": false, "result": {...} or null, "error": "TransportError('failed to access /dev/ttyACM15')"}
```

* The exit code is 0 if `ok` is true, else 1.
* `ok` is false if the command failed, including `"outcome_success": false` in `result`. You must stop processing if `"ok": false`!
* Usage errors (unknown command, missing or invalid option) are returned as envelope too: Check the parameters using `mpmcp schema <command>`.
* 'mpmcp highlevel-build-flash' may take several minutes: Run it in the foreground with the maximum Bash timeout of 10 minutes.

## Parallelims NOT supported

* Never run mpmcp commands in parallel! Wait till one is finished and then start the new one.
* A lock enforces this: A second command returns `"ok": false` with the error 'Another mpmcp command is running'. Wait and retry, do not delete the lock.

## Directory structure

The directories created by the mpmcp tools MUST follow this layout:

```
.
├── micropython/                     # git clone of https://github.com/micropython/micropython.git
├── micropython_tests/               # optional: modified testsuite clone
└── mpmcp_results/
    ├── PROTOCOL.md                  # append prompts and mpmcp calls here
    ├── TESTRESULTS_SUMMARY.md
    └── <tentacle_label>_<hhmmss>_<commit_tag>/
        ├── log_folder/              # 'mpmcp highlevel-build-flash --log-folder' parameter
        ├── agent_results/           # agent test results
        └── mpmcp/
            ├── highlevel-list-tentacles_in.json       # the mpmcp command line
            ├── highlevel-list-tentacles_return.json   # the JSON envelope returned from mpmcp
            ├── highlevel-build-flash_in.json          # the mpmcp command line
            └── highlevel-build-flash_return.json      # the JSON envelope returned from mpmcp
```

Rules:

* Maintain the directory structure above
* Do not store files outside this directory structure
* Store all test results
* <hhmmss>: The timestamp at the time the directory was created
* '<command>_in.json': The mpmcp command line as `{"argv": ["mpmcp", "highlevel-build-flash", "--serial", "4721", ...]}`.
* '<command>_return.json': The JSON envelope printed by mpmcp, saved 1:1. Example: `mpmcp highlevel-list-tentacles | tee .../mpmcp/highlevel-list-tentacles_return.json`.
* If a command is called several times in the same directory: Append a counter, for example 'mediumlevel-flash_2_return.json'.

## mpmcp highlevel-build-flash

### Sequence

* Create the folder '<tentacle_label>_<hhmmss>_<commit_tag>/log_folder'.
* Now run 'mpmcp highlevel-build-flash --log-folder ...' and pass given folder.
* This ensures that the user can see the logfiles growing.

## Git commits and tags

Rationale: A commit hash is not intuitive for a human brain. Therefore tag all commits you use to compile firmware and run tests.
When working in a git repository (e.g. a MicroPython clone):

* When using a commit to compile firmware and run tests: Tag this commit
* A <commit_tag> has the structure: <mpmcpyyyy-MM-dd>_<label>. The <label> could be `last_working_commit` or `first_commit_with_error`. Full example: `2026-11-15_last_working_commit`
* If a commit is related to a PR (for example https://github.com/micropython/micropython/pull/19967): Add the PR number to the <commit_tag>. For example: `mpmcp2026-11-15_PR19967` or `mpmcp2026-11-15_last_commit_before_PR19967`
* Never push to git.


## TESTRESULTS_SUMMARY.md

Create a table with columns:
* Tentacle: <tentacle_label>
* Commit: <commit_tag>
* Time: <hhmmss>
* Outcome: For example 'Same crash as issue'

After each test running against a tentacle append a line to this table
