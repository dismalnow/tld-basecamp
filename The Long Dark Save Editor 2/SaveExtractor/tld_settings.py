"""List survival settings or write an edited copy to a new file."""

from __future__ import annotations

import argparse
import difflib
import hashlib
import re
import sys
import textwrap
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import DefaultDict, Dict, FrozenSet, Iterator, List, Optional, Sequence, Tuple, Union
from xml.etree import ElementTree as ET
from xml.parsers import expat

import tld_options as options
import tld_save_codec as codec
from tld_keys import (ACTIONS, CONFIRMED_KEYS, ELEMENT_IDS, KEY_CODES, MODIFIERS, MOUSE_ELEMENTS,
                      TESTED_KEYS)
from tld_save_codec import DecodedSave, JsonValue, NestedJson, Number
from tld_save_edit import Difference, EditError, check_new_file_path, differences, write_new_file

KEYBOARD = "m_RewiredKeyboardMap"
MOUSE = "m_RewiredMouseMap"
KEPT = ("m_LastValidUtcTicks", "m_Version", "m_Changelist", "m_Dict", "CompressedSizeBytes")
SETTINGS_FOLDER = r"%LOCALAPPDATA%\Hinterland\TheLongDarkNoSync\Survival"
TOKEN = "m_SteamCloudToken"
QUALITY = "m_QualityLevelSettingsSerialized"
FieldPath = Tuple[str, ...]
Record = Dict[str, JsonValue]
TABLES: Dict[FieldPath, Dict[str, options.Spec]] = {
    (): options.TOP_LEVEL, ("m_Resolution",): options.RESOLUTION,
    (QUALITY,): options.QUALITY, (QUALITY, "m_QualityCustom"): options.CUSTOM_QUALITY,
}
# Kinds of settings edit that no one has loaded in the game yet. Their output says so. set-option and
# set-key stood here until the game, v2.60, loaded settings that both had edited. It kept three option
# values, left out a fourth that the edit had set to its default, and showed and obeyed three new keys.
# A kind of edit that the tool learns later goes in here until the owner has seen it in the game.
NOT_TESTED_IN_GAME: FrozenSet[str] = frozenset()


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


def settings_time(slot: Record) -> str:
    """The UTC time in a settings file, as the options command shows it."""
    return _header_number(slot, "m_LastValidUtcTicks")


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


def _editable(spec: options.Spec) -> bool:
    return isinstance(spec, tuple) or spec in ("whole", "decimal", "switch")


def _paths(parent: FieldPath = ()) -> Iterator[Tuple[FieldPath, options.Spec]]:
    for name, spec in TABLES[parent].items():
        path = (*parent, name)
        yield path, spec
        if path in TABLES:
            yield from _paths(path)


def _child_record(value: JsonValue, path: FieldPath) -> Optional[Record]:
    if path == (QUALITY,):
        value = value.value if isinstance(value, NestedJson) else None
    return value if isinstance(value, dict) else None


def _parent_record(slot: Record, path: FieldPath) -> Record:
    fields = slot
    for index, name in enumerate(path, 1):
        child = _child_record(fields.get(name), path[:index])
        if child is None:
            label = " > ".join(path[:index])
            raise EditError(f"This file has no readable {label} record. An edit does not put a record in")
        fields = child
    return fields


def _missing_options(fields: Record, parent: FieldPath = ()) -> Iterator[Tuple[str, int]]:
    for name, spec in TABLES[parent].items():
        path = (*parent, name)
        label = " > ".join(path)
        if path in TABLES:
            child = _child_record(fields.get(name), path)
            if child is None:
                reason = "unreadable" if name in fields else "missing"
                count = sum(_editable(kind) for _, kind in _paths(path))
                yield f"{label}: {reason} record. An edit does not put a record in.", count
            else:
                yield from _missing_options(child, path)
        elif name not in fields and _editable(spec):
            if isinstance(spec, tuple):
                yield f"{label}: word", 1
                for line in textwrap.wrap(", ".join(spec), width=108):
                    yield "  " + line, 0
            else:
                yield f"{label}: {spec}", 1


def _name(text: str, names: Sequence[str], kind: str) -> str:
    choices = {name.casefold(): name for name in names}
    query = text.casefold()
    if query in choices:
        return choices[query]
    close = difflib.get_close_matches(query, choices, n=3, cutoff=0.0)
    raise EditError(f"Unknown {kind} {text}. Did you mean " + ", ".join(choices[key] for key in close) + "?")


