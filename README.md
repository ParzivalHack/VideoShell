# VideoShell - Easily turn your terminal session into a shareable MP4 video
Run your commands once, then replay them with animated typing and the output in order. Your desktop stays out of the picture.

VideoShell is a Python library and cli tool that records your shell session as you work. It saves locally the commands you run, what the terminal prints, and when it all happens. Since it never captures your screen, you can switch windows, check the docs, or get a notification halfway through, without any of that ending up in the video.

Finally reproduced that bug after ten tries? **Keep the take that worked.** You can trim long pauses, speed up the replay, mask sensitive text, or try any of six terminal themes, all from the same recording. Generate as many versions as you like, without running a single command again.

Great for **tutorials and courses**, **bug** and **vulnerability reports**, **video PoCs**, **documentation** and **articles**:)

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

Use Bash or Zsh on Linux and macOS, and PowerShell 5.1 (or PowerShell 7) with PSReadLine on Windows (`cmd.exe` isn't supported *yet*).

## Pick a look

By default, replay keeps your prompt and follows the recording OS. Choosing `--theme` gives the video a sample prompt for that platform, regardless of where you recorded it. The displayed user and hostname are illustrative. Commands still come from your recording.

<details>
<summary><strong>macOS</strong> · <code>--theme macos</code></summary>

Terminal with an indigo backdrop.

https://github.com/user-attachments/assets/999ea5f2-34e0-48f6-aa65-9d58fc27e71a

</details>

<details>
<summary><strong>Windows</strong> · <code>--theme windows</code></summary>

Windows Terminal with blue folds.

https://github.com/user-attachments/assets/bc0143d9-d183-4975-a7e8-137757c028c3

</details>

<details>
<summary><strong>Debian</strong> · <code>--theme debian</code></summary>

GNOME Terminal with teal hills.

https://github.com/user-attachments/assets/23acc004-e2c6-4dba-8088-e4afec10b51c

</details>

<details>
<summary><strong>Ubuntu</strong> · <code>--theme ubuntu</code></summary>

Ptyxis with purple waves.

https://github.com/user-attachments/assets/4e48e651-38f3-423f-a64c-c0b942141a05

</details>

<details>
<summary><strong>Kali</strong> · <code>--theme kali</code></summary>

QTerminal on Xfce.

https://github.com/user-attachments/assets/4bb16897-f1d8-4ef5-8ef3-d61c2ffbfdb4

</details>

<details>
<summary><strong>Arch</strong> · <code>--theme arch</code></summary>

A tiled foot terminal under Sway.

https://github.com/user-attachments/assets/257d67df-e0da-40bc-a9a7-78daf6106583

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
