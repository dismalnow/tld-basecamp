"""The game's own maps for a pad: what each control of a pad does when no layout of Steam is in between."""

from typing import Dict, Tuple

# All of this is the game's own data, v2.61: its input manager holds one map for a standard gamepad and one
# each for five named pads. A control is (number, name), a stick axis, a trigger or a button, in the order
# of the game's data. A binding is (number of the control, number of the action), in that order too. The
# actions are those of ACTIONS in tld_keys.py. Every binding takes the whole range of its control, with no
# modifier. Whether the game reads a control as an axis or as a button is left out. The game's data for
# the five named pads also holds two entries each that name no action. They are left out too.
PAD_VERSION = "2.61 191146"

Control = Tuple[int, str]
Binding = Tuple[int, int]

PAD_TITLES: Dict[str, str] = {
    "gamepad": "Gamepad",
    "dualshock4": "Sony DualShock 4",
    "dualsense": "Sony DualSense",
    "joycons": "Joy-Con (Dual)",
    "switch": "Nintendo Switch Console",
    "procontroller": "Pro Controller",
}

PAD_CONTROLS: Dict[str, Tuple[Control, ...]] = {
    "gamepad": (
        (0, "Left Stick X"), (1, "Left Stick Y"), (2, "Right Stick X"), (3, "Right Stick Y"),
        (4, "Action Bottom Row 1"), (5, "Action Bottom Row 2"), (6, "Action Bottom Row 3"),
        (7, "Action Top Row 1"), (8, "Action Top Row 2"), (9, "Action Top Row 3"), (10, "Left Shoulder 1"),
        (11, "Left Shoulder 2"), (12, "Right Shoulder 1"), (13, "Right Shoulder 2"), (14, "Center 1"),
        (15, "Center 2"), (16, "Center 3"), (17, "Left Stick Button"), (18, "Right Stick Button"),
        (19, "D-Pad Up"), (20, "D-Pad Right"), (21, "D-Pad Down"), (22, "D-Pad Left"),
    ),
    "dualshock4": (
        (0, "Left Stick X"), (1, "Left Stick Y"), (2, "Right Stick X"), (3, "Right Stick Y"), (6, "Cross"),
        (7, "Circle"), (8, "Square"), (9, "Triangle"), (10, "L1"), (4, "L2"), (11, "R1"), (5, "R2"),
        (12, "Share"), (13, "Options"), (14, "PS Button"), (15, "Touchpad Button"), (16, "L3"), (17, "R3"),
        (18, "D-Pad Up"), (19, "D-Pad Right"), (20, "D-Pad Down"), (21, "D-Pad Left"),
    ),
    "dualsense": (
        (0, "Left Stick X"), (1, "Left Stick Y"), (2, "Right Stick X"), (3, "Right Stick Y"), (6, "Cross"),
        (7, "Circle"), (8, "Square"), (9, "Triangle"), (10, "L1"), (4, "L2"), (11, "R1"), (5, "R2"),
        (12, "Create"), (13, "Options"), (14, "PS Button"), (15, "Touchpad Button"), (24, "Mute"), (16, "L3"),
        (17, "R3"), (18, "D-Pad Up"), (19, "D-Pad Right"), (20, "D-Pad Down"), (21, "D-Pad Left"),
    ),
    "joycons": (
        (0, "Left Stick X"), (1, "Left Stick Y"), (2, "Right Stick X"), (3, "Right Stick Y"), (4, "B"),
        (5, "A"), (6, "Y"), (7, "X"), (8, "L"), (9, "R"), (10, "ZL"), (11, "ZR"), (12, "- Button"),
        (13, "+ Button"), (14, "Capture Button"), (15, "HOME"), (16, "Left Stick"), (17, "Right Stick"),
        (18, "Up Button"), (19, "Right Button"), (20, "Down Button"), (21, "Left Button"), (24, "Left SL"),
        (25, "Left SR"), (26, "Right SL"), (27, "Right SR"),
    ),
    "switch": (
        (0, "Left Stick X"), (1, "Left Stick Y"), (2, "Right Stick X"), (3, "Right Stick Y"), (4, "B"),
        (5, "A"), (6, "Y"), (7, "X"), (8, "L"), (9, "R"), (10, "ZL"), (11, "ZR"), (12, "- Button"),
        (13, "+ Button"), (14, "Capture Button"), (15, "HOME"), (16, "Left Stick"), (17, "Right Stick"),
        (18, "Up Button"), (19, "Right Button"), (20, "Down Button"), (21, "Left Button"),
    ),
    "procontroller": (
        (0, "Left Stick X"), (1, "Left Stick Y"), (2, "Right Stick X"), (3, "Right Stick Y"), (4, "B"),
        (5, "A"), (6, "Y"), (7, "X"), (8, "L"), (9, "R"), (10, "ZL"), (11, "ZR"), (12, "- Button"),
        (13, "+ Button"), (14, "Capture Button"), (15, "HOME"), (16, "Left Stick"), (17, "Right Stick"),
        (18, "+Control Pad Up"), (19, "+Control Pad Right"), (20, "+Control Pad Down"),
        (21, "+Control Pad Left"),
    ),
}

