r"""Write invented saves, a profile, settings, layouts and example game and Steam folders to try the tools on.

    python tld_example_save.py NEW_FOLDER

NEW_FOLDER must not exist yet, or it must be empty. The tool writes two survival saves,
sandbox1 and sandbox2, a survival profile, a settings file, a keypad layout, a Steam layout, a game folder
and a Steam folder.
README.md uses these files, so each example there can be run as it stands, without a save of your own.

Nothing in these files comes from a game that somebody played. The numbers are invented.
The items are records from the file of item records next to this tool, which hold an item as
it was and nothing that belongs to a save. No game wrote these files and no game has loaded
them. They are for the tools in this folder.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple
from xml.etree import ElementTree as ET

import tld_save_codec as codec
import tld_save_edit as edit
from tld_feats import PROFILE_FEATS
from tld_save_codec import DecodedSave, JsonValue, NestedJson, Number
from tld_save_edit import EditError

BUILD = "189457"        # the game build that wrote the item records
ITEM_VERSION = "5"      # the version number those records carry
GAME_FOLDER = "TheLongDark"
LAYOUT_FILE: str = "keypad.json"
STEAM_LAYOUT_FILE: str = "steam-layout.vdf"
STEAM_FOLDER: str = "Steam"
Place = Tuple[str, str, str]
Turn = Tuple[str, str, str, str]


def _numbers(literals: Sequence[str]) -> List[JsonValue]:
    return [Number(literal) for literal in literals]


def _water(prefab: str, number: str, stored: str, clock: str, place: Place, turn: Turn) -> Dict[str, JsonValue]:
    """One of the two entries that hold the water a player carries. The file of item records has none."""
    gear: Dict[str, JsonValue] = {
        "m_HoursPlayed": Number(clock),
        "m_Position": _numbers(place),
        "m_Rotation": _numbers(turn),
        "m_InstanceIDProxy": Number(number),
        "m_CurrentHPProxy": Number("100.0"),
        "m_NormalizedCondition": Number("1.0"),
        "m_BeenInPlayerInventoryProxy": True,
        "m_HasBeenOwnedByPlayer": True,
        "m_WaterSupplySerialized": NestedJson({"m_VolumeProxy": Number(stored)}),
        "m_GearItemSaveVersion": Number(ITEM_VERSION),
        "m_InspectSerialized": NestedJson({}),
    }
    return {"m_PrefabName": prefab, "m_SerializedGear": NestedJson(gear)}


def _player_records(condition: str, calories: str, thirst: str, fatigue: str) -> Dict[str, JsonValue]:
    """The five records of the player's own values. The game leaves a number out when it is 0: here the cold."""
    quiet: Dict[str, JsonValue] = {"m_NumSecondsSinceLastVoiceOver": Number("Infinity")}
    return {
        "m_Condition_Serialized": NestedJson({"m_CurrentHPProxy": Number(condition), **quiet}),
        "m_Hunger_Serialized": NestedJson({"m_CurrentReserveCaloriesProxy": Number(calories), **quiet}),
        "m_Thirst_Serialized": NestedJson({"m_CurrentThirstProxy": Number(thirst), **quiet,
                                           "m_ThirstLevelForPreviousVoiceOver": "SlightlyThirsty"}),
        "m_Fatigue_Serialized": NestedJson({"m_CurrentFatigueProxy": Number(fatigue), **quiet}),
        "m_Freezing_Serialized": NestedJson(dict(quiet)),
    }


def _skill_records(points: Dict[str, str]) -> NestedJson:
    """The records of the nine skills. A skill without points has no number, as in a save of the game."""
    names = ("Firestarting", "CarcassHarvesting", "Cooking", "IceFishing", "Rifle", "Archery", "ClothingRepair",
             "Revolver", "Gunsmithing")
    skills: Dict[str, JsonValue] = {}
    for name in names:
        content: Dict[str, JsonValue] = {}
        if name in points:
            content["m_Points"] = Number(points[name])
        if name == "CarcassHarvesting":
            content["m_NumHoursToConvertToSkillPoints"] = Number("0.25")
        skills[f"m_Skill_{name}Serialized"] = NestedJson(content)
    return NestedJson(skills)


def _affliction_records(sprained_ankle: bool) -> Dict[str, JsonValue]:
    """The five records of the afflictions the tools read: one sprained ankle with its pain, or none."""
    cases = 1 if sprained_ankle else 0
    ankle: Dict[str, JsonValue] = {
        "m_CausesLocIDs": ["GAMEPLAY_Fall"] * cases,
        "m_Locations": _numbers(["3"] * cases),
        "m_ElapsedHoursList": _numbers(["2.5"] * cases),
        "m_DurationHoursList": _numbers(["72.5"] * cases),
        "m_ElapsedRestList": _numbers(["0.0"] * cases),
    }
    wrist: Dict[str, JsonValue] = {name: [] for name in ankle}
    return {
        "m_HypothermiaSerialized": NestedJson({"m_ElapsedWarmTime": Number("0.0"),
                                               "m_CauseLocID": "GAMEPLAY_ColdWeather"}),
        "m_SprainPainSerialized": NestedJson({"m_Locations": _numbers(["5"] * cases),
                                              "m_Causes": ["GAMEPLAY_Fall"] * cases,
                                              "m_EndTimes": _numbers(["58.25"] * cases)}),
        "m_SprainedAnkleSerialized": NestedJson(ankle),
        "m_SprainedWristSerialized": NestedJson(wrist),
        "m_BurnsSerialized": NestedJson({"m_ElapsedHours": Number("0.0"), "m_DurationHours": Number("0.0"),
                                         "m_CauseLocID": "GAMEPLAY_Campfire"}),
    }


