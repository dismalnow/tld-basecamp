"""Check the game's pad tables, both layout listings and the command line."""

from __future__ import annotations

import contextlib
import io
import unittest
from pathlib import Path
from typing import Dict, Iterator, List, Sequence, Tuple
from unittest import mock

import tld_pad_data as data
from tld_keys import ACTIONS

HEADINGS: Dict[str, str] = {
    "xbox": "Pad: Xbox One Controller, on the map for a standard gamepad.",
    "xbox360": "Pad: Xbox 360 Controller, on the map for a standard gamepad.",
    "gamepad": "Pad: a standard gamepad, with the names of the game's input library.",
    "dualshock4": "Pad: Sony DualShock 4, on its own map.",
    "dualsense": "Pad: Sony DualSense, on its own map.",
    "joycons": "Pad: Joy-Con (Dual), on its own map.",
    "switch": "Pad: Nintendo Switch Console, on its own map.",
    "procontroller": "Pad: Pro Controller, on its own map.",
}
VERSION_LINE: str = "The game's own layout for a pad, game v2.61."
LAST_LINE: str = (
    "A settings file holds no map for a pad. This is what a pad does when it reaches the game without "
    "a layout of Steam.")
MISSING_ACTIONS: str = (
    "22 known actions have no control on this pad: Mouse_Horizontal, Mouse_Vertical, Compass, "
    "QuickSelectSlot1, QuickSelectSlot2, QuickSelectSlot3, QuickSelectSlot4, Up, Down, Left, Right, "
    "SafeCrackLeft, SafeCrackRight, Clothing, FirstAid, QuickSave, QuickLoad, Interact_ScrollDown, "
    "Interact_ScrollUp, Crafting, Cooking, TrainStatus")

XBOX: List[str] = [
    VERSION_LINE,
    "Pad: Xbox One Controller, on the map for a standard gamepad.",
    "Control            | Actions",
    "Left Stick X       | Move_Horizontal, Menu_Primary_MoveHorizontal",
    "Left Stick Y       | Move_Vertical, Menu_Primary_MoveVertical, Scroll",
    "Right Stick X      | Camera_Horizontal",
    "Right Stick Y      | Camera_Vertical",
    "A                  | Continue, Interact, Inventory_Equip, PickUp, SaveJournal, "
    "FlyModeAcceptPlacement, Struggle_Tap",
    "B                  | PutBack, Escape, Holster, FlyModeCancelPlacement",
    "X                  | Reload, Delete, BuyNow, FlyModeToggleCoords, Equip, Inventory_Examine, "
    "ShowStatsScreen, Overwrite, FeedFire_TakeTorch, ResetAllTimeStats, Options_Confirm, Carry, "
    "HarvestCharcoal, Map_World, Menu_HinterlandMailingList",
    "Y                  | Inventory_Drop, ShowAccountPicker, Inventory, FlyModeLockOrientation, "
    "Rename, Menu_ToolSelect, Quarter, OpenMap",
    "Left Shoulder      | FlyModeMoveDown, OpenRadial, Inventory_FilterLeft, RotateCounterClockwise",
    "Left Trigger       | FlyModeMoveSlow, AltFire, Container_SelectLeftTable, TabLeft",
    "Right Shoulder     | Sprint, Inventory_FilterRight, FlyModeMoveUp, RotateClockwise",
    "Right Trigger      | Fire, FlyModeMoveFast, Container_SelectRightTable, TabRight",
    "View               | PauseMenu",
    "Menu               | ActionsPanel, Journal",
    "Left Stick Button  | FlyModeToggleEnabled1, Inventory_Sort, AutoWalk",
    "Right Stick Button | FlyModeToggleEnabled2, Crouch, Inventory_AddToSatchel, "
    "Menu_SkyboundInsiders, SafehouseCustomize",
    "D-Pad Up           | LightSource, Menu_Secondary_MoveUp",
    "D-Pad Right        | Weapon, Menu_Secondary_MoveRight",
    "D-Pad Down         | Decoy, Menu_Secondary_MoveDown",
    "D-Pad Left         | StartFire, Menu_Secondary_MoveLeft",
    "Without an action: Guide",
    MISSING_ACTIONS,
    LAST_LINE,
]