PAD_BINDINGS: Dict[str, Tuple[Binding, ...]] = {
    "gamepad": (
        (0, 0), (0, 26), (1, 1), (1, 27), (1, 97), (2, 4), (3, 5), (4, 19), (4, 6), (4, 33), (4, 12), (4, 81),
        (4, 60), (4, 39), (5, 13), (5, 18), (5, 14), (5, 61), (7, 10), (7, 79), (7, 25), (7, 64), (7, 11),
        (7, 34), (7, 68), (7, 80), (7, 40), (7, 69), (7, 38), (8, 30), (8, 67), (8, 16), (8, 49), (8, 78),
        (8, 24), (14, 17), (15, 15), (19, 21), (19, 75), (21, 22), (21, 74), (22, 20), (22, 73), (20, 23),
        (20, 76), (10, 59), (10, 77), (10, 31), (11, 47), (11, 46), (11, 36), (12, 7), (12, 32), (12, 58),
        (13, 45), (13, 48), (13, 37), (17, 62), (17, 35), (18, 63), (18, 9), (18, 85), (7, 86), (8, 88),
        (7, 87), (7, 89), (11, 91), (13, 92), (7, 95), (18, 96), (15, 83), (8, 90), (17, 100), (10, 103),
        (12, 102), (18, 107),
    ),
    "dualshock4": (
        (0, 0), (0, 26), (1, 1), (1, 27), (1, 97), (2, 4), (3, 5), (6, 19), (6, 6), (6, 33), (6, 12), (6, 81),
        (6, 60), (6, 39), (7, 13), (7, 61), (7, 14), (7, 18), (8, 10), (8, 79), (8, 64), (8, 25), (8, 11),
        (8, 34), (8, 68), (8, 80), (8, 40), (8, 69), (8, 38), (9, 16), (9, 30), (9, 67), (9, 78), (9, 24),
        (9, 49), (15, 15), (13, 17), (18, 75), (18, 21), (20, 74), (20, 22), (21, 73), (21, 20), (19, 76),
        (19, 23), (10, 59), (10, 77), (10, 31), (4, 46), (4, 47), (4, 36), (11, 7), (11, 32), (11, 58), (5, 45),
        (5, 48), (5, 37), (16, 62), (16, 35), (17, 63), (17, 9), (8, 86), (9, 88), (8, 87), (8, 89), (4, 91),
        (5, 92), (17, 85), (8, 95), (17, 96), (15, 83), (9, 90), (10, 103), (11, 102), (16, 100), (17, 107),
    ),
    "dualsense": (
        (0, 0), (0, 26), (1, 1), (1, 27), (1, 97), (2, 4), (3, 5), (6, 19), (6, 6), (6, 33), (6, 12), (6, 81),
        (6, 60), (6, 39), (7, 13), (7, 61), (7, 14), (7, 18), (8, 10), (8, 79), (8, 64), (8, 25), (8, 11),
        (8, 34), (8, 68), (8, 80), (8, 40), (8, 69), (8, 38), (8, 86), (8, 87), (8, 89), (8, 95), (9, 16),
        (9, 30), (9, 67), (9, 78), (9, 24), (9, 49), (9, 88), (9, 90), (10, 77), (10, 31), (10, 103), (10, 59),
        (4, 46), (4, 36), (4, 91), (4, 47), (11, 7), (11, 32), (11, 102), (11, 58), (5, 45), (5, 37), (5, 92),
        (5, 48), (13, 17), (15, 15), (15, 83), (16, 35), (16, 100), (16, 62), (17, 9), (17, 85), (17, 96),
        (17, 63), (17, 107), (18, 75), (18, 21), (19, 76), (19, 23), (20, 74), (20, 22), (21, 73), (21, 20),
    ),
    "joycons": (
        (0, 0), (0, 26), (1, 1), (1, 27), (1, 97), (2, 4), (3, 5), (5, 19), (5, 6), (5, 33), (5, 12), (5, 81),
        (5, 60), (5, 39), (4, 13), (4, 61), (4, 14), (4, 18), (6, 10), (6, 79), (6, 64), (6, 25), (6, 11),
        (6, 34), (6, 68), (6, 80), (6, 40), (6, 69), (6, 38), (7, 16), (7, 30), (7, 67), (7, 78), (7, 24),
        (7, 49), (13, 17), (12, 15), (18, 75), (18, 21), (20, 74), (20, 22), (21, 73), (21, 20), (19, 76),
        (19, 23), (8, 59), (8, 77), (8, 31), (10, 46), (10, 47), (10, 36), (9, 7), (9, 32), (9, 58), (11, 45),
        (11, 48), (11, 37), (16, 62), (16, 35), (17, 63), (17, 9), (6, 86), (7, 88), (6, 87), (6, 89), (10, 91),
        (11, 92), (17, 85), (6, 95), (17, 96), (12, 83), (7, 90), (8, 103), (9, 102), (16, 100),
    ),
    "switch": (
        (0, 0), (0, 26), (1, 1), (1, 27), (1, 97), (2, 4), (3, 5), (5, 19), (5, 6), (5, 33), (5, 12), (5, 81),
        (5, 60), (5, 39), (4, 13), (4, 61), (4, 14), (4, 18), (6, 10), (6, 79), (6, 64), (6, 25), (6, 11),
        (6, 34), (6, 68), (6, 80), (6, 40), (6, 69), (6, 38), (7, 16), (7, 30), (7, 67), (7, 78), (7, 24),
        (7, 49), (13, 17), (12, 15), (18, 75), (18, 21), (20, 74), (20, 22), (21, 73), (21, 20), (19, 76),
        (19, 23), (8, 59), (8, 77), (8, 31), (10, 46), (10, 47), (10, 36), (9, 7), (9, 32), (9, 58), (11, 45),
        (11, 48), (11, 37), (16, 62), (16, 35), (17, 63), (17, 9), (6, 86), (7, 88), (6, 87), (6, 89), (10, 91),
        (11, 92), (17, 85), (6, 95), (17, 96), (12, 83), (7, 90), (8, 103), (9, 102), (16, 100),
    ),
    "procontroller": (
        (0, 0), (0, 26), (1, 1), (1, 27), (1, 97), (2, 4), (3, 5), (5, 19), (5, 6), (5, 33), (5, 12), (5, 81),
        (5, 60), (5, 39), (4, 13), (4, 61), (4, 14), (4, 18), (6, 10), (6, 79), (6, 64), (6, 25), (6, 11),
        (6, 34), (6, 68), (6, 80), (6, 40), (6, 69), (6, 38), (7, 16), (7, 30), (7, 67), (7, 78), (7, 24),
        (7, 49), (13, 17), (12, 15), (18, 75), (18, 21), (20, 74), (20, 22), (21, 73), (21, 20), (19, 76),
        (19, 23), (8, 59), (8, 77), (8, 31), (10, 46), (10, 47), (10, 36), (9, 7), (9, 32), (9, 58), (11, 45),
        (11, 48), (11, 37), (16, 62), (16, 35), (17, 63), (17, 9), (6, 86), (7, 88), (6, 87), (6, 89), (10, 91),
        (11, 92), (17, 85), (6, 95), (17, 96), (12, 83), (7, 90), (8, 103), (9, 102), (16, 100),
    ),
}

