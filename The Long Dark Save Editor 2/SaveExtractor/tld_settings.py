"""List options and key bindings in a survival settings file."""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import DefaultDict, Dict, Iterator, List, Optional, Sequence, Tuple
from xml.etree import ElementTree as ET

import tld_save_codec as codec
from tld_keys import ACTIONS, KEY_CODES, MODIFIERS, MOUSE_ELEMENTS
from tld_save_codec import DecodedSave, JsonValue, NestedJson, Number
from tld_save_edit import EditError

KEYBOARD = "m_RewiredKeyboardMap"
MOUSE = "m_RewiredMouseMap"
KEPT = ("m_LastValidUtcTicks", "m_Version", "m_Changelist", "m_Dict", "CompressedSizeBytes")
SETTINGS_FOLDER = r"%LOCALAPPDATA%\Hinterland\TheLongDarkNoSync\Survival"


def settings_fields(save: DecodedSave) -> Dict[str, JsonValue]:
    """Return the fields of a survival settings file, or explain which other kind of file this is."""
    if save.entries:
        raise EditError("this is a save with entries. Use tld_save_edit.py for a save")
    if KEYBOARD in save.slot:
        return save.slot
    if "m_FeatsSerialized" in save.slot:
        raise EditError("this is a survival profile. Use tld_profile.py for a profile")
    raise EditError("this file has an empty entry table and no keyboard map or feat record. "
                    f"Choose settings_survival. followed by digits in {SETTINGS_FOLDER}")