def _photo_records() -> Dict[str, JsonValue]:
    """Two color photos from Mountain Town, and the counts the game keeps of them."""
    film = "efec667909d6f854ba386356f9836571"       # the game's id for color film
    photos: List[JsonValue] = [
        {"m_PhotoID": f"photo1:{index}", "m_FilmPack": film, "m_Day": Number(day),
         "m_RegionLocalizationKey": "SCENENAME_MountainTownRegion", "m_LocationLocalizationKey": location}
        for index, (day, location) in enumerate((("2", "SCENENAME_MiltonHouse"),
                                                 ("3", "GAMEPLAY_mtTownCentre")))]
    counts = NestedJson({"m_FilmPhotoCounts": {"GearItemData_FilmBoxColour": Number("2")},
                         "m_RegionPhotoCounts": {"MountainTownRegion": Number("2")}})
    return {"m_PhotoManagerSerialized": photos, "m_AchievementManagerSerialized": counts}


def _start(name: str, shown: str, game_id: str, saved_at: str, scene: str, clock: str, place: Place, turn: Turn,
           water: Sequence[Tuple[str, str, str]], records: Dict[str, JsonValue],
           scene_document: Dict[str, JsonValue]) -> bytes:
    """A save with the player's own records and the water entries. The other items are added to it."""
    eyes = (place[0], edit.float32_literal(float(place[1]) + 1.75), place[2])
    player: Dict[str, JsonValue] = {
        "m_SaveGamePosition": _numbers(place),
        "m_SaveGameRotation": _numbers(turn),
        "m_StartGearAppliedProxy": True,
        "m_PlayerInVehicleCameraPos": _numbers(eyes),
        "m_KnownCodes": [],
    }
    carried = [_water(prefab, number, stored, clock, place, turn) for prefab, number, stored in water]
    document: Dict[str, JsonValue] = {
        "m_GameManagerSerialized": NestedJson({"m_SceneTransitionDataSerialized": NestedJson({
            "m_TeleportPlayerSaveGamePosition": True, "m_SceneSaveFilenameCurrent": scene})}),
        "m_TimeOfDay_Serialized": NestedJson({"m_HoursPlayedNotPausedProxy": Number(clock)}),
        "m_PlayerManagerSerialized": NestedJson(player),
        "m_PlayerClimbRopeSerialized": NestedJson({"m_RopeGuid": ""}),
        **records,
        "m_Inventory_Serialized": NestedJson({"m_SerializedItems": carried, "m_QuickSelectInstanceIDs": []}),
    }
    slot: Dict[str, JsonValue] = {
        "m_InternalName": name,
        "m_DisplayName": shown,
        "m_Timestamp": saved_at,
        "m_GameMode": "SANDBOX",
        "m_GameId": Number(game_id),
        "m_Version": Number("100"),
        "m_Changelist": Number(BUILD),
        "m_Dict": {"boot": {"m_SceneName": scene}, "global": document, scene: scene_document},
    }
    return codec.encode_save(DecodedSave(slot))


def _change(data: bytes, entry: int, change: Callable[[Dict[str, JsonValue]], None]) -> bytes:
    """The save after change has altered the record of one inventory entry."""
    save = codec.decode_save(data)
    gear = edit._gear_of(edit._inventory_items(save)[entry])
    if gear is None:
        raise EditError(f"the example has no readable record at inventory entry {entry}")
    change(gear)
    return codec.encode_save(save)


def _part(gear: Dict[str, JsonValue], name: str) -> Dict[str, JsonValue]:
    held = gear.get(name)
    if not isinstance(held, NestedJson) or not isinstance(held.value, dict):
        raise EditError(f"the record of the example item has no part {name}")
    return held.value


def _wear(gear: Dict[str, JsonValue]) -> None:
    _part(gear, "m_ClothingItemSerialized")["m_WearingProxy"] = True


def _fire_one_round(gear: Dict[str, JsonValue]) -> None:
    _part(gear, "m_WeaponItemSerialized")["m_SpentCasingsInClip"] = Number("1")


def _burn(gear: Dict[str, JsonValue]) -> None:
    """A torch that has burned 34.2 of its 90 minutes. Its condition, 62%, is what is left of them."""
    torch = _part(gear, "m_TorchItemSerialized")
    torch["m_StateProxy"] = "Extinguished"
    torch["m_ElapsedBurnMinutesProxy"] = Number("34.2")


def _scene_with_a_locker(place: Place) -> Dict[str, JsonValue]:
    """A scene that holds one stick on the floor and a locker with a can of soda, for the reader to list."""
    def stored(prefab: str, weight: str, where: Place) -> Dict[str, JsonValue]:
        gear: Dict[str, JsonValue] = {"m_Position": _numbers(where), "m_NormalizedCondition": Number("1.0"),
                                      "m_WeightKG": Number(weight)}
        return {"m_PrefabName": prefab, "m_SearializedGear": NestedJson(gear)}

    floor = (edit.float32_literal(float(place[0]) + 1.5), place[1], place[2])
    locker = (edit.float32_literal(float(place[0]) - 2.25), place[1],
              edit.float32_literal(float(place[2]) + 1.0))
    container: Dict[str, JsonValue] = {
        "m_PrefabName": "CONTAINER_Locker",
        "m_SearializedContainer": NestedJson({"m_Position": _numbers(locker),
                                              "m_SerializedItems": [stored("GEAR_Soda", "250000000", locker)]}),
    }
    return {
        "m_GearManagerSerialized": NestedJson(
            {"m_SerializedItems": [stored("GEAR_Stick", "150000000", floor)]}),
        "m_ContainerManagerSerialized": NestedJson({"m_SerializedContainers": [container]}),
    }


_POTABLE_WATER: str = "ee84a2e67c4c34f139368b6c21b44216"
_PTARMIGAN_DOWN: str = "a19980035a051384f947e8ea44731387"


