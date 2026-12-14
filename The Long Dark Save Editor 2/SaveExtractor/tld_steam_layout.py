"""List what a controller layout of Steam does: each control of each action set."""

import argparse
import codecs
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from tld_settings import format_table

# A block of Valve's text KeyValues: its entries in the order of the file. A value is a text or another block.
# A key can be there more than once, and a layout uses that: every group and every set is an entry "group" or
# "preset".
Block = List[Tuple[str, Any]]

TOP_KEY = "controller_mappings"
NO_NAME = "(no name)"
CONTROLLERS: Dict[str, str] = {
    "controller_steamcontroller_gordon": "Steam Controller",
    "controller_neptune": "Steam Deck",
    "controller_xboxone": "Xbox One controller",
    "controller_xbox360": "Xbox 360 controller",
    "controller_ps4": "DualShock 4",
    "controller_ps5": "DualSense",
    "controller_switch_pro": "Switch Pro Controller",
    "controller_generic": "generic gamepad",
}
# Steam's names for the parts of a controller, and for the inputs of a part.
SOURCES: Dict[str, str] = {
    "switch": "Buttons", "button_diamond": "A B X Y", "dpad": "D-pad", "joystick": "Left stick",
    "right_joystick": "Right stick", "left_trigger": "Left trigger", "right_trigger": "Right trigger",
    "left_trackpad": "Left trackpad", "right_trackpad": "Right trackpad", "center_trackpad": "Center trackpad",
    "gyro": "Gyro",
}
INPUTS: Dict[str, str] = {
    "button_a": "A", "button_b": "B", "button_x": "X", "button_y": "Y",
    "dpad_north": "up", "dpad_south": "down", "dpad_east": "right", "dpad_west": "left",
    "click": "click", "touch": "touch", "edge": "soft pull",
    "left_bumper": "Left bumper", "right_bumper": "Right bumper",
    "button_escape": "Start", "button_menu": "Select",
    "button_back_left": "Left grip", "button_back_right": "Right grip",
    "button_back_left_upper": "Upper left grip", "button_back_right_upper": "Upper right grip",
    "button_capture": "Capture button",
}
# The parts whose inputs are named without the part: "A" and "Left bumper" say enough.
BARE_SOURCES = ("switch", "button_diamond")
BINDING_WORDS: Dict[str, str] = {
    "key_press": "key", "xinput_button": "pad", "mouse_button": "mouse", "mouse_wheel": "wheel",
    "controller_action": "Steam", "mode_shift": "mode shift",
}
# The modes in which a part works as a whole, with no input of its own to bind: a stick that moves, a pad that
# steers the mouse. A group in such a mode says what it does by its mode alone, unless it names an action.
WHOLE_MODES = ("joystick_move", "joystick_camera", "joystick_mouse", "mouse_joystick", "absolute_mouse",
               "relative_mouse", "flickstick", "scrollwheel", "gyro_to_mouse")
# The kinds of action in a set of actions: analog ones for a stick, a pad or the gyro, analog ones for a
# trigger, and buttons.
ACTION_KINDS = ("stickpadgyro", "analogtrigger", "button")
CLOSING = ("This is what the file holds. Steam uses a layout only while it is the one chosen for the game and "
           "the controller.")

_TOKEN = re.compile(r'"((?:[^"\\]|\\.)*)"|([{}])|//[^\n]*|\s+', re.DOTALL)
_ESCAPES = {"n": "\n", "t": "\t", "\\": "\\", '"': '"'}


class LayoutError(Exception):
    """A file that cannot be listed as a controller layout, with a message that a player can act on."""


def _unescape(text: str) -> str:
    return re.sub(r"\\(.)", lambda found: _ESCAPES.get(found.group(1), found.group(0)), text)


def parse_keyvalues(text: str) -> Block:
    """Read Valve's text KeyValues, as Steam writes it: every key and every text in double quotes."""
    root: Block = []
    stack: List[Block] = []
    current = root
    key: Optional[str] = None
    position = 0
    line = 1
    while position < len(text):
        found = _TOKEN.match(text, position)
        if found is None:
            raise LayoutError(f"line {line}: a text in double quotes or a brace was expected, and "
                              f"{text[position:position + 20]!r} is there")
        position = found.end()
        quoted, brace = found.group(1), found.group(2)
        if quoted is not None:
            if key is None:
                key = _unescape(quoted)
            else:
                current.append((key, _unescape(quoted)))
                key = None
        elif brace == "{":
            if key is None:
                raise LayoutError(f"line {line}: a block opens without a name")
            child: Block = []
            current.append((key, child))
            stack.append(current)
            current, key = child, None
        elif brace == "}":
            if key is not None:
                raise LayoutError(f"line {line}: the entry {key!r} has no value")
            if not stack:
                raise LayoutError(f"line {line}: a block closes that was never opened")
            current = stack.pop()
        line += found.group(0).count("\n")
    if key is not None:
        raise LayoutError(f"the last entry, {key!r}, has no value")
    if stack:
        raise LayoutError("the file ends inside a block: a closing brace is missing")
    return root


