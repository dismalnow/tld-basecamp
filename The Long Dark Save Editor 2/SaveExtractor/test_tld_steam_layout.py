"""Check the two listings of a Steam layout with invented KeyValues and controller bindings."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from typing import Iterator, List, Sequence, Tuple
from unittest import mock

import tld_steam_layout as steam

NamedBlock = Tuple[str, steam.Block]


def preset(name: str, *sources: Tuple[str, str]) -> NamedBlock:
    return "preset", [("name", name), ("group_source_bindings", list(sources))]


def group(number: str, mode: str, *contents: NamedBlock) -> NamedBlock:
    return "group", [("id", number), ("mode", mode), *contents]


def control(name: str, *presses: Tuple[str, Sequence[str]]) -> NamedBlock:
    activators: steam.Block = []
    for kind, bindings in presses:
        activators.append((kind, [("bindings", [("binding", text) for text in bindings])]))
    return name, [("activators", activators)]


def cells(lines: Sequence[str]) -> List[Tuple[str, ...]]:
    """The cells in each table row, without the padding between columns."""
    return [tuple(cell.strip() for cell in line.split("|")) for line in lines if "|" in line]


def run_main(*arguments: str) -> Tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = steam.main(arguments)
    return code, out.getvalue(), err.getvalue()


class KeyValuesTests(unittest.TestCase):
    def test_order_repeated_keys_nested_blocks_comments_and_windows_lines(self) -> None:
        text = ('// "skip" { this }\r\n"mark"\t"first"\r\n"box" {\r\n'
                '\t"mark" "two\r\nlines" // }\r\n\t"inner" {"mark" "// kept"}\r\n'
                '\t"mark" ""\r\n}\r\n"mark" "last"\r\n')
        self.assertEqual(steam.parse_keyvalues(text), [
            ("mark", "first"),
            ("box", [("mark", "two\r\nlines"), ("inner", [("mark", "// kept")]), ("mark", "")]),
            ("mark", "last"),
        ])

    def test_known_escapes_are_read_and_an_unknown_escape_is_kept(self) -> None:
        text = r'"say\"" "quote=\" slash=\\ line=\n tab=\t keep=\q"'
        self.assertEqual(steam.parse_keyvalues(text), [('say"', 'quote=" slash=\\ line=\n tab=\t keep=\\q')])

    def test_empty_text(self) -> None:
        self.assertEqual(steam.parse_keyvalues(""), [])

    def test_parser_refusals_name_the_problem_and_the_line_when_known(self) -> None:
        for text, reason in (
            ('// comment\r\n"a" "two\r\nlines"\r\nbare',
             "line 4: a text in double quotes or a brace was expected, and 'bare' is there"),
            ('"a" "b"\n{', "line 2: a block opens without a name"),
            ('"box" {\n"loose"\n}', "line 3: the entry 'loose' has no value"),
            ('"box" {}\r\n}', "line 2: a block closes that was never opened"),
            ('"box" { "last"', "the last entry, 'last', has no value"),
            ('"box" { "inner" {}', "the file ends inside a block: a closing brace is missing"),
        ):
            with self.subTest(text=text):
                with self.assertRaises(steam.LayoutError) as caught:
                    steam.parse_keyvalues(text)
                self.assertEqual(str(caught.exception), reason)


class ReadLayoutTests(unittest.TestCase):
    def test_byte_order_mark_and_mixed_case_mapping_name(self) -> None:
        for prefix in (b"", b"\xef\xbb\xbf"):
            with self.subTest(prefix=prefix):
                self.assertEqual(steam.read_layout(prefix + b'"Controller_Mappings" {"title" "Cabin"}'),
                                 [("title", "Cabin")])

    def test_refuses_bad_bytes_empty_file_and_another_kind_of_file(self) -> None:
        for data, reason in (
            (b'\n\xff', "it is not text in UTF-8 (invalid start byte at byte 1)"),
            (b"", "the file is empty"),
            (b'"shelf" {}', "it is not a controller layout: its first entry is 'shelf', "
                            "and a layout begins with 'controller_mappings'"),
        ):
            with self.subTest(data=data):
                with self.assertRaises(steam.LayoutError) as caught:
                    steam.read_layout(data)
                self.assertEqual(str(caught.exception), reason)


class ListingTests(unittest.TestCase):
    def test_layout_title_and_controller(self) -> None:
        languages: NamedBlock = ("LOCALIZATION", [
            ("french", [("Heading", "Autre")]), ("English", [("hEADING", "Cabin lights")])])
        for fields, title, pad in (
            ([("title", "Cabin"), ("controller_type", "Controller_Neptune")],
             "Cabin", "Steam Deck (Controller_Neptune)"),
            ([("title", "#Heading"), ("controller_type", "Dial_Pad")], "Cabin lights", "Dial_Pad"),
            ([("title", "#Unlisted")], "#Unlisted", "no controller named"),
            ([], "(no title)", "no controller named"),
        ):
            with self.subTest(title=title):
                lines = steam.layout_lines([*fields, languages, preset("Porch")])
                self.assertEqual(lines[:2], [f"Steam layout: {title}", f"For: {pad}"])

    def test_set_heading_uses_the_english_title_only_when_it_differs(self) -> None:
        mappings: steam.Block = [
            ("actions", [("bOw", [("title", "#One")]), ("STERN", [("title", "#Two")]), ("Deck", [])]),
            ("localization", [("english", [("one", "Bow"), ("two", "Aft controls")])]),
            preset("Bow"), preset("Stern"), preset("Deck"), preset("Rail"),
        ]
        headings = [line for line in steam.layout_lines(mappings) if line.startswith("Set ")]
        self.assertEqual(headings, ["Set Bow", "Set Stern, shown as Aft controls", "Set Deck", "Set Rail"])

    def test_control_names_bare_sources_triggers_and_unknown_names(self) -> None:
        press = ("Full_Press", ["key_press K"])
        mappings: steam.Block = [
            group("1", "switches", ("inputs", [control("LEFT_BUMPER", press)])),
            group("2", "four_buttons", ("inputs", [control("button_A", press)])),
            group("3", "trigger", ("inputs", [control("CLICK", press), control("edge", press)])),
            group("4", "dpad", ("inputs", [control("dpad_NORTH", press)])),
            group("5", "dial", ("inputs", [control("ExtraRim", press)])),
            preset("Cabin", ("1", "switch active"), ("2", "button_diamond active"),
                   ("3", "right_trigger active"), ("4", "left_trackpad active"), ("5", "rudder active")),
        ]
        self.assertEqual(cells(steam.layout_lines(mappings)), [
            ("Control", "Does"), ("Left bumper", "key K"), ("A", "key K"),
            ("Right trigger: full pull", "key K"), ("Right trigger: soft pull", "key K"),
            ("Left trackpad: up", "key K"), ("rudder: ExtraRim", "key K"),
        ])

    def test_binding_words_and_the_label_after_a_comma(self) -> None:
        for binding, shown in (
            ("game_action Loft Fold, Paper, more", "Fold"),
            ("KEY_PRESS P, Paper, more", "key P"),
            ("xinput_button LEFT_SHOULDER, label", "pad LEFT_SHOULDER"),
            ("mouse_button LEFT, label", "mouse LEFT"),
            ("mouse_wheel SCROLL_UP, label", "wheel SCROLL_UP"),
            ("controller_action CHANGE_PRESET 3 0, label", "Steam CHANGE_PRESET 3 0"),
            ("mode_shift left_trackpad 4, label", "mode shift left_trackpad 4"),
            ("new_binding  Mixed Words", "new_binding  Mixed Words"),
        ):
            with self.subTest(binding=binding):
                button = control("button_b", ("FULL_PRESS", [binding]))
                mappings = [group("1", "four_buttons", ("inputs", [button])),
                            preset("Loft", ("1", "switch active"))]
                self.assertEqual(cells(steam.layout_lines(mappings)), [("Control", "Does"), ("B", shown)])

    def test_bindings_and_presses_keep_their_order_across_groups_on_one_control(self) -> None:
        first = control("button_a", ("fUlL_PrEsS", ["game_action Loft Fold", "key_press L"]),
                        ("Long_Press", ["game_action Loft Pin", "mouse_wheel DOWN"]))
        second = control("button_A", ("full_press", ["key_press Z"]))
        mappings: steam.Block = [
            group("8", "four_buttons", ("inputs", [first])), group("3", "switches", ("inputs", [second])),
            preset("Loft", ("8", "button_diamond active"), ("3", "switch active")),
        ]
        self.assertEqual(cells(steam.layout_lines(mappings)), [
            ("Control", "Does"), ("A", "Fold, key L, Pin (long press), wheel DOWN (long press), key Z")])

    def test_analog_action_and_whole_mode_both_keep_their_bound_inputs(self) -> None:
        click = control("click", ("Full_Press", ["key_press P"]))
        mappings: steam.Block = [
            group("1", "joystick_move", ("gameactions", [("Loft", "Drift")]), ("inputs", [click])),
            group("2", "flickstick", ("inputs", [click])),
            preset("Loft", ("1", "joystick active"), ("2", "right_joystick active")),
        ]
        self.assertEqual(cells(steam.layout_lines(mappings)), [
            ("Control", "Does"), ("Left stick", "Drift (analog)"), ("Left stick: click", "key P"),
            ("Right stick", "works as flickstick"), ("Right stick: click", "key P")])

    def test_only_active_groups_get_rows_and_mode_shifts_are_marked(self) -> None:
        button = control("touch", ("Full_Press", ["key_press P"]))
        mappings: steam.Block = [
            group("1", "buttons", ("inputs", [button])), group("2", "scrollwheel"),
            preset("Loft", ("2", "right_trackpad inactive"), ("2", "center_trackpad"),
                   ("1", "left_trackpad ACTIVE ModeShift")),
        ]
        self.assertEqual(steam.layout_lines(mappings)[3:-1], [
            "Control                           | Does", "Left trackpad: touch [mode shift] | key P"])

    def test_idle_parts_are_named_in_source_order_even_in_an_empty_set(self) -> None:
        mappings: steam.Block = [
            group("1", "buttons"), group("2", "trigger"), group("3", "flickstick"),
            preset("Quiet", ("2", "right_trigger active"), ("1", "gyro active")),
            preset("Busy", ("3", "joystick active"), ("1", "left_trackpad active")),
        ]
        self.assertEqual(steam.layout_lines(mappings)[2:-1], [
            "Set Quiet", "Nothing is bound in this set.", "Switched on with nothing bound: Right trigger, Gyro",
            "Set Busy", "Control    | Does", "Left stick | works as flickstick",
            "Switched on with nothing bound: Left trackpad",
        ])

    def test_by_action_keeps_the_order_of_the_file_and_joins_controls_in_order(self) -> None:
        buttons = [control("button_y", ("fUlL_pReSs", ["game_action Pier wAvE"])),
                   control("button_a", ("Long_Press", ["game_action Pier WAVE"]))]
        mappings: steam.Block = [
            ("actions", [("PIER", [
                ("Button", [("Wave", ""), ("Unused", "")]),
                ("StickPadGyro", [("Veer", []), ("Drift", [])]), ("AnalogTrigger", [("Dip", [])])])]),
            group("2", "joystick_move", ("gameactions", [("Pier", "vEER")])),
            group("1", "four_buttons", ("inputs", buttons)),
            preset("Pier", ("2", "joystick active"), ("1", "button_diamond active modeshift")),
        ]
        lines = steam.layout_lines(mappings, by_action=True)
        self.assertEqual(cells(lines), [
            ("Action", "Control"), ("Wave", "Y [mode shift], A [mode shift] (long press)"), ("Unused", ""),
            ("Veer", "Left stick"), ("Drift", ""), ("Dip", ""),
        ])
        self.assertIn("Unused |", lines)

    def test_by_action_names_a_preset_with_no_matching_set_and_refuses_a_layout_without_actions(self) -> None:
        mappings: steam.Block = [("actions", [("Loft", [])]), preset("Pier")]
        self.assertEqual(steam.layout_lines(mappings, by_action=True)[2:-1],
                         ["Set Pier", "This set names no actions of a game."])
        key = control("button_b", ("Full_Press", ["key_press K"]))
        keys_only = [group("1", "switches", ("inputs", [key])), preset("Loft", ("1", "switch active"))]
        with self.assertRaises(steam.LayoutError) as caught:
            steam.layout_lines(keys_only, by_action=True)
        self.assertIn("it names no actions of a game", str(caught.exception))
        self.assertIn("List it without --by-action", str(caught.exception))

    def test_set_filter_ignores_case_and_an_unknown_name_lists_the_choices(self) -> None:
        mappings = [preset("Stern"), preset("Bow")]
        self.assertEqual(steam.layout_lines(mappings, only_set="bOW")[2:-1],
                         ["Set Bow", "Nothing is bound in this set."])
        with self.assertRaises(steam.LayoutError) as caught:
            steam.layout_lines(mappings, only_set="Loft")
        self.assertEqual(str(caught.exception), "it has no set named 'Loft'. Its sets: Stern, Bow")

    def test_missing_group_and_layout_without_a_preset(self) -> None:
        with self.assertRaises(steam.LayoutError) as caught:
            steam.layout_lines([preset("Cabin", ("7", "switch active"))])
        self.assertEqual(str(caught.exception),
                         "a set names the group 7, and the file holds no group with that number")
        with self.assertRaises(steam.LayoutError) as caught:
            steam.layout_lines([("group_source_bindings", [])])
        self.assertEqual(str(caught.exception), "it holds no set. A layout in Steam's older form, which binds "
                         "its groups at the top of the file, is not listed")

    def test_both_views_end_with_the_note_about_the_chosen_layout(self) -> None:
        mappings: steam.Block = [("actions", [("Pier", [])]), preset("Pier")]
        for by_action in (False, True):
            with self.subTest(by_action=by_action):
                self.assertEqual(steam.layout_lines(mappings, by_action=by_action)[-1], steam.CLOSING)


class SharedGroupAndOddFileTests(unittest.TestCase):
    def test_the_layout_has_to_be_the_first_entry_and_a_block(self) -> None:
        for data, reason in (
            (b'"shelf" {} "controller_mappings" {}',
             "it is not a controller layout: its first entry is 'shelf', and a layout begins with "
             "'controller_mappings'"),
            (b'"controller_mappings" ""',
             "it is not a controller layout: its entry 'controller_mappings' holds a text, and a layout holds "
             "a block there"),
            (b"\xef\xbb\xbf\xff", "it is not text in UTF-8 (invalid start byte at byte 3)"),
        ):
            with self.subTest(data=data):
                with self.assertRaises(steam.LayoutError) as caught:
                    steam.read_layout(data)
                self.assertEqual(str(caught.exception), reason)

    def test_a_group_that_serves_two_sets_gives_each_set_its_own_analog_action(self) -> None:
        mappings: steam.Block = [
            ("actions", [("Day", [("StickPadGyro", [("Roll", [])])]),
                         ("Night", [("StickPadGyro", [("Yaw", [])])]),
                         ("Dusk", [("StickPadGyro", [("Roll", [])])])]),
            group("1", "joystick_move", ("gameactions", [("Day", "Roll"), ("NIGHT", "Yaw")])),
            preset("Day", ("1", "gyro active")), preset("Night", ("1", "gyro active")),
            preset("Dusk", ("1", "gyro active")),
        ]
        self.assertEqual(cells(steam.layout_lines(mappings)), [
            ("Control", "Does"), ("Gyro", "Roll (analog)"),
            ("Control", "Does"), ("Gyro", "Yaw (analog)"),
            ("Control", "Does"), ("Gyro", "Roll (analog, set Day), Yaw (analog, set NIGHT)"),
        ])
        self.assertEqual(cells(steam.layout_lines(mappings, by_action=True)), [
            ("Action", "Control"), ("Roll", "Gyro"), ("Action", "Control"), ("Yaw", "Gyro"),
            ("Action", "Control"), ("Roll", ""),
        ])

    def test_a_binding_that_names_another_set_is_marked_and_does_not_count_for_this_set(self) -> None:
        button = control("button_a", ("Full_Press", ["game_action Loft Go, Go, , "]),
                         ("Long_Press", ["game_action pier Go"]))
        mappings: steam.Block = [
            ("actions", [("Pier", [("Button", [("Go", "")])])]),
            group("1", "four_buttons", ("inputs", [button])), preset("Pier", ("1", "button_diamond active")),
        ]
        self.assertEqual(cells(steam.layout_lines(mappings)),
                         [("Control", "Does"), ("A", "Go (set Loft), Go (long press)")])
        self.assertEqual(cells(steam.layout_lines(mappings, by_action=True)),
                         [("Action", "Control"), ("Go", "A (long press)")])

    def test_an_idle_group_keeps_its_mark_and_an_unknown_part_keeps_its_spelling(self) -> None:
        mappings: steam.Block = [
            group("1", "dpad"), group("2", "flickstick"), group("3", "dpad"),
            preset("Pier", ("1", "gyro active"), ("2", "gyro active modeshift"), ("3", "Rim active modeshift"),
                   ("2", "Rim active")),
        ]
        lines = steam.layout_lines(mappings)
        self.assertEqual(cells(lines), [("Control", "Does"), ("Gyro [mode shift]", "works as flickstick"),
                                        ("Rim", "works as flickstick")])
        self.assertIn("Switched on with nothing bound: Gyro, Rim [mode shift]", lines)

    def test_keys_of_plain_entries_are_read_in_any_case(self) -> None:
        button = control("button_a", ("Full_Press", ["key_press K"]))
        mappings: steam.Block = [
            ("TITLE", "Cabin"), ("Controller_Type", "controller_ps4"),
            ("group", [("ID", "1"), ("Mode", "four_buttons"), ("inputs", [button])]),
            ("preset", [("NAME", "Pier"), ("group_source_bindings", [("1", "button_diamond active")])]),
        ]
        self.assertEqual(steam.layout_lines(mappings)[:5], [
            "Steam layout: Cabin", "For: DualShock 4 (controller_ps4)", "Set Pier",
            "Control | Does", "A       | key K"])

    def test_a_set_title_without_an_english_text_is_not_shown(self) -> None:
        mappings: steam.Block = [("actions", [("Pier", [("title", "#Set_Pier")])]), preset("Pier")]
        self.assertEqual(steam.layout_lines(mappings)[2], "Set Pier")

    def test_a_tab_after_the_word_of_a_binding_and_a_layout_with_nothing_to_list_by_action(self) -> None:
        key = control("button_b", ("Full_Press", ["key_press\tK, Label"]))
        mappings: steam.Block = [group("1", "switches", ("inputs", [key])),
                                 preset("Pier", ("1", "switch active"))]
        self.assertEqual(cells(steam.layout_lines(mappings)), [("Control", "Does"), ("B", "key K")])
        with self.assertRaises(steam.LayoutError) as caught:
            steam.layout_lines([preset("Pier")], by_action=True)
        self.assertEqual(str(caught.exception), "it names no actions of a game, so there is nothing to list by "
                                                "action. List it without --by-action")


class CommandTests(unittest.TestCase):
    def test_show_prints_the_selected_set_by_action(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "cabin.vdf")
            path.write_bytes(b'"controller_mappings" {"title" "Cabin" "actions" {"Loft" {"Button" {"Fold" ""}}}'
                             b'"preset" {"name" "Loft"} "preset" {"name" "Pier"}}')
            code, out, err = run_main("show", str(path), "--set", "LOFT", "--by-action")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, "Steam layout: Cabin\nFor: no controller named\nSet Loft\nAction | Control\n"
                         f"Fold   |\n{steam.CLOSING}\n")

    def test_missing_file_and_refused_contents_only_print_to_stderr(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "cabin.vdf")
            code, out, err = run_main("show", str(path))
            self.assertEqual((code, out), (2, ""))
            self.assertTrue(err.startswith(f"Could not read {path}: "), err)
            path.write_bytes(b"")
            self.assertEqual(run_main("show", str(path)), (1, "", f"Refused: {path}: the file is empty\n"))

    def test_argparse_requires_a_command_and_a_layout_file(self) -> None:
        for arguments, missing in (([], "command"), (["show"], "LAYOUT_FILE")):
            with self.subTest(arguments=arguments):
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                        self.assertRaises(SystemExit) as caught:
                    steam.main(arguments)
                self.assertEqual((caught.exception.code, out.getvalue()), (2, ""))
                self.assertIn("usage:", err.getvalue())
                self.assertIn(missing, err.getvalue())


def put_file(path: Path, data: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


class FindTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.choices = self.root / "steamapps" / "common" / "Steam Controller Configs"
        self.downloads = self.root / "steamapps" / "workshop" / "content" / "241100"

    def download(self, number: str, name: str, fields: bytes) -> Path:
        return put_file(self.downloads / number / name, b'"controller_mappings" {' + fields + b'}')

    def test_empty_folder_names_the_game_missing_locations_and_next_command(self) -> None:
        templates = Path("controller_base", "templates")
        expected = [
            f"Steam folder: {self.root}", "Game: 305620",
            f"No file under {self.choices.relative_to(self.root)} says which layout is chosen.",
            f"No layout under {self.downloads.relative_to(self.root)} names the game.",
            "List a layout with: show FILE. A chosen entry names a downloaded layout by its number "
            f"(workshop), or a template of Steam under {templates} (template).",
        ]
        self.assertEqual(steam.find_lines(self.root), expected)
        self.download("41", "71_legacy.bin", b'"url" "workshop://781"')
        self.assertEqual(steam.find_lines(self.root), expected)

    def test_find_lines_refuses_a_file_or_a_missing_folder(self) -> None:
        reason = "it is not a folder. Name the folder where Steam is installed, the one that holds steamapps"
        for path in (put_file(self.root / "notes", b""), self.root / "missing"):
            with self.subTest(name=path.name):
                with self.assertRaises(steam.LayoutError) as caught:
                    steam.find_lines(path)
                self.assertEqual(str(caught.exception), reason)

    def test_chosen_rows_follow_account_and_file_names(self) -> None:
        later = self.choices / "28" / "config"
        first = self.choices / "16" / "config"
        put_file(later / "configset_controller_ps5.vdf",
                 b'\xef\xbb\xbf"Controller_Config" {"305620" {"workshop" "84"}}')
        put_file(first / "configset_dial_Mini.vdf", b'"controller_config" {"781" {"workshop" "83"}}')
        put_file(first / "configset_controller_xboxone.vdf",
                 b'"controller_config" {"781" {"workshop" "82"} "305620" {"template" "ridge.vdf"}}')
        put_file(first / "configset_918.vdf", b'"controller_config" {}')
        for name in ("other.vdf", "configset_spare.txt", "configset_pad.vdf.bak"):
            put_file(first / name, b'"controller_config" {"305620" {"workshop" "81"}}')
        lines = steam.find_lines(self.root)
        self.assertIn("Which layout is chosen for the game, by the files of each account:", lines)
        self.assertEqual(cells(lines), [
            ("Account", "For", "Chosen"),
            ("16", "918", "none"),
            ("16", "Xbox One controller (controller_xboxone)", "template ridge.vdf"),
            ("16", "dial_Mini", "none"),
            ("28", "DualSense (controller_ps5)", "workshop 84"),
        ])
        self.assertEqual([line for line in lines if line.startswith("none:")], [
            "none: Steam then uses the default of the game for that controller. These files do not say "
            "which layout that is.",
        ])

    def test_unreadable_choices_have_a_reason_and_no_row(self) -> None:
        config = self.choices / "16" / "config"
        syntax = put_file(config / "configset_a.vdf", b"}")
        encoding = put_file(config / "configset_b.vdf", b"\xff")
        put_file(config / "configset_c.vdf", b'"controller_config" {"305620" {"workshop" "84"}}')
        lines = steam.find_lines(self.root)
        self.assertEqual(cells(lines), [("Account", "For", "Chosen"), ("16", "c", "workshop 84")])
        self.assertFalse(any(line.startswith("none:") for line in lines))
        unread = [line for line in lines if line.startswith("Could not be read:")]
        self.assertEqual(len(unread), 2)
        self.assertEqual(unread[0],
                         f"Could not be read: {syntax}: line 1: a block closes that was never opened")
        self.assertTrue(unread[1].startswith(f"Could not be read: {encoding}: "), unread[1])
        self.assertIn("0xff", unread[1])

    def test_only_the_requested_games_edited_layout_is_listed(self) -> None:
        config = self.choices / "16" / "config"
        for number, name in (("305620", "Cabin.vdf"), ("781", "Pier.vdf")):
            put_file(config / number / name, b'"controller_mappings" {"preset" {"name" "Deck"}}')
        for game, name in (("305620", "Cabin.vdf"), ("781", "Pier.vdf")):
            with self.subTest(game=game):
                edited = [line for line in steam.find_lines(self.root, game) if line.startswith("Edited")]
                self.assertEqual(edited, [f"Edited by the player for this game: {config / game / name}"])

    def test_downloaded_rows_match_by_url_or_all_three_sets_and_list_the_file_details(self) -> None:
        untitled = self.download("43", "73_legacy.bin", b'"url" "workshop://305620"')
        sets = self.download("42", "controller_configuration.vdf",
                             b'"actions" {"mENu" {} "InteractiveDISPLAY" {} "gamePLAY" {}} '
                             b'"title" "#Pier" "localization" {"french" {"Pier" "Quai"}} '
                             b'"controller_type" "Dial_Pad" "revision" "6"')
        url = self.download("41", "71_legacy.bin",
                            b'"URL" "workshop://305620/41" "TiTlE" "#Deck" "revision" "3" '
                            b'"controller_type" "Controller_Neptune" '
                            b'"Localization" {"french" {"deck" "Pont"} "English" {"deck" "Lookout"}}')
        self.download("44", "74_legacy.bin", b'"url" "workshop://781" "actions" {"Gameplay" {} "Menu" {}}')
        put_file(self.downloads / "45" / "75_legacy.bin", b'"other" {"url" "workshop://305620"}')
        lines = steam.find_lines(self.root)
        self.assertIn("Layouts of the game among the downloaded ones:", lines)
        self.assertEqual(cells(lines), [
            ("Number", "For", "Title", "Revision", "File"),
            ("41", "Steam Deck (Controller_Neptune)", "Lookout", "3", str(url)),
            ("42", "Dial_Pad", "#Pier", "6", str(sets)),
            ("43", "", "(no title)", "", str(untitled)),
        ])

    def test_a_game_number_does_not_match_a_longer_number_in_the_address(self) -> None:
        self.download("41", "71_legacy.bin", b'"url" "workshop://70/41"')
        own = self.download("42", "72_legacy.bin", b'"url" "workshop://7"')
        self.assertEqual(cells(steam.find_lines(self.root, "7"))[1:], [("42", "", "(no title)", "", str(own))])

    def test_download_folders_come_in_the_order_of_their_numbers(self) -> None:
        self.download("100", "71_legacy.bin", b'"url" "workshop://305620"')
        self.download("99", "72_legacy.bin", b'"url" "workshop://305620"')
        self.download("pier", "73_legacy.bin", b'"url" "workshop://305620"')
        self.assertEqual([row[0] for row in cells(steam.find_lines(self.root))[1:]], ["99", "100", "pier"])

    def test_a_game_has_to_be_named_by_a_number(self) -> None:
        for game in ("x", "", "..", "30 5620"):
            with self.subTest(game=game), self.assertRaises(steam.LayoutError) as caught:
                steam.find_lines(self.root, game)
            self.assertEqual(str(caught.exception), "the game has to be named by its number in Steam, and "
                             f"{game!r} is not a number. The Long Dark is 305620")

    def test_a_file_that_is_no_layout_is_not_an_edited_layout(self) -> None:
        folder = self.choices / "72" / "config" / "305620"
        put_file(folder / "note.txt", b"")
        own = put_file(folder / "controller_ps4.vdf", b'"controller_mappings" {}')
        lines = steam.find_lines(self.root)
        self.assertEqual([line for line in lines if line.startswith("Edited")],
                         [f"Edited by the player for this game: {own}"])

    def test_names_under_actions_that_hold_a_text_are_no_sets(self) -> None:
        self.download("43", "73_legacy.bin", b'"actions" {"Gameplay" "" "Menu" "" "InteractiveDisplay" ""}')
        self.assertIn(f"No layout under {self.downloads.relative_to(self.root)} names the game.",
                      steam.find_lines(self.root))

    def test_a_folder_that_cannot_be_listed_is_said_and_not_taken_for_empty(self) -> None:
        self.downloads.mkdir(parents=True)
        listing = Path.iterdir

        def refuse(folder: Path) -> Iterator[Path]:
            if folder == self.downloads:
                raise PermissionError(13, "Permission denied")
            return listing(folder)

        with mock.patch.object(Path, "iterdir", refuse):
            lines = steam.find_lines(self.root)
        self.assertNotIn(f"No layout under {self.downloads.relative_to(self.root)} names the game.", lines)
        self.assertEqual(lines[-3:-1], [
            f"Could not be read: {self.downloads}: Permission denied",
            "What could not be read is missing above, so a layout can be missing from these lists."])

    def test_find_command_refuses_a_nonfolder_on_stderr(self) -> None:
        path = put_file(self.root / "note", b"")
        reason = "it is not a folder. Name the folder where Steam is installed, the one that holds steamapps"
        self.assertEqual(run_main("find", str(path)), (1, "", f"Refused: {path}: {reason}\n"))

    def test_find_command_prints_find_lines_and_uses_the_requested_game(self) -> None:
        put_file(self.choices / "16" / "config" / "configset_918.vdf",
                 b'"controller_config" {"781" {"workshop" "82"}}')
        other = self.download("82", "92_legacy.bin", b'"url" "workshop://781/82" "title" "Pier"')
        self.download("83", "93_legacy.bin", b'"actions" {"Gameplay" {} "Menu" {} "InteractiveDisplay" {}}')
        expected = "\n".join(steam.find_lines(self.root)) + "\n"
        self.assertEqual(run_main("find", str(self.root)), (0, expected, ""))
        code, out, err = run_main("find", str(self.root), "--game", "781")
        self.assertEqual((code, err), (0, ""))
        lines = out.splitlines()
        self.assertEqual(lines[:2], [f"Steam folder: {self.root}", "Game: 781"])
        self.assertEqual(cells(lines), [
            ("Account", "For", "Chosen"), ("16", "918", "workshop 82"),
            ("Number", "For", "Title", "Revision", "File"), ("82", "", "Pier", "", str(other)),
        ])


if __name__ == "__main__":
    unittest.main()