DUALSHOCK4: List[str] = [
    VERSION_LINE,
    "Pad: Sony DualShock 4, on its own map.",
    "Control         | Actions",
    "Left Stick X    | Move_Horizontal, Menu_Primary_MoveHorizontal",
    "Left Stick Y    | Move_Vertical, Menu_Primary_MoveVertical, Scroll",
    "Right Stick X   | Camera_Horizontal",
    "Right Stick Y   | Camera_Vertical",
    "Cross           | Continue, Interact, Inventory_Equip, PickUp, SaveJournal, "
    "FlyModeAcceptPlacement, Struggle_Tap",
    "Circle          | PutBack, FlyModeCancelPlacement, Holster, Escape",
    "Square          | Reload, Delete, FlyModeToggleCoords, BuyNow, Equip, Inventory_Examine, "
    "ShowStatsScreen, Overwrite, FeedFire_TakeTorch, ResetAllTimeStats, Options_Confirm, Carry, "
    "HarvestCharcoal, Map_World, Menu_HinterlandMailingList",
    "Triangle        | Inventory, Inventory_Drop, ShowAccountPicker, Rename, Menu_ToolSelect, "
    "FlyModeLockOrientation, Quarter, OpenMap",
    "L1              | FlyModeMoveDown, OpenRadial, Inventory_FilterLeft, RotateCounterClockwise",
    "L2              | AltFire, FlyModeMoveSlow, Container_SelectLeftTable, TabLeft",
    "R1              | Sprint, Inventory_FilterRight, FlyModeMoveUp, RotateClockwise",
    "R2              | Fire, FlyModeMoveFast, Container_SelectRightTable, TabRight",
    "Options         | PauseMenu",
    "Touchpad Button | ActionsPanel, Journal",
    "L3              | FlyModeToggleEnabled1, Inventory_Sort, AutoWalk",
    "R3              | FlyModeToggleEnabled2, Crouch, Inventory_AddToSatchel, Menu_SkyboundInsiders, "
    "SafehouseCustomize",
    "D-Pad Up        | Menu_Secondary_MoveUp, LightSource",
    "D-Pad Right     | Menu_Secondary_MoveRight, Weapon",
    "D-Pad Down      | Menu_Secondary_MoveDown, Decoy",
    "D-Pad Left      | Menu_Secondary_MoveLeft, StartFire",
    "Without an action: Share, PS Button",
    MISSING_ACTIONS,
    LAST_LINE,
]


def reference_map(pad: str) -> Tuple[Dict[int, str], Tuple[data.Binding, ...]]:
    map_name = "gamepad" if pad in data.GAMEPAD_NAMES else pad
    controls = data.PAD_CONTROLS[map_name]
    names = data.GAMEPAD_NAMES[pad][1] if pad in data.GAMEPAD_NAMES else dict(controls)
    return {number: names[number] for number, _ in controls if number in names}, data.PAD_BINDINGS[map_name]


def cells(lines: Sequence[str]) -> List[Tuple[str, ...]]:
    return [tuple(cell.strip() for cell in line.split("|")) for line in lines]


@contextlib.contextmanager
def invented_maps(bindings: Tuple[data.Binding, ...]) -> Iterator[None]:
    controls = ((7, "Rim"), (3, "Lever"), (9, "Eye"))
    with contextlib.ExitStack() as changes:
        changes.enter_context(mock.patch.dict(ACTIONS, {40: "Rest", 5: "Turn", 12: "Pick"}, clear=True))
        changes.enter_context(mock.patch.dict(data.PAD_TITLES, {"gamepad": "Gamepad", "trial": "Trial Pad"},
                                              clear=True))
        changes.enter_context(mock.patch.dict(data.PAD_CONTROLS, {"gamepad": controls, "trial": controls},
                                              clear=True))
        changes.enter_context(mock.patch.dict(data.PAD_BINDINGS, {"gamepad": bindings, "trial": bindings},
                                              clear=True))
        pads = {"pocket": ("Pocket Pad", {3: "Tap", 7: "Dial"})}
        changes.enter_context(mock.patch.dict(data.GAMEPAD_NAMES, pads, clear=True))
        yield