def _texts(block: Block, name: str) -> List[str]:
    return [value for key, value in block if key.lower() == name and isinstance(value, str)]


def _blocks(block: Block, name: str) -> List[Block]:
    return [value for key, value in block if key.lower() == name and isinstance(value, list)]


def _text(block: Block, name: str) -> str:
    found = _texts(block, name)
    return found[0] if found else ""


def read_layout(data: bytes) -> Block:
    """Return the block of a layout file that holds the layout."""
    start = len(codecs.BOM_UTF8) if data.startswith(codecs.BOM_UTF8) else 0
    try:
        text = data[start:].decode("utf-8")
    except UnicodeDecodeError as error:
        raise LayoutError(f"it is not text in UTF-8 ({error.reason} at byte {error.start + start})") from error
    root = parse_keyvalues(text)
    if not root:
        raise LayoutError("the file is empty")
    key, value = root[0]
    if key.lower() != TOP_KEY:
        raise LayoutError(f"it is not a controller layout: its first entry is {key!r}, and a layout begins "
                          f"with {TOP_KEY!r}")
    if not isinstance(value, list):
        raise LayoutError(f"it is not a controller layout: its entry {key!r} holds a text, and a layout holds "
                          "a block there")
    return value


def _english(mappings: Block, text: str) -> str:
    """Return the English text for a title such as #Set_Gameplay, or the title itself."""
    if not text.startswith("#"):
        return text
    for languages in _blocks(mappings, "localization"):
        for english in _blocks(languages, "english"):
            for key, value in english:
                if key.lower() == text[1:].lower() and isinstance(value, str):
                    return value
    return text


def _binding_text(binding: str) -> Tuple[str, str, str]:
    """Return what a binding does, and the action and its set when it is an action of the game."""
    parts = binding.split(None, 1)
    command = parts[0].lower() if parts else ""
    words = parts[1].split(",")[0].split() if len(parts) > 1 else []
    if command == "game_action" and len(words) >= 2:
        return words[1], words[1], words[0]
    if command in BINDING_WORDS and words:
        return f"{BINDING_WORDS[command]} {' '.join(words)}", "", ""
    return binding.strip(), "", ""


def _press_note(activator: str) -> str:
    """Return a note for a press that is not the plain one, such as a long press."""
    return "" if activator.lower() == "full_press" else f" ({activator.replace('_', ' ').lower()})"


def _input_name(source: str, mode: str, name: str) -> str:
    if mode == "trigger" and name.lower() == "click":
        label = "full pull"
    else:
        label = INPUTS.get(name.lower(), name)
    return label if source.lower() in BARE_SOURCES else f"{SOURCES.get(source.lower(), source)}: {label}"


# A row: the control, what it does, the action's name when it is an action of the game, and the note of the
# press.
Row = Tuple[str, str, str, str]


def _group_rows(group: Block, source: str, mark: str, set_name: str) -> List[Row]:
    """Return the rows of one group as it sits on a part of the controller in one set."""
    part = SOURCES.get(source.lower(), source) + mark
    mode = _text(group, "mode").lower()
    rows: List[Row] = []
    # A group can serve several sets, with an analog action for each. The one of this set counts. When none is
    # for this set, the file's entries are shown with the set that each names.
    analog = [(key, action) for found in _blocks(group, "gameactions") for key, action in found
              if isinstance(action, str)]
    own = [action for key, action in analog if key.lower() == set_name.lower()]
    for action in own:
        rows.append((part, f"{action} (analog)", action, ""))
    if not own:
        rows.extend((part, f"{action} (analog, set {key})", "", "") for key, action in analog)
    if not rows and mode in WHOLE_MODES:
        rows.append((part, f"works as {mode}", "", ""))
    for inputs in _blocks(group, "inputs"):
        for name, body in inputs:
            if not isinstance(body, list):
                continue
            control = _input_name(source, mode, name) + mark
            for activators in _blocks(body, "activators"):
                for activator, settings in activators:
                    if not isinstance(settings, list):
                        continue
                    for bindings in _blocks(settings, "bindings"):
                        for binding in _texts(bindings, "binding"):
                            text, action, action_set = _binding_text(binding)
                            if action and action_set.lower() != set_name.lower():
                                text, action = f"{action} (set {action_set})", ""
                            note = _press_note(activator)
                            rows.append((control, text + note, action, note))
    return rows