def _wanted_item(kind: str, goods: str, quantity: str) -> Dict[str, JsonValue]:
    """One wanted item, including the unrelated fields that the game writes for that type."""
    item: Dict[str, JsonValue] = {}
    if kind != "GearAmount":
        item["m_ExchangeItemType"] = kind
    item.update({"m_GearItemData": _PTARMIGAN_DOWN, "m_ItemCategory": "e4abb03f915b9334f9d1e13f1fca665b",
                 "m_PowderType": "", "m_LiquidType": "", "m_Amount": Number("2"),
                 "m_Weight": Number("-1294967296")})
    if kind == "CategoryWeight":
        item.update({"m_ItemCategory": goods, "m_Weight": Number(quantity), "IsWeight": True})
    elif kind == "CategoryAmount":
        item.update({"m_ItemCategory": goods, "m_Amount": Number(quantity), "m_Weight": Number("705032704")})
    elif kind == "Liquid":
        item.update({"m_LiquidType": goods, "m_LiquidVolume": Number(quantity)})
    elif kind == "GearAmount":
        item.update({"m_GearItemData": goods, "m_LiquidType": _POTABLE_WATER, "m_Amount": Number(quantity),
                     "m_LiquidVolume": Number("1000000000")})
    else:
        raise EditError(f"the example has no price for an item of type {kind}")
    return item


def _exchange(name: str, description: str, gained: str, limit: str,
              prices: Sequence[Tuple[str, str, str, str]]) -> Dict[str, JsonValue]:
    return {
        "m_Description": {"m_LocalizationID": description}, "m_MaxExchangeInSingleTrade": Number(limit),
        "m_GainedItem": gained, "m_GainedItemAmount": Number("1"),
        "m_UnlockedExchanges": [], "m_UnlockedConversations": [],
        "m_ExchangeItems": [_wanted_item(kind, goods, full) for kind, goods, full, _ in prices],
        "m_CheapExchangeItems": [_wanted_item(kind, goods, cheap) for kind, goods, _, cheap in prices],
        "m_TradeExchangeName": name,
    }


def _trader_record() -> Dict[str, JsonValue]:
    meat = "473132e5ce883ab4eb72fb53594b7190"
    hides = "d4cbecc3ac5fef14bb982e380ee992da"
    kerosene = "095871882a4a44fbab401411f1165c05"
    fuse = "2f3277c3f9f89134ab81e260a8fa07de"
    salt = _exchange("Salt", "GAMEPLAY_SaltDescription", "b8437071e8471e04a94d16849995a081", "3", [
        ("CategoryWeight", meat, "3000000000", "2000000000"),
        ("Liquid", _POTABLE_WATER, "1000000000", "500000000")])
    rifle_ammo = "b077bbe3815612345a39da9a3518c642"
    ammo = _exchange("RifleAmmoBox", "GAMEPLAY_RifleAmmoBoxDescription", rifle_ammo, "10", [
        ("CategoryAmount", hides, "4", "2"), ("Liquid", _POTABLE_WATER, "4500000000", "3000000000"),
        ("GearAmount", _PTARMIGAN_DOWN, "6", "4")])
    work_boots = "aa8d7c8447ff75a4a97c3467d4242dfb"
    boots = _exchange("ClothingOther", "GAMEPLAY_WorkBootsDescription", work_boots, "1", [
        ("Liquid", kerosene, "1000000000", "500000000"), ("GearAmount", fuse, "2", "1")])
    active = {key: value for key, value in salt.items() if key != "m_CheapExchangeItems"}
    return {
        "m_SystemEnabled": True, "m_CurrentTrust": Number("64"), "m_HighestTrust": Number("70"),
        "m_NumCancelledTrades": Number("1"), "m_ContactsThisAurora": Number("1"),
        "m_TimeLastTradeComplete": Number("96.5"), "m_HasInterruptedPlayerPassingTime": True,
        "m_UnlockedExchangeNames": ["Food2"],
        "m_UnlockedConversations": [{"m_ConversationName": "Trader_MenuFlow_WhoAreYou"},
                                    {"m_ConversationName": "Trader_Conversation_Neutral_Where"},
                                    {"m_ConversationName": "Trader_RequestMission_Help",
                                     "m_TrustThreshold": Number("100")}],
        "m_ConversationsHad": ["Trader_MenuFlow_TraderIntro", "Trader_MenuFlow_WhoAreYou"],
        "m_UnlockedTraderImprovements": [], "m_LastAuroraNum": Number("4"),
        "m_AvailableExchangesThisAurora": [salt, ammo, boots], "m_SpecialRequests": [],
        "m_ActiveTrade": {"m_ExchangeBoxScene": "CoastalRegion",
                          "m_ExchangeStates": [{"m_Exchange": active, "m_ExchangedItems": []}]},
    }


