"""Read the game's own maps for a pad from an installed copy of The Long Dark, and compare them with the tables.

Needs the package UnityPy, as tld_game_names.py does. It only reads.
"""

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import tld_game_names as game
import tld_pad_data as data
from tld_keys import ACTIONS

# The game keeps its input data in the prefab of its input manager. The catalog says which bundle holds it.
MANAGER_ASSET = "Assets/Prefabs/Scripts/SCRIPT_InputManager.prefab"
MANAGER_NAME = "SCRIPT_InputManager"
# The game's data names a pad by a fixed number. These are the pads that the game has a map for, with the
# keys of tld_pad_data.py.
GAMEPAD_GUID = "83b427e4-086f-47f3-bb06-be266abd1ca5"
MAP_KEYS: Dict[str, str] = {
    GAMEPAD_GUID: "gamepad",
    "cd9718bf-a87a-44bc-8716-60a0def28a9f": "dualshock4",
    "5286706d-19b4-4a45-b635-207ce78d8394": "dualsense",
    "521b808c-0248-4526-bc10-f1d16ee76bf1": "joycons",
    "1fbdd13b-0795-4173-8a95-a2a75de9d204": "switch",
    "7bf3154b-9db8-4d52-950f-cd0eed8a5819": "procontroller",
}
# A control of the tables is an axis or a button. The game's data also names a whole stick and the whole D-pad.
AXIS_OR_BUTTON = (0, 1)

Tree = Dict[str, Any]


@dataclass
class PadTables:
    """What an installed game says, in the form of the tables in tld_pad_data.py."""
    titles: Dict[str, str] = field(default_factory=dict)
    controls: Dict[str, Tuple[Tuple[int, str], ...]] = field(default_factory=dict)
    bindings: Dict[str, Tuple[Tuple[int, int], ...]] = field(default_factory=dict)
    names: Dict[str, Tuple[str, Dict[int, str]]] = field(default_factory=dict)
    actions: Dict[int, List[str]] = field(default_factory=dict)   # an action number can be there twice
    notes: List[str] = field(default_factory=list)                # what the reading passed over
    gaps: int = 0                                                 # notes that leave a part of the game unread
    pads_on_gamepad: int = 0


def _dicts(value: Any) -> List[Tree]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _controls(pad: Tree) -> Tuple[Tuple[int, str], ...]:
    return tuple((int(item["_id"]), str(item.get("_name", "")))
                 for item in _dicts(pad.get("elementIdentifiers"))
                 if item.get("_elementType") in AXIS_OR_BUTTON and isinstance(item.get("_id"), int))


def _gap(tables: PadTables, note: str) -> None:
    """Add a note about a part of the game's data that could not be read, so that it cannot be compared."""
    tables.notes.append(note)
    tables.gaps += 1


def tables_from(user_data: Tree, templates: Dict[str, Tree], hardware: Dict[str, Tree]) -> PadTables:
    """Build the tables from the game's input data: the manager's data, and its pads by their numbers."""
    tables = PadTables()
    for action in _dicts(user_data.get("actions")):
        if isinstance(action.get("_id"), int):
            tables.actions.setdefault(action["_id"], []).append(str(action.get("_name", "")).replace(" ", "_"))
    for pad_map in _dicts(user_data.get("joystickMaps")):
        number = str(pad_map.get("hardwareGuidString", ""))
        pad = templates.get(number) or hardware.get(number)
        key = MAP_KEYS.get(number, number)
        if pad is None:
            _gap(tables, f"A map is for the pad {number}, and the game's data holds no pad with that number.")
            continue
        if key in tables.titles:
            _gap(tables, f"{key}: the game's data holds more than one map for this pad. Only the first one is "
                         "read.")
            continue
        tables.titles[key] = str(pad.get("controllerName", ""))
        tables.controls[key] = _controls(pad)
        bindings: List[Tuple[int, int]] = []
        left_out = 0
        for entry in _dicts(pad_map.get("actionElementMaps")):
            action, control = entry.get("_actionId"), entry.get("_elementIdentifierId")
            if action not in tables.actions or not isinstance(control, int):
                left_out += 1
                continue
            bindings.append((control, action))
        tables.bindings[key] = tuple(bindings)
        if left_out:
            tables.notes.append(f"{key}: entries of the map that name no known action or no control: "
                                f"{left_out}. They are left out, as in the tables.")
    gamepad = templates.get(GAMEPAD_GUID)
    if gamepad is None:
        _gap(tables, "The game's data holds no pad with the number of the standard gamepad.")
        return tables
    listed = {number for number, _ in _controls(gamepad)}
    pads = _dicts(gamepad.get("joysticks"))
    tables.pads_on_gamepad = len(pads)
    fitting: Dict[str, Tree] = {}
    for pad in pads:
        fitting.setdefault(str(pad.get("name", "")), pad)
    for key, (title, _) in data.GAMEPAD_NAMES.items():
        if title not in fitting:
            _gap(tables, f"{title} is not among the pads that the game's data fits to the standard gamepad.")
            continue
        own = hardware.get(str(fitting[title].get("joystickGuid", "")))
        if own is None:
            _gap(tables, f"The game's data fits {title} to the standard gamepad and holds no record of the pad "
                         "itself.")
            continue
        own_names = {item.get("_id"): str(item.get("_name", ""))
                     for item in _dicts(own.get("elementIdentifiers"))}
        names: Dict[int, str] = {}
        for pair in _dicts(fitting[title].get("elementIdentifierMappings")):
            control, own_control = pair.get("templateId"), pair.get("joystickId")
            if control in listed and own_control in own_names and not pair.get("splitAxis"):
                names[control] = own_names[own_control]
        tables.names[key] = (title, names)
    return tables


