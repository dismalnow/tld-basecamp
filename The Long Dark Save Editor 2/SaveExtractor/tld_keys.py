"""The names behind the numbers in the key maps of a survival settings file."""

from typing import Dict, FrozenSet

# The actions, the key codes and the modifiers are the numbers and names in the game's own code, v2.60.
# TrainStatus is the one action that v2.61 added.
# The numbers of the mouse elements were read in settings files that the game wrote, from the actions bound
# to them. Mouse Button 3, Mouse Button 4 and Mouse Button 5 are the names on the game's key screen for
# 5, 6 and 7. The names for 0 to 4 are plain descriptions.

ACTIONS: Dict[int, str] = {
    0: "Move_Horizontal", 1: "Move_Vertical", 2: "Mouse_Horizontal", 3: "Mouse_Vertical",
    4: "Camera_Horizontal", 5: "Camera_Vertical", 6: "Interact", 7: "Sprint", 8: "Compass",
    9: "Crouch", 10: "Reload", 11: "Equip", 12: "PickUp", 13: "PutBack", 14: "Holster",
    15: "ActionsPanel", 16: "Inventory", 17: "PauseMenu", 18: "Escape", 19: "Continue",
    20: "StartFire", 21: "LightSource", 22: "Decoy", 23: "Weapon", 24: "Menu_ToolSelect",
    25: "BuyNow", 26: "Menu_Primary_MoveHorizontal", 27: "Menu_Primary_MoveVertical",
    30: "Inventory_Drop", 31: "Inventory_FilterLeft", 32: "Inventory_FilterRight",
    33: "Inventory_Equip", 34: "Inventory_Examine", 35: "Inventory_Sort",
    36: "Container_SelectLeftTable", 37: "Container_SelectRightTable", 38: "Options_Confirm",
    39: "Struggle_Tap", 40: "FeedFire_TakeTorch", 41: "QuickSelectSlot1", 42: "QuickSelectSlot2",
    43: "QuickSelectSlot3", 44: "QuickSelectSlot4", 45: "Fire", 46: "AltFire", 47: "FlyModeMoveSlow",
    48: "FlyModeMoveFast", 49: "FlyModeLockOrientation", 52: "Up", 54: "Down", 55: "Left",
    56: "Right", 58: "FlyModeMoveUp", 59: "FlyModeMoveDown", 60: "FlyModeAcceptPlacement",
    61: "FlyModeCancelPlacement", 62: "FlyModeToggleEnabled1", 63: "FlyModeToggleEnabled2",
    64: "FlyModeToggleCoords", 65: "SafeCrackLeft", 66: "SafeCrackRight", 67: "ShowAccountPicker",
    68: "ShowStatsScreen", 69: "ResetAllTimeStats", 73: "Menu_Secondary_MoveLeft",
    74: "Menu_Secondary_MoveDown", 75: "Menu_Secondary_MoveUp", 76: "Menu_Secondary_MoveRight",
    77: "OpenRadial", 78: "Rename", 79: "Delete", 80: "Overwrite", 81: "SaveJournal", 82: "Clothing",
    83: "Journal", 84: "FirstAid", 85: "Inventory_AddToSatchel", 86: "Carry", 87: "HarvestCharcoal",
    88: "Quarter", 89: "Map_World", 90: "OpenMap", 91: "TabLeft", 92: "TabRight", 93: "QuickSave",
    94: "QuickLoad", 95: "Menu_HinterlandMailingList", 96: "Menu_SkyboundInsiders", 97: "Scroll",
    98: "Interact_ScrollDown", 99: "Interact_ScrollUp", 100: "AutoWalk", 102: "RotateClockwise",
    103: "RotateCounterClockwise", 105: "Crafting", 106: "Cooking", 107: "SafehouseCustomize",
    108: "TrainStatus",
}