def _option(text: str) -> Tuple[FieldPath, options.Spec]:
    paths = dict(_paths())
    paths.update({(key,): "kept" for key in KEPT})
    query = tuple(part.strip().casefold() for part in text.split(">"))
    matches = [p for p in paths if tuple(k.casefold() for k in p) == query
               or (len(query) == 1 and p[-1].casefold() == query[0])]
    if len(matches) > 1:
        raise EditError("More than one option has that name. Use the full path: "
                        + " or ".join(" > ".join(p) for p in matches))
    if not matches:
        names = [" > ".join(p) if len(query) > 1 else p[-1] for p in paths]
        _name(text, names, "option")
        raise EditError(f"Choose the full path of {text} as options shows it")
    path = matches[0]
    spec = paths[path]
    if not _editable(spec):
        reasons = {"map": "a key map. Use set-key to change an existing keyboard binding",
                   "text": "a text field", "token": "a text field holding a token",
                   "kept": "a field the game keeps for itself",
                   "record": "a record. Choose an option inside it",
                   "document": "a document. Choose an option inside it"}
        raise EditError(f"{text} is {reasons[spec]}. Run options --all to see the editable options")
    return path, spec


def _requested(spec: options.Spec, text: str) -> JsonValue:
    if isinstance(spec, tuple):
        for word in spec:
            if word.casefold() == text.casefold():
                return word
        raise EditError("Choose a word from " + ", ".join(spec))
    if spec == "switch":
        if text.lower() in ("yes", "no"):
            return text.lower() == "yes"
        raise EditError("For a switch, use yes or no")
    if spec == "whole":
        if re.fullmatch(r"[0-9]+", text):
            return Number(text.lstrip("0") or "0")
        raise EditError("Use a whole number written with digits only")
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,4})?", text):
        raise EditError("Use a decimal number written with digits and up to four places after the point")
    whole, _, fraction = text.partition(".")
    return Number((whole.lstrip("0") or "0") + "." + (fraction.rstrip("0") or "0"))


def _check_stored(path: FieldPath, spec: options.Spec, value: JsonValue) -> None:
    if isinstance(spec, tuple) and isinstance(value, str) or spec == "switch" and isinstance(value, bool):
        return
    if isinstance(value, Number):
        if spec == "whole" and re.fullmatch(r"-?[0-9]+", value.literal):
            return
        if spec == "decimal":
            try:
                if Decimal(value.literal).is_finite():
                    return
            except InvalidOperation:
                pass
    raise EditError(f"The option table does not fit this file at {' > '.join(path)}. "
                    "Run options to see the value it holds")


def _inserted_keys(fields: Record, path: FieldPath) -> List[str]:
    order = list(TABLES[path[:-1]])
    later = set(order[order.index(path[-1]) + 1:]) - set(KEPT)
    # Even in an older file, keep unknown fields and all existing fields in their original order.
    following = next((key for key in fields if key in later), None)
    if following is None and len(path) == 1:
        following = ("m_LastValidUtcTicks" if "m_LastValidUtcTicks" in fields
                     else next((key for key in fields if key in KEPT), None))
    keys = list(fields)
    keys.insert(keys.index(following) if following is not None else len(keys), path[-1])
    return keys


def _put_option(fields: Record, path: FieldPath, value: JsonValue) -> None:
    name = path[-1]
    if name in fields:
        fields[name] = value
    else:
        ordered = {key: value if key == name else fields[key] for key in _inserted_keys(fields, path)}
        fields.clear()
        fields.update(ordered)


def _check_documents(value: JsonValue, path: str = "") -> None:
    if isinstance(value, NestedJson):
        _check_documents(value.value, path)
    elif isinstance(value, dict):
        for key, child in value.items():
            label = f"{path} > {key}" if path else key
            _check_documents(child, TOKEN if path == TOKEN else label)
    elif isinstance(value, list):
        for i, child in enumerate(value):
            _check_documents(child, TOKEN if path == TOKEN else f"{path}[{i}]")
    elif isinstance(value, str) and codec.holds_unread_document(value):
        raise EditError(f"The settings hold a nested document at {path} that cannot be read exactly. "
                        "Choose settings written by the game")


