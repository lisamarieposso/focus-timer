#!/usr/bin/env python3
"""Pomodoro focus timer with terminal UI."""

import curses
import time
import subprocess
import sys
import os

WORK_MINS = 25
SHORT_BREAK_MINS = 5
LONG_BREAK_MINS = 15
LONG_BREAK_EVERY = 4

DIGITS = {
    "0": ["███", "█ █", "█ █", "█ █", "███"],
    "1": [" █ ", "██ ", " █ ", " █ ", "███"],
    "2": ["███", "  █", "███", "█  ", "███"],
    "3": ["███", "  █", "███", "  █", "███"],
    "4": ["█ █", "█ █", "███", "  █", "  █"],
    "5": ["███", "█  ", "███", "  █", "███"],
    "6": ["███", "█  ", "███", "█ █", "███"],
    "7": ["███", "  █", "  █", "  █", "  █"],
    "8": ["███", "█ █", "███", "█ █", "███"],
    "9": ["███", "█ █", "███", "  █", "███"],
    ":": [" ", "█", " ", "█", " "],
}


def notify(title, message):
    try:
        subprocess.Popen(
            ["osascript", "-e",
             f'display notification "{message}" with title "{title}" sound name "Glass"'],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
    except Exception:
        pass


def draw_digit(win, row, col, ch, color):
    lines = DIGITS.get(ch, ["   "] * 5)
    for i, line in enumerate(lines):
        try:
            win.addstr(row + i, col, line, color)
        except curses.error:
            pass


def draw_clock(win, row, col, minutes, seconds, color):
    time_str = f"{minutes:02d}:{seconds:02d}"
    x = col
    for ch in time_str:
        draw_digit(win, row, x, ch, color)
        x += 4 if ch != ":" else 2


def draw_progress(win, row, col, width, elapsed, total, color):
    filled = int((elapsed / total) * width) if total > 0 else 0
    bar = "█" * filled + "░" * (width - filled)
    pct = int((elapsed / total) * 100) if total > 0 else 0
    try:
        win.addstr(row, col, f"[{bar}] {pct:3d}%", color)
    except curses.error:
        pass


PHASES = ["work", "short_break", "long_break"]
PHASE_LABELS = {
    "work": "FOCUS",
    "short_break": "SHORT BREAK",
    "long_break": "LONG BREAK",
}
PHASE_DURATIONS = {
    "work": WORK_MINS * 60,
    "short_break": SHORT_BREAK_MINS * 60,
    "long_break": LONG_BREAK_MINS * 60,
}


def next_phase(phase, pomodoros_done):
    if phase == "work":
        if pomodoros_done % LONG_BREAK_EVERY == 0:
            return "long_break"
        return "short_break"
    return "work"


def main(stdscr):
    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.timeout(200)

    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_RED, -1)      # work
    curses.init_pair(2, curses.COLOR_GREEN, -1)    # break
    curses.init_pair(3, curses.COLOR_CYAN, -1)     # accent
    curses.init_pair(4, curses.COLOR_WHITE, -1)    # normal
    curses.init_pair(5, curses.COLOR_YELLOW, -1)   # paused

    phase = "work"
    pomodoros = 0
    elapsed = 0.0
    paused = False
    last_tick = time.time()

    while True:
        height, width = stdscr.getmaxyx()
        stdscr.erase()

        total = PHASE_DURATIONS[phase]
        remaining = max(0, total - int(elapsed))
        mins, secs = divmod(remaining, 60)

        work_color = curses.color_pair(1) | curses.A_BOLD
        break_color = curses.color_pair(2) | curses.A_BOLD
        phase_color = work_color if phase == "work" else break_color
        paused_color = curses.color_pair(5) | curses.A_BOLD

        clock_color = paused_color if paused else phase_color

        center_col = width // 2

        # Title
        label = PHASE_LABELS[phase]
        if paused:
            label += "  [PAUSED]"
        try:
            stdscr.addstr(2, center_col - len(label) // 2, label, clock_color)
        except curses.error:
            pass

        # Big clock
        clock_row = 4
        clock_col = center_col - 11
        draw_clock(stdscr, clock_row, clock_col, mins, secs, clock_color)

        # Progress bar
        bar_width = min(50, width - 12)
        bar_col = center_col - bar_width // 2 - 3
        draw_progress(stdscr, clock_row + 7, bar_col, bar_width, int(elapsed), total, phase_color)

        # Stats
        stats_row = clock_row + 9
        pomodoro_dots = "🍅" * pomodoros if pomodoros <= 8 else f"🍅 ×{pomodoros}"
        stats = f"Pomodoros completed: {pomodoros}  {pomodoro_dots}"
        try:
            stdscr.addstr(stats_row, center_col - len(stats) // 2, stats,
                          curses.color_pair(4))
        except curses.error:
            pass

        # Controls
        controls = "[p] pause/resume   [s] skip   [r] reset   [q] quit"
        try:
            stdscr.addstr(height - 2, center_col - len(controls) // 2, controls,
                          curses.color_pair(3))
        except curses.error:
            pass

        stdscr.refresh()

        # Handle input
        key = stdscr.getch()
        if key in (ord("q"), ord("Q")):
            break
        elif key in (ord("p"), ord("P"), ord(" ")):
            paused = not paused
            last_tick = time.time()
        elif key in (ord("s"), ord("S")):
            if phase == "work":
                pomodoros += 1
                notify("Pomodoro complete!", f"Time for a break. Session #{pomodoros} done.")
            phase = next_phase(phase, pomodoros)
            elapsed = 0.0
            last_tick = time.time()
        elif key in (ord("r"), ord("R")):
            elapsed = 0.0
            paused = False
            last_tick = time.time()

        # Tick
        now = time.time()
        if not paused:
            elapsed += now - last_tick
        last_tick = now

        # Phase complete
        if elapsed >= total:
            if phase == "work":
                pomodoros += 1
                notify("Pomodoro complete!", f"Great work! Session #{pomodoros} done. Time to rest.")
            else:
                notify("Break over!", "Time to focus again.")
            phase = next_phase(phase, pomodoros)
            elapsed = 0.0


def run():
    os.environ.setdefault("TERM", "xterm-256color")
    try:
        curses.wrapper(main)
    except KeyboardInterrupt:
        pass
    print("\nGood work! See you next session. 🍅")


if __name__ == "__main__":
    run()
