# Setup — what the engine needs

| Need | Why | Check |
|---|---|---|
| Python 3.10+ | the CLI | `python3 --version` |
| ffmpeg | render, mix, decode | `ffmpeg -version` |
| A bold sans font (Inter) | word cards, end card | `fc-match -f '%{file}\n' "Inter:weight=bold"` |
| fontconfig (`fc-match`) | finds installed fonts by name | `which fc-match` |
| faster-whisper (optional) | word timings | `launch-video transcribe --help` |

## macOS (Apple Silicon or Intel)

macOS ships Python 3.9 and no ffmpeg. Install Homebrew, then the rest:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

```bash
eval "$(/opt/homebrew/bin/brew shellenv)" && brew install ffmpeg python@3.12 fontconfig && brew install --cask font-inter
```

The Homebrew installer asks for the user's Mac password once. Run it in a terminal the user can see and let them type it; an agent never types passwords. Homebrew's installer also tells you to add `eval "$(/opt/homebrew/bin/brew shellenv)"` to `~/.zprofile`.

Then install the engine in its own environment:

```bash
python3.12 -m venv .venv && .venv/bin/pip install -e ".[dev]" && .venv/bin/python -m pytest
```

All tests should pass. If the font tests fail with "No bold sans font found", fontconfig or Inter is missing.

## Linux

```bash
sudo apt install ffmpeg python3 python3-venv fontconfig fonts-inter
```

## Without a local install

If the user cannot install anything, you can still do the script, the voice, the word timings, the music measurements and the shot list. Rendering waits for the install.
