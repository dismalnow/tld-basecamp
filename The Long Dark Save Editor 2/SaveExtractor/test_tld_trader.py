"""Check the Trader report with invented records, exchanges and saves."""

from __future__ import annotations

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from typing import Any, Dict, List, Optional, Tuple

import tld_example_save as example
import tld_save_codec as codec
import tld_trader as trader
import tld_trader_data as data
from tld_save_codec import DecodedSave, NestedJson, Number
from tld_taxonomy import TAXONOMY_LOOKUP

SALT: str = "b8437071e8471e04a94d16849995a081"
DOWN: str = "a19980035a051384f947e8ea44731387"
HIDES: str = "d4cbecc3ac5fef14bb982e380ee992da"
MEAT: str = "473132e5ce883ab4eb72fb53594b7190"
WATER: str = "ee84a2e67c4c34f139368b6c21b44216"
OPEN: str = ("Types of exchange that are open from the start: Ammo, Blueprints, Books, ClothingOther, "
             "CookingOil, Flour, Food1, Lights, Recipes, RevolverAmmoBox, RifleAmmoBox, Salt.")
LIMITS: str = "The game keeps the trust between -100 and 500."
FIELDS: Tuple[Tuple[str, str], ...] = (
    ("trust", "m_CurrentTrust"), ("highest trust so far", "m_HighestTrust"),
    ("canceled trades", "m_NumCancelledTrades"), ("contacts in this aurora", "m_ContactsThisAurora"),
    ("last aurora that was counted", "m_LastAuroraNum"),
    ("time stamp of the last finished trade", "m_TimeLastTradeComplete"),
)


FLAG: str = "m_HasInterruptedPlayerPassingTime"


def switch_row(label: str, field: str, value: Optional[bool]) -> Tuple[str, str, str]:
    return (label, "yes" if value else "no",
            f"{field} is left out, which means no" if value is None else f"{field} {str(value).lower()}")


def state_table(enabled: Optional[bool], *numbers: Optional[str],
                interrupted: Optional[bool] = None) -> List[str]:
    rows = [("what", "value", "in the save"), switch_row("switched on", "m_SystemEnabled", enabled)]
    for (label, field), value in zip(FIELDS, numbers):
        rows.append((label, value or "0", f"{field} {value}" if value is not None
                     else f"{field} is left out, which means 0"))
    rows.append(switch_row("has interrupted the passing of time", FLAG, interrupted))
    return [f"{label:<37} | {value:<5} | {source}" for label, value, source in rows]


def command(*args: str) -> Tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = trader.main(args)
    return code, out.getvalue(), err.getvalue()


