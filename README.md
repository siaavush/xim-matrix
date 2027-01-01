# XIM MATRIX agent skill

Ask your agent to explain a XIM MATRIX profile, remap keys, build Smart Actions or tune aiming. It works from a Manager export and gives you a new copy to import. No device connection is needed.

> Swap F and R in `profile.txt`. Keep the timing and modifiers. Save a new copy and show me exactly what changed.

## Install with your agent

Give this prompt to an agent that can access your files and run terminal commands:

> Install `https://github.com/siaavush/xim-matrix` as a personal skill named `xim-matrix`. Check for an existing installation first. If you find one, show me its path and stop. Otherwise, clone the full repository into your skills directory. Confirm that you can load `SKILL.md` and find its bundled files. Do not connect to a device.

This repository is private. Sign in to GitHub on the machine where the agent runs. Never paste a token into chat.

## Install manually

Install on the machine where the agent runs. For a remote agent, use its host, not your laptop. Copying only [SKILL.md](SKILL.md) leaves out the tools and presets.

| Agent | Install folder | How to start a request |
| --- | --- | --- |
| [Hermes Agent](https://hermesagent.com/docs/user-guide/features/skills) | `~/.hermes/skills/xim-matrix` | `/xim-matrix` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/xim-matrix` | `/xim-matrix` |
| [GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills) | `~/.agents/skills/xim-matrix` | `Use the /xim-matrix skill.` |
| [OpenClaw](https://github.com/openclaw/openclaw/blob/main/docs/tools/skills.md) | `~/.openclaw/skills/xim-matrix` | `/skill xim-matrix` |
| [Codex CLI](https://learn.chatgpt.com/docs/build-skills) | `~/.agents/skills/xim-matrix` | `$xim-matrix` |

For **one agent**, clone into its folder from the table. For example, on macOS or Linux with Hermes:

```sh
git clone https://github.com/siaavush/xim-matrix.git ~/.hermes/skills/xim-matrix
```

Start a new session after installing. If the folder already exists, check its contents before making changes.

### Share one install across agents

If several agents run under the same user, use this **instead of** separate clones:

```sh
git clone https://github.com/siaavush/xim-matrix.git ~/.agents/skills/xim-matrix
```

- **Copilot CLI and Codex CLI** discover this folder directly. **OpenClaw** does too unless you changed `OPENCLAW_STATE_DIR`.
- **Claude Code:** Link the shared folder into `~/.claude/skills/` as `xim-matrix`. On macOS or Linux, if that name is unused, run `mkdir -p ~/.claude/skills && ln -s ~/.agents/skills/xim-matrix ~/.claude/skills/xim-matrix`.
- **Hermes:** Add `~/.agents/skills` to `skills.external_dirs` in the active profile's `config.yaml`. This exposes all skills in that directory. A profile-local copy takes precedence.

To update a Git installation, run `git pull --ff-only` inside the installed `xim-matrix` folder, then start a new session.

## Try it with a profile

1. In XIM MATRIX Manager, copy the full config for your game and platform. Save all three lines as `profile.txt` where the agent can read it.
2. Start with the command from your agent's row and ask: "Inspect `profile.txt`. Tell me the platform, movement keys and binding count. Don't edit anything or connect to Bluetooth."
3. Check that the answer matches Manager. Then ask for an edit. Paste the returned copy block into a duplicate config before replacing your original.

Use a full **XMC** export for profile settings. A single **XMMB** export only contains one binding. Paste it through **Add Binding**.

### More prompts

- "Compare the Hip and ADS curves. Does this profile inherit Hip settings?"
- "Explain what happens when I press Mouse Back, including every wait and release."
- "Bind F6 to both bumpers while held. If F6 is already used, stop and show me the current binding."
- "Change only Hip mouse sensitivity to 12.5 cm/360. Leave ADS and all bindings untouched."

## Requirements and limits

- **File editing:** The agent runs the bundled tools with Python 3.10+. No extra packages or manual Python commands are needed. Supported export versions: `20260714` and `20260930`.
- **Device access:** Optional. The agent's host needs Bluetooth access, the `bleak` package and supported firmware `7.00.20260930` on the XIM. A remote agent cannot use your laptop's Bluetooth by default.
- **Safety:** Direct writes skip Manager's import checks. Back up first. The `keep` operation permanently deletes omitted slots. See the [Bluetooth guide](ble.md) before requesting a device change.

If the skill is missing, check that `xim-matrix/SKILL.md` sits directly under the chosen skills directory. In Copilot CLI, run `/skills reload`, then `/skills get xim-matrix`. For OpenClaw, run `openclaw skills info xim-matrix` in a terminal.

See the [skill instructions](SKILL.md) for supported edits and the [field reference](fields.md) for units and storage limits.
