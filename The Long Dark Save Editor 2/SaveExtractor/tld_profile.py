"""List survival profile feats or write an edited copy to a new file."""

from __future__ import annotations

import argparse
import copy
import hashlib
import re
import sys
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Dict, FrozenSet, List, Optional, Sequence, Tuple

import tld_save_codec as codec
from tld_feats import BY_FIELD, PROFILE_FEATS, Feat, feat_name
from tld_save_codec import DecodedSave, JsonValue, NestedJson, Number
from tld_save_edit import Difference, EditError, check_new_file_path, differences, write_new_file

FEATS_FIELD = "m_FeatsSerialized"
# Kinds of profile edit that no one has loaded in the game yet. Their output says so. unlock-feats stood
# here until the game, v2.60, loaded a profile that it had written, showed every feat as unlocked and
# kept the values. set-feat writes the same fields one feat at a time, and no profile that it wrote has
# been loaded yet.
NOT_TESTED_IN_GAME: FrozenSet[str] = frozenset({"set-feat"})


def profile_fields(save: DecodedSave) -> Dict[str, JsonValue]:
    """Return the profile's feat record, or explain which part identifies a different file."""
    if save.entries:
        raise EditError("this is a save with entries. Use tld_save_edit.py for a save")
    document = save.slot.get(FEATS_FIELD)
    if isinstance(document, NestedJson) and isinstance(document.value, dict):
        return document.value
    raise EditError(f"this file has an empty entry table without a readable {FEATS_FIELD} record. "
                    "Choose a survival profile")


def _check_documents(value: JsonValue, path: str = "") -> None:
    if isinstance(value, NestedJson):
        _check_documents(value.value, path)
    elif isinstance(value, dict):
        for key, inner in value.items():
            _check_documents(inner, f"{path} > {key}" if path else key)
    elif isinstance(value, list):
        for index, inner in enumerate(value):
            _check_documents(inner, f"{path}[{index}]")
    elif isinstance(value, str) and codec.holds_unread_document(value):
        raise EditError(f"the profile holds a nested document at {path} that cannot be read exactly. "
                        "Choose a profile written by the game")


def stored_value(feat: Feat, held: JsonValue) -> Optional[str]:
    """Read a counter or switch. An omitted counter has no literal and counts as zero."""
    if not feat.counter:
        if isinstance(held, str) and held in ("true", "false"):
            return held
    elif isinstance(held, NestedJson) and isinstance(held.value, dict):
        record = held.value
        if feat.accumulator and feat.accumulator in record:
            acc = record[feat.accumulator]
            if not isinstance(acc, Number) or not Decimal(acc.literal).is_finite():
                raise EditError(f"{feat.name} is not stored as expected at {feat.accumulator}")
        if feat.counter not in record:
            return None
        value = record[feat.counter]
        pattern = r"[0-9]+" if feat.whole else r"[0-9]+\.[0-9]+"
        if isinstance(value, Number) and re.fullmatch(pattern, value.literal):
            return value.literal
    raise EditError(f"{feat.name} is not stored as expected in {feat.field}. Choose another feat")


def _unlocked(feat: Feat, stored: Optional[str]) -> bool:
    return Decimal(stored or "0") >= feat.limit if feat.counter else stored == "true"


def list_feats(save: DecodedSave) -> List[str]:
    fields = profile_fields(save)
    lines: List[str] = []
    unlocked = held = unread = 0
    for feat in PROFILE_FEATS:
        label = f"{feat.shown} ({feat.name})"
        if feat.field not in fields:
            lines.append(f"{label}  not held by this profile")
            continue
        held += 1
        try:
            stored = stored_value(feat, fields[feat.field])
        except EditError as error:
            lines.append(f"{label}  {error}")
            unread += 1
            continue
        ready = _unlocked(feat, stored)
        unlocked += int(ready)
        progress = f"{stored or '0'} of {feat.limit} {feat.unit}  " if feat.counter else ""
        omitted = f" (the profile leaves {feat.counter} out)" if stored is None else ""
        lines.append(f"{label}  {progress}{'unlocked' if ready else 'locked'}{omitted}")
    unconfirmed = ", ".join(feat.name for feat in PROFILE_FEATS if not feat.confirmed)
    if unconfirmed:
        lines.append(f"Unconfirmed limits: {unconfirmed} (from the C# editor).")
    unknown = [field for field in fields if field not in BY_FIELD]
    if unknown:
        lines.append("Not known to this tool: " + ", ".join(unknown))
    uncertain = f" ({unread} unreadable)" if unread else ""
    lines.append(f"Unlocked: {unlocked} of {held} feats held{uncertain}.")
    return lines