class RecordTests(unittest.TestCase):
    def test_record_and_refusals(self) -> None:
        record = {"m_SystemEnabled": True}
        save = DecodedSave({"m_Dict": {"global": {"m_TraderSerialized": record}}})
        self.assertIs(trader.trader_record(save), record)
        for entries, reason in (
            ({}, "the save has no entry global, and that is where the game keeps the Trader"),
            ({"global": {}}, "the entry global holds no m_TraderSerialized, so this save has no record of "
             "the Trader"),
            ({"global": {"m_TraderSerialized": []}}, "m_TraderSerialized in the entry global is not a record"),
            ({"global": {"m_TraderSerialized": "{}"}},
             "m_TraderSerialized in the entry global is not a record"),
            ({"global": {"m_TraderSerialized": NestedJson({})}}, "m_TraderSerialized in the entry global is a "
             "text that holds a document. The game keeps a record there"),
            ({"global": []}, "the entry global is not a record, so the Trader cannot be read from it"),
        ):
            with self.subTest(reason=reason):
                with self.assertRaises(trader.TraderError) as caught:
                    trader.trader_record(DecodedSave({"m_Dict": entries}))
                self.assertEqual(str(caught.exception), reason)

    def test_table_distinguishes_a_stored_zero_false_and_missing_fields(self) -> None:
        for enabled in (True, False, None):
            with self.subTest(enabled=enabled):
                record = {} if enabled is None else {"m_SystemEnabled": enabled}
                self.assertEqual(trader.report_lines(record, "slot")[1:10], state_table(enabled, *([None] * 6)))
        values = ("-12", "0", "2", "5", "7", "8.250")
        held = {key: Number(value) for (_, key), value in zip(FIELDS, values)}
        self.assertEqual(trader.report_lines(held, "slot")[1:10], state_table(None, *values))
        for interrupted in (True, False):
            with self.subTest(interrupted=interrupted):
                self.assertEqual(trader.report_lines({FLAG: interrupted}, "slot")[1:10],
                                 state_table(None, *([None] * 6), interrupted=interrupted))

    def test_a_null_is_refused_where_the_game_leaves_a_field_out(self) -> None:
        for record, key in (
            ({"m_CurrentTrust": None}, "m_CurrentTrust"), ({"m_SystemEnabled": None}, "m_SystemEnabled"),
            ({FLAG: None}, FLAG), ({"m_TimeLastTradeComplete": None}, "m_TimeLastTradeComplete"),
            ({"m_ConversationsHad": None}, "m_ConversationsHad"), ({"m_ActiveTrade": None}, "m_ActiveTrade"),
            ({"m_SpecialRequests": [{"m_TradeExchangeName": None}]}, "m_TradeExchangeName"),
            ({"m_ActiveTrade": {"m_TradeState": None}}, "m_TradeState"),
        ):
            reason = f"^{key} is null. The game leaves a field out and writes no null$"
            with self.subTest(key=key), self.assertRaisesRegex(trader.TraderError, reason):
                trader.report_lines(record, "slot")
        with self.assertRaisesRegex(trader.TraderError, "^m_ExchangeItemType is null"):
            trader.wanted_text({"m_ExchangeItemType": None})

    def test_malformed_table_values_name_the_field(self) -> None:
        for _, key in FIELDS[:-1]:
            reason = f"^{key} is not a whole number$"
            with self.subTest(key=key), self.assertRaisesRegex(trader.TraderError, reason):
                trader.report_lines({key: Number("2.5")}, "slot")
        with self.assertRaisesRegex(trader.TraderError, "^m_SystemEnabled is neither true nor false$"):
            trader.report_lines({"m_SystemEnabled": Number("1")}, "slot")
        with self.assertRaisesRegex(trader.TraderError, "^m_TimeLastTradeComplete is not a number$"):
            trader.report_lines({"m_TimeLastTradeComplete": "soon"}, "slot")
        with self.assertRaisesRegex(trader.TraderError, f"^{FLAG} is neither true nor false$"):
            trader.report_lines({FLAG: "yes"}, "slot")

    def test_next_exchange_and_improvement_at_and_between_thresholds(self) -> None:
        for trust, exchange, improvement in (
            (-10, ("Food2", 50), ("MoreRareExchanges", 250)),
            (0, ("Food2", 50), ("MoreRareExchanges", 250)),
            (50, ("ClothingLegs", 100), ("MoreRareExchanges", 250)),
            (125, ("Food3", 150), ("MoreRareExchanges", 250)),
            (250, ("Tools", 300), ("CheaperPrice", 350)),
            (350, ("Medicine", 400), ("MoreRareExchanges", 450)),
            (450, ("Weapons", 500), None), (500, None, None),
        ):
            with self.subTest(trust=trust):
                lines = trader.report_lines({"m_CurrentTrust": Number(str(trust))}, "slot")
                self.assertEqual(lines[10:13], [
                    LIMITS, "Next type of exchange: %s, at %s trust." % exchange if exchange
                    else "Trust opens no further type of exchange.",
                    "Next improvement: %s, at %s trust." % improvement if improvement
                    else "Trust brings no further improvement.",
                ])

    def test_a_number_above_the_most_trust_is_never_named_as_next(self) -> None:
        above = data.TRUST_MAX + 1
        with mock.patch.object(trader, "IMPROVEMENT_UNLOCKS", ((above, "CheaperPrice"),)), \
                mock.patch.object(trader, "EXCHANGE_UNLOCKS", ((above, "Weapons"),)):
            lines = trader.report_lines({"m_CurrentTrust": Number(str(data.TRUST_MAX))}, "slot")
        self.assertEqual(lines[11:13], ["Trust opens no further type of exchange.",
                                        "Trust brings no further improvement."])

    def test_types_that_open_at_the_same_number_are_named_together(self) -> None:
        with mock.patch.object(trader, "EXCHANGE_UNLOCKS", ((10, "Second"), (10, "First"), (20, "Third"))):
            lines = trader.report_lines({}, "slot")
        self.assertEqual(lines[11], "Next type of exchange: First, Second, at 10 trust.")

    def test_stored_unlocks_and_talks_are_independent_of_trust(self) -> None:
        record = {"m_UnlockedExchangeNames": ["Food3", "Tools"],
                  "m_UnlockedTraderImprovements": ["CheaperPrice", Number("0")],
                  "m_UnlockedConversations": [{}, {"m_ConversationName": "Talk",
                                                   "m_TrustThreshold": Number("0")}],
                  "m_ConversationsHad": ["Intro"]}
        lines = trader.report_lines(record, "slot", talks=True)
        self.assertEqual(lines[13:17], [OPEN, "Types of exchange that this save has opened: Food3, Tools.",
                                        "Improvements that this save has: CheaperPrice, MoreRareExchanges.",
                                        "Talks: 1 had, 2 opened."])
        self.assertEqual(lines[-5:], ["Talks had: 1", "  Intro", "Talks opened: 2", "  (no name)",
                                      "  Talk, from 0 trust"])
        for key in record:
            with self.subTest(key=key), self.assertRaisesRegex(trader.TraderError, key):
                trader.report_lines({key: "one"}, "slot")
        with self.assertRaisesRegex(trader.TraderError, "m_UnlockedTraderImprovements"):
            trader.report_lines({"m_UnlockedTraderImprovements": [Number("2")]}, "slot")
        by_number = trader.report_lines({"m_UnlockedTraderImprovements": [Number("1")]}, "slot")
        self.assertEqual(by_number[15], "Improvements that this save has: CheaperPrice.")


