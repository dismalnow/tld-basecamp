"""List mod keys and check a keypad layout against mod settings and the game's controls."""

import sys

# Running this reader must leave the source folder alone, including Python's bytecode cache.
if __name__ == "__main__":
    sys.dont_write_bytecode = True

import argparse
import json
import os
import re
import stat
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import DefaultDict, Dict, FrozenSet, Iterator, List, Optional, Sequence, Set, Tuple

from tld_keys import FIXED_KEYS, KEY_CODES
from tld_save_codec import Number
from tld_save_edit import EditError
from tld_settings import Binding, controls_by_key, format_table, natural_order, read_key_bindings


# Unity's KeyCode names add five keyboard keys and four aliases to the game's own list. Its numbered
# mouse and joystick names are case-sensitive too. The pairing of mouse buttons follows the names of
# elements 3 through 7 in the game's mouse map. This pairing has not been tried in the game.
EXTRA_KEYS: FrozenSet[str] = frozenset(("Percent", "LeftCurlyBracket", "Pipe", "RightCurlyBracket", "Tilde"))
ALIASES: Dict[str, str] = {"LeftApple": "LeftCommand", "LeftMeta": "LeftCommand",
                           "RightApple": "RightCommand", "RightMeta": "RightCommand"}
MOUSE_KEYS: FrozenSet[str] = frozenset(f"Mouse{i}" for i in range(7))
MOUSE_BUTTONS: Dict[int, str] = {i + 3: f"Mouse{i}" for i in range(5)}
PAD_KEYS: FrozenSet[str] = frozenset(f"Joystick{pad}Button{button}" for pad in ("", *map(str, range(1, 9)))
                                     for button in range(20))
KEY_NAMES: FrozenSet[str] = (frozenset(KEY_CODES.values()) - {"None"} | EXTRA_KEYS | frozenset(ALIASES)
                             | MOUSE_KEYS | PAD_KEYS)
GAME_EXAMPLE = r"C:\Program Files (x86)\Steam\steamapps\common\TheLongDark"
HOTKEY_FILE = "tld_hotkeys.json"
_JSON_KINDS: Dict[type, str] = {list: "a list", str: "text", Number: "a number", bool: "true or false",
                                type(None): "null", dict: "an object"}
# These two runs of Unity key codes go from Keypad0 to KeypadEquals and from F1 to F15.
_NUMPAD_KEYS: Tuple[str, ...] = tuple(KEY_CODES[code] for code in range(256, 273))
_FUNCTION_KEYS: Tuple[str, ...] = tuple(KEY_CODES[code] for code in range(282, 297))


@dataclass(frozen=True)
class Dll:
    name: str
    turned_off: bool

    @property
    def shown(self) -> str:
        return self.name + ", turned off" if self.turned_off else self.name


NO_DLL = Dll("none of this name", False)


@dataclass(frozen=True)
class ModKey:
    mod: str
    setting: str
    key: str
    dll: Dll


@dataclass
class ModListing:
    summary: str
    rows: List[ModKey]
    unread: List[str]


@dataclass(frozen=True)
class Button:
    name: str
    key: str
    purpose: str


@dataclass
class Layout:
    keypad: Optional[str]
    buttons: List[Button]


def _name_order(name: str) -> Tuple[Tuple[Tuple[int, str], ...], str, str]:
    # File names can also have leading zeros. Break ties consistently on case-sensitive file systems.
    unpadded = re.sub(r"(?<![0-9])0+(?=[0-9])", "", name)
    return natural_order(unpadded), name.casefold(), name


def _key_order(name: str) -> Tuple[int, Tuple[Tuple[int, str], ...]]:
    kind = 2 if name in PAD_KEYS else 1 if name in MOUSE_KEYS else 0
    return kind, natural_order(name)


def _letters_and_digits(name: str) -> str:
    return "".join(ch for ch in name if ch.isalnum()).casefold()