@dataclass(frozen=True)
class OptionChange:
    path: FieldPath
    old: JsonValue
    new: JsonValue

    def describe(self) -> str:
        old = "(left out, put in by this edit)" if self.old is None else _scalar(self.old)
        return f"{' > '.join(self.path)}: {old} -> {_scalar(self.new)}"

    def prove(self, before: Record, after: Record) -> None:
        parent, name = self.path[:-1], self.path[-1]
        left, right = _parent_record(before, parent), _parent_record(after, parent)
        label = " > ".join(self.path)
        expected = list(differences(self.old, self.new, label))
        if self.old is None:
            order = _inserted_keys(left, self.path)
            expected = [(" > ".join(parent), "fields " + ", ".join(left), "fields " + ", ".join(order))]
            # A field-list difference hides the record's children. Check all the common children too.
            details = list(differences(before, after, each_field=True))
            if name in left or list(right) != order or [item[0] for item in details] != [label]:
                raise EditError("safety check failed: the inserted option or its neighboring fields differ")
        if right.get(name) != self.new or list(differences(before, after)) != expected:
            raise EditError("safety check failed: the settings differ outside the exact option edit asked for")


def _change_option(slot: Record, name: str, text: str) -> Tuple[OptionChange, List[str]]:
    path, spec = _option(name)
    fields = _parent_record(slot, path[:-1])
    old = fields.get(path[-1])
    if path[-1] in fields:
        _check_stored(path, spec, old)
    new = _requested(spec, text)
    same = old == new
    if isinstance(old, Number) and isinstance(new, Number):
        same = Decimal(old.literal) == Decimal(new.literal)
    if same:
        raise EditError(f"{' > '.join(path)} already holds {_scalar(old)}. Nothing to change")
    _put_option(fields, path, new)
    notes = ["The range the game accepts for this number is unknown."] if isinstance(new, Number) else []
    return OptionChange(path, old, new), notes


def _options(name: str, size: int, slot: Record, maps: Sequence[MapList], show_all: bool) -> List[str]:
    values = [line for key, value in slot.items() if key not in (KEYBOARD, MOUSE) and key not in KEPT
              for line in ([f"{TOKEN}: (not shown: a token)"] if key == TOKEN else _option_lines(key, value))]
    time = settings_time(slot)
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
    missing = list(_missing_options(slot))
    if show_all:
        lines.extend(("Left out of this file",
                      "The game seems to leave an option out while it holds its default."))
        lines.extend(line for line, _ in missing)
    else:
        count = _count(sum(n for _, n in missing), "editable option")
        lines.append(f"{count} left out. Use --all to list them.")
    return lines


def _integer(text: str) -> Optional[int]:
    text = text.strip()
    if re.fullmatch(r"[+-]?[0-9]+", text):
        try:
            return int(text)
        except ValueError:
            pass  # the literal is too long for this Python interpreter
    return None


def natural_order(text: str) -> Tuple[Tuple[int, str], ...]:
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
        name = natural_order(self.name)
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