class ExchangeTests(unittest.TestCase):
    def test_goods_lookup(self) -> None:
        for identifier, expected in (
            (SALT, "Salt (GEAR_SaltBag)"), (HIDES, 'the category "Any Cured Hides"'),
            (WATER, "potable water"), ("z", "goods that this tool does not know (z)"),
            ("", "(nothing named)"), (None, "(nothing named)"),
        ):
            with self.subTest(identifier=identifier):
                self.assertEqual(trader.goods_name(identifier), expected)

    def test_four_prices_use_only_their_own_goods_quantities_and_handed_in_fields(self) -> None:
        base = {"m_GearItemData": DOWN, "m_ItemCategory": MEAT, "m_PowderType": "", "m_LiquidType": WATER,
                "m_Amount": Number("6"), "m_Weight": Number("-1294967296"),
                "m_LiquidVolume": Number("1000000000"),
                "m_ExchangedAmount": Number("2"), "m_ExchangedWeight": Number("750000000"),
                "m_ExchangedLiquidVolume": Number("125000000")}
        for fields, expected in (
            ({}, "6 x Ptarmigan Down (GEAR_PtarmiganFeathers), 2 handed in"),
            ({"m_ExchangeItemType": "CategoryWeight", "m_Weight": Number("3000000000"), "IsWeight": True},
             '3 kg from the category "Any Raw Animal or Raw Fish meat", 0.75 kg handed in'),
            ({"m_ExchangeItemType": "Liquid"}, "1 L of potable water, 0.125 L handed in"),
            ({"m_ExchangeItemType": "CategoryAmount", "m_ItemCategory": HIDES,
              "m_Weight": Number("705032704"), "m_Amount": Number("4")},
             '4 from the category "Any Cured Hides", 2 handed in'),
        ):
            with self.subTest(expected=expected):
                self.assertEqual(trader.wanted_text({**base, **fields}), expected)

    def test_item_type_by_number_and_a_type_without_words(self) -> None:
        self.assertEqual(trader.wanted_text({"m_ExchangeItemType": Number("5"), "m_LiquidType": WATER}),
                         "0 L of potable water")
        self.assertEqual(trader.wanted_text({"m_ExchangeItemType": "BurnDays", "m_Amount": Number("3")}),
                         "BurnDays, which this tool does not put into words (m_Amount 3)")
        for value in ([], True, Number("10"), Number("-1")):
            with self.subTest(value=value), self.assertRaisesRegex(trader.TraderError, "neither a name nor"):
                trader.wanted_text({"m_ExchangeItemType": value})

    def test_exchange_with_optional_name_and_prices(self) -> None:
        self.assertEqual(trader.exchange_lines({}), [
            "  (no name): 0 x (nothing named), at most 0 in one trade", "    price:         (nothing)"])
        price = {"m_GearItemData": DOWN, "m_Amount": Number("4")}
        exchange = {"m_TradeExchangeName": "Salt", "m_GainedItem": SALT, "m_GainedItemAmount": Number("1"),
                    "m_MaxExchangeInSingleTrade": Number("3"), "m_ExchangeItems": [price],
                    "m_CheapExchangeItems": [{**price, "m_Amount": Number("2")}]}
        self.assertEqual(trader.exchange_lines(exchange), [
            "  Salt: 1 x Salt (GEAR_SaltBag), at most 3 in one trade",
            "    price:         4 x Ptarmigan Down (GEAR_PtarmiganFeathers)",
            "    cheaper price: 2 x Ptarmigan Down (GEAR_PtarmiganFeathers)"])
        exchange["m_CheapExchangeItems"] = []
        self.assertEqual(len(trader.exchange_lines(exchange)), 2)

    def test_trade_scenes_exchanges_and_box_counts(self) -> None:
        state = {"m_Exchange": {}, "m_ExchangedItems": [{"item": "first"}, {"item": "second"}]}
        for scene, where in (("CoastalRegion", "the exchange box is in Coastal Highway (CoastalRegion)"),
                             ("QuietBay", "the exchange box is in QuietBay"),
                             ("", "the save names no scene for the exchange box")):
            with self.subTest(scene=scene):
                trade: Dict[str, Any] = {"m_ExchangeStates": [state, {"m_Exchange": {}}]}
                if scene:
                    trade["m_ExchangeBoxScene"] = scene
                lines = trader.report_lines({"m_ActiveTrade": trade}, "slot")
                self.assertIn(f"A trade is under way with 2 exchanges: {where}.", lines)
                self.assertEqual([line for line in lines if "items in the exchange box" in line],
                                 ["    items in the exchange box for it: 2",
                                  "    items in the exchange box for it: 0"])
        for stored, shown in ((None, "Open (m_TradeState is left out, which means Open)"),
                              ("Closed", "Closed (m_TradeState Closed)"),
                              (Number("2"), "Completed (m_TradeState 2)")):
            with self.subTest(stored=stored):
                trade = {} if stored is None else {"m_TradeState": stored}
                lines = trader.report_lines({"m_ActiveTrade": trade}, "slot")
                at = lines.index("A trade is under way with 0 exchanges: the save names no scene for the "
                                 "exchange box.")
                self.assertEqual(lines[at + 1], f"  state: {shown}")
        self.assertEqual(trader.report_lines({"m_ActiveTrade": {}}, "slot")[-1],
                         "The Trader takes an item at 50% condition or better.")
        self.assertEqual(trader.report_lines({}, "slot")[-1], "No trade is under way.")
        for stored in (Number("3"), Number("-1"), True, "", []):
            with self.subTest(stored=stored), self.assertRaisesRegex(trader.TraderError, "^m_TradeState is "):
                trader.report_lines({"m_ActiveTrade": {"m_TradeState": stored}}, "slot")
        for trade, field in (([], "m_ActiveTrade"), ({"m_ExchangeStates": [{}]}, "m_Exchange"),
                             ({"m_ExchangeStates": [{"m_Exchange": {}, "m_ExchangedItems": {}}]},
                              "m_ExchangedItems")):
            with self.subTest(field=field), self.assertRaisesRegex(trader.TraderError, field):
                trader.report_lines({"m_ActiveTrade": trade}, "slot")

    def test_special_request_and_its_text_fields(self) -> None:
        record = {"m_SpecialRequests": [{"m_TradeExchangeName": "Salt"}],
                  "m_SpecialRequestHeaderLocID": "Header", "m_SpecialRequestDescriptionLocID": "Description"}
        lines = trader.report_lines(record, "slot")
        self.assertEqual(lines[18:], [
            "Special requests: 1", "  Salt: 0 x (nothing named), at most 0 in one trade",
            "    price:         (nothing)", "  m_SpecialRequestHeaderLocID Header",
            "  m_SpecialRequestDescriptionLocID Description", "No trade is under way.",
            "The Trader takes an item at 50% condition or better."])


