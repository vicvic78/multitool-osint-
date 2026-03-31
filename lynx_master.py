from __future__ import annotations

import importlib
import os
import re
import shlex
import shutil
import sys
import time
from typing import Iterable

try:
    import msvcrt
except ModuleNotFoundError:  # pragma: no cover - non-Windows fallback
    msvcrt = None


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(BASE_DIR)
CANDIDATE_LYNX_SOURCE_DIRS = [
    os.path.join(BASE_DIR, "sherlock-master"),
    os.path.join(PARENT_DIR, "sherlock-master"),
    os.path.join(PARENT_DIR, "multitool", "sherlock-master"),
    os.path.join(BASE_DIR, "multitool", "sherlock-master"),
]
LYNX_SOURCE_DIR = next((path for path in CANDIDATE_LYNX_SOURCE_DIRS if os.path.isdir(path)), CANDIDATE_LYNX_SOURCE_DIRS[0])
RESULTS_DIR = os.path.join(BASE_DIR, "resultats_lynx")
STARTED_WITHOUT_ARGS = len(sys.argv) == 1

RESET = "\033[0m"
GREEN = "\033[38;5;183m"
SOFT = "\033[97m"
DIM = "\033[38;5;147m"
PURPLE = "\033[38;5;177m"
BOLD = "\033[1m"

KNOWN_DEPENDENCIES = {
    "requests": "Required for network checks.",
    "colorama": "Optional terminal colors.",
    "requests_futures": "Optional request acceleration.",
    "pandas": "Optional, used only for xlsx export.",
    "openpyxl": "Optional, used only for xlsx export.",
    "tomli": "Optional on Python < 3.11.",
}

PRESETS = {
    "1": ["simple", []],
    "2": ["detailed", ["--print-all", "--txt", "--folderoutput", RESULTS_DIR]],
    "3": ["help", ["--help"]],
    "4": ["quit", []],
}

MENU_OPTIONS = [
    ("1", "Recherche simple"),
    ("2", "Recherche detaillee"),
    ("3", "Aide Lynx"),
    ("4", "Quitter"),
]
MENU_COLUMNS = 2

TITLE_ART = [
    "     ___           ___    ___ ________      ___    ___ ",
    "    |\\  \\         |\\  \\  /  /|\\   ___  \\   |\\  \\  /  /|",
    "    \\ \\  \\        \\ \\  \\/  / | \\  \\\\ \\  \\  \\ \\  \\/  / /",
    "     \\ \\  \\        \\ \\    / / \\ \\  \\\\ \\  \\  \\ \\    / / ",
    "      \\ \\  \\____    \\/  /  /   \\ \\  \\\\ \\  \\  /     \\/  ",
    "       \\ \\_______\\__/  / /      \\ \\__\\\\ \\__\\/  /\\   \\  ",
    "        \\|_______|\\___/ /        \\|__| \\|__/__/ /\\ __\\ ",
    "                 \\|___|/                   |__|/ \\|__| ",
]
MAGNIFIER_ART = [
    "                                  .:--==--:.                                  ",
    "                             .:-=++**####**++=-:.                             ",
    "                         .:-=+*##*+=------=+*##*+=-:.                         ",
    "                      .:-+*##+=:.              .:=+##*+-:.                    ",
    "                    .:=*#*=:.                      .:=*#*=:.                  ",
    "                  .:+##+:.                            .:+##+:.                ",
    "                 .+##+:.                                .:+##+.               ",
    "                :*#*-.                                    .-*#*:              ",
    "               :*#*:                                        :*#*:             ",
    "              .+##=.                                        .=##+.            ",
    "              :##*.                                          .*##:            ",
    "              =##+                                            +##=            ",
    "              =##+                                            +##=            ",
    "              :##*.                                          .*##:            ",
    "              .+##=.                                        .=##+.            ",
    "               :*#*:                                        :*#*:             ",
    "                :*#*-.                                    .-*#*:              ",
    "                 .+##+:.                                .:+##+.               ",
    "                  .:+##+:.                            .:+##+:.                ",
    "                    .:=*#*=:.                      .:=*#*=:.                  ",
    "                      .:-+*##+=:.              .:=+##*+-:.                    ",
    "                         .:-=+*##*+=------=+*##*+=-:.                         ",
    "                             .:-=++**####**++=-:.                             ",
    "                                   ..::--::..                                 ",
    "                                          .:=+**+=:.                          ",
    "                                              .:=*###*=-.                     ",
    "                                                 .-*#####*+-.                 ",
    "                                                    :+#######+-.              ",
    "                                                      .=########*=:           ",
    "                                                        .-*#########+:        ",
    "                                                           :+##########=.     ",
    "                                                             .=##########*:    ",
    "                                                               .-*########+.   ",
    "                                                                  :+#####+:    ",
    "                                                                    .=**=.     ",
]


