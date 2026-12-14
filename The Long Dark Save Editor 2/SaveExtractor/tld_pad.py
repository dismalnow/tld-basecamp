"""List the game's own layout for a pad, by control or by action."""

import argparse
import sys
from collections import defaultdict
from pathlib import Path
from typing import DefaultDict, Dict, List, Optional, Sequence, Tuple

import tld_pad_data as data
from tld_keys import ACTIONS
from tld_settings import format_table

PADS: Tuple[str, ...] = (*data.GAMEPAD_NAMES, *data.PAD_TITLES)
DEFAULT_PAD: str = PADS[0]


def _pad_controls(pad: str) -> Tuple[str, str, Dict[int, str]]:
    """The map key, its heading, and the pad's control names in map order."""
    if pad in data.GAMEPAD_NAMES:
        title, labels = data.GAMEPAD_NAMES[pad]
        controls = {number: labels[number] for number, _ in data.PAD_CONTROLS["gamepad"] if number in labels}
        return "gamepad", f"Pad: {title}, on the map for a standard gamepad.", controls
    if pad == "gamepad":
        heading = "Pad: a standard gamepad, with the names of the game's input library."
    else:
        heading = f"Pad: {data.PAD_TITLES[pad]}, on its own map."
    return pad, heading, dict(data.PAD_CONTROLS[pad])


def layout_lines(pad: str = DEFAULT_PAD, by_action: bool = False) -> List[str]:
    """List the game's map using the controls available on this pad."""
    map_name, heading, controls = _pad_controls(pad)
    lines = [f"The game's own layout for a pad, game v{data.PAD_VERSION.split()[0]}.", heading]
    actions_by_control: DefaultDict[int, List[str]] = defaultdict(list)
    controls_by_action: DefaultDict[int, List[str]] = defaultdict(list)
    hidden = 0
    for number, action in data.PAD_BINDINGS[map_name]:
        if number not in controls:
            hidden += 1
            continue
        actions_by_control[number].append(ACTIONS[action])
        controls_by_action[action].append(controls[number])

    if by_action:
        lines.extend(format_table(("Action", "ID", "Control"), [
            (ACTIONS[action], str(action), ", ".join(controls_by_action.get(action, [])))
            for action in sorted(ACTIONS)]))
    else:
        lines.extend(format_table(("Control", "Actions"), [
            (name, ", ".join(actions_by_control[number]))
            for number, name in controls.items() if number in actions_by_control]))
        unused = [name for number, name in controls.items() if number not in actions_by_control]
        lines.append("Without an action: " + ", ".join(unused) if unused else "Every control has an action.")
        missing = [ACTIONS[action] for action in sorted(ACTIONS.keys() - controls_by_action.keys())]
        if missing:
            count = len(missing)
            words = "known action has" if count == 1 else "known actions have"
            lines.append(f"{count} {words} no control on this pad: " + ", ".join(missing))
        else:
            lines.append("Every known action has a control on this pad.")
    if hidden == 1:
        lines.append("1 binding of the map is on a control that this pad does not have.")
    elif hidden:
        lines.append(f"{hidden} bindings of the map are on controls that this pad does not have.")
    lines.append("A settings file holds no map for a pad. This is what a pad does when it reaches the game "
                 "without a layout of Steam.")
    return lines


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    layout = commands.add_parser("layout", help="list the game's own map for a pad")
    layout.add_argument("pad", nargs="?", choices=PADS, default=DEFAULT_PAD, metavar="PAD",
                        help=f"the pad to list ({', '.join(PADS)}). The default is {DEFAULT_PAD}")
    layout.add_argument("--by-action", action="store_true", help="list each action and the controls that do it")
    check = commands.add_parser("check",
                                help="compare the tables with an installed game. Needs the package UnityPy")
    check.add_argument("--game-dir", type=Path, metavar="FOLDER",
                       help="the folder that holds tld.exe. Without it: the folder that TLD_GAME_DIR names")
    args = parser.parse_args(argv)
    if args.command == "check":
        import tld_pad_game  # only this command reads files, and it needs a package that the listing does not
        return tld_pad_game.main_check(args.game_dir)
    for line in layout_lines(args.pad, args.by_action):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