class PadDataTests(unittest.TestCase):
    def test_table_references_and_public_pad_choices(self) -> None:
        self.assertRegex(data.PAD_VERSION, r"^\d+(?:\.\d+)+ \d+$")
        self.assertEqual(data.PAD_CONTROLS.keys(), data.PAD_TITLES.keys())
        self.assertEqual(data.PAD_BINDINGS.keys(), data.PAD_TITLES.keys())
        for pad, controls in data.PAD_CONTROLS.items():
            with self.subTest(pad=pad):
                numbers = {number for number, _ in controls}
                self.assertEqual(len(numbers), len(controls))
                self.assertEqual(len({name for _, name in controls}), len(controls))
                bindings = data.PAD_BINDINGS[pad]
                self.assertEqual(len(set(bindings)), len(bindings))
                for number, action in bindings:
                    self.assertIn(number, numbers)
                    self.assertIn(action, ACTIONS)
        for pad, (_, names) in data.GAMEPAD_NAMES.items():
            with self.subTest(pad=pad):
                self.assertEqual(set(names) - dict(data.PAD_CONTROLS["gamepad"]).keys(), set())

        import tld_pad
        self.assertEqual(tld_pad.PADS, (*data.GAMEPAD_NAMES, *data.PAD_TITLES))
        self.assertEqual(tld_pad.PADS, tuple(HEADINGS))
        self.assertEqual(tld_pad.DEFAULT_PAD, "xbox")


