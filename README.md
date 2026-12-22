# VideoShell - Turn your terminal session into a shareable MP4 video
Run your commands once, then replay them with animated typing, the original prompt, and the output in order. Your desktop stays out of the picture.

Great for **tutorials**, **bug** and **vulnerability reports**, **video PoCs**, and those “how tf did you do that?” moments :)

## Quick start

```bash
videoshell start
echo "Hello from VideoShell"
videoshell stop
videoshell --generate --title "First run"
```

Run `start` in your terminal and work as usual. Type `videoshell stop` or exit the child shell when you're done. Generate turns the latest session into a **1080p, 30 fps H.264 MP4** in the current directory. FFmpeg comes with the install. Replay never runs your commands again.

## Install

VideoShell requires Python 3.9 or newer. Use a virtual environment if you're installing into a system-managed Python.

**Windows x64 and Linux x86-64** (glibc 2.28+)

```sh
pip install videoshell
```

**macOS** (from source)

```sh
git clone https://github.com/ParzivalHack/VideoShell
cd VideoShell
pip install .
```

Use Bash or Zsh on Linux and macOS, and PowerShell 5.1 (or PowerShell 7) with PSReadLine on Windows (`cmd.exe` isn't supported).

## Pick a look

The theme follows the recording OS when available. Choose any of the six looks on any platform. Your prompt stays yours.

<details>
<summary><strong>macOS</strong> · <code>--theme macos</code></summary>

Terminal with an indigo backdrop.

<!-- Paste the macOS demo video URL here on its own line. -->

</details>

<details>
<summary><strong>Windows</strong> · <code>--theme windows</code></summary>

Windows Terminal with blue folds.

<!-- Paste the Windows demo video URL here on its own line. -->

</details>

<details>
<summary><strong>Debian</strong> · <code>--theme debian</code></summary>

GNOME Terminal with teal hills.

<!-- Paste the Debian demo video URL here on its own line. -->

</details>

<details>
<summary><strong>Ubuntu</strong> · <code>--theme ubuntu</code></summary>

Ptyxis with purple waves.

<!-- Paste the Ubuntu demo video URL here on its own line. -->

</details>

<details>
<summary><strong>Kali</strong> · <code>--theme kali</code></summary>

QTerminal on Xfce.

<!-- Paste the Kali demo video URL here on its own line. -->

</details>

<details>
<summary><strong>Arch</strong> · <code>--theme arch</code></summary>

A tiled foot terminal under Sway.

<!-- Paste the Arch demo video URL here on its own line. -->

</details>

## Make it yours

```sh
videoshell --generate --theme kali --title "Debugging a build" --speed 1.5 --max-idle 1
```

| Option | What it does |
| --- | --- |
| `--output-dir PATH` | Creates the folder if needed. Defaults to the current directory. |
| `--title TEXT` | Centers a title above the terminal. |
| `--title-color COLOR` | Accepts a name like `coral` or quoted hex like `"#ff5555"`. |
| `--theme NAME` | Picks a look from the demos above. |
| `--speed FLOAT` | Sets playback speed. Defaults to `1`. |
| `--max-idle SECONDS` | Caps pauses before speed adjustment. Defaults to `2`. |
| `--redact REGEX` | Masks matches in the video. Repeat for more patterns. |
| `--watermark on\|off` | On by default. Choose `off` if you're really, really, *really* sure. |

## Render from Python

```python
from videoshell import render_session

digest = render_session("session.jsonl", "demo.mp4", theme="arch", speed=1.5)
```

## Before you share

VideoShell uses a pseudo-terminal and temporary shell hooks to capture submitted commands and timed output. It doesn't save raw keystrokes or edit your shell config. Custom prompts, full-screen apps, unusual control sequences, and missing glyphs can affect replay.

**Printed secrets stay in the recording.** Owner-only sessions live in `~/.videoshell/<id>/session.jsonl`. Bash history filters are disabled in the recording shell. Redaction only changes the video and can miss text. Watch the replay before posting it.

Generation prints the session's SHA-256. Comparing it with a hash shared earlier can reveal changes. It can't prove a session is authentic.

[Apache 2.0 license](https://github.com/ParzivalHack/VideoShell/blob/main/LICENSE.md) · [DejaVu Sans Mono license](https://github.com/ParzivalHack/VideoShell/blob/main/src/videoshell/LICENSE_DEJAVU)