def requested_value(feat: Feat, text: str) -> str:
    if not feat.counter:
        if text.lower() in ("yes", "unlocked"):
            return "true"
        if text.lower() == "no":
            return "false"
        raise EditError(f"For {feat.name}, use yes, no or unlocked")
    if text.lower() == "unlocked":
        text = str(feat.limit)
    pattern = r"[0-9]+" if feat.whole else r"[0-9]+(?:\.[0-9]{1,2})?"
    if not re.fullmatch(pattern, text):
        kind = "a whole number" if feat.whole else "a number with up to two decimal places"
        raise EditError(f"For {feat.name}, use {kind} from 0 to {feat.limit}, or unlocked")
    number = Decimal(text)
    if number > feat.limit:
        raise EditError(f"For {feat.name}, use a value from 0 to {feat.limit}, or unlocked")
    literal = format(number, "f")
    if feat.whole:
        return literal
    whole, _, fraction = literal.partition(".")
    return whole + "." + (fraction.rstrip("0") or "0")


@dataclass(frozen=True)
class FeatChange:
    feat: Feat
    old: Optional[str]
    new: str

    def difference(self) -> Difference:
        path = f"{FEATS_FIELD} > {self.feat.field}"
        if self.feat.counter:
            return f"{path} > {self.feat.counter}", self.old or "(left out)", self.new
        return path, codec.render_json(self.old), codec.render_json(self.new)


@dataclass(frozen=True)
class ProfileEdit:
    data: bytes
    changes: Tuple[FeatChange, ...]
    missing: Tuple[str, ...]


def _put(fields: Dict[str, JsonValue], change: FeatChange) -> None:
    feat = change.feat
    if not feat.counter:
        fields[feat.field] = change.new
        return
    document = fields[feat.field]
    assert isinstance(document, NestedJson) and isinstance(document.value, dict)
    number = Number(change.new)
    if change.old is None:
        document.value = {feat.counter: number, **document.value}
    else:
        document.value[feat.counter] = number


def _prove(original: bytes, edited: bytes, changes: Sequence[FeatChange]) -> None:
    check = codec.verify_save(edited)
    if not check.identical or check.entries:
        raise EditError("safety check failed: the edited profile must rebuild exactly with an empty "
                        "entry table")
    before, after = codec.decode_save(original), codec.decode_save(edited)
    found = list(differences(before.slot, after.slot, each_field=True))
    if found != [change.difference() for change in changes]:
        raise EditError("safety check failed: the profile differs outside the exact changes asked for")
    fields = profile_fields(after)
    for change in changes:
        if change.old is None:
            record = fields[change.feat.field]
            if not (isinstance(record, NestedJson) and isinstance(record.value, dict)
                    and next(iter(record.value), None) == change.feat.counter):
                raise EditError(f"safety check failed: {change.feat.counter} must be first in its record")


def _edit(original: bytes, name: Optional[str], value: str) -> ProfileEdit:
    check = codec.verify_save(original)
    if not check.identical:
        raise EditError(f"this file does not pass the exact rebuild check: {check.detail}")
    save = codec.decode_save(original)
    _check_documents(save.slot)
    fields = profile_fields(save)
    missing = tuple(feat.name for feat in PROFILE_FEATS if feat.field not in fields)
    if name in missing:
        raise EditError(f"this profile does not hold {name}. Run feats to see which feats it holds")
    changes: List[FeatChange] = []
    for field, held in fields.items():
        feat = BY_FIELD.get(field)
        if feat is None or (name is not None and name != feat.name):
            continue
        old = stored_value(feat, held)
        if name is None and _unlocked(feat, old):
            continue
        new = requested_value(feat, value)
        same = Decimal(old or "0") == Decimal(new) if feat.counter else old == new
        if same:
            raise EditError(f"{feat.name} already holds {old or '0 (left out)'}. Nothing to change")
        change = FeatChange(feat, old, new)
        _put(fields, change)
        changes.append(change)
    if not changes:
        raise EditError("There are no feats left to unlock in this profile. Nothing to change")
    edited = codec.encode_save(save)
    _prove(original, edited, changes)
    return ProfileEdit(edited, tuple(changes), missing)


