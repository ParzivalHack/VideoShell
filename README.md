# VideoShell - Turn your terminal session into a shareable MP4 video
Run your commands once, then replay them with animated typing and the output in order. Your desktop stays out of the picture.

Great for **tutorials**, **bug** and **vulnerability reports**, **video PoCs**, and those “how tf did you do that?” moments :)

## Quick start

```bash
videoshell start
echo "Hello from VideoShell"
videoshell stop # "exit" works as well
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

By default, replay keeps your prompt and follows the recording OS. Choosing `--theme` gives the video a sample prompt for that platform, regardless of where you recorded it. The displayed user and hostname are illustrative. Commands still come from your recording.

<details>
<summary><strong>macOS</strong> · <code>--theme macos</code></summary>

Terminal with an indigo backdrop.

https://github.com/user-attachments/assets/3a9e18f6-bcca-44c2-ac82-34084f386f27

</details>

<details>
<summary><strong>Windows</strong> · <code>--theme windows</code></summary>

Windows Terminal with blue folds.

https://github.com/user-attachments/assets/26d1d2a2-9aa1-449e-95f4-5fc31c5bd517

</details>

<details>
<summary><strong>Debian</strong> · <code>--theme debian</code></summary>

GNOME Terminal with teal hills.

https://github.com/user-attachments/assets/b4b4c8fd-19fa-42cf-b3fe-8e41c2b1497f

</details>

<details>
<summary><strong>Ubuntu</strong> · <code>--theme ubuntu</code></summary>

Ptyxis with purple waves.

https://github.com/user-attachments/assets/6eb4442c-c118-403d-994d-e0f70ee34e64

</details>

<details>
<summary><strong>Kali</strong> · <code>--theme kali</code></summary>

QTerminal on Xfce.

https://github.com/user-attachments/assets/e852cbed-3e11-4243-8381-8b83b5033145

</details>

<details>
<summary><strong>Arch</strong> · <code>--theme arch</code></summary>

A tiled foot terminal under Sway.

https://github.com/user-attachments/assets/8a2e4e76-af9c-44a8-a242-fbd8822548e7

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
| `--hide-path` | Shows `./Desktop` in every prompt. Also replaces exact copies of recognized absolute or home-relative prompt paths in commands and output. |
| `--speed FLOAT` | Sets playback speed. Defaults to `1`. |
| `--max-idle SECONDS` | Caps pauses before speed adjustment. Defaults to `2`. |
| `--redact REGEX` | Masks matches in the video. Repeat for more patterns. |
| `--watermark on\|off` | On by default. Choose `off` if you're really, really, *really* sure. |

## Render from Python

```python
from videoshell import render_session

digest = render_session("session.jsonl", "demo.mp4", theme="arch", hide_path=True, speed=1.5)
```

## Before you share

`--hide-path` uses a themed prompt even when the original prompt is unrecognized. Other paths, aliases and alternative spellings can still appear in the video. Use `--redact` for additional sensitive text. Neither option changes the saved session.

VideoShell uses a pseudo-terminal and temporary shell hooks to capture submitted commands and timed output. It doesn't save raw keystrokes or edit your shell config. Custom prompts, full-screen apps, unusual control sequences, and missing glyphs can affect replay.

**Printed secrets stay in the recording.** Owner-only sessions live in `~/.videoshell/<id>/session.jsonl`. Bash history filters are disabled in the recording shell. Redaction only changes the video and can miss text. Watch the replay before posting it.

Generation prints the session's SHA-256. Comparing it with a hash shared earlier can reveal changes. It can't prove a session is authentic.

[Apache 2.0 license](https://github.com/ParzivalHack/VideoShell/blob/main/LICENSE.md) · [DejaVu Sans Mono license](https://github.com/ParzivalHack/VideoShell/blob/main/src/videoshell/LICENSE_DEJAVU)