class CompleteReportTests(unittest.TestCase):
    def test_report_before_first_contact(self) -> None:
        record = {"m_SystemEnabled": True, "m_UnlockedExchangeNames": [], "m_UnlockedConversations": [],
                  "m_ConversationsHad": [], "m_UnlockedTraderImprovements": [],
                  "m_AvailableExchangesThisAurora": [], "m_SpecialRequests": []}
        expected = ["The Trader in fresh. Limits and unlocks are those of the game v2.61 191146.",
                    *state_table(True, *([None] * 6)), LIMITS, "Next type of exchange: Food2, at 50 trust.",
                    "Next improvement: MoreRareExchanges, at 250 trust.", OPEN,
                    "Types of exchange that this save has opened: none.",
                    "Improvements that this save has: none.",
                    "Talks: 0 had, 0 opened.", "Offers in this aurora: none", "Special requests: none",
                    "No trade is under way."]
        self.assertEqual(trader.report_lines(record, "fresh"), expected)
        self.assertEqual(trader.report_lines(record, "fresh", True),
                         expected + ["Talks had: none", "Talks opened: none"])

    def test_full_example_with_and_without_talks(self) -> None:
        record = trader.trader_record(codec.decode_save(example.example_saves()["sandbox2"]))
        salt = "  Salt: 1 x Salt (GEAR_SaltBag), at most 3 in one trade"
        meat = 'kg from the category "Any Raw Animal or Raw Fish meat"'
        hides = 'from the category "Any Cured Hides"'
        down = "x Ptarmigan Down (GEAR_PtarmiganFeathers)"
        salt_price = f"    price:         3 {meat}, 1 L of potable water"
        expected = [
            "The Trader in sandbox2. Limits and unlocks are those of the game v2.61 191146.",
            *state_table(True, "64", "70", "1", "1", "4", "96.5", interrupted=True), LIMITS,
            "Next type of exchange: ClothingLegs, at 100 trust.",
            "Next improvement: MoreRareExchanges, at 250 trust.", OPEN,
            "Types of exchange that this save has opened: Food2.", "Improvements that this save has: none.",
            "Talks: 2 had, 3 opened.", "Offers in this aurora: 3", salt, salt_price,
            f"    cheaper price: 2 {meat}, 0.5 L of potable water",
            "  RifleAmmoBox: 1 x Rifle Ammunition (GEAR_RifleAmmoBox), at most 10 in one trade",
            f"    price:         4 {hides}, 4.5 L of potable water, 6 {down}",
            f"    cheaper price: 2 {hides}, 3 L of potable water, 4 {down}",
            "  ClothingOther: 1 x Work Boots (GEAR_WorkBoots), at most 1 in one trade",
            "    price:         1 L of kerosene, 2 x Replacement Fuse (GEAR_Fuse)",
            "    cheaper price: 0.5 L of kerosene, 1 x Replacement Fuse (GEAR_Fuse)",
            "Special requests: none", "A trade is under way with 1 exchange: the exchange box is in "
            "Coastal Highway (CoastalRegion).", "  state: Open (m_TradeState is left out, which means Open)",
            salt, salt_price, "    items in the exchange box for it: 0",
            "The Trader takes an item at 50% condition or better.",
        ]
        self.assertEqual(trader.report_lines(record, "sandbox2"), expected)
        self.assertEqual(trader.report_lines(record, "sandbox2", True), expected + [
            "Talks had: 2", "  Trader_MenuFlow_TraderIntro", "  Trader_MenuFlow_WhoAreYou", "Talks opened: 3",
            "  Trader_MenuFlow_WhoAreYou", "  Trader_Conversation_Neutral_Where",
            "  Trader_RequestMission_Help, from 100 trust"])

    def test_command_output_exit_codes_and_refusals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "slot")
            code, out, err = command("report", str(path))
            self.assertEqual((code, out), (2, ""))
            self.assertTrue(err.startswith(f"Could not read {path}: "), err)
            for contents, reason in (
                (codec.lzf_compress(b"{}"),
                 "decoded, but there is no m_Dict entry table, so this is not a TLD save"),
                (codec.encode_save(DecodedSave({"m_Dict": {"global": {}}})),
                 "the entry global holds no m_TraderSerialized, so this save has no record of the Trader"),
            ):
                path.write_bytes(contents)
                self.assertEqual(command("report", str(path)), (1, "", f"Refused: {path}: {reason}\n"))
            record = {"m_SystemEnabled": True}
            contents = codec.encode_save(DecodedSave({"m_Dict": {"global": {"m_TraderSerialized": record}}}))
            path.write_bytes(contents)
            for flags in ([], ["--talks"]):
                expected = "\n".join(trader.report_lines(record, "slot", bool(flags))) + "\n"
                self.assertEqual(command("report", str(path), *flags), (0, expected, ""))
            self.assertEqual(path.read_bytes(), contents)