def _dll_names(files: Sequence[Path]) -> Dict[str, Dll]:
    found: Dict[str, Dll] = {}
    for path in files:  # already in natural name order
        match = re.fullmatch(r"(.*)\.dll(.*)", path.name, re.IGNORECASE | re.DOTALL)
        if match:
            name = _letters_and_digits(match[1])
            off = bool(match[2])
            if name not in found or (found[name].turned_off and not off):
                found[name] = Dll(path.name, off)
    return found


def _is_file(path: Path) -> bool:
    try:
        return stat.S_ISREG(path.stat().st_mode)
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError:
        # Try to read an inaccessible JSON file so its system error appears under Not read.
        return path.name.casefold().endswith(".json")


def _top_files(game: Path) -> List[Path]:
    mods = game / "Mods"
    guide = (f"Name the game's folder, the one that holds Mods, for example {GAME_EXAMPLE}. "
             "MelonLoader makes Mods when it is installed")
    try:
        if not game.exists():
            raise EditError(f"{game} is not there. {guide}")
        if not game.is_dir():
            raise EditError(f"{game} is a file. {guide}")
        if not mods.is_dir():
            if Path(os.path.abspath(game)).name.casefold() == "mods":
                raise EditError(f"{game} is the Mods folder itself. Name the folder above it, "
                                "the game's folder")
            raise EditError(f"{game} holds no Mods folder. {guide}")
        return sorted((p for p in mods.iterdir() if _is_file(p)), key=lambda p: _name_order(p.name))
    except OSError as error:
        raise EditError(f"could not list the Mods folder: {error}. Check that it can be read") from error


def _invalid_constant(text: str) -> None:
    raise ValueError(f"{text} is not a JSON value")


def _read_json(data: bytes) -> object:
    return json.loads(data.decode("utf-8-sig"), parse_int=Number, parse_float=Number,
                      parse_constant=_invalid_constant)


def _read_object(path: Path) -> Dict[str, object]:
    try:
        document = _read_json(path.read_bytes())
    except OSError as error:
        raise ValueError(f"cannot be opened: {error.strerror or error}") from error
    except UnicodeDecodeError as error:
        raise ValueError("not UTF-8") from error
    except (ValueError, RecursionError) as error:
        raise ValueError(f"not JSON: {error}") from error
    if not isinstance(document, dict):
        raise ValueError(f"it holds {_JSON_KINDS[type(document)]}, not an object")
    return document


def _read_button(value: object, index: int, names: Set[str]) -> Button:
    place = f"buttons[{index}]"
    if not isinstance(value, dict):
        raise EditError(f"{place} holds {_JSON_KINDS[type(value)]}. Write an object for each button, "
                        "with the fields button, key and for")
    for field in value:
        if field not in ("button", "key", "for"):
            raise EditError(f"{place} has the field {field}, which a button does not use. "
                            "A button has the fields button, key and for")
    name = value.get("button")
    if not isinstance(name, str) or not name.strip():
        raise EditError(f'{place} needs a name: the field button, as text that is not empty, for example "1"')
    if name in names:
        raise EditError(f"button {name} is named twice. Give each button a name of its own")
    if "key" not in value:
        raise EditError(f"button {name} has no field key. Give it the key that it sends, for example F5")
    key = value["key"]
    if not isinstance(key, str):
        raise EditError(f'button {name}: key holds {_JSON_KINDS[type(key)]}. '
                        'Write the name of the key as text, for example "F5"')
    if key == "None":
        raise EditError(f"button {name}: None is not a key. Leave a button that sends no key out of the layout")
    if key in PAD_KEYS:
        raise EditError(f"button {name}: {key} is a button of a game pad. A keypad sends keys of the "
                        "keyboard and buttons of the mouse")
    if key not in KEY_NAMES:
        raise EditError(f"button {name}: {key} is not the name of a key. Write the name as Unity spells it, "
                        "for example F5, Keypad7 or Mouse3")
    purpose = value.get("for")
    if purpose is not None and not isinstance(purpose, str):
        raise EditError(f"button {name}: for holds {_JSON_KINDS[type(purpose)]}. Write as text what the button "
                        "is for")
    return Button(name, key, purpose or "")


