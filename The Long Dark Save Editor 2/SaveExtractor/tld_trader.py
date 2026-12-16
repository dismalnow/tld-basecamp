"""Report what a save holds for the Trader: his trust, what is open, his offers and a trade under way."""

import argparse
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from tld_save_codec import DecodedSave, NestedJson, Number, SaveFormatError, decode_save
from tld_save_reader import SCENE_TO_REGION
from tld_settings import format_table
from tld_taxonomy import display_name
from tld_trader_data import (EXCHANGE_UNLOCKS, GOODS, IMPROVEMENT_UNLOCKS, IMPROVEMENTS, ITEM_TYPES,
                             MIN_CONDITION_PERCENT, OPEN_FROM_START, TRADE_STATES, TRADER_VERSION, TRUST_MAX,
                             TRUST_MIN)

# Where a save keeps the Trader: one record in the entry of the whole game.
ENTRY = "global"
RECORD = "m_TraderSerialized"
# The game counts a weight and a volume in billionths of a kilogram and of a liter.
_BILLION = Decimal(1_000_000_000)
# The whole numbers of the record, in the order in which the game writes them, with what each one counts.
COUNTS: Tuple[Tuple[str, str], ...] = (
    ("m_CurrentTrust", "trust"),
    ("m_HighestTrust", "highest trust so far"),
    ("m_NumCancelledTrades", "canceled trades"),
    ("m_ContactsThisAurora", "contacts in this aurora"),
    ("m_LastAuroraNum", "last aurora that was counted"),
)
# What a wanted item counts, and the field of the item that names the goods for it.
_NAMED_BY: Dict[str, str] = {
    "GearAmount": "m_GearItemData", "GearWeight": "m_GearItemData", "CategoryAmount": "m_ItemCategory",
    "CategoryWeight": "m_ItemCategory", "Liquid": "m_LiquidType",
}


class TraderError(ValueError):
    """The save holds nothing that reads as the record of the Trader. The message says what is wrong."""


def trader_record(save: DecodedSave) -> Dict[str, Any]:
    """The record of the Trader in a decoded save. Raises TraderError when the save has none that reads.

    The game keeps the record as a record. A text there that holds a document of its own is refused, as
    anything else is that is no record.
    """
    if ENTRY not in save.entries:
        raise TraderError(f"the save has no entry {ENTRY}, and that is where the game keeps the Trader")
    world = save.entries[ENTRY]
    if not isinstance(world, dict):
        raise TraderError(f"the entry {ENTRY} is not a record, so the Trader cannot be read from it")
    if RECORD not in world:
        raise TraderError(f"the entry {ENTRY} holds no {RECORD}, so this save has no record of the Trader")
    record = world[RECORD]
    if isinstance(record, NestedJson):
        raise TraderError(f"{RECORD} in the entry {ENTRY} is a text that holds a document. The game keeps a "
                          "record there")
    if not isinstance(record, dict):
        raise TraderError(f"{RECORD} in the entry {ENTRY} is not a record")
    return record


def _value(record: Dict[str, Any], key: str) -> Any:
    """The value under a key. None when the game left the field out. A null in its place is refused."""
    if key not in record:
        return None
    if record[key] is None:
        raise TraderError(f"{key} is null. The game leaves a field out and writes no null")
    return record[key]


def _whole(record: Dict[str, Any], key: str) -> Optional[int]:
    """The whole number under a key. None when the game left it out."""
    value = _value(record, key)
    if value is None:
        return None
    if isinstance(value, Number):
        try:
            return int(value.literal)
        except ValueError:
            pass
    raise TraderError(f"{key} is not a whole number")


def _amount(value: Any, key: str) -> Decimal:
    """A weight in kilograms or a volume in liters, from the game's count in billionths."""
    if value is None:
        return Decimal(0)
    if isinstance(value, Number):
        try:
            return Decimal(value.literal) / _BILLION
        except InvalidOperation:
            pass
    raise TraderError(f"{key} is not a number")