def set_feat(original: bytes, name: str, value: str) -> ProfileEdit:
    try:
        name = feat_name(name, [feat.name for feat in PROFILE_FEATS])
    except ValueError as error:
        raise EditError(str(error)) from error
    return _edit(original, name, value)


def unlock_feats(original: bytes) -> ProfileEdit:
    return _edit(original, None, "unlocked")


def first_other_change(before: DecodedSave, after: DecodedSave, *,
                       history: bool = False) -> Optional[Difference]:
    """Find a difference outside a profile edit. Compare actual fields even if a key looks like a path.

    Project the permitted values onto a copy of the original, then compare the whole result. For a previous
    restore, a counter may also have returned to an older literal, or to being left out.
    """
    _check_documents(before.slot)
    projected = copy.deepcopy(before)
    original, proposed = profile_fields(projected), profile_fields(after)
    for feat in PROFILE_FEATS:
        if feat.field not in original or feat.field not in proposed:
            continue
        try:
            old = stored_value(feat, original[feat.field])
            new = stored_value(feat, proposed[feat.field])
            if new == old:
                continue
            if new is None:
                if history:
                    doc = original[feat.field]
                    assert isinstance(doc, NestedJson) and isinstance(doc.value, dict)
                    del doc.value[feat.counter]
                continue
            if feat.counter and not history and new != requested_value(feat, new):
                continue
        except EditError:
            # An unreadable or unwritable value must match the original exactly.
            continue
        _put(original, FeatChange(feat, old, new))
    return next(differences(projected.slot, after.slot, each_field=True), None)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (("feats", "list the feats and their progress"),
                            ("set-feat", "change one feat"), ("unlock-feats", "unlock every feat held")):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("profile", type=Path, metavar="PROFILE", help="the survival profile to read")
        if name == "set-feat":
            command.add_argument("--feat", required=True, metavar="NAME", help="the data name shown by feats")
            command.add_argument("--to", required=True, metavar="VALUE", help="a number, yes, no or unlocked")
        if name != "feats":
            command.add_argument("--out", required=True, type=Path, metavar="NEW_FILE", help="a new file")
    args = parser.parse_args(argv)
    try:
        data = args.profile.read_bytes()
    except OSError as error:
        print(f"Could not read {args.profile}: {error}", file=sys.stderr)
        return 2
    try:
        if args.command == "feats":
            try:
                save = codec.decode_save(data)
            except codec.SaveFormatError as error:
                raise EditError(f"this file cannot be decoded as a survival profile: {error}") from error
            for line in list_feats(save):
                print(line)
            return 0
        check_new_file_path(args.out)
        if codec.PROFILE_NAME.fullmatch(args.out.name):
            raise EditError(f"{args.out.name} is named like a live profile. "
                            "Choose a name such as profile.edited")
        edit = set_feat(data, args.feat, args.to) if args.command == "set-feat" else unlock_feats(data)
        write_new_file(args.out, edit.data)
    except (EditError, codec.SaveFormatError) as error:
        print(f"Refused: {error}", file=sys.stderr)
        if args.command != "feats":
            print("Nothing was written.", file=sys.stderr)
        return 1
    print(f"Profile:  {args.profile.name}, {len(data):,} bytes, passes the exact rebuild check")
    for change in edit.changes:
        print(f"Change:   {change.feat.shown} ({change.feat.name})  "
              f"{change.old or '0 (left out)'} -> {change.new}")
    if args.command == "unlock-feats":
        count = len(edit.changes)
        print(f"Unlocked: {count} feat{'' if count == 1 else 's'}")
        if edit.missing:
            print("Not held by this profile: " + ", ".join(edit.missing))
    print("Checked:  the edited profile rebuilds exactly and differs only in the values shown")
    print("Checked:  the entry table is empty")
    if args.command in NOT_TESTED_IN_GAME:
        print(f"Untested: no profile changed by {args.command} has been loaded in the game yet.")
    print(f"Written:  {args.out}, {len(edit.data):,} bytes")
    print(f"SHA-256:  {hashlib.sha256(edit.data).hexdigest()}")
    print(f"{args.profile.name} itself was not changed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