# Many pads fit the map for a standard gamepad. The game's data names the controls of each of them.
# These are the names for two of them, by the number of the control in that map.
GAMEPAD_NAMES: Dict[str, Tuple[str, Dict[int, str]]] = {
    "xbox": ("Xbox One Controller", {
        0: "Left Stick X", 1: "Left Stick Y", 2: "Right Stick X", 3: "Right Stick Y", 4: "A", 5: "B", 7: "X",
        8: "Y", 10: "Left Shoulder", 11: "Left Trigger", 12: "Right Shoulder", 13: "Right Trigger", 14: "View",
        15: "Menu", 16: "Guide", 17: "Left Stick Button", 18: "Right Stick Button", 19: "D-Pad Up",
        20: "D-Pad Right", 21: "D-Pad Down", 22: "D-Pad Left",
    }),
    "xbox360": ("Xbox 360 Controller", {
        0: "Left Stick X", 1: "Left Stick Y", 2: "Right Stick X", 3: "Right Stick Y", 4: "A", 5: "B", 7: "X",
        8: "Y", 10: "Left Shoulder", 11: "Left Trigger", 12: "Right Shoulder", 13: "Right Trigger", 14: "Back",
        15: "Start", 16: "Guide", 17: "Left Stick Button", 18: "Right Stick Button", 19: "D-Pad Up",
        20: "D-Pad Right", 21: "D-Pad Down", 22: "D-Pad Left",
    }),
}