def read_layout(data: bytes, label: str) -> Layout:
    """Read a player's keypad layout in order, keeping the names and keys exactly as written."""
    try:
        document = _read_json(data)
    except UnicodeDecodeError as error:
        raise EditError(f"the layout {label} is not UTF-8. Save it as UTF-8") from error
    except (ValueError, RecursionError) as error:
        raise EditError(f"the layout {label} is not JSON: {error}") from error
    shape = "A layout is an object with the fields keypad and buttons"
    if not isinstance(document, dict):
        raise EditError(f"the layout {label} holds {_JSON_KINDS[type(document)]}, not an object. {shape}")
    for field in document:
        if field not in ("keypad", "buttons"):
            raise EditError(f"the layout {label} has the field {field}, which a layout does not use. {shape}")
    keypad = document.get("keypad")
    if keypad is not None and not isinstance(keypad, str):
        raise EditError(f"keypad holds {_JSON_KINDS[type(keypad)]}. Write the name of the keypad as text")
    if "buttons" not in document:
        raise EditError(f"the layout {label} has no field buttons. {shape}")
    values = document["buttons"]
    if not isinstance(values, list):
        raise EditError(f"buttons holds {_JSON_KINDS[type(values)]}. "
                        "Write a list, with an object for each button")
    buttons: List[Button] = []
    names: Set[str] = set()
    for index, value in enumerate(values):
        button = _read_button(value, index, names)
        buttons.append(button)
        names.add(button.name)
    return Layout(keypad if keypad and keypad.strip() else None, buttons)


def _mod_keys(document: Dict[str, object]) -> Iterator[Tuple[str, str]]:
    pending = list(reversed(document.items()))
    while pending:
        path, value = pending.pop()
        if isinstance(value, str) and value in KEY_NAMES:
            yield path, value
        elif isinstance(value, dict):
            pending.extend((f"{path} > {k}", v) for k, v in reversed(value.items()))
        elif isinstance(value, list):
            pending.extend((f"{path}[{i}]", value[i]) for i in reversed(range(len(value))))


def _hotkeys(document: Dict[str, object], label: str, unread: List[str]) -> Iterator[Tuple[str, str]]:
    for key, items in document.items():
        if key not in KEY_NAMES:
            unread.append(f"{label}: the field {key} is not the name of a key")
        elif not isinstance(items, list) or not all(isinstance(item, str) for item in items):
            unread.append(f"{label}: the field {key} does not hold a list of item names")
        else:
            yield f"hotkey for {len(items)} item{'' if len(items) == 1 else 's'}", key


def read_mod_keys(game: Path) -> ModListing:
    """Read only top-level mod JSON and the HotkeyMod file. Match DLLs by their names alone."""
    files = _top_files(game)
    dlls = _dll_names(files)
    sources = [p for p in files if p.name.casefold().endswith(".json")]
    hotkeys = game / "UserData" / HOTKEY_FILE
    summary = f"Settings files: {len(sources)} in Mods"
    if _is_file(hotkeys):
        summary += f", and {HOTKEY_FILE} in UserData."
        sources.append(hotkeys)
    else:
        summary += f". UserData holds no {HOTKEY_FILE}."
    rows: List[ModKey] = []
    unread: List[str] = []
    for path in sources:
        label = f"{path.parent.name}\\{path.name}"
        try:
            document = _read_object(path)
        except ValueError as error:
            unread.append(f"{label}: {error}")
            continue
        mod = "HotkeyMod" if path == hotkeys else path.name[:-5]
        dll = dlls.get(_letters_and_digits(mod), NO_DLL)
        pairs = _hotkeys(document, label, unread) if path == hotkeys else _mod_keys(document)
        rows.extend(ModKey(mod, setting, key, dll) for setting, key in pairs)
    rows.sort(key=lambda row: _name_order(row.mod))
    return ModListing(summary, rows, unread)