def format_table(header: Tuple[str, ...], rows: Sequence[Tuple[str, ...]]) -> List[str]:
    all_rows = [header, *rows]
    widths = [max(len(cell) for cell in column) for column in zip(*all_rows)]
    return [" | ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip() for row in all_rows]


def _by_control(bindings: Sequence[Binding]) -> Dict[Control, List[Binding]]:
    by_control: DefaultDict[Control, List[Binding]] = defaultdict(list)
    for binding in bindings:
        by_control[binding.control].append(binding)
    return by_control


def controls_by_key(bindings: Sequence[Binding]) -> Iterator[Tuple[Control, str]]:
    """Yield each control and its actions with their marks, in the order shown by keys --by-key."""
    groups = _by_control(bindings)
    for control in sorted(groups, key=Control.order):
        held = sorted(groups[control], key=lambda binding: _action_order(binding.action))
        yield control, ", ".join(_action_name(b.action) + b.marks for b in held)


def _key_rows(bindings: Sequence[Binding], by_key: bool, show_all: bool) -> List[str]:
    if by_key:
        pairs = [(key.name, actions) for key, actions in controls_by_key(bindings)]
        return format_table(("Key or mouse element", "Actions"), pairs)

    by_action: DefaultDict[int, List[Binding]] = defaultdict(list)
    for binding in bindings:
        by_action[binding.action].append(binding)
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
    lines = format_table(("Action", "ID", "Keyboard", "Mouse"), rows)
    shared: List[str] = []
    by_control = _by_control(bindings)
    for key in sorted(by_control, key=Control.order):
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


def _settings_maps(data: bytes) -> Tuple[Record, Tuple[MapList, MapList]]:
    try:
        save = codec.decode_save(data)
    except codec.SaveFormatError as error:
        raise EditError(f"this file cannot be decoded as survival settings: {error}. "
                        "This tool does not read the story game's settings") from error
    slot = settings_fields(save)
    return slot, (_read_maps(slot, KEYBOARD, "Keyboard"), _read_maps(slot, MOUSE, "Mouse"))


def _checked_maps(maps: Sequence[MapList]) -> Tuple[List[DeviceMap], List[str]]:
    documents: List[DeviceMap] = []
    notes: List[str] = []
    for device in maps:
        if device.errors:
            raise EditError(" ".join(device.errors))
        documents.extend(device.maps)
        notes.extend(device.notes)
    return documents, notes


def read_key_bindings(data: bytes) -> Tuple[List[Binding], List[str]]:
    """Read settings as the keys command does, including its unread binding lines and map notes."""
    _, maps = _settings_maps(data)
    documents, notes = _checked_maps(maps)
    bindings: List[Binding] = []
    unread: List[str] = []
    for doc in documents:
        for index, (_, row) in enumerate(doc.bindings, 1):
            try:
                bindings.append(_binding(row, doc.mouse))
            except EditError as error:
                unread.append(f"{doc.label}, binding {index}: {error}")
    return bindings, (["Not read", *unread] if unread else []) + notes


KEY_FIELDS = ("keyboardKeyCode", "elementIdentifierId")


def _row_number(row: ET.Element, name: str) -> int:
    cells = [child for child in row if _tag(child) == name]
    number = _integer(cells[0].text or "") if len(cells) == 1 and not len(cells[0]) else None
    if number is None:
        raise EditError(f"{name} must hold one readable whole number. Choose a binding written by the game")
    return number


def _keyboard_text(slot: Record) -> str:
    maps = slot.get(KEYBOARD)
    if not isinstance(maps, list) or len(maps) != 1:
        raise EditError("The keyboard list must hold exactly one map. Run keys to see the maps in this file")
    if not isinstance(maps[0], str):
        raise EditError("The keyboard map must be XML text. Choose settings written by the game")
    return maps[0]


@dataclass
class KeyboardText:
    document: DeviceMap
    source: bytes
    spans: Dict[Tuple[int, str], Tuple[int, int]]

    @classmethod
    def read(cls, text: str) -> KeyboardText:
        document = _parse_map(text, "Keyboard map")
        if document.mouse:
            raise EditError("The keyboard list must hold a KeyboardMap. Choose settings written by the game")
        # ElementTree reads the fields. Expat supplies offsets into the same text without serializing XML.
        # Give both the bytes and their encoding, independent of the game's UTF-16 declaration.
        source = text.encode("utf-8")
        parser = expat.ParserCreate(encoding="UTF-8", namespace_separator="}")
        stack: List[str] = []
        spans: Dict[Tuple[int, str], Tuple[int, int]] = {}
        row = -1
        start = 0

        def opened(tag: str, attributes: Dict[str, str]) -> None:
            nonlocal row, start
            stack.append(tag.rsplit("}", 1)[-1])
            if len(stack) == 3 and stack[2] == "ActionElementMap":
                row += 1
            if len(stack) == 4:
                start = parser.CurrentByteIndex

        def closed(tag: str) -> None:
            if len(stack) == 4 and stack[2] == "ActionElementMap" and stack[-1] in KEY_FIELDS:
                end = parser.CurrentByteIndex
                # Match a direct numeric text node. Quoted '>' characters can occur in an opening tag.
                span = re.fullmatch(rb"""<(?:[^<>"']|"[^"]*"|'[^']*')*>[ \t\r\n]*([+-]?[0-9]+)[ \t\r\n]*""",
                                    source[start:end])
                if span:
                    lo, hi = span.span(1)
                    spans[row, stack[-1]] = (start + lo, start + hi)
            stack.pop()

        parser.StartElementHandler = opened
        parser.EndElementHandler = closed
        try:
            parser.Parse(source, True)
        except (ValueError, expat.ExpatError) as error:
            raise EditError(f"The keyboard map cannot be read as XML: {error}") from error
        return cls(document, source, spans)

    def rows_for(self, action: int) -> List[int]:
        return [i for i, (_, row) in enumerate(self.document.bindings)
                if _row_number(row, "actionId") == action]

    def pair(self, index: int) -> Tuple[int, int]:
        _, row = self.document.bindings[index]
        if _row_number(row, "elementType") != 1:
            raise EditError("This binding needs elementType 1. Choose a keyboard button binding")
        for modifier in ("modifierKey1", "modifierKey2", "modifierKey3"):
            if _row_number(row, modifier) != 0:
                raise EditError("This binding uses a modifier key. Choose a binding without a modifier")
        return _row_number(row, KEY_FIELDS[0]), _row_number(row, KEY_FIELDS[1])

    def span(self, index: int, name: str) -> Tuple[int, int]:
        try:
            return self.spans[index, name]
        except KeyError as error:
            raise EditError(f"{name} must be written as a whole number in the text of the binding") from error

    def replace(self, replacements: Dict[Tuple[int, str], bytes]) -> bytes:
        pieces: List[bytes] = []
        offset = 0
        for (lo, hi), value in sorted((self.span(*key), value) for key, value in replacements.items()):
            pieces.extend((self.source[offset:lo], value))
            offset = hi
        return b"".join([*pieces, self.source[offset:]])


@dataclass(frozen=True)
class KeyChange:
    action: int
    old_code: int
    new_code: int

    def difference(self) -> Difference:
        return (_action_name(self.action), Control(False, self.old_code, ()).name,
                Control(False, self.new_code, ()).name)

    def describe(self) -> str:
        action, old, new = self.difference()
        return f"{action}: {old} -> {new}"

    def prove(self, before: Record, after: Record) -> None:
        found = [path for path, _, _ in differences(before, after)]
        if found != [KEYBOARD + "[0]"]:
            raise EditError("safety check failed: the settings differ outside the one keyboard map")
        try:
            changes = _keyboard_changes(_keyboard_text(before), _keyboard_text(after))
        except EditError as error:
            raise EditError(f"safety check failed: {error}") from error
        if changes != [self]:
            raise EditError("safety check failed: the keyboard map differs outside the binding asked for")


def _keyboard_changes(old_text: str, new_text: str) -> List[KeyChange]:
    """Read both maps and put back the old numeric literals. Every other byte must already match."""
    old, new = KeyboardText.read(old_text), KeyboardText.read(new_text)
    before, after = old.document.bindings, new.document.bindings
    if len(before) != len(after):
        raise EditError("the number of keyboard bindings differs")
    changes: List[KeyChange] = []
    restore: Dict[Tuple[int, str], bytes] = {}
    for index, ((group, left), (other_group, right)) in enumerate(zip(before, after)):
        if group != other_group or [c.tag for c in left] != [c.tag for c in right]:
            raise EditError(f"the group or fields of keyboard binding {index + 1} differ")
        changed = [_tag(a) for a, b in zip(left, right) if a.text != b.text]
        if not changed:
            continue
        for tag in changed:
            if tag not in KEY_FIELDS:
                raise EditError(f"keyboard binding {index + 1} differs at {tag}")
        action = _row_number(left, "actionId")
        old_code, _ = old.pair(index)
        new_code, element = new.pair(index)
        key = KEY_CODES.get(new_code)
        if action not in ACTIONS or len(old.rows_for(action)) != 1:
            raise EditError("choose a known action with exactly one keyboard binding")
        if key not in ELEMENT_IDS or ELEMENT_IDS[key] != element or old_code == new_code:
            raise EditError(f"the key numbers of {_action_name(action)} do not match a key change")
        for name, number in zip(KEY_FIELDS, (new_code, element)):
            lo, hi = new.span(index, name)
            if new.source[lo:hi] != str(number).encode("ascii"):
                raise EditError(f"{name} is not written as the new key's number")
            lo, hi = old.span(index, name)
            restore[index, name] = old.source[lo:hi]
        changes.append(KeyChange(action, old_code, new_code))
    if new.replace(restore) != old.source:
        raise EditError("the keyboard map text differs outside the two numbers of a changed binding")
    return changes


def _change_key(slot: Record, action_name: str, key_name: str) -> Tuple[KeyChange, List[str]]:
    actions = {name: number for number, name in ACTIONS.items()}
    codes = {name: number for number, name in KEY_CODES.items()}
    action = actions[_name(action_name, list(actions), "action")]
    key = _name(key_name, list(codes), "key")
    if key == "None":
        raise EditError("Choose a key other than None. This edit changes the key of an existing binding")
    keyboard = KeyboardText.read(_keyboard_text(slot))
    mouse = _read_maps(slot, MOUSE, "Mouse")
    if mouse.errors:
        raise EditError(" ".join(mouse.errors))
    rows = keyboard.rows_for(action)
    if not rows:
        on_mouse = any(_row_number(row, "actionId") == action for doc in mouse.maps for _, row in doc.bindings)
        note = " It has a mouse binding." if on_mouse else ""
        raise EditError(f"{_action_name(action)} has no keyboard binding.{note} "
                        "This tool changes the key of a binding that is there. Run keys to choose one")
    if len(rows) != 1:
        raise EditError(f"{_action_name(action)} has more than one keyboard binding. Choose another action")
    index = rows[0]
    old_code, _ = keyboard.pair(index)
    new_code = codes[key]
    if new_code == old_code:
        raise EditError(f"{_action_name(action)} is already on {key}. Nothing to change")
    notes: List[str] = []
    if key not in CONFIRMED_KEYS and key not in TESTED_KEYS:
        notes.append(f"The number of {key} follows the order of the game's key list and is unconfirmed.")
    shared = set()
    for doc in (keyboard.document, *mouse.maps):
        for _, row in doc.bindings:
            # A mouse element has its own number space. Only a keyboardKeyCode can name this key.
            if any(_tag(cell) == "keyboardKeyCode" and _integer(cell.text or "") == new_code for cell in row):
                shared.add(_row_number(row, "actionId"))
    shared.discard(action)
    if shared:
        names = ", ".join(_action_name(a) for a in sorted(shared, key=_action_order))
        notes.append(f"{key} also serves {names}. "
                     "One key on several actions is normal in the game's own layout.")
    replacements = {(index, field): str(number).encode("ascii")
                    for field, number in zip(KEY_FIELDS, (new_code, ELEMENT_IDS[key]))}
    slot[KEYBOARD] = [keyboard.replace(replacements).decode("utf-8")]
    return KeyChange(action, old_code, new_code), notes


def _edit(data: bytes, command: str, name: str, value: str) -> Tuple[bytes, List[str]]:
    check = codec.verify_save(data)
    if not check.identical:
        raise EditError(f"These settings do not pass the exact rebuild check: {check.detail}")
    save = codec.decode_save(data)
    slot = settings_fields(save)
    _check_documents(slot)
    change: Union[OptionChange, KeyChange]
    if command == "set-option":
        change, notes = _change_option(slot, name, value)
    else:
        change, notes = _change_key(slot, name, value)
    edited = codec.encode_save(save)
    check = codec.verify_save(edited)
    if not check.identical or check.entries:
        raise EditError("safety check failed: the edited settings must rebuild exactly "
                        "with an empty entry table")
    change.prove(codec.decode_save(data).slot, codec.decode_save(edited).slot)
    return edited, ["Change:   " + change.describe(), *notes]


def _key_differences(before: Record, after: Record, history: bool) -> List[Difference]:
    try:
        left, right = _keyboard_text(before), _keyboard_text(after)
        mouse = _read_maps(before, MOUSE, "Mouse")
        if mouse.errors:
            raise EditError(" ".join(mouse.errors))
        try:
            changes = _keyboard_changes(left, right)
        except EditError:
            if not history:
                raise
            # A restore can put an old key spelling or an unknown old key code back.
            changes = [KeyChange(c.action, c.new_code, c.old_code) for c in _keyboard_changes(right, left)]
    except EditError as error:
        raise EditError(f"{KEYBOARD}: {error}") from error
    return [change.difference() for change in changes]


def _record_changes(before: Record, after: Record, parent: FieldPath, history: bool) -> Iterator[Difference]:
    # Compare actual keys, including the order in each record. A field name can itself contain " > ".
    order = dict(before)
    specs = TABLES[parent]
    for name in before:
        if name in after:
            continue
        path = (*parent, name)
        spec = specs.get(name, "unknown")
        if not history or not _editable(spec):
            raise EditError(f"{' > '.join(path)} is missing from the edited file")
        _check_stored(path, spec, before[name])
        del order[name]
        yield " > ".join(path), _scalar(before[name]), "(live file leaves it out)"

    for name, new in after.items():
        path = (*parent, name)
        label = " > ".join(path)
        old = before.get(name)
        if name in before and next(differences(old, new), None) is None:
            continue
        spec = specs.get(name, "unknown")
        if path in TABLES:
            left, right = _child_record(old, path), _child_record(new, path)
            if left is None or right is None:
                raise EditError(f"{label} differs. An edit requires the same record in both files")
            yield from _record_changes(left, right, path, history)
        elif path == (KEYBOARD,):
            yield from _key_differences(before, after, history)
        elif _editable(spec):
            if name in before:
                _check_stored(path, spec, old)
            _check_stored(path, spec, new)
            if not history:
                try:
                    canonical = _requested(spec, _scalar(new))
                except EditError as error:
                    raise EditError(f"{label}: {error}") from error
                if canonical != new:
                    raise EditError(f"{label} is not written in the form used by set-option")
            _put_option(order, path, new)
            yield label, _scalar(old) if name in before else "(live file leaves it out)", _scalar(new)
        else:
            # A refusal names the field only. A token or an older field can hold private text.
            raise EditError(f"{label} differs. The settings editor keeps this field as it is")
    if list(order) != list(after):
        moved = [a for a, b in zip(order, after) if a != b]
        raise EditError(f"The order of the fields differs at {' > '.join(parent) or 'the top level'}: "
                        + ", ".join(moved))


def settings_changes(before: DecodedSave, after: DecodedSave, *,
                     history: bool = False) -> Tuple[Difference, ...]:
    """Return option and binding changes, or name the first change the settings editor cannot make.

    A previous restore may have returned an option to an older value or to being left out.
    """
    left, right = settings_fields(before), settings_fields(after)
    _check_documents(left)
    _check_documents(right)
    return tuple(_record_changes(left, right, (), history))


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("options", help="list the stored options and count the bindings")
    listing.add_argument("--all", action="store_true", help="also list the options this file leaves out")
    keys = commands.add_parser("keys", help="list keyboard and mouse bindings")
    option = commands.add_parser("set-option", help="change one option")
    option.add_argument("--option", required=True, metavar="NAME", help="the option's path or last name")
    option.add_argument("--to", required=True, metavar="VALUE", help="the new option value")
    key = commands.add_parser("set-key", help="change the keyboard binding of one action")
    key.add_argument("--action", required=True, metavar="NAME", help="the action name shown by keys")
    key.add_argument("--key", required=True, metavar="KEY", help="the new keyboard key")
    for command in (option, key):
        command.add_argument("--out", required=True, type=Path, metavar="NEW_FILE", help="a new file")
    for command in (listing, keys, option, key):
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
    editing = args.command in ("set-option", "set-key")
    try:
        if editing:
            if codec.SETTINGS_NAME.fullmatch(args.out.name):
                raise EditError(f"{args.out.name} is named like a live settings file. "
                                "Choose a name such as settings.edited")
            check_new_file_path(args.out)
            name, value = (args.option, args.to) if args.command == "set-option" else (args.action, args.key)
            edited, changes = _edit(data, args.command, name, value)
            write_new_file(args.out, edited)
            lines = [f"Settings: {args.settings.name}, {len(data):,} bytes, passes the exact rebuild check",
                     *changes, "Checked:  the edited settings rebuild exactly and differ only as shown",
                     "Checked:  the entry table is empty"]
            if args.command in NOT_TESTED_IN_GAME:
                lines.append(f"Untested: {args.command} is not tested in game.")
            lines.extend((f"Written:  {args.out}, {len(edited):,} bytes",
                          f"SHA-256:  {hashlib.sha256(edited).hexdigest()}",
                          f"{args.settings.name} itself was not changed."))
        elif args.command == "keys" and not args.raw:
            bindings, notes = read_key_bindings(data)
            lines = _key_rows(bindings, args.by_key, args.all) + notes
        else:
            slot, maps = _settings_maps(data)
            if args.command == "options":
                lines = _options(args.settings.name, len(data), slot, maps, args.all)
            else:
                documents, notes = _checked_maps(maps)
                lines = [line for doc in documents for line in _raw(doc)] + notes
    except (EditError, codec.SaveFormatError) as error:
        print(f"Refused: {error}", file=sys.stderr)
        if editing:
            print("Nothing was written.", file=sys.stderr)
        return 1
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