def _tree(item: Any) -> Tree:
    try:
        tree = item.read_typetree()
    except Exception:  # noqa: BLE001 - UnityPy raises many kinds; an object it cannot read holds nothing for us
        return {}
    return tree if isinstance(tree, dict) else {}


def _pointed(by_id: Dict[Tuple[int, int], Any], owner: Any, pointer: Any) -> Optional[Any]:
    """Return the object in the owner's own file that a pointer of the game's data names."""
    if not isinstance(pointer, dict) or pointer.get("m_FileID", 0) != 0:
        return None
    return by_id.get((id(owner.assets_file), pointer.get("m_PathID", 0)))


def read_game(game_dir: Path) -> PadTables:
    """Read the pad maps of the game installed in a folder."""
    unitypy = game.load_unitypy()
    catalog = game_dir / game.BASE_CATALOG
    try:
        text = catalog.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise game.GameFilesError(f"{catalog} could not be read: {error}") from error
    bundle = game.asset_holders(game.parse_catalog(text, catalog.name), catalog.name).get(MANAGER_ASSET)
    if bundle is None:
        raise game.GameFilesError(f"{catalog.name} names no bundle for {MANAGER_ASSET}. This version of the "
                                  "game keeps its input data somewhere else")
    path = game_dir / game.BASE_BUNDLES / bundle
    try:
        objects = list(unitypy.load(str(path)).objects)
    except Exception as error:  # noqa: BLE001 - UnityPy raises many kinds; the player needs the file's name
        raise game.GameFilesError(f"{path.name} could not be opened as a Unity bundle: {error}") from error
    by_id = {(id(item.assets_file), item.path_id): item for item in objects}
    for item in objects:
        if item.type.name != "GameObject":
            continue
        try:
            name = item.peek_name() or ""
        except Exception:  # noqa: BLE001 - one object UnityPy cannot read must not end the search
            continue
        if name != MANAGER_NAME:
            continue
        for part in _dicts(_tree(item).get("m_Component")):
            component = _pointed(by_id, item, part.get("component"))
            manager = _tree(component) if component is not None else {}
            user_data = manager.get("_userData")
            if not isinstance(user_data, dict) or "joystickMaps" not in user_data:
                continue  # another component of the same game object, or one without the maps
            files = _pointed(by_id, component, manager.get("_controllerDataFiles"))
            files_tree = _tree(files) if files is not None else {}
            templates, hardware = {}, {}
            for pointer in _dicts(files_tree.get("joystickTemplates")):
                found = _pointed(by_id, files, pointer)
                tree = _tree(found) if found is not None else {}
                if tree.get("templateGuid"):
                    templates[str(tree["templateGuid"])] = tree
            for pointer in _dicts(files_tree.get("hardwareJoystickMaps")):
                found = _pointed(by_id, files, pointer)
                tree = _tree(found) if found is not None else {}
                if tree.get("controllerGuid"):
                    hardware[str(tree["controllerGuid"])] = tree
            return tables_from(user_data, templates, hardware)
    raise game.GameFilesError(f"{path.name} holds no input manager with pad maps. This version of the game "
                              "keeps its input data in another form")


def _times(count: int) -> str:
    return {1: "once", 2: "twice"}.get(count, f"{count} times")