def _settings_by_key(rows: Sequence[ModKey]) -> Tuple[Dict[str, List[str]], Dict[str, List[str]]]:
    counted: DefaultDict[str, List[str]] = defaultdict(list)
    turned_off: DefaultDict[str, List[str]] = defaultdict(list)
    for row in rows:
        group = turned_off if row.dll.turned_off else counted
        group[ALIASES.get(row.key, row.key)].append(f"{row.mod} {row.setting}")
    return counted, turned_off


def _game_controls(bindings: Sequence[Binding]) -> Dict[str, List[str]]:
    controls: DefaultDict[str, List[str]] = defaultdict(list)
    for control, actions in controls_by_key(bindings):
        key = MOUSE_BUTTONS.get(control.code) if control.mouse else KEY_CODES.get(control.code)
        if key is not None:
            controls[key].append(f"{control.name} for {actions}")
    for key, label in FIXED_KEYS.items():
        controls[key].append(f"{key} for {label}, fixed in its code")
    return controls


def _used_by(settings: Sequence[str], controls: Sequence[str]) -> str:
    uses = [", ".join(settings)] if settings else []
    if controls:
        uses.append("the game: " + "; ".join(controls))
    return "; ".join(uses) or "nothing"


def _game_overlaps(groups: Dict[str, List[str]], bindings: Sequence[Binding]) -> List[str]:
    controls = _game_controls(bindings)
    matches = [f"{key}: {_used_by(uses, controls[key])}"
               for key, uses in groups.items() if key in controls]
    if matches:
        return ["Also on a key or button of the game", *matches]
    return ["No key of a mod is on a key or button of the game."]


def _uncompared(keys: Sequence[str]) -> Iterator[str]:
    pads = sum(k in PAD_KEYS for k in keys)
    if pads == 1:
        yield ("1 key is a button of a game pad. A settings file holds no pad map, "
               "so it is not compared with the game.")
    elif pads:
        yield (f"{pads} keys are buttons of a game pad. A settings file holds no pad map, "
               "so they are not compared with the game.")
    extra = sum(k in ("Mouse5", "Mouse6") for k in keys)
    if extra == 1:
        yield ("1 key is a mouse button that the game's mouse map has no element for, "
               "so it is not compared with the game.")
    elif extra:
        yield (f"{extra} keys are mouse buttons that the game's mouse map has no element for, "
               "so they are not compared with the game.")


def _closing(keys: Sequence[str], unread: Sequence[str]) -> Iterator[str]:
    yield from _uncompared(keys)
    if unread:
        yield "Not read"
        yield from unread
        yield "The keys of what was not read are missing above."
    yield "Keys that a mod sets in its own code are not shown. No settings file holds them."


def _listing(mods: ModListing, game_keys: Optional[Tuple[List[Binding], List[str]]]) -> List[str]:
    lines = [mods.summary]
    if mods.rows:
        lines.extend(format_table(("Mod", "Setting", "Key", "DLL"),
                                  [(r.mod, r.setting, r.key, r.dll.shown) for r in mods.rows]))
    else:
        lines.append("No settings file of a mod holds a key.")
    counted, turned_off = _settings_by_key(mods.rows)
    groups = {key: counted[key] for key in sorted(counted, key=_key_order)}
    shared = [f"{key}: {', '.join(uses)}" for key, uses in groups.items() if len(uses) > 1]
    lines.extend(["On more than one setting", *shared] if shared else ["No key is on more than one setting."])
    if game_keys is None:
        lines.append("Use --settings SETTINGS to compare the keys with a settings file of the game.")
    else:
        bindings, notes = game_keys
        lines.extend(_game_overlaps(groups, bindings))
        lines.extend(notes)
    off = sum(len(rows) for rows in turned_off.values())
    if off == 1:
        lines.append("1 setting of a mod that is turned off is listed, and no check counts it.")
    elif off:
        lines.append(f"{off} settings of a mod that is turned off are listed, and no check counts them.")
    lines.extend(_closing(list(groups) if game_keys is not None else [], mods.unread))
    return lines