def _count(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def _scalar(value: JsonValue) -> str:
    if isinstance(value, Number):
        return value.literal
    if isinstance(value, str):
        return value or "(empty text)"
    if value is None:
        return "(null)"
    return "yes" if value else "no"


def _option_lines(path: str, value: JsonValue) -> Iterator[str]:
    if isinstance(value, NestedJson):
        yield from _option_lines(path, value.value)
    elif isinstance(value, dict):
        if not value:
            yield f"{path}: (empty record)"
        for key, child in value.items():
            yield from _option_lines(f"{path} > {key}", child)
    elif isinstance(value, list):
        if not value:
            yield f"{path}: (empty list)"
        elif any(isinstance(child, (NestedJson, dict, list)) for child in value):
            for index, child in enumerate(value):
                yield from _option_lines(f"{path}[{index}]", child)
        else:
            yield f"{path}: " + ", ".join(_scalar(child) for child in value)
    else:
        yield f"{path}: {_scalar(value)}"


def _header_number(slot: Dict[str, JsonValue], key: str) -> str:
    if key not in slot:
        return f"missing {key}"
    value = slot[key]
    if not isinstance(value, Number) or not re.fullmatch(r"-?[0-9]+", value.literal):
        return f"{key} is not a whole number"
    if key == "m_Changelist":
        return value.literal
    try:
        stamp = datetime(1, 1, 1) + timedelta(microseconds=int(value.literal) // 10)
    except (ValueError, OverflowError):
        return f"{key} is outside the date range"
    return stamp.isoformat(sep=" ", timespec="minutes") + " UTC"


def _tag(element: ET.Element) -> str:
    return element.tag.rsplit("}", 1)[-1]


class _MapTreeBuilder(ET.TreeBuilder):
    def __init__(self) -> None:
        super().__init__()
        self.namespaces: Dict[str, str] = {}
        self.started = False

    def start_ns(self, prefix: str, uri: str) -> None:
        if not self.started:
            self.namespaces[prefix] = uri

    def start(self, tag: str, attrs: Dict[str, str]) -> ET.Element:
        self.started = True
        return super().start(tag, attrs)


@dataclass
class DeviceMap:
    label: str
    mouse: bool
    root: ET.Element
    namespaces: Dict[str, str]
    metadata: List[ET.Element]
    bindings: List[Tuple[str, ET.Element]]


def _parse_map(text: str, label: str) -> DeviceMap:
    # The game writes neither declaration, and the XML reader would expand an entity. The text is checked
    # before any parsing, because which declarations a parser reports differs between Python versions.
    for declaration in ("DOCTYPE", "ENTITY"):
        if f"<!{declaration}" in text:
            raise EditError(f"{label} holds a {declaration} declaration, which the game does not write. "
                            "Choose settings written by the game")
    builder = _MapTreeBuilder()
    try:
        root = ET.fromstring(text, parser=ET.XMLParser(target=builder))
    except (ET.ParseError, ValueError, LookupError) as error:
        raise EditError(f"{label} cannot be read as XML: {error}. "
                        "Choose settings written by the game") from error
    kind = _tag(root)
    if kind not in ("KeyboardMap", "MouseMap"):
        raise EditError(f"{label} has root {kind}. Choose a file with KeyboardMap or MouseMap documents")
    metadata: List[ET.Element] = []
    bindings: List[Tuple[str, ET.Element]] = []
    for child in root:
        name = _tag(child)
        rows = [row for row in child if _tag(row) == "ActionElementMap"]
        if rows or name in ("buttonMaps", "axisMaps"):
            bindings.extend((name, row) for row in rows)
        else:
            metadata.append(child)
    return DeviceMap(label, kind == "MouseMap", root, builder.namespaces, metadata, bindings)


@dataclass
class MapList:
    device: str
    maps: List[DeviceMap] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)


def _read_maps(slot: Dict[str, JsonValue], key: str, device: str) -> MapList:
    result = MapList(device)
    if key not in slot:
        result.notes.append(f"This file holds no {device.lower()} map.")
        return result
    values = slot[key]
    if not isinstance(values, list):
        result.errors.append(f"{key} must be a list of text. Choose a survival settings file")
        return result
    if len(values) != 1:
        result.notes.append(f"{device} list holds {_count(len(values), 'map')}.")
    for index, text in enumerate(values, 1):
        label = f"{device} map {index}"
        if not isinstance(text, str):
            result.errors.append(f"{label} is not text. {key} must be a list of text")
            continue
        try:
            document = _parse_map(text, label)
        except EditError as error:
            result.errors.append(str(error))
            continue
        result.maps.append(document)
        if any(_tag(child) == "enabled" and (child.text or "").strip().lower() == "false"
               for child in document.metadata):
            result.notes.append(f"{label} is disabled.")
    return result


def _options(name: str, size: int, slot: Dict[str, JsonValue], maps: Sequence[MapList]) -> List[str]:
    values = [line for key, value in slot.items() if key not in (KEYBOARD, MOUSE) and key not in KEPT
              for line in _option_lines(key, value)]
    time = _header_number(slot, "m_LastValidUtcTicks")
    build = _header_number(slot, "m_Changelist")
    lines = [f"Settings: {name}, {size:,} bytes", f"Time: {time}  Build: {build}", "Options", *values]
    for device in maps:
        total = sum(len(doc.bindings) for doc in device.maps)
        amount = _count(total, "binding") if device.maps or not device.errors else "binding count unavailable"
        details = device.errors + device.notes
        lines.append(f"{device.device}: {amount}" + (". " + " ".join(details) if details else ""))
    lines.extend(("Use the keys command to list the bindings.", "Kept by the game"))
    for key in KEPT:
        if key in slot:
            lines.extend(_option_lines(key, slot[key]))
        else:
            lines.append(f"{key}: (missing)")
    lines.append(_count(len(values), "option value") + " listed.")
    return lines


def _integer(text: str) -> Optional[int]:
    text = text.strip()
    if re.fullmatch(r"[+-]?[0-9]+", text):
        try:
            return int(text)
        except ValueError:
            pass  # the literal is too long for this Python interpreter
    return None


def _natural(text: str) -> Tuple[Tuple[int, str], ...]:
    """Sort digit runs by their length and digits, so F2 comes before F10."""
    parts = re.split(r"([0-9]+)", text.casefold())
    return tuple((len(part) if index % 2 else 0, part) for index, part in enumerate(parts))


@dataclass(frozen=True)
class Control:
    mouse: bool
    code: int
    modifiers: Tuple[str, ...]

    @property
    def name(self) -> str:
        if self.mouse:
            base = MOUSE_ELEMENTS.get(self.code, f"mouse element {self.code}")
        else:
            base = KEY_CODES.get(self.code, f"key code {self.code}")
        return "+".join((*self.modifiers, base))

    def order(self) -> Tuple[bool, bool, int, Tuple[Tuple[int, str], ...]]:
        name = _natural(self.name)
        if self.mouse:
            return True, self.code not in MOUSE_ELEMENTS, self.code, name
        known = self.code in KEY_CODES
        unknown = not known or any(mod.startswith("modifier ") for mod in self.modifiers)
        return False, unknown, 0 if known else self.code, name


@dataclass(frozen=True)
class Binding:
    action: int
    control: Control
    marks: str


def _binding(element: ET.Element, mouse: bool) -> Binding:
    values = {_tag(child): (child.text or "").strip() for child in element}
    key_field = "elementIdentifierId" if mouse else "keyboardKeyCode"
    action, code = (_integer(values.get(key, "")) for key in ("actionId", key_field))
    if action is None or code is None:
        bad = [key for key, number in (("actionId", action), (key_field, code)) if number is None]
        ending = "a whole number." if len(bad) == 1 else "whole numbers."
        raise EditError(" and ".join(bad) + " must be " + ending)
    mods: List[str] = []
    for key in ("modifierKey1", "modifierKey2", "modifierKey3"):
        text = values.get(key, "")
        number = _integer(text)
        if text and number is None:
            mods.append(f"modifier {text}")
        elif number:
            mods.append(MODIFIERS.get(number, f"modifier {number}"))
    marks = []
    if values.get("enabled", "").lower() == "false":
        marks.append("off")
    if values.get("invert", "").lower() == "true":
        marks.append("inverted")
    if _integer(values.get("axisContribution", "")) == 1:
        marks.append("negative")
    if mouse and _integer(values.get("elementType", "")) == 0:
        half = _integer(values.get("axisRange", ""))
        if half in (1, 2):
            marks.append("positive half" if half == 1 else "negative half")
    return Binding(action, Control(mouse, code, tuple(mods)), "".join(f" ({mark})" for mark in marks))


def _action_name(number: int) -> str:
    return ACTIONS.get(number, f"action {number}")


def _action_order(number: int) -> Tuple[bool, str, int]:
    return number not in ACTIONS, ACTIONS.get(number, "").casefold(), number


def _table(header: Tuple[str, ...], rows: Sequence[Tuple[str, ...]]) -> List[str]:
    all_rows = [header, *rows]
    widths = [max(len(cell) for cell in column) for column in zip(*all_rows)]
    return [" | ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip() for row in all_rows]


def _key_rows(bindings: Sequence[Binding], by_key: bool, show_all: bool) -> List[str]:
    by_control: DefaultDict[Control, List[Binding]] = defaultdict(list)
    by_action: DefaultDict[int, List[Binding]] = defaultdict(list)
    for binding in bindings:
        by_control[binding.control].append(binding)
        by_action[binding.action].append(binding)
    controls = sorted(by_control, key=Control.order)
    if by_key:
        pairs = []
        for key in controls:
            held = sorted(by_control[key], key=lambda binding: _action_order(binding.action))
            pairs.append((key.name, ", ".join(_action_name(b.action) + b.marks for b in held)))
        return _table(("Key or mouse element", "Actions"), pairs)

    unbound = ACTIONS.keys() - by_action.keys()
    actions = set(by_action)
    if show_all:
        actions.update(unbound)
    rows = []
    for action in sorted(actions, key=_action_order):
        held = by_action.get(action, [])
        keyboard = ", ".join(b.control.name + b.marks for b in held if not b.control.mouse)
        mouse = ", ".join(b.control.name + b.marks for b in held if b.control.mouse)
        rows.append((_action_name(action), str(action), keyboard, mouse))
    lines = _table(("Action", "ID", "Keyboard", "Mouse"), rows)
    shared: List[str] = []
    for key in controls:
        uses = {b.action for b in by_control[key]}
        if len(uses) > 1:
            names = ", ".join(_action_name(a) for a in sorted(uses, key=_action_order))
            shared.append(f"{key.name}: {names}")
    if shared:
        lines.extend(("On more than one action",
                      "This is normal. The game uses these actions in different situations.", *shared))
    count = len(unbound)
    lines.append(f"{_count(count, 'known action')} {'has' if count == 1 else 'have'} no binding."
                 + ("" if show_all else " Use --all to list them."))
    return lines


def _xml_field(element: ET.Element) -> str:
    value = (element.text or "") + "".join(ET.tostring(child, encoding="unicode") for child in element)
    return f"{_tag(element)}={value}"


def _raw(document: DeviceMap) -> Iterator[str]:
    root = document.root
    attrs = [(f"xmlns:{prefix}" if prefix else "xmlns") + f"={uri}"
             for prefix, uri in document.namespaces.items()]
    prefixes = {uri: prefix for prefix, uri in document.namespaces.items() if prefix}
    prefixes["http://www.w3.org/XML/1998/namespace"] = "xml"
    for key, value in root.attrib.items():
        if key.startswith("{"):
            uri, name = key[1:].rsplit("}", 1)
            key = f"{prefixes[uri]}:{name}"
        attrs.append(f"{key}={value}")
    fields = attrs + [_xml_field(child) for child in document.metadata]
    yield f"{document.label} ({_tag(root)}): " + "  ".join(fields)
    for index, (group, row) in enumerate(document.bindings, 1):
        yield f"  {group} {index}: " + "  ".join(_xml_field(child) for child in row)


def _keys(maps: Sequence[MapList], raw: bool, by_key: bool, show_all: bool) -> List[str]:
    documents: List[DeviceMap] = []
    notes: List[str] = []
    for device in maps:
        if device.errors:
            raise EditError(" ".join(device.errors))
        documents.extend(device.maps)
        notes.extend(device.notes)
    if raw:
        return [line for doc in documents for line in _raw(doc)] + notes
    bindings: List[Binding] = []
    unread: List[str] = []
    for doc in documents:
        for index, (_, row) in enumerate(doc.bindings, 1):
            try:
                bindings.append(_binding(row, doc.mouse))
            except EditError as error:
                unread.append(f"{doc.label}, binding {index}: {error}")
    lines = _key_rows(bindings, by_key, show_all)
    if unread:
        lines.extend(("Not read", *unread))
    return lines + notes


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    options = commands.add_parser("options", help="list the stored options and count the bindings")
    keys = commands.add_parser("keys", help="list keyboard and mouse bindings")
    for command in (options, keys):
        command.add_argument("settings", type=Path, metavar="SETTINGS",
                             help="the survival settings file to read")
    view = keys.add_mutually_exclusive_group()
    view.add_argument("--all", action="store_true", help="include every action without a binding")
    view.add_argument("--by-key", action="store_true", help="list the actions on each key or mouse element")
    view.add_argument("--raw", action="store_true", help="show the map and binding fields in file order")
    args = parser.parse_args(argv)
    try:
        data = args.settings.read_bytes()
    except OSError as error:
        print(f"Could not read {args.settings}: {error}", file=sys.stderr)
        return 2
    try:
        try:
            save = codec.decode_save(data)
        except codec.SaveFormatError as error:
            raise EditError(f"this file cannot be decoded as survival settings: {error}. "
                            "This tool does not read the story game's settings") from error
        slot = settings_fields(save)
        maps = (_read_maps(slot, KEYBOARD, "Keyboard"), _read_maps(slot, MOUSE, "Mouse"))
        if args.command == "options":
            lines = _options(args.settings.name, len(data), slot, maps)
        else:
            lines = _keys(maps, args.raw, args.by_key, args.all)
    except EditError as error:
        print(f"Refused: {error}", file=sys.stderr)
        return 1
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