def example_saves(records_file: Optional[Path] = None) -> Dict[str, bytes]:
    """The two example saves, by file name. The same bytes on every run."""
    records = edit.load_item_records(records_file or edit.ITEM_RECORDS_FILE).entries

    def carry(data: bytes, *prefabs: str) -> bytes:
        for prefab in prefabs:
            if prefab not in records:
                raise EditError(f"the file of item records holds no {prefab}, which the example needs")
            data = edit.add_item(data, records[prefab]).data
        return data

    # sandbox1: a character in the Quonset gas station, 52 hours into a game.
    place: Place = ("4.713862", "0.0274658", "-2.385127")
    turn: Turn = ("0.049484618", "0.325121969", "-0.01703892", "0.944222748")
    first = _start(
        "sandbox1", "Example", "1", "2026-01-10 09:30:00", "QuonsetGasStation", "52.3478546", place, turn,
        water=(("GEAR_WaterSupplyPotable", "-73410", "2000000000"),
               ("GEAR_WaterSupplyNotPotable", "-73412", "500000000")),
        records={**_player_records("61.5324059", "1820.4375", "34.1870651", "58.9160156"),
                 "m_SkillsManagerSerialized": _skill_records({"Firestarting": "14", "Cooking": "3"}),
                 "m_FeatsEnabledSerialized": NestedJson({"m_FeatsEnabledThisSandbox": ["ColdFusion",
                                                                                       "ExpertTrapper"]}),
                 **_affliction_records(sprained_ankle=True), **_photo_records()},
        scene_document=_scene_with_a_locker(place))
    first = carry(first, "GEAR_WoodMatches", "GEAR_Hatchet", "GEAR_WoolSweater", "GEAR_CottonHoodie",
                  "GEAR_BasicBoots", "GEAR_Crackers", "GEAR_BeefJerky", "GEAR_EnergyBar", "GEAR_BirchbarkTea",
                  "GEAR_Revolver", "GEAR_Rifle", "GEAR_RifleAmmoBox", "GEAR_Camera", "GEAR_FilmBoxColour",
                  "GEAR_LampFuel", "GEAR_JerrycanRusty", "GEAR_BottleHydrogenPeroxide", "GEAR_Stick",
                  "GEAR_Torch", "GEAR_BedRoll", "GEAR_BottleAntibiotics", "GEAR_Prybar")
    first = edit.set_stack_count(first, "GEAR_WoodMatches", 23).data
    first = edit.set_stack_count(first, "GEAR_RifleAmmoBox", 8).data
    first = edit.set_stack_count(first, "GEAR_Stick", 5).data
    first = edit.set_stack_count(first, "GEAR_BottleAntibiotics", 6).data
    first = edit.set_weapon_rounds(first, "GEAR_Revolver", 5).data
    first = edit.set_weapon_rounds(first, "GEAR_Rifle", 2).data
    first = edit.set_item_condition(first, "GEAR_Torch", 62.0).data
    names = [item.prefab for item in edit.list_items(codec.decode_save(first))]
    for prefab, change in (("GEAR_CottonHoodie", _wear), ("GEAR_BasicBoots", _wear),
                           ("GEAR_Revolver", _fire_one_round), ("GEAR_Torch", _burn)):
        first = _change(first, names.index(prefab), change)

    # sandbox2: another character, outdoors at Mystery Lake, with a few other items.
    place = ("842.3127", "31.4416", "417.6639")
    turn = ("0.0141669046", "0.9844626", "0.09479297", "-0.147128925")
    second = _start(
        "sandbox2", "Example 2", "2", "2026-01-12 18:05:00", "LakeRegion", "118.062347", place, turn,
        water=(("GEAR_WaterSupplyPotable", "-51730", "1000000000"),
               ("GEAR_WaterSupplyNotPotable", "-51732", "0")),
        records={**_player_records("88.25", "2210.5", "12.75", "30.5"),
                 "m_SkillsManagerSerialized": _skill_records({"Firestarting": "40", "Rifle": "6"}),
                 "m_FeatsEnabledSerialized": NestedJson({"m_FeatsEnabledThisSandbox": []}),
                 **_affliction_records(sprained_ankle=False), "m_TraderSerialized": _trader_record()},
        scene_document={"m_GearManagerSerialized": NestedJson({"m_SerializedItems": []})})
    second = carry(second, "GEAR_KeroseneLampB", "GEAR_Hatchet", "GEAR_Bow", "GEAR_Stick", "GEAR_FlareA",
                   "GEAR_Mittens")
    second = edit.set_item_condition(second, "GEAR_Hatchet", 100.0).data
    second = edit.set_stack_count(second, "GEAR_Stick", 12).data
    names = [item.prefab for item in edit.list_items(codec.decode_save(second))]
    second = _change(second, names.index("GEAR_Mittens"), _wear)

    made = {"sandbox1": first, "sandbox2": second}
    for name, data in made.items():
        check = codec.verify_save(data)
        if not check.identical:
            raise EditError(f"the example save {name} does not pass the exact rebuild check: {check.detail}")
    return made


def example_profile() -> bytes:
    """An invented profile with counters, fractional progress and three locked switches."""
    amounts = {
        "BookSmarts": ("37", ""), "ColdFusion": ("100.0", "0.3125"),
        "EfficientMachine": ("410.25", "0.4375"), "FireMaster": ("0", ""),
        "FreeRunner": ("12.5", "6.750"), "SnowWalker": ("243.75", "11.125"),
        "ExpertTrapper": ("100", ""), "StraightToHeart": ("19", "0.375"),
        "BlizzardWalker": ("14.25", "0.625"),
    }
    feats: Dict[str, JsonValue] = {}
    for feat in PROFILE_FEATS:
        if feat.counter:
            counter, fraction = amounts[feat.name]
            record: Dict[str, JsonValue] = {feat.counter: Number(counter)}
            if feat.accumulator:
                record[feat.accumulator] = Number(fraction)
            feats[feat.field] = NestedJson(record)
        else:
            feats[feat.field] = "false"
    slot: Dict[str, JsonValue] = {
        "m_ChangelistValidatedAgainst": Number("189463"),
        "m_UnlockedAchievements": ["ExampleTrail"], "m_ViewedNotifications": ["ExampleNotice"],
        "m_CinematicsViewed": ["ExampleOpening"], "m_TraderDialoguesHeard": [Number("17")],
        "m_NumGamesPlayed": Number("6"),
        "m_AllTimeStats": NestedJson([{"m_StatsDictionary": {"-17": "5.25", "42": "13"}}]),
        "m_SandboxRecords": [], "m_BestTimes": {"ExampleCrossing": Number("9.75")},
        "m_UnlockedBadgesViewed": ["ExampleBadge"], "m_UnlockedBadges": ["ExampleBadge"],
        "m_FeatsSerialized": NestedJson(feats), "m_MostRecentChallengeMode": "ExampleCrossing",
        "m_NewGameCustomModeString": "ExampleCustom", "m_UnlockedRegions": ["ExampleRange"],
        "m_Version": Number("23"), "m_Changelist": Number("189463"), "m_Dict": {},
        "CompressedSizeBytes": Number("827"),
    }
    data = codec.encode_save(DecodedSave(slot))
    check = codec.verify_save(data)
    if not check.identical:
        raise EditError(f"the example profile does not pass the exact rebuild check: {check.detail}")
    return data