def _layout_listing(layout: Layout, mods: ModListing, bindings: Sequence[Binding],
                    notes: Sequence[str]) -> List[str]:
    counted, turned_off = _settings_by_key(mods.rows)
    controls = _game_controls(bindings)
    buttons_by_key: DefaultDict[str, List[str]] = defaultdict(list)
    table: List[Tuple[str, ...]] = []
    multiple: List[str] = []
    unused: List[str] = []
    off: List[str] = []
    for button in layout.buttons:
        key = ALIASES.get(button.key, button.key)
        buttons_by_key[key].append(button.name)
        settings = counted.get(key, [])
        game = controls.get(key, [])
        table.append((button.name, button.key, button.purpose, _used_by(settings, game)))
        uses = len(settings) + bool(game)
        label = f"{button.name} ({button.key})"
        if uses > 1:
            multiple.append(f"{label}: {uses} uses")
        elif uses == 0:
            unused.append(label)
        if key in turned_off:
            off.append(f"{label}: {', '.join(turned_off[key])}")

    size = len(layout.buttons)
    name = f"{layout.keypad}, " if layout.keypad else ""
    lines = [f"Layout: {name}{size} button{'' if size == 1 else 's'}.", mods.summary]
    if table:
        lines.extend(format_table(("Button", "Key", "For", "Used by"), table))
    else:
        lines.append("The layout holds no button.")
    shared = [f"{key}: {', '.join(names)}" for key, names in buttons_by_key.items() if len(names) > 1]
    lines.extend(["Buttons with more than one use", *multiple] if multiple
                 else ["No button has more than one use."])
    lines.extend(["Buttons without a use", *unused] if unused else ["Every button has a use."])
    lines.extend(["Keys on more than one button", *shared] if shared
                 else ["No key is on more than one button."])
    if off:
        lines.extend(["Set by a mod that is turned off", *off])
    occupied = buttons_by_key.keys() | counted.keys() | turned_off.keys() | controls.keys()
    for group, heading, none in ((_NUMPAD_KEYS, "Free on the numpad: ", "No key of the numpad is free."),
                                 (_FUNCTION_KEYS, "Free function keys: ", "No function key is free.")):
        free = [key for key in group if key not in occupied]
        lines.append(heading + ", ".join(free) if free else none)
    lines.append(f"Never free: {', '.join(FIXED_KEYS)}. The game reads them in its own code.")
    lines.extend(notes)
    lines.extend(_closing(list(buttons_by_key), mods.unread))
    return lines


def _read_input(label: str) -> Optional[bytes]:
    try:
        return Path(label).read_bytes()
    except OSError as error:
        print(f"Could not read {label}: {error}", file=sys.stderr)
        return None


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    keys = commands.add_parser("keys", help="list the keys stored by mods")
    layout_command = commands.add_parser("layout", help="check the layout of a keypad")
    layout_command.add_argument("layout", metavar="LAYOUT",
                                help="the JSON file that lists the keypad's buttons")
    for command in (keys, layout_command):
        command.add_argument("game", type=Path, metavar="GAME_FOLDER",
                             help="the game's folder, the one that holds Mods")
        command.add_argument("--settings", type=Path, metavar="SETTINGS", required=command is layout_command,
                             help="compare with these survival settings")
    args = parser.parse_args(argv)
    try:
        layout = None
        if args.command == "layout":
            data = _read_input(args.layout)
            if data is None:
                return 2
            layout = read_layout(data, args.layout)
        mods = read_mod_keys(args.game)
        game_keys = None
        if args.settings is not None:
            data = _read_input(str(args.settings))
            if data is None:
                return 2
            game_keys = read_key_bindings(data)
    except EditError as error:
        print(f"Refused: {error}", file=sys.stderr)
        return 1
    if layout is not None:
        assert game_keys is not None  # argparse requires --settings for layout.
        lines = _layout_listing(layout, mods, *game_keys)
    else:
        lines = _listing(mods, game_keys)
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