def _set_rows(mappings: Block, preset: Block, set_name: str) -> Tuple[List[Row], List[str]]:
    """Return the rows of one set, and the parts that are switched on in it with nothing bound."""
    groups = {_text(group, "id"): group for group in _blocks(mappings, "group")}
    rows: List[Row] = []
    idle: List[str] = []
    for sources in _blocks(preset, "group_source_bindings"):
        for group_id, value in sources:
            words = value.split() if isinstance(value, str) else []
            if len(words) < 2 or words[1].lower() != "active":
                continue
            if group_id not in groups:
                raise LayoutError(f"a set names the group {group_id}, and the file holds no group with that "
                                  "number")
            mark = " [mode shift]" if "modeshift" in [word.lower() for word in words[2:]] else ""
            found = _group_rows(groups[group_id], words[0], mark, set_name)
            rows.extend(found)
            if not found:
                idle.append(SOURCES.get(words[0].lower(), words[0]) + mark)
    return rows, idle


def _set_actions(mappings: Block, name: str) -> Optional[Tuple[str, List[str]]]:
    """Return the title of a set of actions and its actions, or None when the file names no such set."""
    for actions in _blocks(mappings, "actions"):
        for key, body in actions:
            if key.lower() != name.lower() or not isinstance(body, list):
                continue
            names = [action for kind, block in body if kind.lower() in ACTION_KINDS and isinstance(block, list)
                     for action, _ in block]
            title = _english(mappings, _text(body, "title"))
            return ("" if title.startswith("#") else title), names
    return None


def layout_lines(mappings: Block, only_set: Optional[str] = None, by_action: bool = False) -> List[str]:
    """Return the listing of a layout: every set, by control or by action."""
    kind = _text(mappings, "controller_type")
    title = _english(mappings, _text(mappings, "title")) or "(no title)"
    known = f"{CONTROLLERS[kind.lower()]} ({kind})" if kind.lower() in CONTROLLERS else kind
    lines = [f"Steam layout: {title}", f"For: {known or 'no controller named'}"]
    presets = _blocks(mappings, "preset")
    if not presets:
        raise LayoutError("it holds no set. A layout in Steam's older form, which binds its groups at the top "
                          "of the file, is not listed")
    names = [_text(preset, "name") or NO_NAME for preset in presets]
    if only_set is not None:
        if only_set.lower() not in [name.lower() for name in names]:
            raise LayoutError(f"it has no set named {only_set!r}. Its sets: {', '.join(names) or 'none'}")
        presets = [preset for preset, name in zip(presets, names) if name.lower() == only_set.lower()]
        names = [name for name in names if name.lower() == only_set.lower()]
    if by_action and not _blocks(mappings, "actions"):
        raise LayoutError("it names no actions of a game, so there is nothing to list by action. List it "
                          "without --by-action")
    for preset, name in zip(presets, names):
        actions = _set_actions(mappings, name)
        shown = f", shown as {actions[0]}" if actions and actions[0] and actions[0] != name else ""
        lines.append(f"Set {name}{shown}")
        rows, idle = _set_rows(mappings, preset, name)
        if by_action:
            if actions is None:
                lines.append("This set names no actions of a game.")
                continue
            controls: Dict[str, List[str]] = {}
            for control, _, action, note in rows:
                if action:
                    controls.setdefault(action.lower(), []).append(control + note)
            lines.extend(format_table(("Action", "Control"), [
                (action, ", ".join(controls.get(action.lower(), []))) for action in actions[1]]))
            continue
        merged: Dict[str, List[str]] = {}
        for control, text, _, _ in rows:
            merged.setdefault(control, []).append(text)
        if merged:
            lines.extend(format_table(("Control", "Does"), [
                (control, ", ".join(texts)) for control, texts in merged.items()]))
        else:
            lines.append("Nothing is bound in this set.")
        if idle:
            lines.append(f"Switched on with nothing bound: {', '.join(idle)}")
    lines.append(CLOSING)
    return lines


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    show = commands.add_parser("show", help="list what each control does in a layout file of Steam")
    show.add_argument("layout", type=Path, metavar="LAYOUT_FILE", help="a controller layout as Steam keeps it")
    show.add_argument("--set", dest="only_set", metavar="NAME", help="list this set only, for example Gameplay")
    show.add_argument("--by-action", action="store_true",
                      help="list every action that the layout names, with the controls that do it")
    args = parser.parse_args(argv)
    try:
        data = args.layout.read_bytes()
    except OSError as error:
        print(f"Could not read {args.layout}: {error.strerror or error}", file=sys.stderr)
        return 2
    try:
        lines = layout_lines(read_layout(data), args.only_set, args.by_action)
    except LayoutError as error:
        print(f"Refused: {args.layout}: {error}", file=sys.stderr)
        return 1
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