class LayoutTests(unittest.TestCase):
    def setUp(self) -> None:
        import tld_pad
        self.tool = tld_pad

    def command(self, *args: str) -> Tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = self.tool.main(args)
        return code, out.getvalue(), err.getvalue()

    def test_default_xbox_and_dualshock4_match_the_complete_listings(self) -> None:
        self.assertEqual(self.tool.layout_lines(), XBOX)
        for args, expected in ((("layout",), XBOX), (("layout", "xbox"), XBOX),
                               (("layout", "dualshock4"), DUALSHOCK4)):
            with self.subTest(args=args):
                self.assertEqual(self.command(*args), (0, "\n".join(expected) + "\n", ""))

    def test_every_control_view_against_the_map(self) -> None:
        for pad, heading in HEADINGS.items():
            with self.subTest(pad=pad):
                names, bindings = reference_map(pad)
                lines = self.tool.layout_lines(pad)
                self.assertEqual(lines[:2], [VERSION_LINE, heading])
                self.assertEqual(cells(lines[2:3]), [("Control", "Actions")])
                rows: List[Tuple[str, str]] = []
                unused: List[str] = []
                for number, name in names.items():
                    actions = [ACTIONS[a] for c, a in bindings if c == number]
                    if actions:
                        rows.append((name, ", ".join(actions)))
                    else:
                        unused.append(name)
                self.assertEqual(cells(lines[3:3 + len(rows)]), rows)
                available = {a for c, a in bindings if c in names}
                missing = [ACTIONS[a] for a in sorted(ACTIONS.keys() - available)]
                count = len(missing)
                wording = "known action has" if count == 1 else "known actions have"
                summary = (f"{count} {wording} no control on this pad: " + ", ".join(missing)
                           if missing else "Every known action has a control on this pad.")
                self.assertEqual(lines[3 + len(rows):], [
                    "Without an action: " + ", ".join(unused) if unused else "Every control has an action.",
                    summary, LAST_LINE])

    def test_xbox360_uses_its_own_button_names_and_gamepad_names_unused_controls(self) -> None:
        expected = "\n".join(XBOX).replace(HEADINGS["xbox"], HEADINGS["xbox360"])
        expected = expected.replace("\nView ", "\nBack ").replace("\nMenu  ", "\nStart ")
        self.assertEqual("\n".join(self.tool.layout_lines("xbox360")), expected)
        self.assertIn("Without an action: Action Bottom Row 3, Action Top Row 3, Center 3",
                      self.tool.layout_lines("gamepad"))

    def test_every_action_view_against_the_map(self) -> None:
        for pad, heading in HEADINGS.items():
            with self.subTest(pad=pad):
                names, bindings = reference_map(pad)
                lines = self.tool.layout_lines(pad, by_action=True)
                self.assertEqual(lines[:2], [VERSION_LINE, heading])
                self.assertEqual(cells(lines[2:3]), [("Action", "ID", "Control")])
                expected = [(ACTIONS[action], str(action), ", ".join(
                    names[c] for c, a in bindings if a == action and c in names)) for action in sorted(ACTIONS)]
                self.assertEqual(cells(lines[3:-1]), expected)
                self.assertEqual(lines[-1], LAST_LINE)
                self.assertTrue(all(line == line.rstrip() for line in lines))
                self.assertEqual(self.command("layout", pad, "--by-action"), (0, "\n".join(lines) + "\n", ""))

    def test_several_controls_on_one_action_keep_binding_order_in_both_views(self) -> None:
        with invented_maps(((3, 12), (7, 5), (9, 40), (7, 12))):
            prefix = [VERSION_LINE, "Pad: Trial Pad, on its own map."]
            self.assertEqual(self.tool.layout_lines("trial"), prefix + [
                "Control | Actions", "Rim     | Turn, Pick", "Lever   | Pick", "Eye     | Rest",
                "Every control has an action.", "Every known action has a control on this pad.", LAST_LINE])
            self.assertEqual(self.tool.layout_lines("trial", True), prefix + [
                "Action | ID | Control", "Turn   | 5  | Rim", "Pick   | 12 | Lever, Rim",
                "Rest   | 40 | Eye", LAST_LINE])

    def test_one_hidden_binding_leaves_one_action_without_a_control(self) -> None:
        with invented_maps(((3, 12), (7, 5), (9, 40))):
            prefix = [VERSION_LINE, "Pad: Pocket Pad, on the map for a standard gamepad."]
            tail = ["1 binding of the map is on a control that this pad does not have.", LAST_LINE]
            self.assertEqual(self.tool.layout_lines("pocket"), prefix + [
                "Control | Actions", "Dial    | Turn", "Tap     | Pick", "Every control has an action.",
                "1 known action has no control on this pad: Rest"] + tail)
            self.assertEqual(self.tool.layout_lines("pocket", True), prefix + [
                "Action | ID | Control", "Turn   | 5  | Dial", "Pick   | 12 | Tap", "Rest   | 40 |"] + tail)

    def test_three_hidden_bindings_keep_actions_available_on_other_controls(self) -> None:
        with invented_maps(((9, 12), (7, 5), (3, 40), (9, 5), (9, 40), (3, 12))):
            lines = self.tool.layout_lines("pocket")
            tail = ["3 bindings of the map are on controls that this pad does not have.", LAST_LINE]
            self.assertEqual(lines[3:], ["Dial    | Turn", "Tap     | Rest, Pick",
                                         "Every control has an action.",
                                         "Every known action has a control on this pad."] + tail)
            self.assertEqual(self.tool.layout_lines("pocket", True)[3:], [
                "Turn   | 5  | Dial", "Pick   | 12 | Tap", "Rest   | 40 | Tap"] + tail)

    def test_argparse_requires_a_command_and_offers_only_the_loaded_choices(self) -> None:
        with invented_maps(()):
            self.assertEqual(self.tool.PADS, tuple(HEADINGS))
            for args in ([], ["layout", "pocket"], ["layout", "unlisted"]):
                with self.subTest(args=args):
                    out, err = io.StringIO(), io.StringIO()
                    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                            self.assertRaises(SystemExit) as stopped:
                        self.tool.main(args)
                    self.assertEqual(stopped.exception.code, 2)
                    self.assertEqual(out.getvalue(), "")
                    self.assertIn("usage:", err.getvalue())
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as stopped:
            self.tool.main(["layout", "--help"])
        self.assertEqual(stopped.exception.code, 0)
        for pad in HEADINGS:
            self.assertIn(pad, out.getvalue())

    def test_main_opens_no_file_in_either_view(self) -> None:
        with contextlib.ExitStack() as changes:
            functions = ("builtins.open", "io.open", "os.open")
            watched = [changes.enter_context(mock.patch(name)) for name in functions]
            watched.append(changes.enter_context(mock.patch.object(Path, "read_bytes")))
            for args in (("layout",), ("layout", "dualshock4", "--by-action")):
                code, out, err = self.command(*args)
                self.assertEqual((code, err), (0, ""))
                self.assertTrue(out.startswith(VERSION_LINE + "\n"))
            for opened in watched:
                opened.assert_not_called()


if __name__ == "__main__":
    unittest.main()
