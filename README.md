# Focus Timer

A Pomodoro timer that runs in your terminal with a big block-digit clock and progress bar.

## How to run

```bash
python3 timer.py
```

## How it works

- **25 minutes** of focused work
- **5-minute** short break after each session
- **15-minute** long break after every 4 sessions
- Desktop notifications when each phase ends

## Keyboard controls

| Key | Action |
|-----|--------|
| `p` or `Space` | Pause / resume |
| `s` | Skip to next phase |
| `r` | Reset current phase |
| `q` | Quit |

## Requirements

- Python 3
- macOS (notifications use `osascript`)