def _plain(amount: Decimal) -> str:
    """A number without the zeros that say nothing: 3 and 0.75, not 3.000000000 and 0.750000000."""
    text = format(amount, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def _records(value: Any, key: str) -> List[Dict[str, Any]]:
    """The records of a list in the save. A list that the game left out is an empty one."""
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise TraderError(f"{key} is not a list of records")
    return value


def _names(value: Any, key: str) -> List[str]:
    """The texts of a list in the save. A list that the game left out is an empty one."""
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise TraderError(f"{key} is not a list of names")
    return value


def goods_name(identifier: Any) -> str:
    """What the game's identifier of an item, a category or a liquid stands for, in words."""
    if not isinstance(identifier, str) or not identifier:
        return "(nothing named)"
    known = GOODS.get(identifier)
    if known is None:
        return f"goods that this tool does not know ({identifier})"
    kind, name = known
    if kind == "gear":
        return f"{display_name(name)} ({name})"
    if kind == "category":
        return f"the category \"{name}\""
    return name


def _item_type(item: Dict[str, Any]) -> str:
    """The game's name for what a wanted item counts. The game leaves the first of its names out."""
    value = _value(item, "m_ExchangeItemType")
    if value is None:
        return ITEM_TYPES[0]
    if isinstance(value, str):
        return value
    if isinstance(value, Number) and value.literal.isdigit() and int(value.literal) < len(ITEM_TYPES):
        return ITEM_TYPES[int(value.literal)]
    raise TraderError("m_ExchangeItemType of a wanted item is neither a name nor one of the game's numbers")


def wanted_text(item: Dict[str, Any]) -> str:
    """One thing that the Trader wants for an exchange, with how much of it was handed in when some was."""
    kind = _item_type(item)
    field = _NAMED_BY.get(kind)
    if field is None:
        held = ", ".join(f"{key} {value.literal}" for key, value in item.items() if isinstance(value, Number))
        return f"{kind}, which this tool does not put into words ({held})"
    goods = goods_name(_value(item, field))
    if kind in ("GearAmount", "CategoryAmount"):
        wanted = _whole(item, "m_Amount") or 0
        done = _whole(item, "m_ExchangedAmount") or 0
        link = "x" if kind == "GearAmount" else "from"
        text = f"{wanted} {link} {goods}"
        return f"{text}, {done} handed in" if done else text
    stored, handed, unit = (("m_LiquidVolume", "m_ExchangedLiquidVolume", "L") if kind == "Liquid"
                            else ("m_Weight", "m_ExchangedWeight", "kg"))
    link = "from" if kind == "CategoryWeight" else "of"
    text = f"{_plain(_amount(_value(item, stored), stored))} {unit} {link} {goods}"
    done_amount = _amount(_value(item, handed), handed)
    return f"{text}, {_plain(done_amount)} {unit} handed in" if done_amount else text


def _price(exchange: Dict[str, Any], key: str) -> str:
    items = _records(_value(exchange, key), key)
    return ", ".join(wanted_text(item) for item in items) if items else "(nothing)"


def exchange_lines(exchange: Dict[str, Any], indent: str = "  ") -> List[str]:
    """The lines for one exchange: what it gives, how often it fits in a trade, and its two prices."""
    name = _value(exchange, "m_TradeExchangeName")
    title = name if isinstance(name, str) and name else "(no name)"
    count = _whole(exchange, "m_GainedItemAmount") or 0
    most = _whole(exchange, "m_MaxExchangeInSingleTrade") or 0
    gained = goods_name(_value(exchange, "m_GainedItem"))
    lines = [f"{indent}{title}: {count} x {gained}, at most {most} in one trade",
             f"{indent}  price:         {_price(exchange, 'm_ExchangeItems')}"]
    if _records(_value(exchange, "m_CheapExchangeItems"), "m_CheapExchangeItems"):
        lines.append(f"{indent}  cheaper price: {_price(exchange, 'm_CheapExchangeItems')}")
    return lines


def _stored_count(record: Dict[str, Any], key: str) -> Tuple[str, str]:
    number = _whole(record, key)
    if number is None:
        return "0", f"{key} is left out, which means 0"
    return str(number), f"{key} {number}"


def _stored_switch(record: Dict[str, Any], key: str) -> Tuple[str, str]:
    value = _value(record, key)
    if value is None:
        return "no", f"{key} is left out, which means no"
    if isinstance(value, bool):
        return "yes" if value else "no", f"{key} {str(value).lower()}"
    raise TraderError(f"{key} is neither true nor false")


def _state_rows(record: Dict[str, Any]) -> List[Tuple[str, str, str]]:
    rows = [("switched on", *_stored_switch(record, "m_SystemEnabled"))]
    for key, what in COUNTS:
        rows.append((what, *_stored_count(record, key)))
    stamp = _value(record, "m_TimeLastTradeComplete")
    if stamp is None:
        rows.append(("time stamp of the last finished trade", "0",
                     "m_TimeLastTradeComplete is left out, which means 0"))
    elif isinstance(stamp, Number):
        rows.append(("time stamp of the last finished trade", stamp.literal,
                     f"m_TimeLastTradeComplete {stamp.literal}"))
    else:
        raise TraderError("m_TimeLastTradeComplete is not a number")
    rows.append(("has interrupted the passing of time",
                 *_stored_switch(record, "m_HasInterruptedPlayerPassingTime")))
    return rows


def _trust_lines(trust: int) -> List[str]:
    lines = [f"The game keeps the trust between {TRUST_MIN} and {TRUST_MAX}."]
    ahead = sorted({(level, name) for level, name in EXCHANGE_UNLOCKS if trust < level <= TRUST_MAX})
    if ahead:
        level = ahead[0][0]
        names = ", ".join(name for at, name in ahead if at == level)
        lines.append(f"Next type of exchange: {names}, at {level} trust.")
    else:
        lines.append("Trust opens no further type of exchange.")
    better = [(level, name) for level, name in IMPROVEMENT_UNLOCKS if trust < level <= TRUST_MAX]
    if better:
        lines.append(f"Next improvement: {better[0][1]}, at {better[0][0]} trust.")
    else:
        lines.append("Trust brings no further improvement.")
    return lines


def _improvement(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, Number) and value.literal.isdigit() and int(value.literal) < len(IMPROVEMENTS):
        return IMPROVEMENTS[int(value.literal)]
    raise TraderError("m_UnlockedTraderImprovements holds what is neither a name nor one of the game's numbers")


def _open_lines(record: Dict[str, Any]) -> List[str]:
    unlocked = _names(_value(record, "m_UnlockedExchangeNames"), "m_UnlockedExchangeNames")
    improvements = _value(record, "m_UnlockedTraderImprovements")
    if improvements is not None and not isinstance(improvements, list):
        raise TraderError("m_UnlockedTraderImprovements is not a list")
    better = [_improvement(value) for value in improvements or []]
    talks = _records(_value(record, "m_UnlockedConversations"), "m_UnlockedConversations")
    had = _names(_value(record, "m_ConversationsHad"), "m_ConversationsHad")
    return [f"Types of exchange that are open from the start: {', '.join(OPEN_FROM_START)}.",
            f"Types of exchange that this save has opened: {', '.join(unlocked) if unlocked else 'none'}.",
            f"Improvements that this save has: {', '.join(better) if better else 'none'}.",
            f"Talks: {len(had)} had, {len(talks)} opened."]


def _trade_state(trade: Dict[str, Any]) -> str:
    """The line for the state of a trade. The game leaves the first of its states out."""
    value = _value(trade, "m_TradeState")
    if value is None:
        return f"  state: {TRADE_STATES[0]} (m_TradeState is left out, which means {TRADE_STATES[0]})"
    if isinstance(value, str) and value:
        return f"  state: {value} (m_TradeState {value})"
    if isinstance(value, Number) and value.literal.isdigit() and int(value.literal) < len(TRADE_STATES):
        return f"  state: {TRADE_STATES[int(value.literal)]} (m_TradeState {value.literal})"
    raise TraderError("m_TradeState is neither a name nor one of the game's numbers")


def _trade_lines(trade: Any) -> List[str]:
    if trade is None:
        return ["No trade is under way."]
    if not isinstance(trade, dict):
        raise TraderError("m_ActiveTrade is not a record")
    states = _records(_value(trade, "m_ExchangeStates"), "m_ExchangeStates")
    scene = _value(trade, "m_ExchangeBoxScene")
    if isinstance(scene, str) and scene:
        region = SCENE_TO_REGION.get(scene)
        where = f"the exchange box is in {region} ({scene})" if region else f"the exchange box is in {scene}"
    else:
        where = "the save names no scene for the exchange box"
    lines = [f"A trade is under way with {len(states)} exchange{'' if len(states) == 1 else 's'}: {where}.",
             _trade_state(trade)]
    for state in states:
        exchange = _value(state, "m_Exchange")
        if not isinstance(exchange, dict):
            raise TraderError("m_Exchange of the trade under way is not a record")
        lines.extend(exchange_lines(exchange))
        handed = _value(state, "m_ExchangedItems")
        if handed is not None and not isinstance(handed, list):
            raise TraderError("m_ExchangedItems of the trade under way is not a list")
        lines.append(f"    items in the exchange box for it: {len(handed or [])}")
    return lines


def report_lines(record: Dict[str, Any], save_name: str, talks: bool = False) -> List[str]:
    """Everything the record of the Trader holds, as lines to print."""
    lines = [f"The Trader in {save_name}. Limits and unlocks are those of the game v{TRADER_VERSION}."]
    lines.extend(format_table(("what", "value", "in the save"), _state_rows(record)))
    lines.extend(_trust_lines(_whole(record, "m_CurrentTrust") or 0))
    lines.extend(_open_lines(record))
    offers = _records(_value(record, "m_AvailableExchangesThisAurora"), "m_AvailableExchangesThisAurora")
    lines.append(f"Offers in this aurora: {len(offers) if offers else 'none'}")
    for offer in offers:
        lines.extend(exchange_lines(offer))
    requests = _records(_value(record, "m_SpecialRequests"), "m_SpecialRequests")
    lines.append(f"Special requests: {len(requests) if requests else 'none'}")
    for request in requests:
        lines.extend(exchange_lines(request))
    for key in ("m_SpecialRequestHeaderLocID", "m_SpecialRequestDescriptionLocID"):
        text = _value(record, key)
        if isinstance(text, str) and text:
            lines.append(f"  {key} {text}")
    trade = _value(record, "m_ActiveTrade")
    lines.extend(_trade_lines(trade))
    if offers or requests or trade is not None:
        lines.append(f"The Trader takes an item at {MIN_CONDITION_PERCENT}% condition or better.")
    if talks:
        had = _names(_value(record, "m_ConversationsHad"), "m_ConversationsHad")
        lines.append(f"Talks had: {len(had) if had else 'none'}")
        lines.extend(f"  {name}" for name in had)
        opened = _records(_value(record, "m_UnlockedConversations"), "m_UnlockedConversations")
        lines.append(f"Talks opened: {len(opened) if opened else 'none'}")
        for talk in opened:
            name = _value(talk, "m_ConversationName")
            level = _whole(talk, "m_TrustThreshold")
            title = name if isinstance(name, str) and name else "(no name)"
            lines.append(f"  {title}" if level is None else f"  {title}, from {level} trust")
    return lines


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    report = commands.add_parser("report", help="list what a save holds for the Trader")
    report.add_argument("save", type=Path, metavar="SAVE", help="a save file of the game, which is only read")
    report.add_argument("--talks", action="store_true", help="also name the talks that were had and opened")
    args = parser.parse_args(argv)
    try:
        data = args.save.read_bytes()
    except OSError as error:
        print(f"Could not read {args.save}: {error.strerror or error}", file=sys.stderr)
        return 2
    try:
        lines = report_lines(trader_record(decode_save(data)), args.save.name, args.talks)
    except (SaveFormatError, TraderError) as error:
        print(f"Refused: {args.save}: {error}", file=sys.stderr)
        return 1
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