KEY_CODES: Dict[int, str] = {
    0: "None", 8: "Backspace", 9: "Tab", 12: "Clear", 13: "Return", 19: "Pause", 27: "Escape",
    32: "Space", 33: "Exclaim", 34: "DoubleQuote", 35: "Hash", 36: "Dollar", 38: "Ampersand",
    39: "Quote", 40: "LeftParen", 41: "RightParen", 42: "Asterisk", 43: "Plus", 44: "Comma",
    45: "Minus", 46: "Period", 47: "Slash", 48: "Alpha0", 49: "Alpha1", 50: "Alpha2", 51: "Alpha3",
    52: "Alpha4", 53: "Alpha5", 54: "Alpha6", 55: "Alpha7", 56: "Alpha8", 57: "Alpha9", 58: "Colon",
    59: "Semicolon", 60: "Less", 61: "Equals", 62: "Greater", 63: "Question", 64: "At",
    91: "LeftBracket", 92: "Backslash", 93: "RightBracket", 94: "Caret", 95: "Underscore",
    96: "BackQuote", 97: "A", 98: "B", 99: "C", 100: "D", 101: "E", 102: "F", 103: "G", 104: "H",
    105: "I", 106: "J", 107: "K", 108: "L", 109: "M", 110: "N", 111: "O", 112: "P", 113: "Q",
    114: "R", 115: "S", 116: "T", 117: "U", 118: "V", 119: "W", 120: "X", 121: "Y", 122: "Z",
    127: "Delete", 256: "Keypad0", 257: "Keypad1", 258: "Keypad2", 259: "Keypad3", 260: "Keypad4",
    261: "Keypad5", 262: "Keypad6", 263: "Keypad7", 264: "Keypad8", 265: "Keypad9",
    266: "KeypadPeriod", 267: "KeypadDivide", 268: "KeypadMultiply", 269: "KeypadMinus",
    270: "KeypadPlus", 271: "KeypadEnter", 272: "KeypadEquals", 273: "UpArrow", 274: "DownArrow",
    275: "RightArrow", 276: "LeftArrow", 277: "Insert", 278: "Home", 279: "End", 280: "PageUp",
    281: "PageDown", 282: "F1", 283: "F2", 284: "F3", 285: "F4", 286: "F5", 287: "F6", 288: "F7",
    289: "F8", 290: "F9", 291: "F10", 292: "F11", 293: "F12", 294: "F13", 295: "F14", 296: "F15",
    300: "Numlock", 301: "CapsLock", 302: "ScrollLock", 303: "RightShift", 304: "LeftShift",
    305: "RightControl", 306: "LeftControl", 307: "RightAlt", 308: "LeftAlt", 309: "RightCommand",
    310: "LeftCommand", 311: "LeftWindows", 312: "RightWindows", 313: "AltGr", 315: "Help",
    316: "Print", 317: "SysReq", 318: "Break", 319: "Menu",
}

MOUSE_ELEMENTS: Dict[int, str] = {
    0: "Mouse Horizontal", 1: "Mouse Vertical", 2: "Mouse Wheel", 3: "Left Mouse Button",
    4: "Right Mouse Button", 5: "Mouse Button 3", 6: "Mouse Button 4", 7: "Mouse Button 5",
}

MODIFIERS: Dict[int, str] = {
    0: "None", 1: "Control", 2: "Alt", 3: "Shift", 4: "Command",
}

# The game reads these keys in its own code, v2.61, by their key codes: each takes one kind of
# screenshot. No key map of a settings file holds them. The labels are the game's own text, and its key
# screen shows the three with a lock.
FIXED_KEYS: Dict[str, str] = {
    "F8": "Debug Screenshot", "F9": "Screenshot", "F10": "High Resolution Screenshot (HUD Disabled)",
}

# The element number follows the order of the game's key list, with Space through Escape in the
# order observed in keyboard maps. The game wrote the pairs in CONFIRMED_KEYS by itself: they stand
# in settings that no edit had touched, or, for T, in the binding that v2.61 added for its new action.
_ELEMENT_ORDER = (
    "A B C D E F G H I J K L M N O P Q R S T U V W X Y Z Alpha0 Alpha1 Alpha2 Alpha3 Alpha4 Alpha5 "
    "Alpha6 Alpha7 Alpha8 Alpha9 Keypad0 Keypad1 Keypad2 Keypad3 Keypad4 Keypad5 Keypad6 Keypad7 Keypad8 "
    "Keypad9 KeypadPeriod KeypadDivide KeypadMultiply KeypadMinus KeypadPlus KeypadEnter KeypadEquals "
    "Space Backspace Tab Clear Return Pause Escape Exclaim DoubleQuote Hash Dollar Ampersand Quote LeftParen "
    "RightParen Asterisk Plus Comma Minus Period Slash Colon Semicolon Less Equals Greater Question At "
    "LeftBracket Backslash RightBracket Caret Underscore BackQuote Delete UpArrow DownArrow RightArrow "
    "LeftArrow Insert Home End PageUp PageDown F1 F2 F3 F4 F5 F6 F7 F8 F9 F10 F11 F12 F13 F14 F15 "
    "Numlock CapsLock ScrollLock RightShift LeftShift RightControl LeftControl RightAlt LeftAlt RightCommand "
    "LeftCommand LeftWindows RightWindows AltGr Help Print SysReq Break Menu"
)
ELEMENT_IDS: Dict[str, int] = {name: i for i, name in enumerate(_ELEMENT_ORDER.split(), 1)}
CONFIRMED_KEYS: FrozenSet[str] = frozenset((
    "A C D E F G I J K M Q S T W X Y Z Alpha1 Alpha2 Alpha3 Alpha4 Space Tab Return Escape UpArrow "
    "DownArrow RightArrow LeftArrow F5 F6 LeftShift LeftControl LeftAlt"
).split())
# An edit wrote the pairs in TESTED_KEYS. The game then showed each key on its key screen, the key did
# its action, and the game wrote the same pair back. The test does not tell whether the game would
# have written the same element number by itself.
TESTED_KEYS: FrozenSet[str] = frozenset(("R", "LeftBracket", "Keypad5"))