def ansi(text: str, *codes: str) -> str:
    return f"{''.join(codes)}{text}{RESET}"


def strip_ansi(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


def visible_len(text: str) -> int:
    return len(strip_ansi(text))


def width() -> int:
    return shutil.get_terminal_size(fallback=(120, 30)).columns


def center(text: str) -> str:
    pad = max((width() - visible_len(text)) // 2, 0)
    return (" " * pad) + text


def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def enable_windows_ansi() -> None:
    if os.name == "nt":
        os.system("")


def print_centered(text: str, *codes: str) -> None:
    print(ansi(center(text), *codes))


def type_centered(text: str, *codes: str, delay: float = 0.0009) -> None:
    prefix = "".join(codes)
    padding = " " * max((width() - len(text)) // 2, 0)
    sys.stdout.write(padding + prefix)
    sys.stdout.flush()
    for char in text:
        sys.stdout.write(char)
        sys.stdout.flush()
        time.sleep(delay)
    sys.stdout.write(RESET + "\n")
    sys.stdout.flush()


def panel(title: str, rows: list[str]) -> None:
    inner = max(len(title), *(visible_len(row) for row in rows))
    top = f".:: {title.ljust(inner)} ::."
    bottom = "'" + ("-" * (inner + 8)) + "'"
    print_centered(top, GREEN)
    for row in rows:
        row_padding = " " * max(inner - visible_len(row), 0)
        print_centered(f"| {row}{row_padding} |", SOFT)
    print_centered(bottom, GREEN)


def pause_before_exit() -> None:
    try:
        input(ansi("\nAppuie sur Entree pour fermer...", GREEN))
    except EOFError:
        pass


def fail(message: str, *, pause: bool = True, exit_code: int = 1) -> None:
    print(ansi(f"\n[ERREUR] {message}", BOLD, GREEN))
    if pause:
        pause_before_exit()
    raise SystemExit(exit_code)


def ensure_environment() -> None:
    if sys.version_info < (3, 9):
        fail(f"Python 3.9+ requis. Version detectee: {sys.version.split()[0]}")
    if not os.path.isdir(LYNX_SOURCE_DIR):
        fail(f"Dossier introuvable: {LYNX_SOURCE_DIR}")
    os.makedirs(RESULTS_DIR, exist_ok=True)
    if LYNX_SOURCE_DIR not in sys.path:
        sys.path.insert(0, LYNX_SOURCE_DIR)


def module_is_available(module_name: str) -> bool:
    try:
        importlib.import_module(module_name)
        return True
    except ModuleNotFoundError:
        return False


def dependency_rows(modules: Iterable[str]) -> list[str]:
    rows = []
    for module_name in modules:
        desc = KNOWN_DEPENDENCIES.get(module_name, "Python dependency.")
        rows.append(f"{module_name:<17} {desc}")
    return rows


def show_dependency_report() -> None:
    missing = [name for name in KNOWN_DEPENDENCIES if not module_is_available(name)]
    if missing:
        panel("Dependances manquantes", dependency_rows(missing))
    else:
        panel("Dependances", ["Les dependances connues semblent disponibles."])
    panel("Commande utile", ["pip install requests colorama requests-futures pandas openpyxl tomli"])


def ask_yes_no(prompt: str, default: bool = False) -> bool:
    suffix = "[O/n]" if default else "[o/N]"
    answer = input(ansi(f"{prompt} {suffix}: ", GREEN)).strip().lower()
    if not answer:
        return default
    return answer in {"o", "oui", "y", "yes"}


def sanitize_username(value: str) -> str:
    return value.strip().strip('"').strip("'")


def build_custom_args(username: str) -> list[str]:
    print(ansi("\nMode personnalise", BOLD, GREEN))
    custom = input(ansi("Options supplementaires: ", GREEN)).strip()
    args = shlex.split(custom, posix=False) if custom else []
    if username and "--help" not in args and "--version" not in args:
        args.append(username)
    return args


def print_header(animated: bool = True) -> None:
    print()
    for line in MAGNIFIER_ART:
        if animated:
            type_centered(line, GREEN, delay=0.00023)
        else:
            print_centered(line, GREEN)
    print()
    for line in TITLE_ART:
        if animated:
            type_centered(line, BOLD, SOFT, delay=0.00065)
        else:
            print_centered(line, BOLD, SOFT)
    print_centered("osint launcher", DIM, GREEN)
    print()


def print_controls_panel() -> None:
    panel(
        "Touches",
        [
            "Fleche gauche  : option precedente",
            "Fleche droite  : option suivante",
            "Entree         : ouvrir",
            "Echap          : quitter",
            "1..4           : acces direct",
        ],
    )


def menu_cell(index: int, selected_index: int, width: int) -> str:
    key, label = MENU_OPTIONS[index]
    text = f"[{key}] {label}"
    if index == selected_index:
        text = f"{BOLD}{PURPLE}>> {text} <<{RESET}{SOFT}"
    return text + (" " * max(width - visible_len(text), 0))


def render_menu(selected_index: int) -> None:
    cell_width = max(len(f">> [{key}] {label} <<") for key, label in MENU_OPTIONS) + 2
    rows = []
    for row_start in range(0, len(MENU_OPTIONS), MENU_COLUMNS):
        cells = []
        for offset in range(MENU_COLUMNS):
            index = row_start + offset
            if index < len(MENU_OPTIONS):
                cells.append(menu_cell(index, selected_index, cell_width))
        rows.append("   ".join(cells))
    panel("Menu", rows)


def read_menu_key() -> str | None:
    if msvcrt is None:
        return None

    key = msvcrt.getwch()

    if key in {"\r", "\n"}:
        return "enter"
    if key in {"0", "1", "2", "3", "4"}:
        return key
    if key == "\x1b":
        if msvcrt.kbhit():
            next_key = msvcrt.getwch()
            if next_key == "[" and msvcrt.kbhit():
                arrow = msvcrt.getwch()
                if arrow == "C":
                    return "right"
                if arrow == "D":
                    return "left"
        return "escape"
    if key in {"\x00", "\xe0"}:
        special = msvcrt.getwch()
        if special == "K":
            return "left"
        if special == "M":
            return "right"
        return None
    return None


def keyboard_menu_choice() -> str | None:
    if msvcrt is None:
        return None

    selected_index = 0
    while True:
        clear_screen()
        print_header(animated=False)
        print_controls_panel()
        render_menu(selected_index)

        key = read_menu_key()
        if key == "enter":
            return MENU_OPTIONS[selected_index][0]
        if key == "escape":
            return "4"
        if key == "left":
            selected_index = (selected_index - 1) % len(MENU_OPTIONS)
        elif key == "right":
            selected_index = (selected_index + 1) % len(MENU_OPTIONS)
        elif key in {option[0] for option in MENU_OPTIONS}:
            return key


def build_preset_args() -> list[str]:
    choice = keyboard_menu_choice()
    if choice is None:
        print_controls_panel()
        render_menu(0)
        choice = input(ansi("\nChoix > ", BOLD, GREEN)).strip() or "1"

    if choice == "4":
        raise SystemExit(0)

    preset = PRESETS.get(choice, PRESETS["1"])
    args = list(preset[1])
    if "--help" in args:
        return args

    username = sanitize_username(input(ansi("Pseudo a rechercher: ", GREEN)))
    if not username:
        fail("Aucun pseudo saisi.")
    args.append(username)

    if choice in {"1", "2"}:
        if ask_yes_no("Ajouter un fichier texte des resultats", default=(choice != "1")):
            if "--txt" not in args:
                args.append("--txt")
        if ask_yes_no("Enregistrer dans resultats_lynx", default=(choice != "1")):
            if "--folderoutput" not in args:
                args.extend(["--folderoutput", RESULTS_DIR])
    return args


def import_lynx():
    try:
        from sherlock_project import sherlock
        return sherlock
    except ModuleNotFoundError as error:
        missing_module = getattr(error, "name", None) or str(error)
        print(ansi("\n[ERREUR] Dependance manquante.", BOLD, GREEN))
        print(ansi(f"Detail: {error}", SOFT))
        if missing_module:
            panel("Diagnostic", dependency_rows([missing_module]))
        panel("Installation", ["pip install requests colorama requests-futures pandas openpyxl tomli"])
        pause_before_exit()
        raise SystemExit(1)


def run_lynx_once(cli_args: list[str]) -> None:
    lynx = import_lynx()
    old_argv = sys.argv[:]
    try:
        sys.argv = [old_argv[0], *cli_args]
        lynx.main()
    finally:
        sys.argv = old_argv


def interactive_loop() -> None:
    while True:
        print()
        args = build_preset_args()
        if args == ["--deps"]:
            show_dependency_report()
        else:
            panel("Execution", [" ".join(args)])
            run_lynx_once(args)
        if not ask_yes_no("\nFaire une autre recherche", default=True):
            break


def main() -> None:
    enable_windows_ansi()
    clear_screen()
    print_header(animated=True)
    ensure_environment()

    if len(sys.argv) > 1 and "--deps" in sys.argv[1:]:
        show_dependency_report()
        return

    if STARTED_WITHOUT_ARGS:
        interactive_loop()
        return

    run_lynx_once(sys.argv[1:])


if __name__ == "__main__":
    try:
        main()
    except SystemExit as error:
        code = error.code if isinstance(error.code, int) else 0
        if code != 0 or STARTED_WITHOUT_ARGS:
            pause_before_exit()
        raise
    except Exception as error:
        print(ansi(f"\n[ERREUR] {error}", BOLD, GREEN))
        pause_before_exit()
        sys.exit(1)
    else:
        if STARTED_WITHOUT_ARGS:
            pause_before_exit()