def _example_map(kind: str, guid: str, buttons: Sequence[Tuple[int, int, int]],
                 axes: Sequence[Tuple[int, int, int]] = ()) -> str:
    """Write one compact device map. Each binding gives its action, device element and keyboard code."""
    namespace = "http://guavaman.com/rewired"
    root = ET.Element(kind, {
        "dataVersion": "2", "xmlns:xsi": "http://www.w3.org/2001/XMLSchema-instance",
        "xsi:schemaLocation": f"{namespace} http://guavaman.com/schemas/rewired/1.1/{kind}.xsd",
        "xmlns": namespace,
    })
    for field, value in (("sourceMapId", "4"), ("categoryId", "0"), ("layoutId", "1"), ("name", ""),
                         ("hardwareGuid", guid), ("enabled", "true")):
        ET.SubElement(root, field).text = value
    for group, bindings, element_type in (("buttonMaps", buttons, "1"), ("axisMaps", axes, "0")):
        if not bindings:
            continue
        parent = ET.SubElement(root, group)
        for action, element, key in bindings:
            binding = ET.SubElement(parent, "ActionElementMap")
            fields = (("actionCategoryId", "0"), ("actionId", str(action)), ("elementType", element_type),
                      ("elementIdentifierId", str(element)), ("axisRange", "0"), ("invert", "false"),
                      ("axisContribution", "0"), ("keyboardKeyCode", str(key)), ("modifierKey1", "0"),
                      ("modifierKey2", "0"), ("modifierKey3", "0"), ("enabled", "true"))
            for field, value in fields:
                ET.SubElement(binding, field).text = value
    return '<?xml version="1.0" encoding="utf-16"?>' + ET.tostring(root, encoding="unicode",
                                                                   short_empty_elements=False)


def example_settings() -> bytes:
    """An invented survival settings file with options, shared keys, mouse buttons and axes."""
    keyboard = _example_map("KeyboardMap", "a1728f04-26c1-4d98-8b23-41d70e526c9a", (
        (52, 23, 119), (54, 19, 115), (55, 1, 97), (56, 4, 100), (6, 5, 101), (12, 5, 101),
        (7, 117, 304), (9, 119, 306), (16, 56, 9), (83, 10, 106), (10, 18, 114), (78, 18, 114),
        (17, 60, 27), (93, 102, 286)))
    mouse = _example_map("MouseMap", "c43a917e-5806-46d2-b7f9-8c2451a037be", ((6, 3, 0), (45, 3, 0)),
                         ((2, 0, 0), (3, 1, 0), (97, 2, 0)))
    quality: Dict[str, JsonValue] = {
        "m_ShadowsEnabled": True, "m_ShadowQuality": "High", "m_ShadowResolution": "Medium",
        "m_SSAO": "Low", "m_TextureStreamingBudget": Number("1536"), "m_RockDrawDistance": Number("1.35"),
        "m_GroundDetailsDensity": Number("62.5"),
    }
    slot: Dict[str, JsonValue] = {
        "m_MasterVolume": Number("0.83"), "m_SoundVolume": Number("0.67"),
        "m_MusicVolume": Number("0.24"), "m_VoiceVolume": Number("0.91"), "m_GraphicsMode": "Window",
        "m_Resolution": {"width": Number("1600"), "height": Number("900")}, "m_FieldOfView": Number("77.5"),
        "m_PaperWhite": Number("169.25"), "m_PeakBrightness": Number("713.0"),
        "m_DoneBrightnessAdjustment": True,
        "m_QualityLevelSettingsSerialized": NestedJson({
            "m_CurrentQuality": "Custom", "m_QualityCustom": quality}),
        "m_VsyncCount": Number("1"), "m_StandaloneFramerateCap": Number("87"), "m_Units": "Imperial",
        "m_HudSize": "Regular", "m_SubtitlesState": "On", "m_Language": "English",
        "m_MouseSensitivityPercentage": Number("0.46"), "m_ZoomSensitivityPercentage": Number("0.27"),
        "m_MouseSmoothing": False, "m_RewiredKeyboardMap": [keyboard], "m_RewiredMouseMap": [mouse],
        "m_DisableClickHold": True, "m_AccessibleStruggle": True, "m_AutoWalkEnabled": True,
        "m_LastValidUtcTicks": Number("640778350461845367"), "m_Version": Number("12"),
        "m_Changelist": Number("189471"), "m_Dict": {}, "CompressedSizeBytes": Number("2103"),
    }
    data = codec.encode_save(DecodedSave(slot))
    check = codec.verify_save(data)
    if not check.identical:
        raise EditError(f"the example settings file does not pass the exact rebuild check: {check.detail}")
    return data


def example_layout() -> bytes:
    """An invented keypad layout with one button to a line, as a player could write it."""
    return b'''{
  "keypad": "Example Keypad",
  "buttons": [
    {"button": "1", "key": "F5", "for": "save"},
    {"button": "2", "key": "F9", "for": "load"},
    {"button": "3", "key": "L", "for": "lantern"},
    {"button": "4", "key": "Keypad5", "for": "spare"},
    {"button": "5", "key": "F5", "for": "save on page 2"}
  ]
}
'''