def _table_lines(what: str, key: str, in_game: List[Tuple[Any, Any]],
                 in_table: List[Tuple[Any, Any]]) -> List[str]:
    """Compare two lists of pairs: what one side lacks or holds more often, and the order of equal lists."""
    lines = [f"{key}: {what} {pair[0]} -> {pair[1]} is in the game and not in the table"
             for pair in dict.fromkeys(in_game) if pair not in in_table]
    lines += [f"{key}: {what} {pair[0]} -> {pair[1]} is in the table and not in the game"
              for pair in dict.fromkeys(in_table) if pair not in in_game]
    lines += [f"{key}: {what} {pair[0]} -> {pair[1]} is there {_times(in_game.count(pair))} in the game and "
              f"{_times(in_table.count(pair))} in the table"
              for pair in dict.fromkeys(in_game)
              if pair in in_table and in_game.count(pair) != in_table.count(pair)]
    if not lines and in_game != in_table:
        lines.append(f"{key}: the game lists the same {what}s in another order")
    return lines


def compare(tables: PadTables) -> List[str]:
    """Return one line for each difference between an installed game and the tables of tld_pad_data.py."""
    lines: List[str] = []
    for key in sorted(set(tables.titles) | set(data.PAD_TITLES)):
        if key not in data.PAD_TITLES:
            lines.append(f"{key}: the game has a map for this pad ({tables.titles[key]}), and the tables have "
                         "none")
        elif key not in tables.titles:
            lines.append(f"{key}: the tables have a map for this pad, and the game has none")
        else:
            if tables.titles[key] != data.PAD_TITLES[key]:
                lines.append(f"{key}: the game calls the pad {tables.titles[key]!r}, and the table says "
                             f"{data.PAD_TITLES[key]!r}")
            lines += _table_lines("control", key, list(tables.controls[key]), list(data.PAD_CONTROLS[key]))
            lines += _table_lines("binding", key, list(tables.bindings[key]), list(data.PAD_BINDINGS[key]))
    for key, (title, names) in data.GAMEPAD_NAMES.items():
        if key in tables.names:
            lines += _table_lines("name", f"{key} ({title})", sorted(tables.names[key][1].items()),
                                  sorted(names.items()))
        else:
            lines.append(f"{key}: the game's data gives no names for {title}")
    for number in sorted(set(tables.actions) | set(ACTIONS)):
        if number not in ACTIONS:
            lines.append(f"Action {number} ({', '.join(tables.actions[number])}) is in the game and not in "
                         "ACTIONS of tld_keys.py")
        elif number not in tables.actions:
            lines.append(f"Action {number} ({ACTIONS[number]}) is in ACTIONS of tld_keys.py and not in the "
                         "game")
        elif ACTIONS[number] not in tables.actions[number]:
            lines.append(f"Action {number} is {', '.join(tables.actions[number])} in the game and "
                         f"{ACTIONS[number]} in ACTIONS of tld_keys.py")
    return lines


def command_check(game_dir: Path) -> int:
    tables = read_game(game_dir)
    version = game.game_version(game_dir)
    print(f"Game version: {version or 'not stated'}.")
    if not version.startswith(data.PAD_VERSION):
        print(f"The tables in tld_pad_data.py were read from game version {data.PAD_VERSION}, so differences "
              "below are to be expected.")
    print(f"Maps for a pad in the game: {len(tables.titles)}. Pads that it fits to the standard gamepad: "
          f"{tables.pads_on_gamepad}. Actions: {len(tables.actions)}.")
    for note in tables.notes:
        print(note)
    differences = compare(tables)
    for line in differences:
        print(f"  {line}")
    if differences:
        print(f"{len(differences)} differences from the tables in tld_pad_data.py and tld_keys.py.")
        return 1
    if tables.gaps:
        parts = "1 part" if tables.gaps == 1 else f"{tables.gaps} parts"
        print(f"What was read is as in the tables, but {parts} of the game's data could not be read: see the "
              "notes above. The tables are not confirmed.")
        return 1
    print("The game's maps for a pad are the ones in tld_pad_data.py, and its actions are the ones in "
          "tld_keys.py.")
    return 0


def main_check(option: Optional[Path]) -> int:
    """Run the check for the command line: the game folder from the option or from TLD_GAME_DIR."""
    try:
        return command_check(game.game_dir_of(option))
    except game.GameFilesError as error:
        print(f"Stopped: {error}", file=sys.stderr)
        return 2