class TableTests(unittest.TestCase):
    def test_goods_keys_kinds_and_prefabs(self) -> None:
        for key, (kind, name) in data.GOODS.items():
            with self.subTest(key=key):
                self.assertRegex(key, r"^[0-9a-f]{32}$")
                self.assertIn(kind, ("gear", "category", "liquid"))
                if kind == "gear":
                    self.assertIn(name, TAXONOMY_LOOKUP)

    def test_limits_unlock_order_and_improvement_names(self) -> None:
        self.assertLess(data.TRUST_MIN, 0)
        self.assertLess(data.TRUST_MIN, data.TRUST_MAX)
        for table in (data.EXCHANGE_UNLOCKS, data.IMPROVEMENT_UNLOCKS):
            levels = [level for level, _ in table]
            self.assertEqual(levels, sorted(levels))
        for _, name in data.IMPROVEMENT_UNLOCKS:
            self.assertIn(name, data.IMPROVEMENTS)
        self.assertEqual(data.TRADE_STATES[0], "Open")
        self.assertEqual(len(set(data.TRADE_STATES)), len(data.TRADE_STATES))


@unittest.skipUnless(os.environ.get("TLD_SAVE_DIR"),
                     "set TLD_SAVE_DIR to a folder of real saves to run this")
class RealSaveTests(unittest.TestCase):
    def test_the_report_reads_the_record_of_every_real_save(self) -> None:
        """Only reads. A save without a record of the Trader is passed over."""
        folder = Path(os.environ["TLD_SAVE_DIR"])
        saves = codec.find_saves(folder)
        self.assertTrue(saves, f"no save files found in {folder}")
        for path in saves:
            with self.subTest(save=path.name):
                original = path.read_bytes()
                try:
                    record = trader.trader_record(codec.decode_save(original))
                except trader.TraderError:
                    continue
                report = "\n".join(trader.report_lines(record, path.name, talks=True))
                self.assertNotIn("goods that this tool does not know", report)
                self.assertNotIn("which this tool does not put into words", report)
                self.assertEqual(path.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