def example_steam_layout() -> bytes:
    """The invented controller layout, with tabs and LF line ends on every system."""
    return b'''"controller_mappings"
{
\t"version"\t\t"3"
\t"revision"\t\t"4"
\t"title"\t\t"Example layout"
\t"description"\t\t"An invented layout for the guide of tld-basecamp. No game ships it."
\t"controller_type"\t\t"controller_steamcontroller_gordon"
\t"actions"
\t{
\t\t"Gameplay"
\t\t{
\t\t\t"title"\t\t"#Set_Gameplay"
\t\t\t"legacy_set"\t\t"0"
\t\t\t"StickPadGyro"
\t\t\t{
\t\t\t\t"Move"
\t\t\t\t{
\t\t\t\t\t"title"\t\t"#Action_Move"
\t\t\t\t\t"input_mode"\t\t"joystick_move"
\t\t\t\t}
\t\t\t\t"MouseCamera"
\t\t\t\t{
\t\t\t\t\t"title"\t\t"#Action_MouseCamera"
\t\t\t\t\t"input_mode"\t\t"absolute_mouse"
\t\t\t\t}
\t\t\t}
\t\t\t"Button"
\t\t\t{
\t\t\t\t"Interact"\t\t"#Action_Interact"
\t\t\t\t"Sprint"\t\t"#Action_Sprint"
\t\t\t\t"Crouch"\t\t"#Action_Crouch"
\t\t\t\t"Fire"\t\t"#Action_Fire"
\t\t\t\t"AltFire"\t\t"#Action_AltFire"
\t\t\t\t"Inventory"\t\t"#Action_Inventory"
\t\t\t\t"LightSource"\t\t"#Action_LightSource"
\t\t\t\t"PauseMenu"\t\t"#Action_PauseMenu"
\t\t\t\t"QuickSave"\t\t"#Action_QuickSave"
\t\t\t}
\t\t}
\t\t"Menu"
\t\t{
\t\t\t"title"\t\t"#Set_Menu"
\t\t\t"legacy_set"\t\t"0"
\t\t\t"StickPadGyro"
\t\t\t{
\t\t\t\t"Move"
\t\t\t\t{
\t\t\t\t\t"title"\t\t"#Action_Move"
\t\t\t\t\t"input_mode"\t\t"joystick_move"
\t\t\t\t}
\t\t\t}
\t\t\t"Button"
\t\t\t{
\t\t\t\t"Continue"\t\t"#Action_Continue"
\t\t\t\t"Escape"\t\t"#Action_Escape"
\t\t\t\t"PauseMenu"\t\t"#Action_PauseMenu"
\t\t\t}
\t\t}
\t}
\t"localization"
\t{
\t\t"english"
\t\t{
\t\t\t"Set_Gameplay"\t\t"Gameplay"
\t\t\t"Set_Menu"\t\t"Menus and backpack"
\t\t\t"Action_Move"\t\t"Move"
\t\t\t"Action_Interact"\t\t"Interact"
\t\t}
\t}
\t"group"
\t{
\t\t"id"\t\t"0"
\t\t"mode"\t\t"four_buttons"
\t\t"name"\t\t""
\t\t"description"\t\t""
\t\t"inputs"
\t\t{
\t\t\t"button_a"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"game_action Gameplay Interact, Interact, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t\t"button_b"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"game_action Gameplay Crouch, Crouch, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t\t"button_x"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"game_action Gameplay Inventory, Inventory, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t\t"Long_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"game_action Gameplay LightSource, Light, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t\t"button_y"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"key_press M, Map"
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t}
\t}
\t"group"
\t{
\t\t"id"\t\t"1"
\t\t"mode"\t\t"trigger"
\t\t"name"\t\t""
\t\t"description"\t\t""
\t\t"inputs"
\t\t{
\t\t\t"click"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"game_action Gameplay AltFire, Aim, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t}
\t}
\t"group"
\t{
\t\t"id"\t\t"2"
\t\t"mode"\t\t"trigger"
\t\t"name"\t\t""
\t\t"description"\t\t""
\t\t"inputs"
\t\t{
\t\t\t"click"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"game_action Gameplay Fire, Fire, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t\t"edge"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"game_action Gameplay AltFire, Aim, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t}
\t}
\t"group"
\t{
\t\t"id"\t\t"3"
\t\t"mode"\t\t"joystick_move"
\t\t"name"\t\t""
\t\t"description"\t\t""
\t\t"inputs"
\t\t{
\t\t\t"click"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"game_action Gameplay Sprint, Sprint, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t}
\t\t"settings"
\t\t{
\t\t\t"virtual_mode"\t\t"1"
\t\t}
\t\t"gameactions"
\t\t{
\t\t\t"Gameplay"\t\t"Move"
\t\t}
\t}
\t"group"
\t{
\t\t"id"\t\t"4"
\t\t"mode"\t\t"absolute_mouse"
\t\t"name"\t\t""
\t\t"description"\t\t""
\t\t"inputs"
\t\t{
\t\t\t"click"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"game_action Gameplay Interact, Interact, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t}
\t\t"gameactions"
\t\t{
\t\t\t"Gameplay"\t\t"MouseCamera"
\t\t}
\t}
\t"group"
\t{
\t\t"id"\t\t"5"
\t\t"mode"\t\t"switches"
\t\t"name"\t\t""
\t\t"description"\t\t""
\t\t"inputs"
\t\t{
\t\t\t"button_escape"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"game_action Gameplay Inventory, Inventory, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t\t"button_menu"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"game_action Gameplay PauseMenu, Pause, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t\t"left_bumper"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"mode_shift left_trackpad 7"
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t\t"right_bumper"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"game_action Gameplay Sprint, Sprint, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t\t"button_back_left"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"controller_action CHANGE_PRESET 2 0 0, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t}
\t}
\t"group"
\t{
\t\t"id"\t\t"6"
\t\t"mode"\t\t"dpad"
\t\t"name"\t\t""
\t\t"description"\t\t""
\t\t"inputs"
\t\t{
\t\t\t"dpad_north"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"game_action Gameplay LightSource, Light, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t\t"dpad_south"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"mouse_wheel SCROLL_DOWN, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t}
\t}
\t"group"
\t{
\t\t"id"\t\t"7"
\t\t"mode"\t\t"dpad"
\t\t"name"\t\t""
\t\t"description"\t\t""
\t\t"inputs"
\t\t{
\t\t\t"dpad_north"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"key_press 1, Slot 1"
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t\t"dpad_south"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"key_press 2, Slot 2"
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t}
\t}
\t"group"
\t{
\t\t"id"\t\t"8"
\t\t"mode"\t\t"scrollwheel"
\t\t"name"\t\t""
\t\t"description"\t\t""
\t\t"inputs"
\t\t{
\t\t}
\t}
\t"group"
\t{
\t\t"id"\t\t"9"
\t\t"mode"\t\t"four_buttons"
\t\t"name"\t\t""
\t\t"description"\t\t""
\t\t"inputs"
\t\t{
\t\t\t"button_a"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"game_action Menu Continue, Continue, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t\t"button_b"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"game_action Menu Escape, Back, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t}
\t}
\t"group"
\t{
\t\t"id"\t\t"10"
\t\t"mode"\t\t"switches"
\t\t"name"\t\t""
\t\t"description"\t\t""
\t\t"inputs"
\t\t{
\t\t\t"button_menu"
\t\t\t{
\t\t\t\t"activators"
\t\t\t\t{
\t\t\t\t\t"Full_Press"
\t\t\t\t\t{
\t\t\t\t\t\t"bindings"
\t\t\t\t\t\t{
\t\t\t\t\t\t\t"binding"\t\t"game_action Menu PauseMenu, Pause, , "
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\t"disabled_activators"
\t\t\t\t{
\t\t\t\t}
\t\t\t}
\t\t}
\t}
\t"group"
\t{
\t\t"id"\t\t"11"
\t\t"mode"\t\t"joystick_move"
\t\t"name"\t\t""
\t\t"description"\t\t""
\t\t"inputs"
\t\t{
\t\t}
\t\t"gameactions"
\t\t{
\t\t\t"Menu"\t\t"Move"
\t\t}
\t}
\t"group"
\t{
\t\t"id"\t\t"12"
\t\t"mode"\t\t"trigger"
\t\t"name"\t\t""
\t\t"description"\t\t""
\t\t"inputs"
\t\t{
\t\t}
\t}
\t"preset"
\t{
\t\t"id"\t\t"0"
\t\t"name"\t\t"Gameplay"
\t\t"group_source_bindings"
\t\t{
\t\t\t"5"\t\t"switch active"
\t\t\t"0"\t\t"button_diamond active"
\t\t\t"1"\t\t"left_trigger active"
\t\t\t"2"\t\t"right_trigger active"
\t\t\t"6"\t\t"left_trackpad active"
\t\t\t"8"\t\t"left_trackpad inactive"
\t\t\t"7"\t\t"left_trackpad active modeshift"
\t\t\t"4"\t\t"right_trackpad active"
\t\t\t"3"\t\t"joystick active"
\t\t}
\t}
\t"preset"
\t{
\t\t"id"\t\t"1"
\t\t"name"\t\t"Menu"
\t\t"group_source_bindings"
\t\t{
\t\t\t"10"\t\t"switch active"
\t\t\t"9"\t\t"button_diamond active"
\t\t\t"12"\t\t"left_trigger active"
\t\t\t"11"\t\t"joystick active"
\t\t}
\t}
}
'''


def _mod_settings(fields: Dict[str, object]) -> bytes:
    return json.dumps(fields, indent="\t").encode("utf-8-sig")


def _game_files() -> Dict[str, bytes]:
    """Invented mod settings in file order. The empty DLLs stand in for file names only."""
    hotkeys = {"F1": ["GEAR_Rifle", "GEAR_Revolver"], "F2": ["GEAR_FlareA"]}
    return {
        "Mods/CampLantern.dll": b"",
        "Mods/CampLantern.json": _mod_settings({"enabled": True, "lightKey": "L", "aimButton": "Mouse0",
                                                "warmth": 0.75, "style": "Amber"}),
        "Mods/HotkeyMod.dll": b"",
        "Mods/QuickHands.dll": b"",
        "Mods/QuickHands.json": _mod_settings({"bulkKey": "LeftShift", "dropKey": "Q", "backButton": "Mouse4",
                                               "spareKey": "None", "fastTake": True}),
        "Mods/QuickHandsContainers.json": _mod_settings({"openAllKey": "Q", "sortBy": "Weight"}),
        "Mods/Snapshot Saver.json": _mod_settings({"saveKey": "F5", "loadKey": "F9",
                                                   "padSaveButton": "JoystickButton3", "keepBackups": 10}),
        "Mods/Snapshot.Saver.dll": b"",
        "Mods/TrailMarker.dllBAK": b"",
        "Mods/TrailMarker.json": _mod_settings({"markKey": "L", "eraseKey": "Q"}),
        "UserData/tld_hotkeys.json": json.dumps(hotkeys, indent=2).replace("\n", "\r\n").encode("utf-8"),
    }


def _steam_files() -> Dict[str, bytes]:
    """Three downloaded layouts and the files next to one account's controller choices."""
    downloads = "steamapps/workshop/content/241100"
    config = "steamapps/common/Steam Controller Configs/72/config"
    lookout = b'''"controller_mappings"
{
    "title" "Lookout walk"
    "url" "workshop://305620/410"
    "controller_type" "controller_neptune"
    "revision" "2"
    "group" {"id" "1" "mode" "joystick_move" "gameactions" {"Gameplay" "Move"}}
    "preset" {"name" "Gameplay" "group_source_bindings" {"1" "joystick active"}}
}
'''
    cabin = b'''"controller_mappings"
{
    "title" "#Cabin"
    "localization" {"english" {"Cabin" "Cabin menus"}}
    "controller_type" "controller_ps4"
    "revision" "3"
    "actions" {"Gameplay" {} "Menu" {"StickPadGyro" {"Move" {}}} "InteractiveDisplay" {}}
    "group" {"id" "1" "mode" "joystick_move" "gameactions" {"Menu" "Move"}}
    "preset" {"name" "Gameplay"}
    "preset" {"name" "Menu" "group_source_bindings" {"1" "joystick active"}}
    "preset" {"name" "InteractiveDisplay"}
}
'''
    harbor = b'''"controller_mappings"
{
    "title" "Harbor bells"
    "url" "workshop://780321/412"
    "controller_type" "controller_ps4"
    "revision" "1"
    "preset" {"name" "Pier"}
}
'''
    return {
        f"{downloads}/410/610_legacy.bin": lookout,
        f"{downloads}/411/controller_configuration.vdf": cabin,
        f"{downloads}/412/612_legacy.bin": harbor,
        f"{config}/configset_controller_neptune.vdf": b'"controller_config" {"305620" {"workshop" "410"}}\n',
        f"{config}/configset_controller_ps4.vdf": b'"controller_config" {"780321" {"workshop" "412"}}\n',
        f"{config}/notes.vdf": b'"note" "Example controller files"\n',
    }


class LeftBehind(EditError):
    """Writing the example stopped half way, and a file of it could not be taken away again."""


def _take_away(written: Sequence[Tuple[Path, bytes]], made_folders: Sequence[Path]) -> List[Path]:
    """Remove only files and folders created by this run, starting with their contents."""
    stayed: List[Path] = []
    for path, _ in written:
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        except OSError:
            stayed.append(path)
    for folder in reversed(made_folders):
        try:
            folder.rmdir()
        except FileNotFoundError:
            pass
        except OSError:
            if not any(folder in path.parents for path in stayed):
                stayed.append(folder)
    return stayed


def _make_folder(path: Path, made_folders: List[Path]) -> None:
    try:
        path.mkdir()
    except OSError as error:
        raise EditError(f"could not create the folder {path}: {error}") from error
    made_folders.append(path)


def _write_files(folder: Path, files: Dict[str, bytes], written: List[Tuple[Path, bytes]]) -> None:
    for name, data in files.items():
        path = folder / name
        try:
            with open(path, "xb") as handle:
                written.append((path, data))
                handle.write(data)
            read_back = path.read_bytes()
        except OSError as error:
            raise EditError(f"could not write {path}: {error}") from error
        if read_back != data:
            raise EditError(f"{path} did not read back as written")


def _write_tree(folder: Path, files: Dict[str, bytes], written: List[Tuple[Path, bytes]],
                made_folders: List[Path]) -> None:
    """Create each parent before its children and keep track of every folder for cleanup."""
    parents = {parent for name in files for parent in Path(name).parents}
    for parent in sorted(parents):
        _make_folder(folder / parent, made_folders)
    _write_files(folder, files, written)


def write_example(folder: Path) -> List[Tuple[Path, bytes]]:
    """Write the invented files and their game and Steam folders into a new or empty folder.

    When one of the files cannot be written, what this run wrote is taken away again, so that a second
    run is not refused for a folder that is not empty.
    """
    if folder.exists() and not folder.is_dir():
        raise EditError(f"{folder} is a file. Name a folder that does not exist yet")
    if folder.is_dir() and any(folder.iterdir()):
        raise EditError(f"the folder {folder} is not empty. Name a folder that does not exist yet, so that the "
                        "example saves cannot land among saves of your own")
    made = example_saves()
    made[f"profile_survival.{BUILD}"] = example_profile()
    made[f"settings_survival.{BUILD}"] = example_settings()
    made[LAYOUT_FILE] = example_layout()
    made[STEAM_LAYOUT_FILE] = example_steam_layout()
    missing: List[Path] = []
    for parent in (folder, *folder.parents):
        if parent.exists():
            break
        missing.append(parent)
    written: List[Tuple[Path, bytes]] = []
    made_folders: List[Path] = []
    try:
        for parent in reversed(missing):
            _make_folder(parent, made_folders)
        _write_files(folder, made, written)
        _write_tree(folder / GAME_FOLDER, _game_files(), written, made_folders)
        _write_tree(folder / STEAM_FOLDER, _steam_files(), written, made_folders)
    except EditError as error:
        stayed = _take_away(written, made_folders)
        if stayed:
            names = ", ".join(str(path) for path in stayed)
            next_step = "Delete it before the next run"
            if any(path in made_folders for path in stayed):
                next_step = "Choose another empty folder for the next run"
            raise LeftBehind(f"{error}. What was written before could not be taken away again: {names}. "
                             f"{next_step}") from error
        raise
    return written


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Write two invented survival saves, a profile, a settings file, a keypad layout, "
                    "a Steam layout, a game folder and a Steam folder.")
    parser.add_argument("folder", type=Path, metavar="NEW_FOLDER",
                        help="the folder to write into. It must not exist yet, or it must be empty")
    args = parser.parse_args(argv)
    try:
        written = write_example(args.folder)
    except LeftBehind as error:
        print(f"Stopped: {error}", file=sys.stderr)
        return 1
    except (EditError, codec.SaveFormatError) as error:
        print(f"Refused: {error}", file=sys.stderr)
        print("Nothing was written.", file=sys.stderr)
        return 1
    top_files = [(path, data) for path, data in written if path.parent == args.folder]
    for path, data in top_files:
        print(f"Written:  {path}, {len(data):,} bytes")
        print(f"SHA-256:  {hashlib.sha256(data).hexdigest()}")
    for name, kind in ((GAME_FOLDER, "game"), (STEAM_FOLDER, "Steam")):
        folder = args.folder / name
        count = sum(folder in path.parents for path, _ in written)
        print(f"Written:  {folder}, a {kind} folder with {count} invented files")
    print("All these files are invented. No game wrote them, and no game has loaded them.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
