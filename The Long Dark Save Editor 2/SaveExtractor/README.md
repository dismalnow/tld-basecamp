# SaveExtractor

Python tools for The Long Dark survival saves (game v2.44 and later). One tool here changes
a save file, `tld_save_apply.py`, and only after a checked backup. The readers only read,
and the editor writes its result to a new file. Python 3.9 or newer. Standard library only,
with two exceptions: the wiki helper needs the `requests` package, and the reader of the
game's own files needs `UnityPy`.

| File | What it does |
|---|---|
| `tld_save_reader.py` | Lists every item in a save, as a summary or a CSV |
| `tld_units.py` | Converts the weights and volumes in the listings to pounds and US gallons |
| `test_tld_save_reader.py` | Tests for `tld_save_reader.py`: where it writes its CSV, its region labels, how it decompresses, the weight, liters and calories it reads, the pounds and US gallons it makes of them, and the item names it shows |
| `tld_taxonomy.py` | The item table: category for each `GEAR_` prefab, where the prefab comes from, and the game's display name where a source states it |
| `test_tld_taxonomy.py` | Tests for the display names in `tld_taxonomy.py` |
| `tld_prefab_diff.py` | Checks the item table against saves and the game's own item catalogs |
| `tld_wiki_updater.py` | Lists items on the game's wiki that the item table does not cover. Needs internet access and the `requests` package |
| `test_tld_wiki_updater.py` | Tests for `tld_wiki_updater.py`. They need the `requests` package and never reach the wiki |
| `missing_prefabs.json` | The wiki helper's last report, written by its `--patch` option |
| `tld_game_names.py` | Reads the item names from an installed game and compares them with the item table. Needs the `UnityPy` package |
| `test_tld_game_names.py` | Tests for `tld_game_names.py`. They need neither the game nor `UnityPy`: a stand-in plays the package |
| `tld_save_codec.py` | Decodes a save and encodes it again, exactly. Its `verify` command checks that a save rebuilds byte for byte |
| `test_tld_save_codec.py` | Tests for `tld_save_codec.py` |
| `tld_save_edit.py` | Changes a save and writes the result to a new file. One value of one inventory item: its count, its condition, the liquid it holds, the calories left in it, or the rounds loaded in it. Or the condition of every inventory item at once. Or one item taken out of the inventory, or another one of an item added to it, or an item added that the inventory does not hold, from a file of item records or from another save. Or the player's own values: condition, calories, and the bars for thirst, fatigue and cold. Or the points of one skill. Or an end to hypothermia, sprains and burns. Or the place where the character stands. Its `build-records` and `catalog` commands make and list a file of item records |
| `test_tld_save_edit.py` | Tests for `tld_save_edit.py` |
| `test_tld_game_feats.py` | Tests for the save editor's `feats` and `set-feats` commands |
| `tld_trader.py` | Reports the Trader's trust, offers, talks and trade under way in a save |
| `tld_save_edit.py set-trust` | Changes the Trader's current trust in a new save file |
| `tld_trader_data.py` | The game's limits, unlocks and goods for the Trader |
| `test_tld_trader.py` | Tests for the Trader's tables and reports |
| `tld_profile.py` | Lists feat progress in a survival profile and writes an edited copy |
| `tld_feats.py` | The names and counter limits of the survival feats |
| `test_tld_profile.py` | Tests for the profile listing and edits |
| `tld_settings.py` | Lists survival options and bindings, and writes a copy with one option or key changed |
| `tld_mod_keys.py` | Lists mod keys, shared settings and matches with the game's keyboard and mouse, and checks the layout of a keypad against them |
| `tld_options.py` | Fields, kinds and word choices for survival options and custom graphics settings |
| `tld_keys.py` | Action, key, mouse and modifier names for survival bindings |
| `tld_pad.py` | Lists what each control of a pad does in the game's own maps |
| `tld_pad_data.py` | The game's maps for a standard gamepad and five named pads, from the game's data |
| `tld_pad_game.py` | Reads those maps from an installed game and compares them with the tables. Needs `UnityPy` |
| `tld_steam_layout.py` | Finds a game's controller layouts in Steam and lists the controls in each set |
| `test_tld_settings.py` | Tests for the settings listings and binding names |
| `test_tld_mod_keys.py` | Tests for mod key listings, DLL names, matches with game bindings and the layout check |
| `test_tld_pad.py` | Tests for the pad listing and its tables |
| `test_tld_pad_game.py` | Tests for the comparison of the pad tables with an installed game |
| `test_tld_steam_layout.py` | Tests for finding Steam layouts and listing them by control or by action |
| `test_tld_settings_edit.py` | Checks the option and key tables, edits, refusals and exact rebuild proofs |
| `tld_item_records.jsonl` | The item records that `add-item` and `catalog` read: one inventory entry for each of 432 kinds of item, without the values that belong to a save. `build-records` made it |
| `tld_save_apply.py` | Applies or restores a save, survival profile or settings file after a checked backup |
| `test_tld_save_apply.py` | Tests for `tld_save_apply.py` |
| `test_tld_apply_profile.py` | Tests for applying and restoring a survival profile |
| `test_tld_apply_settings.py` | Tests for applying and restoring survival settings |
| `tld_example_save.py` | Writes invented saves, a profile, settings and layouts, plus game and Steam folders |
| `test_tld_example_save.py` | Tests for `tld_example_save.py` |
| `test_readme_examples.py` | Checks this guide's output against the invented files |
| `ROADMAP.md` | What gets built next, in what order, and where each piece stands |

Run the commands below from this folder. From anywhere else, put this folder's full
path in front of the script name, or Python will not find the script.

## An example save to try the tools on

```powershell
python tld_example_save.py "$env:TEMP\tld-example"
$save = "$env:TEMP\tld-example\sandbox1"
python tld_save_edit.py items $save
```

`tld_example_save.py` writes two invented saves, a profile, a settings file, a keypad layout, a Steam layout,
a game folder and a Steam folder into a new or empty folder.

```text
Written:  C:\Users\you\AppData\Local\Temp\tld-example\sandbox1, 6,606 bytes
SHA-256:  75286b5b1e45aeddb664f9cebbb7e6655cf88d9d57e9d4d0b34649ba315595c1
Written:  C:\Users\you\AppData\Local\Temp\tld-example\sandbox2, 5,499 bytes
SHA-256:  985cbc610ce322b8d71700b15a85e0c779bc8a716e1b425a6424dfe79aed61ea
Written:  C:\Users\you\AppData\Local\Temp\tld-example\profile_survival.189457, 1,045 bytes
SHA-256:  0c1cf54a5b2e0286b35ee1c799d07cd30c947c6818bf7d61b39b0cba91ea518b
Written:  C:\Users\you\AppData\Local\Temp\tld-example\settings_survival.189457, 1,870 bytes
SHA-256:  fdb1e19cada1f405b6ba78fd63e6f8bde18103dc9b597801520044f3a4b24143
Written:  C:\Users\you\AppData\Local\Temp\tld-example\keypad.json, 315 bytes
SHA-256:  8947f6dabd45f831ba3857ea26ef6c671097f4baba7d6c2e9238398d7a8d6f5f
Written:  C:\Users\you\AppData\Local\Temp\tld-example\steam-layout.vdf, 7,999 bytes
SHA-256:  d83523089d39fa0010d14f1c2478cfc9982b7b84fa2909943c22d06cf7c3fca0
Written:  C:\Users\you\AppData\Local\Temp\tld-example\TheLongDark, a game folder with 11 invented files
Written:  %LOCALAPPDATA%\Temp\tld-example\Steam, a Steam folder with 6 invented files
All these files are invented. No game wrote them, and no game has loaded them.
```

- `sandbox1` is a small survival save: a character in a gas station with 24 items, a sprained
  ankle and two photos. The examples below read and change this one.
- `sandbox2` holds a few other items. It is the second save where an example needs one.

- `profile_survival.189457` holds invented feat progress shared between games.
- `settings_survival.189457` holds invented options and keyboard and mouse bindings. The game keeps its
  own settings in a separate folder, as described under [The game's settings](#the-games-settings).
- `keypad.json` is the invented layout of a keypad with five buttons, for
  [Check the layout of a keypad](#check-the-layout-of-a-keypad).
- `steam-layout.vdf` is an invented Steam controller layout with two sets, for
  [What a layout of Steam does](#what-a-layout-of-steam-does).
- `TheLongDark` is an invented game folder. Its `Mods` folder holds five JSON settings files and five
  empty files that stand in for mod DLLs. `UserData` holds the item lists for HotkeyMod's keys.
- `Steam` holds three downloaded layouts and one account's choices. Two layouts belong to The Long Dark.

Nothing in these files comes from a game that somebody played. The numbers are invented. The
items are records from `tld_item_records.jsonl`, which hold an item as it was (its condition,
fuel, calories) and nothing that belongs to a save. No game wrote these files and no game has
loaded them. They are for the tools here, so keep them out of the game's save folder.

The outputs for saves, profiles, settings, mod keys and the keypad and Steam layouts come from these
invented files, so each example can be run as it stands. `test_readme_examples.py` runs them all and compares
what they print with this guide. `items` lists what `sandbox1` carries:

```text
entry  item                         count  condition
    0  GEAR_WaterSupplyPotable                100.0%
    1  GEAR_WaterSupplyNotPotable             100.0%
    2  GEAR_WoodMatches                23     100.0%
    3  GEAR_Hatchet                            84.2%
    4  GEAR_WoolSweater                        79.0%
    5  GEAR_CottonHoodie                       57.0%
    6  GEAR_BasicBoots                        100.0%
    7  GEAR_Crackers                          100.0%
    8  GEAR_BeefJerky                         100.0%
    9  GEAR_EnergyBar                         100.0%
   10  GEAR_BirchbarkTea                      100.0%
   11  GEAR_Revolver                          100.0%
   12  GEAR_Rifle                             100.0%
   13  GEAR_RifleAmmoBox                8     100.0%
   14  GEAR_Camera                            100.0%
   15  GEAR_FilmBoxColour              11     100.0%
   16  GEAR_LampFuel                          100.0%
   17  GEAR_JerrycanRusty                     100.0%
   18  GEAR_BottleHydrogenPeroxide            100.0%
   19  GEAR_Stick                       5     100.0%
   20  GEAR_Torch                              62.0%
   21  GEAR_BedRoll                           100.0%
   22  GEAR_BottleAntibiotics           6     100.0%
   23  GEAR_Prybar                             95.2%
24 inventory items in sandbox1.
```

Things to know about the examples:

- To work on a save of your own, point `$save` at it and leave the rest of a command as it is.
  Your save holds other items, so take the item names and the entry numbers from its own
  listings.

  ```powershell
  $save = "$env:LOCALAPPDATA\Hinterland\TheLongDark\Survival\sandbox1"
  ```

- Most save edits below write `sandbox1.edited` into your temp folder. The Trader example writes
  `sandbox2.edited`. An edit never writes over a file. Before repeating an example, remove its output
  file, for example with `Remove-Item "$env:TEMP\sandbox1.edited"`.
- The outputs show Windows paths, with `C:\Users\you` as the home folder.
- `tld_example_save.py` never writes over a file. When it cannot write all of its files, it takes away
  what it wrote and the folders it made, so a second run can use the same path.

## Read a save

```powershell
python tld_save_reader.py $save --summary
python tld_save_edit.py weights $save
python tld_save_edit.py feats $save
python tld_save_reader.py $save --csv
python tld_save_reader.py $save --out items.csv
python tld_save_reader.py $save --out items.csv --include-unsearched
```

`--csv` writes the item list to `TLD-save-reports` in your home folder, in a file named
after the save: `C:\Users\you\TLD-save-reports\sandbox1.csv`. The folder is made when it
is missing, and a new run replaces the earlier report for that save. `--out` writes the
CSV to the file you name. Nothing is written to the game's save folder unless you point
`--out` there.

`--include-unsearched` adds the loot waiting in containers you have not opened yet. That
is a spoiler, so it is off by default.

### CSV columns

| Column | Meaning |
|---|---|
| `region`, `location` | Where the item is. Region names are the game's own, so the region around the town of Milton is `Mountain Town`. A zone that joins two regions has no region in the game, so it shows its own name: `Ravine`, `Crumbling Highway`, `Cinder Hills Coal Mine`, `No. 3 Coal Mine`. A building that the game uses in several regions, such as a trailer, gets the region of the outdoor zone whose door leads to it. `region` is blank for what you carry, and when the region cannot be determined |
| `location_type` | `player_inventory`, `floor`, `scripted` (placed by the game, not interactive yet), `container`, `container_unsearched` |
| `container` | Container name, for items in containers |
| `category`, `subcategory` | From `tld_taxonomy.py`. `Unknown` means the prefab is not in the table |
| `item` | The name the game gives the item, where the item table has it: `Acorn Bannock` for `GEAR_CookedBannockAcorn`. Otherwise a name made from the prefab name: `Dried Mangos` for `GEAR_DriedMangos`. The word for the item's condition, which the game's inventory puts in front (`Gourmet Acorn Bannock`, `New Beef Jerky`), is left out |
| `prefab` | The `GEAR_` prefab name, exactly as the save stores it. Two prefabs can share one display name, so this is the column that tells items apart |
| `count`, `condition_pct` | Stack size and condition. Both are unknown for unsearched loot |
| `x`, `y`, `z` | Position in the scene |
| `source` | `base`, `DLC01` (Tales from the Far Territory), `DLC02` (Iron Road), `mod:<pack>`, or `legacy` |
| `unit_weight_kg` | Stored kg per item or pack, confirmed in game. See [Carried weight](#carried-weight). |
| `liters` | Liquid the item holds, in liters: the water you carry, a bottle or can, or the fuel in a lamp. Blank when the item holds none, or the game has not set the amount yet |
| `calories` | Calories left in one unit of a food item |
| `unit_weight_lb` | The same stored weight in pounds. Blank when `unit_weight_kg` is blank |
| `gallons` | Liquid the item holds in US gallons. Blank when `liters` is blank |

`unit_weight_kg` is the weight of a whole item or one full pack, such as 1 stick, 12 matches
or 6 pills. It is blank when the save stores no weight, as for water, other liquids, powders,
papers and keys. The game keeps the same number for a food item
that is half eaten, and it does not include the liquid inside a container. So the sum of
these weights is not the carried weight that the game shows. `weights` works that weight out
for the inventory.

### US units in the listings

One US gallon is exactly 3.785411784 liters. One pound is exactly 0.45359237 kilograms.
The listings round the stored metric amount to two decimal places, convert it, then cut off
after two decimals, as the game does. The CSV rounds kilograms and liters to three decimals
independently. Near a rounding boundary, starting from that CSV value can give a different result.

These readings were taken in the game, on v2.60. Water weighs one kilogram per liter. The CSV
reports pounds only when the item has a stored weight.

| Amount | Rounded metric amount | Conversion to five decimals | The game showed |
|---|---|---|---|
| 1.087399904 L | 1.09 L | 0.28795 gal | 0.28 gal |
| 3.590625696 L of water | 3.59 L, 3.59 kg | 0.94838 gal, 7.91460 lb | 0.94 gal, 7.91 lb |
| 2.5 L of water | 2.50 L, 2.50 kg | 0.66043 gal, 5.51156 lb | 0.66 gal, 5.51 lb |
| An item of 0.03 kg | 0.03 kg | 0.06614 lb | 0.06 lb |
| 2.2758 L of water | 2.28 kg | 5.02654 lb | 5.02 lb |
| 23 wood matches, 0.191666... kg | 0.19 kg | 0.41888 lb | 0.41 lb |
| Storm lantern with fuel, 1.764612608 kg | 1.76 kg | 3.88014 lb | 3.88 lb |
| Jerry can with fuel, 1.373607168 kg | 1.37 kg | 3.02033 lb | 3.02 lb |

Every reading agrees with this rule. Converting the exact amounts and cutting would give
5.01 lb for the 2.2758 L of water, 0.42 lb for the matches and 3.89 lb for the lantern.
The game showed 5.02, 0.41 and 3.88 lb. The three gallon readings fit both rules, so the
listings use the rule from weights for gallons until a volume reading settles it independently.
For an amount exactly halfway between hundredths, the listings round half up. The readings
so far give the same result with half up and half to even.

### Carried weight

Run `python tld_save_edit.py weights $save` to see what each inventory entry weighs and how
much you carry. For the example save:

```text
entry  item                         count    kg    lb  how
    0  GEAR_WaterSupplyPotable             2.00  4.40  2 L
    1  GEAR_WaterSupplyNotPotable          0.50  1.10  0.5 L
    2  GEAR_WoodMatches                23  0.19  0.41  23 of a pack of 12
    3  GEAR_Hatchet                        1.50  3.30
    4  GEAR_WoolSweater                    0.25  0.55
    5  GEAR_CottonHoodie                   0.25  0.55  worn: 0.19 kg in the total
    6  GEAR_BasicBoots                     1.00  2.20  worn: 0.75 kg in the total
    7  GEAR_Crackers                       0.10  0.22
    8  GEAR_BeefJerky                      0.05  0.11  175.0 of 350.0 calories
    9  GEAR_EnergyBar                      0.10  0.22
   10  GEAR_BirchbarkTea                   0.10  0.22
   11  GEAR_Revolver                       1.50  3.30  not checked: rounds in a weapon
   12  GEAR_Rifle                          4.00  8.81  not checked: rounds in a weapon
   13  GEAR_RifleAmmoBox                8  0.16  0.35  8 of a pack of 5
   14  GEAR_Camera                         0.00  0.00
   15  GEAR_FilmBoxColour              11  0.18  0.39  11 of a pack of 6
   16  GEAR_LampFuel                       0.19  0.41  0.11630746 L at 0.8 kg per liter
   17  GEAR_JerrycanRusty                  1.37  3.02  1.59200896 L at 0.8 kg per liter
   18  GEAR_BottleHydrogenPeroxide         0.70  1.54  0.5 L at 1.4 kg per liter
   19  GEAR_Stick                       5  0.75  1.65
   20  GEAR_Torch                          0.30  0.66
   21  GEAR_BedRoll                        1.00  2.20
   22  GEAR_BottleAntibiotics           6  0.10  0.22  6 of a pack of 6
   23  GEAR_Prybar                         1.00  2.20
Carried: 16.98 kg, 37.43 lb
Not checked in the game: rounds in a weapon
24 inventory items in sandbox1.
```

`entry` is the inventory position and `item` is the saved prefab name, as in `items`. A stack
shows its unit count. The `kg` and `lb` columns give the full weight of that entry, including
its contents. The `how` column explains the pack, calories, liquid and worn clothing calculations
that apply. `Carried` is the inventory weight, and the last line gives the number of entries.
The line between them repeats each `not checked` note: see the table below. The total covers the
inventory alone. The character's carrying limit is a separate figure.

- The save stores an item's base weight in billionths of a kilogram. Older saves can write the
  same number with an exponent. A missing weight counts as zero. In real saves, an item that
  holds no weight is one to which the game's v2.60 data gives a base weight of zero, or one that
  this data does not hold.
- For a stack, multiply the stored weight by the count and divide by the units in a full pack.
  The game's v2.60 data gives the pack sizes in `StackableItem.m_DefaultUnitsInItem`.
  Most packs are one unit. The matches, antibiotics and rifle ammunition below confirm larger packs.
- For partly eaten food, multiply by the calories remaining divided by the calories in a whole
  unit, as recorded in the save. The jerky reading confirms the proportion. A missing or zero
  whole-unit figure leaves the base weight as it is.
- Add the liquid's liters times its weight per liter. The game's v2.60 liquid data gives
  0.8 kg/L for kerosene, 1.4 for antiseptic and 1 for water and the other liquids. The jerry can
  and antiseptic readings agree. The lamps name no liquid in the data. The storm lantern reading
  confirms the kerosene figure for its fuel.
- A worn piece of clothing shows its full weight on its own line. The total counts 75% of
  its weight, the game's `m_ClothingWeightWhenWornModifier`. Round each entry's contribution
  to hundredths of a kilogram after this adjustment, then add. In the inventory of the readings
  below, with the hoodie worn, the unrounded weights add up to about 20.422667 kg, which would
  show as 45.01 lb. The game showed 45.08 lb: 20.45 kg, the sum of the rounded weights. The three
  other totals below fit in the same way, and none of the four fits the unrounded sum.
- The camera held six shots throughout the four total readings. Loaded film added no weight.

These are screen readings from game v2.60. The sticks, the matches, the antibiotics, the jerry
can, the antiseptic and the worn hoodie are in the example save in the same state, and the listing
above gives them the same kilograms and pounds. The pound conversion starts from the rounded
kilograms. Each total in the second column is already the sum of rounded contributions.

| On screen | Weight worked out (kg) | Rounded kg | Conversion (lb) | Game (lb) |
|---|---:|---:|---:|---:|
| 5 sticks | 0.75 | 0.75 | 1.65347 | 1.65 |
| 23 wood matches | 0.191666... | 0.19 | 0.41888 | 0.41 |
| 6 antibiotics | 0.1 | 0.10 | 0.22046 | 0.22 |
| 5 rifle rounds in a stack | 0.1 | 0.10 | 0.22046 | 0.22 |
| Jerry can with 1.59200896 L of kerosene | 1.373607168 | 1.37 | 3.02033 | 3.02 |
| 0.5 L of antiseptic | 0.7 | 0.70 | 1.54324 | 1.54 |
| Storm lantern with 0.95576576 L of fuel | 1.764612608 | 1.76 | 3.88014 | 3.88 |
| Hoodie, worn | 0.25 | 0.25 | 0.55116 | 0.55 |
| Hoodie, taken off | 0.25 | 0.25 | 0.55116 | 0.55 |
| Jerky, 175.284271 of 350 calories | 0.050081... | 0.05 | 0.11023 | 0.11 |
| Inventory, hoodie worn | 20.45 | 20.45 | 45.08453 | 45.08 |
| Inventory, hoodie taken off | 20.51 | 20.51 | 45.21681 | 45.21 |
| After eating half the jerky, hoodie worn | 20.40 | 20.40 | 44.97430 | 44.97 |
| Same, hat and scarf taken off | 20.44 | 20.44 | 45.06249 | 45.06 |

A `not checked` note marks a weight that still needs an in-game comparison. The row uses the
known rules and the listing repeats each distinct note below the total.

| Note on the row | How the row is counted |
|---|---|
| `food with more calories than a whole one` | Uses the whole item's weight. |
| `liquid whose amount the save does not set` | Adds no liquid weight for the negative stored amount. |
| `liquid amount not written as a whole number` | Counts the number as billionths of a liter, as `liquids` lists it. Another editor may have meant liters: `3.0` would then be 3 liters and 3 kg of water, not 0.000000003 L. See [Liters](#liters). |
| `powder`, `spray paint`, `quarter or carcass` | The effect of the amount in its own record is unknown. |
| `tool with a tool belt worn` | Counts the tool at full weight. |
| `rifle with a rifle scabbard worn` | Counts the rifle at full weight. |
| `rounds in a weapon` | Adds no weight for rounds loaded in a firearm. |

The game data says a worn belt halves the weight of up to three eligible tools and a worn scabbard
halves the weight of one eligible rifle. Which tools the belt picks when more qualify is unknown.
Neither discount has a screen reading. Wet clothing counts as dry. The game data gives no weight
for wetness, and its effect on screen has yet to be checked.

The base weight is the one the save holds. In a real save that another editor has written, a
stack of painkillers and a stack of bandages hold `0.0`, and the game's data gives each 0.1 kg.
The listing shows 0.00 for them. What the game shows for them is not known.

## Check that a save can be rebuilt exactly

`tld_save_codec.py` decodes every layer of a save, encodes it again, and compares the
result with the original file, byte for byte. It is the safety check for any future tool
that changes a save: an edit can only be trusted if an unedited save comes back identical.

```powershell
python tld_save_codec.py verify "$env:TEMP\tld-example"
python tld_save_codec.py verify $save
python tld_save_codec.py verify "$env:LOCALAPPDATA\Hinterland\TheLongDark\Survival"
```

Given a folder, it checks the save files directly inside it (`sandbox1`, `challenge3`,
`ep1sandbox2` and so on) and ignores everything else. The last command checks every save of the
game: allow about a second per save. For the example folder the tool prints:

```text
sandbox1        6,606 bytes    3 entries      111 documents  IDENTICAL
sandbox2        5,499 bytes    3 entries       56 documents  IDENTICAL
2 of 2 saves rebuild byte for byte.
```

| Result | Meaning |
|---|---|
| `IDENTICAL` | The rebuilt save is byte for byte the original |
| `FAILED` | It is not. The next line says why |

Exit code 0 means every save was identical, 1 means at least one failed, and 2 means a
path was wrong.

Two things make an exact rebuild possible:

- Numbers are kept exactly as the game wrote them. The game writes forms such as
  `2.5E-05`, which Python's `json` module would write back as `2.5e-05`.
- The compressor is a port of `Helpers\CLZF.cs` in this repository. It produces the same
  bytes as the game's own compressor. The license notice of that file is reproduced in
  `tld_save_codec.py`, next to the port.

A document that cannot be written back identically is refused. Nothing is changed silently.

Checked on real saves written by game changelists 157357 to 189457 (v2.60): every one rebuilds
byte for byte.

## Change one value in the inventory

`tld_save_edit.py` changes one value in a save and writes the result to a new file. The
save you name is only read. Each command works on one item, except `repair-all`, which works
on the whole inventory.

| Command | What it changes | Tested in the game |
|---|---|---|
| `set-count` | The count of a stack | Yes, on game v2.60 |
| `set-condition` | The condition of an item, or of a whole stack | Yes, on game v2.60 |
| `set-liters` | The liquid an item holds | Yes, on game v2.60 |
| `set-calories` | The calories left in a food item | Yes, on game v2.60 |
| `set-rounds` | The rounds loaded in a rifle, a revolver or a distress pistol, or the shots of film in a camera | Yes, on game v2.60 |
| `repair-all` | The condition of every item below 100% | Yes, on game v2.60 |
| `remove-item` | One item, or one whole stack, leaves the inventory | Yes, on game v2.60 |
| `copy-item` | Another one of an item the inventory holds is added | Yes, on game v2.60 |
| `add-item` | An item is added, from the item records or from the inventory of another save | Yes, on game v2.60 |

### Count

```powershell
python tld_save_edit.py stacks $save
python tld_save_edit.py set-count $save --item GEAR_WoodMatches --count 40 --out "$env:TEMP\sandbox1.edited"
```

`stacks` lists every stack with its entry number, item name, count and condition. When the
inventory holds more than one stack of an item, add `--entry` with the number from that list.

```text
Save:     sandbox1, 6,606 bytes, passes the exact rebuild check
Item:     GEAR_WoodMatches, inventory entry 2
Change:   count 23 -> 40
Checked:  the edited save differs from the original in exactly this one value
Checked:  2 of 3 entries are byte for byte unchanged (all except global)
Written:  C:\Users\you\AppData\Local\Temp\sandbox1.edited, 6,595 bytes
SHA-256:  8eaa68d04c991122e735adb7d9f6334221bda491f6346e6315ea74e4b38e58d1
sandbox1 itself was not changed.
```

### Condition

```powershell
python tld_save_edit.py items $save
python tld_save_edit.py set-condition $save --item GEAR_WoolSweater --condition 100 --out "$env:TEMP\sandbox1.edited"
```

`items` lists everything in the inventory, stacks or not, with the same columns as
`stacks`. The condition is in percent, from 1 to 100, and may have decimals (`62.5`). For
a stack it applies to the whole stack. When the inventory holds more than one of an item,
add `--entry` with the number from that list.

```text
Save:     sandbox1, 6,606 bytes, passes the exact rebuild check
Item:     GEAR_WoolSweater, inventory entry 4
Change:   condition 79.0% -> 100.0% (stored as 0.7895368 -> 1.0)
Checked:  the edited save differs from the original in exactly this one value
Checked:  2 of 3 entries are byte for byte unchanged (all except global)
Written:  C:\Users\you\AppData\Local\Temp\sandbox1.edited, 6,583 bytes
SHA-256:  67f770549d036eab5908e341eaebe751edb42ae4502d1aeb69853d27ebdd130c
sandbox1 itself was not changed.
```

A ruined item (condition 0) is refused: the game keeps more than the condition for it.
`set-condition` also refuses a torch or a flare that has burned. The save keeps its burn
time next to its condition, and changing the condition alone would leave the old burn time.

### Liters

Tested in the game, on v2.60: the water the character carries went from 2 to 2.5 liters. The
game kept the number, the character drank from it, and the game wrote back what was left.

```powershell
python tld_save_edit.py liquids $save
python tld_save_edit.py set-liters $save --item GEAR_WaterSupplyPotable --liters 2.5 --out "$env:TEMP\sandbox1.edited"
```

`liquids` shows liters and US gallons for the water you carry, bottles and cans, and the
fuel in a lamp. When the game has yet to set an amount, liters reads `not set` and gallons
is blank. `set-liters` takes liters from 0 to 999, with up to nine decimal places. When the
inventory holds more than one of an item, add `--entry` with the number from that list.

```text
entry  item                         liters      gallons
    0  GEAR_WaterSupplyPotable      2           0.52
    1  GEAR_WaterSupplyNotPotable   0.5         0.13
   16  GEAR_LampFuel                0.11630746  0.03
   17  GEAR_JerrycanRusty           1.59200896  0.42
   18  GEAR_BottleHydrogenPeroxide  0.5         0.13
5 items that hold liquid among 24 inventory items in sandbox1.
```

```text
Save:     sandbox1, 6,606 bytes, passes the exact rebuild check
Item:     GEAR_WaterSupplyPotable, inventory entry 0
Change:   liters 2 -> 2.5 (stored as 2000000000 -> 2500000000)
Checked:  the edited save differs from the original in exactly this one value
Checked:  2 of 3 entries are byte for byte unchanged (all except global)
Written:  C:\Users\you\AppData\Local\Temp\sandbox1.edited, 6,581 bytes
SHA-256:  55376eabdc0697b18221def53923da5e4e9a8d350510e444eea982f22785b674
sandbox1 itself was not changed.
```

What the tool does not know: how much an item can hold. It will write 5 liters into a
half-liter bottle, and what the game makes of that is untested. An item whose record holds
no amount at all, such as unsafe water when you carry none, is refused, because setting it
would add a field and not change a value.

The game writes an amount as a whole number of billionths of a liter, and so does
`set-liters`: 2.5 liters is `2500000000`. An amount with a decimal point or an exponent,
such as `3.0` or `4E+08`, is not written the way the game writes it. The old C# editor
keeps these amounts as liters, so the tool cannot tell whether such a number means liters
or billionths. `liquids` lists it as billionths, like every other amount, and `set-liters`
refuses to change it. Real saves hold such amounts only where they carry the marks of the C#
editor. A new amount with more than nine decimal places is refused as well, however many digits
it has. Zeros at the end do not count.

### Calories

Tested in the game, on v2.60: a Beef Jerky went from 350 to 175 calories, and the game showed
175.

```powershell
python tld_save_edit.py foods $save
python tld_save_edit.py set-calories $save --item GEAR_Crackers --calories 300 --out "$env:TEMP\sandbox1.edited"
```

`foods` lists the inventory items with calories. `calories` is what is left, exactly as the
save holds it. `full` is the save's figure for an untouched item. The new amount runs from 1
to 9999 and may have decimals. When the inventory holds more than one of an item, add
`--entry` with the number from that list.

```text
entry  item               count  calories  full
    7  GEAR_Crackers                600.0  600.0
    8  GEAR_BeefJerky               175.0  350.0
    9  GEAR_EnergyBar               500.0  500.0
   10  GEAR_BirchbarkTea            100.0  100.0
4 items with calories among 24 inventory items in sandbox1.
```

```text
Save:     sandbox1, 6,606 bytes, passes the exact rebuild check
Item:     GEAR_Crackers, inventory entry 7
Change:   calories 600.0 -> 300.0
Checked:  the edited save differs from the original in exactly this one value
Checked:  2 of 3 entries are byte for byte unchanged (all except global)
Written:  C:\Users\you\AppData\Local\Temp\sandbox1.edited, 6,589 bytes
SHA-256:  6a11fe6d8ef2b2da1470a9e37e1849459d17f9eb3a0fcc7ce3184ef90611e202
sandbox1 itself was not changed.
```

Things to know about calories:

- The amount is stored as a 32-bit float, the way the game writes it (checked against every
  food item in the inventories of real saves). A number with more digits than such a float
  holds is rounded, and the `Change` line shows what was written: `1234.56789` becomes
  `1234.56787`.
- For a stack, the save keeps one figure, the calories of one unit, and that is the figure
  that changes. The `Change` line then ends with `per unit, in a stack of 3`. In the real
  saves checked, every stack of two or more holds untouched food, so what the game does with
  a stack of partly eaten food is unknown.
- `full` is not a limit. Cooked fish in a real save hold more than that figure, and the tool
  writes more than it too.
- Only the calories change. The stored weight stays as it is, which is what the game does
  itself: in a real save, partly eaten pieces of cooked moose have the same stored weight as
  the whole ones next to them. Whether a package is open is left alone too.
- The lowest amount is 1, because the game removes an item with nothing left. To take an item
  out of the inventory, use `remove-item`.

### Rounds

Tested in the game, on v2.60: Vaughn's Rifle went from 0 to 10 rounds. The game showed 10 in
the rifle, and the loose rounds in the inventory were as before.

```powershell
python tld_save_edit.py weapons $save
python tld_save_edit.py set-rounds $save --item GEAR_Rifle --rounds 10 --out "$env:TEMP\sandbox1.edited"
```

`weapons` lists the inventory items that can hold rounds: the rounds loaded, the spent
casings still in the weapon, and how many rounds it holds at once. `set-rounds` takes the new
number of loaded rounds, from 0 to what the weapon holds. When the inventory holds more than
one of a weapon, add `--entry` with the number from that list.

```text
entry  item           rounds  spent casings  holds
   11  GEAR_Revolver       5              1      6
   12  GEAR_Rifle          2              0     10
   14  GEAR_Camera         3              0      6
3 items that can hold rounds among 24 inventory items in sandbox1.
```

```text
Save:     sandbox1, 6,606 bytes, passes the exact rebuild check
Item:     GEAR_Rifle, inventory entry 12
Change:   rounds 2 -> 10 (GEAR_Rifle holds 10)
Checked:  the edited save differs from the original in exactly this one value
Checked:  2 of 3 entries are byte for byte unchanged (all except global)
Written:  C:\Users\you\AppData\Local\Temp\sandbox1.edited, 6,603 bytes
SHA-256:  21bb1a6276e41e7ec37665b1984f4764f6133915427607d2bc37d1588e451345
sandbox1 itself was not changed.
```

Things to know about rounds:

- A save keeps the loaded rounds as a list, with one number for each round. Every loaded
  round in the real saves checked is `100`, so a round that is added is written as `100`. Rounds
  that are taken out come off the end of the list. The one value that changes is that list,
  and the tool checks every round in it after the edit.
- A save does not say how many rounds a weapon holds. The clip sizes in the game's own data,
  v2.60, are 10 for each of the five rifles, 6 for each of the four revolvers, 1 for the
  distress pistol and 6 for the camera. In real saves, a loaded rifle held 10 rounds, and
  rounds and spent casings added up to 6 in each revolver that held casings. A camera had 3
  shots left after 3 photos. Every distress pistol checked was empty.
- A revolver keeps its spent casings in the cylinder until it is reloaded. The tool leaves
  them alone, so the rounds must fit next to them: with one spent casing, as in the revolver
  of the example, at most 5. Reload the revolver in the game to drop the casings.
- The loose ammunition you carry does not change. Rounds are added to the weapon or taken
  out of it, and nothing else is touched. Whether the weapon is jammed is left alone too.
- `weapons` lists the camera and `set-rounds` changes its shots as described in
  [Film and photos](#film-and-photos).

### Film and photos

A camera holds 6 shots. One box of film contains the 6 shots for a reload. The three kinds
are FastFilm-500 (color), FastFilm-500BW (black and white) and FastFilm-500SPA (sepia).

The camera keeps its film in the same record a gun uses for loaded rounds, `m_WeaponItemSerialized`.
Its `m_Clip` list holds one `100` for each shot left. In a real save the player loaded color
film and took three photos. The list then held `[100, 100, 100]`. An empty camera holds `[]`.

The camera's record names its kind of film with a number, `m_SelectedAmmoIndex`. A camera with
black-and-white film holds `1`. For color film the save leaves the number out. The game's own
data lists the kinds in the order color, black and white, sepia, so `2` should be sepia. No
save at hand holds a camera with sepia film.

`set-rounds` changes the number of shots left, from 0 to 6. It leaves the kind alone, so the
shots it adds are of the kind the camera holds: color in a camera that names no kind.
`photos` shows the kind of film. `set-rounds` cannot choose it.

```powershell
python tld_save_edit.py set-rounds $save --item GEAR_Camera --rounds 6 --out "$env:TEMP\sandbox1.edited"
```

Tested in the game, on v2.60: an empty camera went from 0 to 6 shots. The game
showed 6 shots. A photo came out in color and left 5, and the two boxes of film in the
inventory were as before. Shots that the tool adds become film the game counts: when the
player then switched to black-and-white film, the game put the 5 unused shots into the box of
color film, which went from 6 to 11, and loaded the whole box of black-and-white film.

To see the photos taken and the shots left, pass the save to `photos`.

```powershell
python tld_save_edit.py photos $save
```

```text
photo  id        film                day  region                        location
    0  photo1:0  GEAR_FilmBoxColour    2  SCENENAME_MountainTownRegion  SCENENAME_MiltonHouse
    1  photo1:1  GEAR_FilmBoxColour    3  SCENENAME_MountainTownRegion  GAMEPLAY_mtTownCentre
Photos counted for film GearItemData_FilmBoxColour: 2
Photos counted for region MountainTownRegion: 2
Image file photo1: not in the folder of this save
Camera at inventory entry 14: 3 of 6 shots left, film GEAR_FilmBoxColour
2 photos in sandbox1.
```

Each row is one photo from the `m_PhotoManagerSerialized` list in the save's `global` entry.
The first column counts from 0 in the order the photos appear. The next columns give the
saved ID, the film box's item name, the day and the game's keys for the region and location.
An unknown film reference is shown as stored. A blank cell means the save gave no text or
number for that field.

The two count lines in this example come from the game's achievement record,
`m_AchievementManagerSerialized`, also in `global`. Each entry in `m_FilmPhotoCounts` or
`m_RegionPhotoCounts` gives the game's name for the film or region and its saved count.

The images are in a file next to the save. Its name is the part of the photo ID before the
last colon, so both photos here use `photo1`. Each named file gets one line saying whether it
is in the save folder. The example comes without an image file, and the line says so. The tool
never opens an image file. Each camera line gives
its inventory entry, the shots left out of 6 and the kind of film selected in its record.
An unfamiliar index is shown as stored, for example `film kind 7`. Even an empty camera shows
the kind its record names. What the game keeps after the last shot has yet to be seen.
The last line counts the photos in the list.

Saves in one folder share that image file. In a test in the game, a second save took its
first two photos. The game gave them the IDs `photo1:3` and `photo1:4`, after the three photos
of the first save, and `photo1` grew with each photo. So a copy of a save that is put back
with `tld_save_apply.py restore` does not take photos out of the image file, and the tool's
backups hold no images. Copy the image file yourself if you want to keep an older state of it.

Taking a photo also set `m_HasFiredGun` to true in the achievement record of that save, in
which no firearm was fired. What the game uses that field for is not known.

The tool does not read framed photos. The `m_FramedPhotoSerialized` lists in the scene
entries of the real saves checked were all empty, so the form of a saved framed photo is unknown.

### Repair everything

Tested in the game, on v2.60: every item of an inventory that was below 100% went to 100%.
The game showed 100% for the three that were looked at, and in the save the game wrote
afterward none of them is back at its old value. Two stacks of painkillers that had differed
in condition became one stack in the game.

```powershell
python tld_save_edit.py repair-all $save --out "$env:TEMP\sandbox1.edited"
```

`repair-all` sets the condition of every item in the inventory that is below 100% to 100%.
It takes no item name. For each item it follows the rule of `set-condition`, and it leaves
some items alone and counts them in its output.

```text
Save:     sandbox1, 6,606 bytes, passes the exact rebuild check
Change:   condition set to 100% for 9 of the 24 items in the inventory
Left:     14 at 100% already, 0 ruined, 1 burned torches or flares, 0 with a condition this tool does not change
Checked:  the edited save differs from the original in exactly these 9 values
Checked:  2 of 3 entries are byte for byte unchanged (all except global)
Written:  C:\Users\you\AppData\Local\Temp\sandbox1.edited, 6,331 bytes
SHA-256:  8f8a5b59854a5f6ecfaa24762bd1f5e132e8b4bcfa0b7031a77541f14feaeca9
sandbox1 itself was not changed.
```

Things to know about `repair-all`:

- It changes conditions and nothing else. The second check holds for all repaired items at
  once: the edited save must differ from the original in exactly those conditions, each from
  its old value to `1.0`, and in nothing else.
- A ruined item is left alone, as `set-condition` leaves it alone. So is an item whose
  condition is stored in a form the tool does not change.
- A torch or a flare that has burned is left alone too. The save keeps its burn time next to
  its condition, and in the burned torches of real saves the condition is exactly what is left
  of 90 minutes. The torch of the example is made the same way: it has burned 34.2 minutes and
  is at 62%, and the output above counts it. What the game makes of a full condition next to
  that burn time is not known. The C# editor's repair sets every item
  to 100% and marks torches and flares as fresh. `repair-all` skips a torch or a flare that
  has burned, and `set-condition` refuses it.
- Hit points are left alone, as with `set-condition`. The game works them out again from the
  condition when it loads the save.
- No inventory item in the real saves checked is ruined.

### Remove an item

Tested in the game, on v2.60: a Birch Bark Tea was removed. The game did not show it, and the
save the game wrote does not hold it.

```powershell
python tld_save_edit.py items $save
python tld_save_edit.py remove-item $save --item GEAR_Crackers --out "$env:TEMP\sandbox1.edited"
```

`remove-item` takes one item out of the inventory. A stack goes as a whole: to take a few
units out of a stack, use `set-count`. When the inventory holds more than one of an item,
add `--entry` with the number from `items`.

```text
Save:     sandbox1, 6,606 bytes, passes the exact rebuild check
Item:     GEAR_Crackers, inventory entry 7
Change:   removed (condition 100.0%). 23 entries are left in the inventory
Note:     every entry number above 7 is now one lower. Run items again before the next edit
Checked:  the edited inventory is the original one without this entry, and nothing else differs
Checked:  2 of 3 entries are byte for byte unchanged (all except global)
Written:  C:\Users\you\AppData\Local\Temp\sandbox1.edited, 6,497 bytes
SHA-256:  bc47af6abddbbdbcb971c3470dd5b1a20b362dbf927fb6de175885bbe3ea744e
sandbox1 itself was not changed.
```

Things to know about `remove-item`:

- Every entry number above the removed one moves down by one. Run `items` again before the
  next edit.
- The tool leaves some items in place and says why:
  - The two entries that hold the water you carry. Every real save has both. Use
    `set-liters` to empty them.
  - Clothing you are wearing. Take it off in the game first. An item whose clothing record
    the tool cannot read stays as well.
  - The item in your hands, and the last item you held. The save remembers both by the
    item's instance number, and that number would then point at nothing.
  - Any other item whose instance number appears a second time anywhere in the save. In the
    real saves checked that happens only for the item in the hands and the last item held.
  - An item with another item inside it, such as a respirator with its canister, when the
    save holds the instance number of the item inside anywhere outside that inventory entry.
    The item inside goes with the entry, so the same rules apply to its number: it must be a
    whole number of four digits or more, and nothing else in the save may point at it. In
    the real saves checked, nothing else points at the canister of a respirator.
- The two saves differ in one place, the length of the inventory list. The comparison does
  not look inside a list that changed its length, so the tool then checks every item that is
  left against the original list.
- The C# editor removes an item from the list without any of these checks.

### Copy an item

Tested in the game, on v2.60: a Firearm Cleaning Kit was copied. The game showed two. One was
dropped, and the other stayed in the inventory.

```powershell
python tld_save_edit.py items $save
python tld_save_edit.py copy-item $save --item GEAR_Crackers --out "$env:TEMP\sandbox1.edited"
```

`copy-item` adds another one of an item the inventory already holds. The copy goes to the
end of the inventory, so no entry number changes. It is the same as the original in
everything but its instance number: a stack is copied with its count, food with its
calories, a weapon with its rounds. When the inventory holds more than one of an item, add
`--entry` with the number from `items`.

```text
Save:     sandbox1, 6,606 bytes, passes the exact rebuild check
Item:     GEAR_Crackers, inventory entry 7
Change:   copied to a new entry at the end of the inventory, entry 24
Number:   the copy has the instance number -73458. The original keeps -73424
Checked:  the edited inventory is the original one plus this copy, and nothing else differs
Checked:  2 of 3 entries are byte for byte unchanged (all except global)
Written:  C:\Users\you\AppData\Local\Temp\sandbox1.edited, 6,747 bytes
SHA-256:  1ff996fc52324b030bf3b2a192ec4663deb64709b5bc0d2add0fdcee2f7b5677
sandbox1 itself was not changed.
```

Things to know about `copy-item`:

- To add an item the inventory does not hold, use `add-item` below.
- The copy gets an instance number of its own. The number is even and negative, as every
  number is that the game hands out while it runs, in the real saves checked. It is below
  every number in the inventory, and the save holds it nowhere else. An instance number is a
  32-bit whole number, so the copy is refused when no number of -2147483648 or above is
  left for it. The numbers in real saves are far from that limit.
- The tool does not copy some items, and says why:
  - The two entries that hold the water you carry. Use `set-liters` to add water.
  - Clothing you are wearing, because the copy would be worn as well. An item whose clothing
    record the tool cannot read is not copied either.
  - An item whose record names that one item in another way too: a mission object, an item
    with a GUID of its own, or an item with another item inside it, such as a respirator with
    its canister.
- Three things are checked after the copy is made: every original item is still in its
  place, the new item differs from its source in the instance number only, and the save
  holds the new number in that one place.

### Add an item

Tested in the game, on v2.60: seven items that the inventory did not hold were added from the
file of item records: a Hatchet, a stack of 3 Coal, an Energy Bar, Wool Mittens, a Survival Bow,
a container of Lantern Fuel and a Heat Pack. The game showed all seven, the fuel as a second
container next to the one the inventory held. Where it showed a condition, that was the
condition of the record, rounded up to a whole percent. The Hatchet was dropped and picked up,
the mittens were put on, and the Energy Bar was eaten. The save the game wrote afterward no
longer holds the Energy Bar, holds the mittens as worn, and holds the other five as they were
added, with the place and the clock that the game writes for every item.

```powershell
python tld_save_edit.py catalog --find lantern
python tld_save_edit.py add-item $save --item "Storm Lantern" --out "$env:TEMP\sandbox1.edited"
```

`add-item` adds an item that the inventory does not hold. You name the item, and the tool
takes its record from one of two places:

- The file of item records, `tld_item_records.jsonl`, next to `tld_save_edit.py`. It holds
  one record for each kind of item, and `catalog` lists them. `add-item` uses this file
  when you name no other source.
- The inventory of another save, with `--from`. That is the way to an item the file does
  not hold: see "Add an item from another save" below.

Either way the record comes from a save that the game wrote, and the item comes as it was
there: a stack with its count, a lantern with its fuel, food with its calories, and every item
with its condition. The new item goes to the end of the inventory, so no entry number changes.
The save you name is only read.

The file holds 432 kinds of item, of the 695 that have a name in the game's own text: 268
of the base game, 141 of Tales from the Far Territory and 23 of Iron Road. Game build 189457
(v2.60) wrote the records. For an item the file does not hold, name a save that holds it
with `--from`, or build a file from saves of your own: see "The file of item records"
below.

The file is not the whole game, and more than half of it is notes, keys and other
collectibles. By the categories of the item table:

| Category | In the file | With a name in the game |
|---|---|---|
| Notes & Collectibles | 222 | 235 |
| Food | 52 | 141 |
| Tools | 49 | 69 |
| Materials & Crafting | 29 | 47 |
| Clothing | 26 | 94 |
| Medicine & First Aid | 15 | 16 |
| Weapons | 14 | 32 |
| Drinks | 13 | 17 |
| Ammunition & Reloading | 9 | 14 |
| Books & Research | 3 | 28 |
| Internal | 0 | 2 |
| All | 432 | 695 |

```text
name in the game  internal name       count  condition  DLC
Lantern Fuel      GEAR_LampFuel                 100.0%
Storm Lantern     GEAR_KeroseneLampB            100.0%
2 of 432 items in tld_item_records.jsonl fit 'lantern'. Written by game build 189457.
```

```text
Save:     sandbox1, 6,606 bytes, passes the exact rebuild check
Source:   tld_item_records.jsonl, item records of game build 189457
Item:     GEAR_KeroseneLampB (Storm Lantern), condition 100.0%
Change:   added as a new entry at the end of the inventory, entry 24
Number:   the new item has the instance number -73458
Clock:    its 2 clock values are set to the clock of sandbox1, 52.3478546 hours
Place:    it is put where the character stands in sandbox1 and turned the way the character looks: x 4.713862, y 0.0274658, z -2.385127
Checked:  the edited inventory is the original one plus this item, and nothing else differs
Checked:  the new item is the source record with a new instance number, this clock, and the position and the rotation of the character, and nothing else
Checked:  2 of 3 entries are byte for byte unchanged (all except global)
Written:  C:\Users\you\AppData\Local\Temp\sandbox1.edited, 6,711 bytes
SHA-256:  dc746fdc61ff23125a594f2c205ca46f87f7f3bb584b647aaf19efd12a52e3a6
sandbox1 itself was not changed.
```

Things to know about `add-item`:

- `--item` takes the name the game shows or the internal name, in upper or lower case:
  `"Storm Lantern"`, `"storm lantern"` and `GEAR_KeroseneLampB` are the same item. The tool
  looks among the items of the file, or of the donor when you give `--from`.
  - In places the game shows one name for several items: seven flasks are each an
    `Insulated Flask`. The tool then prints their internal names, and you give one of them.
  - A name it does not find gets the closest names it does hold: `lantern` gets
    `Did you mean Lantern Fuel or Storm Lantern?`
  - Four names hold a curly apostrophe, as the game writes them. A plain one finds them
    too: `"Spelunker's Lantern"`, also with `catalog --find`. On a console whose code page
    lacks a character of a name, that character is printed as an escape such as `\u2019`.
- The new item is what its record holds. The lantern above came with 0.96 liters of fuel,
  as `liquids` shows for the new file. To change what came along, run another edit on the
  new file, as in "Several edits, then one apply" below: `set-count`, `set-liters`,
  `set-calories`, `set-rounds` and `set-condition` work on an added item as on any other.
  For more of a stack the inventory already holds, `set-count` on that stack is the shorter
  way.
- The new item is its record in everything but four kinds of value. Those belong to a save
  and not to an item, so the new item gets the ones of the save it goes into:
  - Its instance number, which is found the way `copy-item` finds one.
  - Its clock values. An item's record holds the hours played of its save, and so do the
    parts of a record for food, clothing, cooking pots, flares, lamps, torches, snares,
    carcasses and quarters, and hides and saplings that cure. In real saves that only the
    game has written, nearly every named inventory item holds that clock at the top of its
    record. It is never above the clock of the save, and half a minute below it at most. The
    clock values in the parts are the clock of the save, digit for digit. So a record carries
    the time of its save, and the tool sets each of these values to the clock of the save the
    item goes into. The `Clock` line says how many values that was.
  - Its position. An item in the inventory is where the character is: in real saves, nearly
    every named inventory item holds the position of the character of its save, digit for
    digit. The others hold a place some way from the character, which fits items that were
    picked up after the scene was loaded: they are mostly among the last entries of an
    inventory, and mostly in saves made outdoors. The exception is an item that another
    editor wrote, with 0, 0 and 0. The new item gets the position of the character, and the
    `Place` line prints it.
  - Its rotation. It is not the item's own either: no kind of item that is in the
    inventories of two or more real saves has the same rotation in two of them, and within
    a save many items share one. The new item gets the rotation the save holds for the
    character (`m_SaveGameRotation`), with the numbers as the game wrote them. That is what
    about half of the game's own items hold in a real save written seconds into its game.
    In a few more saves the rotation that the most items share is the character's turn about
    the upright axis, without the tilt of the head. In most it is some other turn, so the
    game does not keep an item in the inventory turned with the character. Which moment
    those turns are from, the tool does not know.
- An item that belongs to a DLC, Tales from the Far Territory or Iron Road, needs `--dlc`.
  `catalog` names the DLC in its last column. What a game without that DLC does with such
  an item has not been tried, so the option is your word that the game that will load the
  file has it.
- A record that another build of the game wrote needs `--other-version`. The file of item
  records names the build that wrote its records, a save names its own (`m_Changelist`),
  and the tool compares the two. It also compares the version number of the item's record
  with the version numbers of the items in the inventory. Taking a record from one build
  to another has not been tried.
- Nothing is added to a save that lacks one of three things where the tool expects them:
  its own clock, the position of the character, and the rotation of the character. Every
  real save checked holds all three.
- After the item is added, the result is checked: every original item is still in its
  place, the new item differs from its record in those four kinds of value only, each of
  its clock values is the clock of the save, its position and its rotation are the
  character's, and the save holds the new number in that one place.

### Add an item from another save

```powershell
$donor = "$env:TEMP\tld-example\sandbox2"
python tld_save_edit.py items $donor
python tld_save_edit.py add-item $save --item "Storm Lantern" --from $donor --out "$env:TEMP\sandbox1.edited"
```

With `--from`, `add-item` takes the record from the inventory of that save, the donor. Any
save that holds the item in its inventory can be the donor, the save you are editing
included. The donor is only read. The second example save holds a Storm Lantern at entry 2:

```text
entry  item                        count  condition
    0  GEAR_WaterSupplyPotable               100.0%
    1  GEAR_WaterSupplyNotPotable            100.0%
    2  GEAR_KeroseneLampB                    100.0%
    3  GEAR_Hatchet                          100.0%
    4  GEAR_Bow                               55.0%
    5  GEAR_Stick                     12     100.0%
    6  GEAR_FlareA                           100.0%
    7  GEAR_Mittens                          100.0%
8 inventory items in sandbox2.
```

The output of `add-item` is the one above with another second line. The new file is the same,
byte for byte, because the lantern of the donor is in the state of the one in the file.

```text
Source:   sandbox2, inventory entry 2
```

Things to know about `--from`:

- When the donor holds more than one entry of the item, the tool lists them with their
  conditions. Add `--from-entry` with the number from `items` on the donor.
- The tool does not take some records, and says why:
  - The two entries that hold the water a player carries. Use `set-liters` to add water.
  - Clothing that is worn in the donor, because the new item would count as worn without
    being put on. Take it off in that game, save, and take the record from that save. A
    clothing record the tool cannot read is not taken either.
  - A record that names that one item in another way too: a mission object, an item with a
    GUID of its own, or an item with another item inside it, such as a respirator with its
    canister.
  - A record without a clock value at its top. Real saves hold such records in a save
    written seconds into its game, and nowhere else.
  - A record without a position or a rotation at its top. No named inventory item in the
    real saves checked is without them.
- `--from` and `--records` do not go together, and `--from-entry` needs `--from`.
- When the tool cannot use one of the two saves, because it does not read it exactly or
  does not find its inventory, the refusal names the donor, or says `this save` for the save
  you are editing.

### The file of item records

```powershell
python tld_save_edit.py catalog
python tld_save_edit.py catalog --find film
```

`catalog` lists what a file of item records holds, in the order of the names the game
shows: that name, the internal name, the count of a stack, the condition, and the DLC an
item belongs to. `--find` keeps the items with that text in one of their two names. Both
`catalog` and `add-item` read the file next to the tool, or another one with
`--records FILE`.

```powershell
python tld_save_edit.py build-records $save $donor --out "$env:TEMP\my_records.jsonl"
python tld_save_edit.py catalog --records "$env:TEMP\my_records.jsonl"
```

`build-records` makes such a file from the inventories of the saves you name. The saves are
only read.

```text
Saves:    2 saves, written by game build 189457: sandbox1, sandbox2
Entries:  32 named inventory entries
Records:  23 kinds of item. Of several entries of one kind, the one in the best condition is kept
Left out: 4 entries, the water a player carries
Left out: 3 entries, worn clothing
Cleared:  every record holds 0 for its instance number, its clock values and its position, and no turn for its rotation. Those belong to a save, and add-item replaces them
Written:  C:\Users\you\AppData\Local\Temp\my_records.jsonl, 11,986 bytes
SHA-256:  9070f57b37b5af23ce2b4a2c95c9ede2cceb25a890ebd84db3cef78fc1403392
No save was changed.
```

Things to know about the file and about `build-records`:

- The file is UTF-8 text. Its first line names the format, the build of the game that wrote
  the saves, and the number of records, as in
  `{"format":1,"changelist":"189457","records":23}`. Every other line is one inventory
  entry, and the lines are in the order of the internal names.
- A record is the entry as the save holds it, without the four kinds of value that belong
  to a save. The file holds 0 for the instance number, for every clock value and for the
  three numbers of the position, and for the rotation the four numbers of no turn at all:
  0, 0, 0 and 1. `add-item` replaces all four when the item goes into a save. So the item
  added from the file is, byte for byte, the item added from the save the record came
  from. And nothing in the file says which save a record comes from, how long that game
  had run, or where its character stood. What a record does hold is the item as it was:
  its condition, the count of a stack, the fuel in a lantern, the calories left in food.
- One record is kept for each kind of item: the one in the best condition, compared before
  any rounding. Of several that are equally good, the one from the save named first is
  kept, and within a save the one with the lowest entry number. A record without a
  condition counts as the worst. So the order of the saves can change which record is kept.
- An entry is left out, and counted in a `Left out` line, when `add-item` could not take it
  from a save either (the list is in "Add an item from another save"), or when the game's
  own text holds no name for the item: `no name in the game's own text`. The example leaves
  out the water of both saves and the clothing that is worn.
- All the saves must be written by one build of the game, and each must name it. A save
  that the tool does not read exactly, or whose inventory it does not find, is refused by
  name, and no file is written.
- Use saves that only the game has written. The tool cannot tell a record that another
  editor wrote from one that the game wrote.
- A file of your own is used with `--records`. The tool never writes over a file, so
  `build-records` cannot replace the file next to the tool.
- The file next to the tool was built this way from real saves that game build 189457
  wrote, and it holds 432 kinds of item. It is 197,132 bytes, with line feeds on every
  system, and its SHA-256 is
  `9b57a003721605e583e6fba040d25975b1ccd5b28e7780d6e1bd7fe9b01b98cc`.
- An item of that file comes as it was when its save was written. `catalog` shows 373 of
  the 432 at a condition of 100.0%, and the lowest is Dog Food at 22.1%. One food item is
  part eaten: Beef Jerky, with 175 of its 350 calories. The Hunting Rifle, the Revolver
  and the Distress Pistol are not loaded, and the Camera holds 3 shots. The Storm Lantern
  holds 0.96 liters and the Jerry Can 1.59. The Work Pants are 54% wet. The `set-` commands
  change the count, the condition, the liters, the calories and the rounds in the new file.

### The checks

Three checks stand between an edit and a written file. If one fails, nothing is left on disk.

1. The original must pass `tld_save_codec.py verify`, and it must hold no nested document
   that the codec could not open. The game writes a nested document without spaces, and the
   codec opens every one of those. A document written another way, with spaces between its
   values for example, stays plain text. The tool then cannot see what is inside it: whether
   an item is worn, whether the character is on a rope, or where the save holds an instance
   number. So every edit refuses such a save and names the place. Another editor may have
   written that document. No real save checked holds one. Text that is not JSON is left
   alone, so a journal note in square brackets is no obstacle.
2. The edited save, decoded again, must differ from the original in exactly what was asked
   for: one value, for `repair-all` one condition for each repaired item, for `remove-item`
   one inventory entry less, for `copy-item` and `add-item` one more, for `set-player`
   and `set-position` one value for each option, and for `cure` the values that end each
   case. Every other entry must be byte for byte unchanged.
3. The new file is read back and compared with what was meant to be written.

The new file must not exist yet, and it must not be named like a live save (`sandbox1`,
`challenge3` and so on). The tool never overwrites anything. Putting the new file in place
of the original is a separate step, done by `tld_save_apply.py`: see the next section.

Exit code 0 means done, 1 means refused with the reason printed, and 2 means the save was
not found or an option was wrong.

Things to know about these edits:

- An item's stored weight does not change with its count (checked across the stacks of real
  saves), so nothing else in the item record needs updating.
- The condition is the fraction in `m_NormalizedCondition`, written the way the game
  writes a 32-bit float (checked against every inventory item of real saves). The item
  record also holds hit points in `m_CurrentHPProxy`. This tool leaves that value alone,
  as the C# editor's repair does. The game reads the condition when it loads a save and
  works the hit points out again: in a save that the C# editor wrote, several items had the
  two values disagreeing. Each of them that the game's next save still held had its
  condition kept and its hit points worked out again.
- The C# editor sets the save's "cheats used" flag whenever it saves. This tool does not.
  It changes only the value you ask for.

Checked with the C# editor's own loader: one count was changed in each of the real saves at
hand, and the loader read every result back with exactly that one difference.

Checked in the game (v2.60, changelist 189457) on a survival save:

- Wood Matches set from 23 to 40. The game showed 40, and its own next save still held 40.
- Wool Socks set from 70% to 100%. The game showed 100%, and its own next save held 100%
  with the hit points worked out again, from 52.5 to 75.0.

Both of those saves, as the game wrote them, pass `verify`.

## Change the player's condition and needs

`tld_save_edit.py` also changes the player's own values: condition, calories, and the three
bars for thirst, fatigue and cold. As with the inventory, the save you name is only read,
the result goes to a new file, and the three checks above stand in between.

Tested in the game, on v2.60: condition 100, calories 2500, hydration 100, rest 100 and
warmth 60 were set in one save, in which the game had left the cold out. The game showed the
first four as set. The cold bar was no longer full. The character stood by a fire, so the bar
was read some way above 60.

```powershell
python tld_save_edit.py player $save
python tld_save_edit.py set-player $save --condition 100 --calories 2500 --hydration 100 --rest 100 --out "$env:TEMP\sandbox1.edited"
```

`player` lists the five values, each the way the game shows it and the way the save holds it:

```text
value      in the game        in the save
condition  61.5%              m_CurrentHPProxy 61.5324059
calories   1820.4             m_CurrentReserveCaloriesProxy 1820.4375
hydration  65.8% of the bar   m_CurrentThirstProxy 34.1870651
rest       41.1% of the bar   m_CurrentFatigueProxy 58.9160156
warmth     100.0% of the bar  m_CurrentFreezingProxy is left out, which means 0
The player's 5 values in sandbox1.
For hydration, rest and warmth the save holds the inverse of the bar: 0 is a full bar, and 100 an empty one.
```

`set-player` takes one or more of these options and changes them in one edit:

| Option | What it sets | From | To |
|---|---|---|---|
| `--condition` | The player's condition, in percent | 1 | 100 |
| `--calories` | The calories the player has in store | 0 | 2500 |
| `--hydration` | The thirst bar, in percent of a full bar. 100 is not thirsty at all | 0 | 100 |
| `--rest` | The fatigue bar, in percent of a full bar. 100 is fully rested | 0 | 100 |
| `--warmth` | The cold bar, in percent of a full bar. 100 is warm | 0 | 100 |

```text
Save:     sandbox1, 6,606 bytes, passes the exact rebuild check
Change:   condition 61.5% -> 100.0% (stored as m_CurrentHPProxy 61.5324059 -> 100.0)
Change:   calories 1820.4 -> 2500.0 (stored as m_CurrentReserveCaloriesProxy 1820.4375 -> 2500.0)
Change:   hydration 65.8% of the bar -> 100.0% of the bar (stored as m_CurrentThirstProxy 34.1870651 -> 0.0)
Change:   rest 41.1% of the bar -> 100.0% of the bar (stored as m_CurrentFatigueProxy 58.9160156 -> 0.0)
Checked:  the edited save differs from the original in exactly these 4 values
Checked:  2 of 3 entries are byte for byte unchanged (all except global)
Written:  C:\Users\you\AppData\Local\Temp\sandbox1.edited, 6,534 bytes
SHA-256:  0f0c3b83304a4c8bc9c45a85692ed2879d4030a821a6482865876793f81ffe06
sandbox1 itself was not changed.
```

Things to know about the player's values:

- Every number is given the way the game shows it, so 100 is the best number for all five.
  The save holds thirst, fatigue and cold the other way round: 0 is a full bar, and 100 an
  empty one. The game's wiki says so of thirst: it "is actually the inverse of what is
  displayed". So `--hydration 80` is written as a thirst of 20, and the `Change` line shows
  both. A real save holds exactly 100 for all three, which is dehydrated, exhausted and
  freezing at once. Most likely the old C# editor wrote those numbers. That is an inference
  from two other marks of that editor in the same save: its header holds `m_Name` and
  `m_BaseName`, which most real saves do not have, and its amounts of liquid are written
  with a decimal point or an exponent. A save does not say who wrote a number.
- The game leaves a number out of a save when it is 0, and `player` then says `is left out,
  which means 0`. In real saves that is common for the cold, and it happens for the fatigue.
  The example leaves the cold out. `set-player` puts such a number in as the first field of
  its record. That is where the game writes it in every real save that holds one. The
  `Change` line says so, and one more check runs: the record must be the original one with
  that number in front, and nothing else in it may differ. Among the lines that this command
  prints are these two:

  ```powershell
  python tld_save_edit.py set-player $save --warmth 60 --out "$env:TEMP\sandbox1.edited"
  ```

  ```text
  Change:   warmth 100.0% of the bar -> 60.0% of the bar (the game had left m_CurrentFreezingProxy out of the save, which means 0. It is put in as 40.0)
  Checked:  the number that was put in is the first in its record, where the game writes it, and nothing else in that record differs
  ```

  The condition is the exception. A save that holds no condition, or a condition of zero or
  less, is the save of a dead character, and the tool does not bring it back.
- The numbers are written as 32-bit floats, the way the game writes them (checked against
  every number that the real saves hold for these five values).
- Only the numbers change. Next to each one the save keeps what the character last said
  about it and whether it is in the journal, in fields such as
  `m_ThirstLevelForPreviousVoiceOver` and `m_DehydratedInLog`. Those are left alone. What the
  game makes of a full thirst bar next to a note that says "dehydrated" is not known.
- The limits are what real saves show. Their calories stay below 2,500. A real save holds a
  condition of 105 while the Well Fed bonus is active, and the tool stops at 100.
- A number that would leave less than 0.0001 in the save, such as `--hydration 99.99999`, is
  refused. The game writes numbers that small in another form. Use 100.

## Change the points of a skill

`tld_save_edit.py` also changes the points of one of the nine skills. The save you name is
only read, the result goes to a new file, and the three checks above stand in between.

Tested in the game, on v2.60: Cooking went from 3 to 350 points, and the game showed level 5.
Archery went to 40 points in a save in which the game had left the points out, and the game
showed the start of level 3.

```powershell
python tld_save_edit.py skills $save
python tld_save_edit.py set-skill $save --skill cooking --points 150 --out "$env:TEMP\sandbox1.edited"
```

`skills` lists the nine skills with their points, the way the save holds them:

```text
skill               points  in the save
fire-starting           14  m_Points 14
carcass-harvesting       0  m_Points is left out, which means 0
cooking                  3  m_Points 3
ice-fishing              0  m_Points is left out, which means 0
rifle                    0  m_Points is left out, which means 0
archery                  0  m_Points is left out, which means 0
mending                  0  m_Points is left out, which means 0
revolver                 0  m_Points is left out, which means 0
gunsmithing              0  m_Points is left out, which means 0
The 9 skills in sandbox1.
The save holds points and no level. The game works the level out from the points.
```

`set-skill` takes one skill by its name in the first column, and the new points as a whole
number from 0 to 9999:

| `--skill` | In the game | Its record in the save |
|---|---|---|
| `fire-starting` | Fire Starting | `m_Skill_FirestartingSerialized` |
| `carcass-harvesting` | Carcass Harvesting | `m_Skill_CarcassHarvestingSerialized` |
| `cooking` | Cooking | `m_Skill_CookingSerialized` |
| `ice-fishing` | Ice Fishing | `m_Skill_IceFishingSerialized` |
| `rifle` | Rifle Firearm | `m_Skill_RifleSerialized` |
| `archery` | Archery | `m_Skill_ArcherySerialized` |
| `mending` | Mending | `m_Skill_ClothingRepairSerialized` |
| `revolver` | Revolver Firearm | `m_Skill_RevolverSerialized` |
| `gunsmithing` | Gunsmithing | `m_Skill_GunsmithingSerialized` |

```text
Save:     sandbox1, 6,606 bytes, passes the exact rebuild check
Skill:    cooking (m_Skill_CookingSerialized)
Change:   points 3 -> 150
Checked:  the edited save differs from the original in exactly this one value
Checked:  2 of 3 entries are byte for byte unchanged (all except global)
Written:  C:\Users\you\AppData\Local\Temp\sandbox1.edited, 6,596 bytes
SHA-256:  c3c601e20fa1ab36d83c8d88a6da0d7f357b4eb451625dde8ffd3b19195c569f
sandbox1 itself was not changed.
```

Things to know about skills:

- The save holds points and no level. The game works the level out from the points. How
  many points a level takes is fixed by the game, and the save does not hold it. The game's
  wiki, on its page about the Skilled Survivor achievement, names totals for level 5: 350
  for Cooking and for Mending, 250 for Ice Fishing, 200 for Fire Starting and 125 for
  Archery. The game showed 350 points of Cooking as level 5, as the wiki says, and 40 points
  of Archery as the start of level 3. The other figures are not checked against the game.
- The game leaves the points out of a save when they are 0, and `skills` then says `is left
  out, which means 0`. In real saves that is so for most skill records.
  `set-skill` puts the points in as the first field of the record. That is where the game
  writes them in every real record that holds them, also where a second number follows the
  points. The `Change` line says so, and the check of a number that was put in runs, as it
  does for the player's values. Among the lines that this command prints are these two:

  ```powershell
  python tld_save_edit.py set-skill $save --skill archery --points 40 --out "$env:TEMP\sandbox1.edited"
  ```

  ```text
  Change:   points 0 -> 40 (the game had left m_Points out of the save, which means 0. It is put in as 40)
  Checked:  the number that was put in is the first in its record, where the game writes it, and nothing else in that record differs
  ```

- `--points 0` on a skill that has points writes a 0. The game would leave the number out.
  The old C# editor writes a 0 as well, and some real saves hold such zeros.
- Only the points change. The record of Carcass Harvesting can hold a second number,
  `m_NumHoursToConvertToSkillPoints`, which is below 1 in every real record that holds it.
  That number is left alone.
- The save has another record with "skills" in its name, `m_PlayerSkillsSerialized`, with
  three numbers of its own. `set-skill` does not read or change it.
- The limit of 9999 only catches a slip of the hand. The numbers in real saves are far
  below it.

## Cure afflictions

`tld_save_edit.py` also ends afflictions. It reads five kinds: hypothermia, sprain pain,
sprained ankles, sprained wrists and burns. `cure` ends every case of those five that the
save holds. The save you name is only read, the result goes to a new file, and the three
checks above stand in between.

Tested in the game, on v2.60, for all five kinds, in two saves. In the first a burn and a
sprained wrist were ended, and the first aid screen showed neither. In the second,
hypothermia, sprain pain and a sprained ankle were ended, which the game's console had given
the character. The game showed no hypothermia and no sprained ankle afterward, and the pain
was not looked for. The saves the game wrote afterward hold no case of any of the five.

```powershell
python tld_save_edit.py afflictions $save
python tld_save_edit.py cure $save --out "$env:TEMP\sandbox1.edited"
```

`afflictions` lists the five kinds, and how many cases of each the save holds:

```text
affliction      cases  in the save
hypothermia         0  m_HypothermiaSerialized
sprain-pain         1  m_SprainPainSerialized
sprained-ankle      1  m_SprainedAnkleSerialized
sprained-wrist      0  m_SprainedWristSerialized
burns               0  m_BurnsSerialized
2 cases of these 5 kinds of affliction in sandbox1.
A save can hold other afflictions, such as frostbite or food poisoning. This tool does not read them.
```

`cure` takes `--out` and nothing else:

```text
Save:     sandbox1, 6,606 bytes, passes the exact rebuild check
Cured:    sprain-pain, 1 case (m_SprainPainSerialized: 3 lists emptied)
Cured:    sprained-ankle, 1 case (m_SprainedAnkleSerialized: 5 lists emptied)
Checked:  the edited save differs from the original in exactly these 8 values
Checked:  2 of 3 entries are byte for byte unchanged (all except global)
Written:  C:\Users\you\AppData\Local\Temp\sandbox1.edited, 6,540 bytes
SHA-256:  07b69e8f549d37e80604f5ae0c6ae27c9c2282027cfc40a4841f90b2dc884de3
sandbox1 itself was not changed.
```

Things to know about curing:

- The save holds an affliction in one of two ways. Hypothermia and burns are there or they
  are gone, and the switch `m_Active` says which. `cure` sets it from `true` to `false`.
  Sprain pain and sprains can be there several times. Their record keeps several lists,
  each with one item for every case, and `cure` empties those lists: three for sprain pain,
  five for sprained ankles and for sprained wrists.
- Everything else in a record stays: how long the hypothermia has lasted, whether a burn is
  bandaged, the timers of the pain sounds. The game leaves the same things behind. A real
  save holds what is left of hypothermia and of a burn that are over, with every such field
  still in place and the switch gone.
- The game leaves `m_Active` out of a record while it is off. `cure` writes `false`, as the
  old C# editor does. When the game saved the two saves of the test again, it left the field
  out, for the burn and for the hypothermia.
- These five kinds are the ones that a real save has shown in use: hypothermia, a burn,
  sprained wrists and sprain pain in saves of games that were played. A sprained ankle is
  stored exactly like a sprained wrist. A test save holds one: the game's console gave it
  one, and the pain with it.
- Other afflictions are neither read nor changed: frostbite, food poisoning, dysentery,
  infections, blood loss, broken ribs, cabin fever, parasites and the rest. `afflictions`
  does not list them, so a save that shows no case here can still hold one of those. A kind
  gets added once a real save shows how the game stores it in use.
- The bonuses in the same part of the save, such as Well Fed, are left alone.
- If one of the five kinds is not stored the way the tool expects, `cure` changes nothing
  and names the kind. A save with nothing to cure is refused as well.
- `cure` does not touch the bars. A character who is still freezing gets hypothermia again:
  see `--warmth` under `set-player`.

## Move the character

`tld_save_edit.py` also moves the character inside the scene the save is in. The save you
name is only read, the result goes to a new file, and the three checks above stand in
between.

Tested in the game, on v2.60: the character was moved about 4.5 meters inside a house, to the
spot where the character of another save stands, just inside the front door. The game loaded
the character at the front door.

```powershell
python tld_save_edit.py position $save
python tld_save_edit.py set-position $save --x 3.5 --y 0.0274658 --z -1.25 --out "$env:TEMP\sandbox1.edited"
```

`position` prints the scene and the three numbers of the position:

```text
Scene:     QuonsetGasStation
Position:  x 4.713862, y 0.0274658, z -2.385127
Where the character stands in sandbox1. y is the height. The numbers count inside this scene only.
```

`set-position` takes one or more of `--x`, `--y` and `--z`:

```text
Save:     sandbox1, 6,606 bytes, passes the exact rebuild check
Scene:    QuonsetGasStation. It is not changed, and the numbers count inside it only
Change:   x 4.713862 -> 3.5
Change:   z -2.385127 -> -1.25
Same:     y is 0.0274658 already
Checked:  the edited save differs from the original in exactly these 2 values
Checked:  2 of 3 entries are byte for byte unchanged (all except global)
Written:  C:\Users\you\AppData\Local\Temp\sandbox1.edited, 6,647 bytes
SHA-256:  ffc13e96c8e938cc0209bff6ade876e14243cf7ceedd4f881a8d14a1dc30c39f
sandbox1 itself was not changed.
```

Things to know about moving:

- The tool does not know the ground, the walls or the floors. A spot inside a wall or under
  the floor is written like any other. Take the numbers from a spot that is known to be
  good: where the character stands in another save of the same scene, as `position` prints
  it, or where an item lies, from the `x`, `y` and `z` columns of the reader's CSV. The
  numbers of the example above are invented, like the save.
- The numbers count inside one scene. Every region and every building has numbers of its
  own. The tool does not take the character to another scene.
- Only the three numbers of `m_SaveGamePosition` change, which are the numbers the old C#
  editor changes. Every real save checked tells the game to put the character at that
  position when it loads (`m_TeleportPlayerSaveGamePosition`).
- The save keeps two more things about the place, and both are left alone. One is the
  direction the character faces, `m_SaveGameRotation`. The other is
  `m_PlayerInVehicleCameraPos`, which in every real save checked is the position with the
  height of the eyes added to `y`: 1.75, or 0.83. After a move it still holds the old place.
  What the game makes of that is part of the in-game test.
- A number that the save holds already stays as the game wrote it, and the output says
  `Same`, as for `y` in the example. The edit goes ahead when one or more of the other
  numbers changes.
- A character in a vehicle, in a snow shelter or on a rope is not moved. `position` says so.
  A real save has the character in a vehicle. When the tool cannot read the record of the
  rope, it does not move the character either, and `position` names the record.
- The numbers are written as 32-bit floats, the way the game writes them (checked against
  the numbers in real saves, all but one of which have this form). They may run from -100000
  to 100000, far beyond any number in a real save. A number closer to 0 than 0.0001 is
  refused, because the game writes numbers that small with an exponent, as it did for that
  one number. Use 0.
- A number with a minus sign and an exponent can be taken for an option. Write it after an
  equals sign: `--y=-1.1920929E-07`.

## The Trader

The `global` entry of a survival save can hold `m_TraderSerialized`, a JSON object with the Trader's
trust, offers, talks and any trade under way. The second invented save has offers and a trade to read.

```powershell
$donor = "$env:TEMP\tld-example\sandbox2"
python tld_trader.py report $donor
```

```text
The Trader in sandbox2. Limits and unlocks are those of the game v2.61 191146.
what                                  | value | in the save
switched on                           | yes   | m_SystemEnabled true
trust                                 | 64    | m_CurrentTrust 64
highest trust so far                  | 70    | m_HighestTrust 70
canceled trades                       | 1     | m_NumCancelledTrades 1
contacts in this aurora               | 1     | m_ContactsThisAurora 1
last aurora that was counted          | 4     | m_LastAuroraNum 4
time stamp of the last finished trade | 96.5  | m_TimeLastTradeComplete 96.5
has interrupted the passing of time   | yes   | m_HasInterruptedPlayerPassingTime true
The game keeps the trust between -100 and 500.
Next type of exchange: ClothingLegs, at 100 trust.
Next improvement: MoreRareExchanges, at 250 trust.
Types of exchange that are open from the start: Ammo, Blueprints, Books, ClothingOther, CookingOil, Flour, Food1, Lights, Recipes, RevolverAmmoBox, RifleAmmoBox, Salt.
Types of exchange that this save has opened: Food2.
Improvements that this save has: none.
Talks: 2 had, 3 opened.
Offers in this aurora: 3
  Salt: 1 x Salt (GEAR_SaltBag), at most 3 in one trade
    price:         3 kg from the category "Any Raw Animal or Raw Fish meat", 1 L of potable water
    cheaper price: 2 kg from the category "Any Raw Animal or Raw Fish meat", 0.5 L of potable water
  RifleAmmoBox: 1 x Rifle Ammunition (GEAR_RifleAmmoBox), at most 10 in one trade
    price:         4 from the category "Any Cured Hides", 4.5 L of potable water, 6 x Ptarmigan Down (GEAR_PtarmiganFeathers)
    cheaper price: 2 from the category "Any Cured Hides", 3 L of potable water, 4 x Ptarmigan Down (GEAR_PtarmiganFeathers)
  ClothingOther: 1 x Work Boots (GEAR_WorkBoots), at most 1 in one trade
    price:         1 L of kerosene, 2 x Replacement Fuse (GEAR_Fuse)
    cheaper price: 0.5 L of kerosene, 1 x Replacement Fuse (GEAR_Fuse)
Special requests: none
A trade is under way with 1 exchange: the exchange box is in Coastal Highway (CoastalRegion).
  state: Open (m_TradeState is left out, which means Open)
  Salt: 1 x Salt (GEAR_SaltBag), at most 3 in one trade
    price:         3 kg from the category "Any Raw Animal or Raw Fish meat", 1 L of potable water
    items in the exchange box for it: 0
The Trader takes an item at 50% condition or better.
```

The first table gives each value and the field it came from. An integer marked `is left out` counts as zero.
When `m_SystemEnabled` is left out, the Trader is switched off. The last row shows the game's field
`m_HasInterruptedPlayerPassingTime` as the save holds it. Its name is all that this guide knows about it.
The next lines show what lies ahead at the current trust. Separate lines list what is always available and
what this save has actually opened.

The limits and thresholds in `tld_trader_data.py` come from the game's own files for v2.61. Saves from
another version may follow different numbers. The trust ranges from -100 to 500.

| Trust | Types of exchange |
|---:|---|
| 50 | Food2 |
| 100 | ClothingLegs |
| 150 | Food3 |
| 200 | ClothingTorso |
| 300 | Tools (common and rare) |
| 400 | Medicine |
| 500 | Weapons |
| 550 | SpecialRequestGroup1, SpecialRequestGroup2, SpecialRequestGroup3, SpecialRequestGroup4 |

The last four types have a threshold above the maximum. Trust alone cannot open them.

| Trust | Improvement |
|---:|---|
| 250 | MoreRareExchanges |
| 350 | CheaperPrice |
| 450 | MoreRareExchanges |

Read an offer from the reward down to its price. In the example, one bag of salt costs 3 kg of raw meat
and 1 L of potable water. `CheaperPrice` lowers that to 2 kg and 0.5 L. Up to three salt exchanges fit
in one trade. Special requests follow the offers. A trade under way names its exchange box and its state,
lists the agreed exchanges and counts the entries already in the box for each. The state is one of the
game's own names, `Open`, `Closed` or `Completed`, and a save leaves `Open` out.

Prices use kilograms and liters. The four wanted-item types used by the v2.61 exchanges are an item by
count, a category by count or weight, and a liquid by volume. The reader also gives `GearWeight` in
kilograms. For `Powder`, `Calories`, `CategoryCalories`, `BurnHours` and `BurnDays` it prints the game's
type name and stored numbers. Exchange types, improvements and talks use the game's internal names.
The report does not say when the Trader can be reached.

With `--talks` the same report ends with the talks already had, followed by the talks opened.
A stored trust threshold appears beside the talk it belongs to.

```powershell
python tld_trader.py report $donor --talks
```

```text
Talks had: 2
  Trader_MenuFlow_TraderIntro
  Trader_MenuFlow_WhoAreYou
Talks opened: 3
  Trader_MenuFlow_WhoAreYou
  Trader_Conversation_Neutral_Where
  Trader_RequestMission_Help, from 100 trust
```

The first invented save has no Trader record. The command gives the reason and exits with code 1.

```powershell
python tld_trader.py report $save
```

```text
Refused: C:\Users\you\AppData\Local\Temp\tld-example\sandbox1: the entry global holds no m_TraderSerialized, so this save has no record of the Trader
```

### Change the trust

This edit has not been tested in the game. No save with an edited trust has been loaded yet.
To raise the current trust in the second invented save from 64 to 150, run

```powershell
python tld_save_edit.py set-trust $donor --trust 150 --out "$env:TEMP\sandbox2.edited"
```

```text
Save:     sandbox2, 5,499 bytes, passes the exact rebuild check
Trader:   m_TraderSerialized in the entry global
Change:   trust 64 -> 150
Checked:  the edited save differs from the original in exactly this one value
Checked:  2 of 3 entries are byte for byte unchanged (all except global)
Kept:     m_HighestTrust (70) and what the save has opened. The guide says what the game does with them
Untested: no save with an edited trust has been loaded in the game yet
Written:  C:\Users\you\AppData\Local\Temp\sandbox2.edited, 5,510 bytes
SHA-256:  03d5a6daa0451feeef21812e7a85cc3af8bf91828b63515a8648c6ea51ea2082
sandbox2 itself was not changed.
```

`--trust` takes a whole number from -100 to 500, including both limits. Those are the limits the v2.61
game code applies when it changes trust. When loading a save, the game takes the stored value as written.

- The edit changes only `m_CurrentTrust`. The highest trust reached (`m_HighestTrust`), opened exchanges,
  improvements and talks keep their saved values. Loading the edited file opens nothing new.
- From the v2.61 game code, a later talk that earns trust or a finished trade should cause the game to
  compare the new trust with its stored high. If the new trust exceeds that high, the game should raise the
  high and open every exchange type and improvement whose threshold it has reached. At a new high of 500
  it should also award an achievement. Raising the stored high in the editor would skip that check for the
  thresholds it passed. These effects have not been tested in the game.
- When the game left `m_CurrentTrust` out, its value is zero. The command puts the new number second,
  directly after `m_SystemEnabled`, and prints a separate check of its position and the other fields.
  If the switch is out of order, the edit is refused so the original fields keep their order.
- `--trust 0` on a held, nonzero trust writes an explicit zero. The game would normally leave the field out.
  A request for the current value is refused.
- If `m_SystemEnabled` is false or missing, the Trader is switched off and the command refuses the edit.
- The original save stays in place. Use `tld_save_apply.py` to put the edited file in place after its
  checked backup, as for the other save edits.

## Feats in the profile

The survival profile holds feat progress across games. In the survival save folder, look for
`profile_survival.` followed by digits. The highest number is the current build's profile.
The build number inside the file can differ from the one in its name.

To list the invented profile, set the path in PowerShell.

```powershell
$profileFile = "$env:TEMP\tld-example\profile_survival.189457"
```

```powershell
python tld_profile.py feats $profileFile
```

```text
Book Smarts (BookSmarts)  37 of 250 hours of research  locked
Cold Fusion (ColdFusion)  100.0 of 100 days  unlocked
Efficient Machine (EfficientMachine)  410.25 of 12000 hours  locked
Fire Master (FireMaster)  0 of 1000 fires started  locked
Free Runner (FreeRunner)  12.5 of 50 kilometers  locked
Snow Walker (SnowWalker)  243.75 of 1000 kilometers  locked
Expert Trapper (ExpertTrapper)  100 of 100 rabbits snared  unlocked
Straight to the Heart (StraightToHeart)  19 of 250 items consumed  locked
Blizzard Walker (BlizzardWalker)  14.25 of 480 hours outside in blizzards  locked
Big Cat Killer (MasterHunter)  locked
Settled Mind (SettledMind)  locked
Celestial Navigator (CelestialNavigator)  locked
Unlocked: 2 of 12 feats held.
```

For each counter, the listing gives the stored amount, the limit in the unmodified game and what it counts.
At or above that limit the feat is unlocked. A missing counter counts as zero. Older builds can omit entire
feats. The listing names those separately and identifies unfamiliar fields without printing their contents.
Three feats have a switch in place of a counter. The game has a thirteenth feat, Darkwalker, with the data
name `NightWalker`. The profile commands do not support it: when a profile holds a record for it, the
listing names that record as not known, and no edit changes it. The profile of the current build holds
no feat record for Darkwalker. When the game's console unlocks every feat, it adds the badge
`Badge_NowhereToHide2020Badge1` to the profile's list of unlocked badges, and the game's text names that
badge Escape the Darkwalker. This tool does not edit badges.

Each feat is listed under the name that the game shows, taken from the game's own English text. For two
feats that is another name altogether than the data name: the game shows `MasterHunter` as Big Cat Killer,
and `NightWalker` as Darkwalker.

| Feat | Limit | Source of the limit |
|---|---:|---|
| Book Smarts | 250 hours of research | Profile written by the game |
| Cold Fusion | 100 days | Profile written by the game |
| Efficient Machine | 12000 hours | Profile written by the game, when its console unlocked the feat |
| Fire Master | 1000 fires started | Profile written by the game, when its console unlocked the feat |
| Free Runner | 50 kilometers | Profile written by the game |
| Snow Walker | 1000 kilometers | Profile written by the game |
| Expert Trapper | 100 rabbits snared | Profile written by the game |
| Straight to the Heart | 250 items consumed | Profile written by the game, when its console unlocked the feat |
| Blizzard Walker | 480 hours outside in blizzards | Profile written by the game, when its console unlocked the feat |

Use the data name in parentheses with `--feat`, in any mix of upper and lower case. Give a whole counter
a whole number, or give a decimal counter up to two decimal places. The range is zero through the limit.
The word `unlocked` sets a counter to its limit. A missing counter is put first in its record.

```powershell
python tld_profile.py set-feat $profileFile --feat FireMaster --to 73 --out "$env:TEMP\profile.edited"
```

```text
Profile:  profile_survival.189457, 1,045 bytes, passes the exact rebuild check
Change:   Fire Master (FireMaster)  0 -> 73
Checked:  the edited profile rebuilds exactly and differs only in the values shown
Checked:  the entry table is empty
Untested: no profile changed by set-feat has been loaded in the game yet.
Written:  C:\Users\you\AppData\Local\Temp\profile.edited, 1,046 bytes
SHA-256:  71f37ca0d614d3bf7463da39f3e6f850cc6b4f9dcc432aa7a40b8e625687be01
profile_survival.189457 itself was not changed.
```

Big Cat Killer, Settled Mind and Celestial Navigator take `yes`, `no` or `unlocked`. The next two examples
also start from the original profile. Give each output a fresh name if keeping the previous example.

```powershell
python tld_profile.py set-feat $profileFile --feat MasterHunter --to yes --out "$env:TEMP\profile.edited"
```

```text
Profile:  profile_survival.189457, 1,045 bytes, passes the exact rebuild check
Change:   Big Cat Killer (MasterHunter)  false -> true
Checked:  the edited profile rebuilds exactly and differs only in the values shown
Checked:  the entry table is empty
Untested: no profile changed by set-feat has been loaded in the game yet.
Written:  C:\Users\you\AppData\Local\Temp\profile.edited, 1,049 bytes
SHA-256:  ccb7cbed2abb35cdee9bcb1c82bc9fd05d0bbadef8e71e32ad13455b285d53e1
profile_survival.189457 itself was not changed.
```

`unlock-feats` unlocks every known feat present in the profile that still needs progress. A counter above
its limit keeps its value. Fractional accumulators, unknown records and the list of badges already shown
are preserved. An unreadable feat stops a bulk edit.

```powershell
python tld_profile.py unlock-feats $profileFile --out "$env:TEMP\profile.edited"
```

```text
Profile:  profile_survival.189457, 1,045 bytes, passes the exact rebuild check
Change:   Book Smarts (BookSmarts)  37 -> 250
Change:   Efficient Machine (EfficientMachine)  410.25 -> 12000.0
Change:   Fire Master (FireMaster)  0 -> 1000
Change:   Free Runner (FreeRunner)  12.5 -> 50.0
Change:   Snow Walker (SnowWalker)  243.75 -> 1000.0
Change:   Straight to the Heart (StraightToHeart)  19 -> 250
Change:   Blizzard Walker (BlizzardWalker)  14.25 -> 480.0
Change:   Big Cat Killer (MasterHunter)  false -> true
Change:   Settled Mind (SettledMind)  false -> true
Change:   Celestial Navigator (CelestialNavigator)  false -> true
Unlocked: 10 feats
Checked:  the edited profile rebuilds exactly and differs only in the values shown
Checked:  the entry table is empty
Written:  C:\Users\you\AppData\Local\Temp\profile.edited, 1,031 bytes
SHA-256:  1d3799f1edae73f2a2c184d01d0a2fb9851a4d6234595b72c83f6e57180bd3f9
profile_survival.189457 itself was not changed.
```

`unlock-feats` has been tested in the game, v2.60. The game loaded the edited profile, showed every feat
that the profile holds as unlocked, gave no notice, and kept the values when it wrote the profile itself.
The game's own console command for unlocking every feat writes the same values: each counter at the limit
in the table above, and `true` for the three switches. `set-feat` writes the same fields one feat at a
time. No profile that it wrote has been loaded in the game yet, and its output says so.
Use `tld_save_apply.py` to put the edited profile in place after a checked backup.

## The feats a game uses

The survival save holds an ordered list of the feats enabled for that game. To see it, run `feats`
on the save. Each line gives the display name and the name stored in the list. An unfamiliar name is
shown as written and marked as unknown.

```powershell
python tld_save_edit.py feats $save
```

```text
Cold Fusion (ColdFusion)
Expert Trapper (ExpertTrapper)
2 feats in use in sandbox1.
```

The second invented save starts with an empty list.

```powershell
python tld_save_edit.py feats $donor
```

```text
This game uses no feats.
0 feats in use in sandbox2.
```

Give `set-feats` the data names in the order you want. Upper and lower case both work. The edit
replaces the whole list and refuses a duplicate, an unknown name or a list the save already holds.

```powershell
python tld_save_edit.py set-feats $save --feats freerunner NightWalker --out "$env:TEMP\sandbox1.edited"
```

```text
Save:     sandbox1, 6,606 bytes, passes the exact rebuild check
Before:   ColdFusion, ExpertTrapper
After:    FreeRunner, NightWalker
Checked:  the edited save rebuilds exactly and differs only in the enabled feat list
Checked:  2 of 3 entries are byte for byte unchanged (all except global)
This tool does not know how many feats this difficulty allows.
Note:     when the game loads this save, it can mark a listed feat as unlocked in your profile.
Written:  C:\Users\you\AppData\Local\Temp\sandbox1.edited, 6,590 bytes
SHA-256:  ca60349b9fb3be1a81ffed9dcce37d63f6be9fe762bef8f02ffe7119ca106a33
sandbox1 itself was not changed.
```

Use `--none` to clear the list. This example starts again from the original first save.

```powershell
python tld_save_edit.py set-feats $save --none --out "$env:TEMP\sandbox1.edited"
```

```text
Save:     sandbox1, 6,606 bytes, passes the exact rebuild check
Before:   ColdFusion, ExpertTrapper
After:    (none)
Checked:  the edited save rebuilds exactly and differs only in the enabled feat list
Checked:  2 of 3 entries are byte for byte unchanged (all except global)
This tool does not know how many feats this difficulty allows.
Written:  C:\Users\you\AppData\Local\Temp\sandbox1.edited, 6,545 bytes
SHA-256:  dd19e1d07105dffa41ea534a04ebfbf76a0d0e5b02688e0b19415f021ecb8345
sandbox1 itself was not changed.
```

BookSmarts, ColdFusion, ExpertTrapper, FreeRunner and SnowWalker have been seen in this list in
game-written saves. The other accepted names come from the game's code. They are EfficientMachine,
FireMaster, StraightToHeart, BlizzardWalker, MasterHunter, SettledMind, CelestialNavigator and
NightWalker. All of those except NightWalker have been in a list that `set-feats` wrote and that the
game then loaded and wrote back unchanged.

`set-feats` has been tested in the game, v2.60. This edit changes only the list in `global` in the
chosen save. The game loaded a save with an edited list and wrote the same list into its own next saves,
with a profile that had unlocked every feat on the list and with one that had not.

Know one effect before you switch on a feat that your profile has not unlocked. When the game loaded
such a save, it marked the listed feats as unlocked in the profile. It did so for every listed feat that
was still locked except Celestial Navigator. `set-feats` prints a note about it whenever the new list
holds a feat. The number of feats allowed at each difficulty is unknown, and so is whether a running game
uses every feat on a longer list.

## The game's settings

The survival game keeps its settings in `%LOCALAPPDATA%\Hinterland\TheLongDarkNoSync\Survival`.
The saves and the survival profile live in a different folder. Each build writes a file named
`settings_survival.` followed by its build number. Choose the file with the highest number for the
current settings. Story mode uses separate settings files that this reader cannot open.

Start with the invented file. `options` shows its size, UTC time and stored build number, then lists
each option in file order. The `>` signs lead through records, including the custom graphics settings.
Numbers keep the spelling in the file. After the options come the binding counts and the five fields
the game keeps for itself. If a map cannot be read, its count line explains why.

```powershell
$settingsFile = "$env:TEMP\tld-example\settings_survival.189457"
python tld_settings.py options $settingsFile
```

```text
Settings: settings_survival.189457, 1,870 bytes
Time: 2031-07-19 14:37 UTC  Build: 189471
Options
m_MasterVolume: 0.83
m_SoundVolume: 0.67
m_MusicVolume: 0.24
m_VoiceVolume: 0.91
m_GraphicsMode: Window
m_Resolution > width: 1600
m_Resolution > height: 900
m_FieldOfView: 77.5
m_PaperWhite: 169.25
m_PeakBrightness: 713.0
m_DoneBrightnessAdjustment: yes
m_QualityLevelSettingsSerialized > m_CurrentQuality: Custom
m_QualityLevelSettingsSerialized > m_QualityCustom > m_ShadowsEnabled: yes
m_QualityLevelSettingsSerialized > m_QualityCustom > m_ShadowQuality: High
m_QualityLevelSettingsSerialized > m_QualityCustom > m_ShadowResolution: Medium
m_QualityLevelSettingsSerialized > m_QualityCustom > m_SSAO: Low
m_QualityLevelSettingsSerialized > m_QualityCustom > m_TextureStreamingBudget: 1536
m_QualityLevelSettingsSerialized > m_QualityCustom > m_RockDrawDistance: 1.35
m_QualityLevelSettingsSerialized > m_QualityCustom > m_GroundDetailsDensity: 62.5
m_VsyncCount: 1
m_StandaloneFramerateCap: 87
m_Units: Imperial
m_HudSize: Regular
m_SubtitlesState: On
m_Language: English
m_MouseSensitivityPercentage: 0.46
m_ZoomSensitivityPercentage: 0.27
m_MouseSmoothing: no
m_DisableClickHold: yes
m_AccessibleStruggle: yes
m_AutoWalkEnabled: yes
Keyboard: 14 bindings
Mouse: 5 bindings
Use the keys command to list the bindings.
Kept by the game
m_LastValidUtcTicks: 640778350461845367
m_Version: 12
m_Changelist: 189471
m_Dict: (empty record)
CompressedSizeBytes: 2103
31 option values listed.
41 editable options left out. Use --all to list them.
```

A settings file does not hold every option the game has. In the real files checked, a field is missing
where its value would be zero, off or the first word of its list. A test in the game, v2.60, showed it
for one option: an edit wrote the first word of a list, the game loaded the file, and the settings it
wrote next left the field out. So the game seems to leave an option out while it holds its default,
and an option that is missing from the listing is no error.

Use `--all` to see which editable options the file leaves out. After the listing above, it prints
the following lines. A missing resolution or quality record appears once. Its fields can only be
edited in a file that already holds the record. The listing hides the value of `m_SteamCloudToken`.

```powershell
python tld_settings.py options $settingsFile --all
```

```text
Left out of this file
The game seems to leave an option out while it holds its default.
m_ShowTimeOfDaySlider: switch
m_ShowFrametime: switch
m_FrameDumperUnlocked: switch
m_ConsoleUnlocked: switch
m_PanningRule: word
  Speakers, Headphones
m_DisplayNumber: whole
m_Brightness: decimal
m_QualityLevelSettingsSerialized > m_QualityCustom > m_PostFxQuality: word
  Low, Medium, High, Ultra, XboxOne, PS4, Switch, SwitchBoost
m_QualityLevelSettingsSerialized > m_QualityCustom > m_AntiAliasingQuality: word
  None, FXAA, SMAA, TAA
m_QualityLevelSettingsSerialized > m_QualityCustom > m_MotionBlurQuality: word
  Off, Low, Medium, High
m_QualityLevelSettingsSerialized > m_QualityCustom > m_FootprintsQuality: word
  Low, Medium, High, Ultra, XboxOne, PS4, Switch, SwitchBoost
m_QualityLevelSettingsSerialized > m_QualityCustom > m_Anisotropy: word
  Off, X2, X4, X8, X16
m_QualityLevelSettingsSerialized > m_QualityCustom > m_LodBiasQuality: word
  Low, Medium, High, Ultra, Fancy
m_QualityLevelSettingsSerialized > m_QualityCustom > m_TerrainLodQuality: word
  Low, Medium, High, Ultra
m_QualityLevelSettingsSerialized > m_QualityCustom > m_AmbientEffectsEnabled: switch
m_QualityLevelSettingsSerialized > m_QualityCustom > m_AdditionalShadowsStructuresEnabled: switch
m_QualityLevelSettingsSerialized > m_QualityCustom > m_AdditionalShadowsTerrainEnabled: switch
m_QualityLevelSettingsSerialized > m_QualityCustom > m_TerrainBlendingEnabled: switch
m_QualityLevelSettingsSerialized > m_QualityCustom > m_MasterTextureLimit: whole
m_QualityLevelSettingsSerialized > m_QualityCustom > m_TextureStreamingEnabled: switch
m_QualityLevelSettingsSerialized > m_QualityCustom > m_SceneDrawDistance: decimal
m_QualityLevelSettingsSerialized > m_QualityCustom > m_ShadowDrawDistance: decimal
m_QualityLevelSettingsSerialized > m_QualityCustom > m_TreeDrawDistance: decimal
m_QualityLevelSettingsSerialized > m_QualityCustom > m_GroundDetailsDrawDistance: decimal
m_FramerateCap: whole
m_StandaloneFramerateCapEnabled: switch
m_AutosaveMinutes: whole
m_WolfMeterEnabled: switch
m_ShowStoryPlayerPosition: switch
m_HudType: word
  Off, Contextual, AlwaysOn
m_InvertY: switch
m_InvertX: switch
m_LockMouseToScreen: switch
m_EnableGamepad: switch
m_GamepadCameraSensitivityPercentage: decimal
m_ReduceCameraMotion: switch
m_LargeSubtitles: switch
m_SwearFilterEnabled: switch
m_MisophoniaFilterEnabled: switch
m_SendUserReports: switch
m_SendTelemetryData: switch
```

`keys` lists the bound actions by name, with the keyboard and mouse bindings side by side. The action and
key names come from the game's code. The game's key screen uses different wording for some of them.
One key can serve several actions because the game uses them in different situations. Unknown actions,
keys, mouse elements and modifiers appear with their numbers.

```powershell
python tld_settings.py keys $settingsFile
```

```text
Action           | ID | Keyboard    | Mouse
Crouch           | 9  | LeftControl |
Down             | 54 | S           |
Fire             | 45 |             | Left Mouse Button
Interact         | 6  | E           | Left Mouse Button
Inventory        | 16 | Tab         |
Journal          | 83 | J           |
Left             | 55 | A           |
Mouse_Horizontal | 2  |             | Mouse Horizontal
Mouse_Vertical   | 3  |             | Mouse Vertical
PauseMenu        | 17 | Escape      |
PickUp           | 12 | E           |
QuickSave        | 93 | F5          |
Reload           | 10 | R           |
Rename           | 78 | R           |
Right            | 56 | D           |
Scroll           | 97 |             | Mouse Wheel
Sprint           | 7  | LeftShift   |
Up               | 52 | W           |
On more than one action
This is normal. The game uses these actions in different situations.
E: Interact, PickUp
R: Reload, Rename
Left Mouse Button: Fire, Interact
80 known actions have no binding. Use --all to list them.
```

Use `--by-key` to look up a key, button or axis and see every action it serves. A modifier is part of
the key combination, as in `Control+K`. A binding can be marked `(off)`, `(inverted)` or `(negative)`
for a disabled binding, an inverted input or a negative axis contribution. A mouse axis can also use
only its `(positive half)` or `(negative half)`. In this view the marks follow the affected action.

```powershell
python tld_settings.py keys $settingsFile --by-key
```

```text
Key or mouse element | Actions
A                    | Left
D                    | Right
E                    | Interact, PickUp
Escape               | PauseMenu
F5                   | QuickSave
J                    | Journal
LeftControl          | Crouch
LeftShift            | Sprint
R                    | Reload, Rename
S                    | Down
Tab                  | Inventory
W                    | Up
Mouse Horizontal     | Mouse_Horizontal
Mouse Vertical       | Mouse_Vertical
Mouse Wheel          | Scroll
Left Mouse Button    | Fire, Interact
```

`--all` adds every known unbound action to the action listing, with empty keyboard and mouse cells.
`--raw` shows each map's fields, then each binding's group, position and stored fields in file order.
It also shows bindings with unreadable IDs, which the other views identify under `Not read`.
Choose one view per command.

```powershell
python tld_settings.py keys $settingsFile --all
python tld_settings.py keys $settingsFile --raw
```

### Change an option or a keyboard binding

`set-option` writes a new file. Give the path shown by `options`, or just its last name when that
name is unique. Names and word choices accept upper or lower case. A switch takes `yes` or `no`.
A whole number takes digits. A decimal takes digits with up to four places after an optional point.
For example, `082.2500` becomes `82.25`, and `82` on a decimal option becomes `82.0`. The tool does
not know the range the game accepts for a number.

The invented file leaves out the HUD type. This edit puts it in the order the game writes the options.
Choosing a value that appears to be a default also writes the field. The tool never removes it.

```powershell
python tld_settings.py set-option $settingsFile --option m_HudType --to AlwaysOn --out "$env:TEMP\option.edited"
```

```text
Settings: settings_survival.189457, 1,870 bytes, passes the exact rebuild check
Change:   m_HudType: (left out, put in by this edit) -> AlwaysOn
Checked:  the edited settings rebuild exactly and differ only as shown
Checked:  the entry table is empty
Written:  C:\Users\you\AppData\Local\Temp\option.edited, 1,884 bytes
SHA-256:  921515398b59b24dea8281cd534da8a5ecbb873086be1d9f3268cff817d5b115
settings_survival.189457 itself was not changed.
```

`set-key` changes the key of one existing keyboard binding. The map stores two numbers for each key.
The edit replaces the numbers in the original text and checks every other character. Here the new key
also opens the inventory. The game uses shared keys for actions in different situations.

```powershell
python tld_settings.py set-key $settingsFile --action Journal --key Tab --out "$env:TEMP\key.edited"
```

```text
Settings: settings_survival.189457, 1,870 bytes, passes the exact rebuild check
Change:   Journal: J -> Tab
Tab also serves Inventory. One key on several actions is normal in the game's own layout.
Checked:  the edited settings rebuild exactly and differ only as shown
Checked:  the entry table is empty
Written:  C:\Users\you\AppData\Local\Temp\key.edited, 1,861 bytes
SHA-256:  c219683348cb725c5169c2cc1bbd74b44124d3aca788eb216b271dd31557eef1
settings_survival.189457 itself was not changed.
```

Settings written by the game have confirmed both numbers for the following keys.

`A C D E F G I J K M Q S T W X Y Z`, `Alpha1 Alpha2 Alpha3 Alpha4`, `Space Tab Return Escape`,
`UpArrow DownArrow RightArrow LeftArrow`, `F5 F6` and `LeftShift LeftControl LeftAlt`.
Three more keys were tested in the game, v2.60, after an edit had written them: `R`, `LeftBracket` and
`Keypad5`. For every other selectable key, the element number follows the order of the game's key list
and is unconfirmed. The edit prints a note when you choose one. If such a number is wrong, the game may
show another key for the action, or none, so look at the key screen of the game after such an edit.

`set-option` and `set-key` have been tested in the game, v2.60. Four options and three keyboard bindings
were edited one after another, `tld_save_apply.py` put the last file in place, and the game loaded it.
The options were one of each kind that `set-option` changes. The settings that the game wrote next kept
the new decimal number, the new whole number and a switch that the edit had put in. They left out the
fourth option, which the edit had set to the first word of its list. The bindings went to a letter, a
bracket and a key of the number pad. The game's key screen showed the three new keys, and each key did
its action. The game wrote both numbers of each key back as the edit had written them. That does not
confirm the second number, because the game may hand back the number it was given. Each command checks
the edited copy before writing it to a fresh output path.

## The mods' keys

In the Steam library, right-click The Long Dark, then choose **Manage** and **Browse local files**. Give
`tld_mod_keys.py keys` the folder Steam opens. MelonLoader makes `Mods` inside it. The command only reads
files.

ModSettings stores each mod's settings in a JSON file at the top of `Mods`. The listing reads every
`.json` file there, including names like `.JSON`. A text value counts whenever it matches a Unity key
name exactly, whatever the field is called. For nested settings, `record > field` names a field and
`list[2]` names the third entry in a list. `None` leaves a key unbound. HotkeyMod uses a separate file,
`UserData\tld_hotkeys.json`. Each key there names a list of items. The table shows how many it holds.

To list the invented mods' keys and see which settings share one, run

```powershell
python tld_mod_keys.py keys "$env:TEMP\tld-example\TheLongDark"
```

```text
Settings files: 5 in Mods, and tld_hotkeys.json in UserData.
Mod                  | Setting            | Key             | DLL
CampLantern          | lightKey           | L               | CampLantern.dll
CampLantern          | aimButton          | Mouse0          | CampLantern.dll
HotkeyMod            | hotkey for 2 items | F1              | HotkeyMod.dll
HotkeyMod            | hotkey for 1 item  | F2              | HotkeyMod.dll
QuickHands           | bulkKey            | LeftShift       | QuickHands.dll
QuickHands           | dropKey            | Q               | QuickHands.dll
QuickHands           | backButton         | Mouse4          | QuickHands.dll
QuickHandsContainers | openAllKey         | Q               | none of this name
Snapshot Saver       | saveKey            | F5              | Snapshot.Saver.dll
Snapshot Saver       | loadKey            | F9              | Snapshot.Saver.dll
Snapshot Saver       | padSaveButton      | JoystickButton3 | Snapshot.Saver.dll
TrailMarker          | markKey            | L               | TrailMarker.dllBAK, turned off
TrailMarker          | eraseKey           | Q               | TrailMarker.dllBAK, turned off
On more than one setting
Q: QuickHands dropKey, QuickHandsContainers openAllKey
Use --settings SETTINGS to compare the keys with a settings file of the game.
2 settings of a mod that is turned off are listed, and no check counts them.
Keys that a mod sets in its own code are not shown. No settings file holds them.
```

The DLL column compares file names by their letters and digits, ignoring case and punctuation. A name
ending in `.dll` takes precedence. If several match, the first in natural name order is shown. A name
with a suffix after `.dll` marks the mod as turned off. Its settings appear in the table and are skipped
by both checks. `none of this name` still counts because a mod can use a different name for its DLL.
A matching DLL can also fail to load. Its name alone cannot tell whether the mod ran.

The shared-key list includes two settings of the same mod. It counts `LeftApple` and `LeftMeta` as
`LeftCommand`, and their right-hand equivalents as `RightCommand`. The table keeps the original spellings.

Give `--settings` the survival settings file from the preceding section to compare with the game's
keyboard and mouse. A key used with a modifier still counts. The game controls and their action marks
appear as they do in `tld_settings.py keys --by-key`.

```powershell
python tld_mod_keys.py keys "$env:TEMP\tld-example\TheLongDark" --settings $settingsFile
```

```text
Settings files: 5 in Mods, and tld_hotkeys.json in UserData.
Mod                  | Setting            | Key             | DLL
CampLantern          | lightKey           | L               | CampLantern.dll
CampLantern          | aimButton          | Mouse0          | CampLantern.dll
HotkeyMod            | hotkey for 2 items | F1              | HotkeyMod.dll
HotkeyMod            | hotkey for 1 item  | F2              | HotkeyMod.dll
QuickHands           | bulkKey            | LeftShift       | QuickHands.dll
QuickHands           | dropKey            | Q               | QuickHands.dll
QuickHands           | backButton         | Mouse4          | QuickHands.dll
QuickHandsContainers | openAllKey         | Q               | none of this name
Snapshot Saver       | saveKey            | F5              | Snapshot.Saver.dll
Snapshot Saver       | loadKey            | F9              | Snapshot.Saver.dll
Snapshot Saver       | padSaveButton      | JoystickButton3 | Snapshot.Saver.dll
TrailMarker          | markKey            | L               | TrailMarker.dllBAK, turned off
TrailMarker          | eraseKey           | Q               | TrailMarker.dllBAK, turned off
On more than one setting
Q: QuickHands dropKey, QuickHandsContainers openAllKey
Also on a key or button of the game
F5: Snapshot Saver saveKey; the game: F5 for QuickSave
F9: Snapshot Saver loadKey; the game: F9 for Screenshot, fixed in its code
LeftShift: QuickHands bulkKey; the game: LeftShift for Sprint
Mouse0: CampLantern aimButton; the game: Left Mouse Button for Fire, Interact
2 settings of a mod that is turned off are listed, and no check counts them.
1 key is a button of a game pad. A settings file holds no pad map, so it is not compared with the game.
Keys that a mod sets in its own code are not shown. No settings file holds them.
```

The closing lines count settings skipped because their mod is turned off. When a counted setting uses a
game pad button, `Mouse5` or `Mouse6`, a separate line counts the distinct buttons of that kind. A
survival settings file has no game pad map or elements for those two mouse buttons. The comparison pairs
`Mouse0` through `Mouse4` with the left, right, middle, fourth and fifth buttons. That pairing follows
the two sets of names and has yet to be tested in the game.

The game also reads three keys in its own code, whatever a settings file holds: `F8`, `F9` and `F10`.
Each takes one kind of screenshot. No settings file holds them, and the game's key screen shows them with
a lock. The comparison counts them as keys of the game and marks them `fixed in its code`. The three were
found in the game's code, v2.61, at the places where it asks for a key by its number. A key that the game
reads in another way is not known to the comparison.

After the comparison, the same notes as in `tld_settings.py keys` identify unread game bindings and
disabled maps. For mod settings, `Not read` gives the file or field and the reason. Other readable settings
still take part in both checks. Keys set in mod code, in `MelonPreferences.cfg`, or in files in
folders inside `Mods` are outside the listing. A weather stage named `Clear` looks just like the key
`Clear`. A different spelling such as `f5` is skipped.

### Check the layout of a keypad

A keypad with buttons of its own can send a key for each button. Its own software sets which key each
button sends. Write that down in a layout file, and `tld_mod_keys.py layout` checks every button against
the keys of the game and of the mods: what uses each key, a key with more than one use, a button whose
key has no use, and the keys that are still free. The command only reads files.

A layout is a JSON file in UTF-8. Keep it outside the game's folder and outside the save folder, for
example in your Documents folder. `tld_example_save.py` writes this one:

```json
{
  "keypad": "Example Keypad",
  "buttons": [
    {"button": "1", "key": "F5", "for": "save"},
    {"button": "2", "key": "F9", "for": "load"},
    {"button": "3", "key": "L", "for": "lantern"},
    {"button": "4", "key": "Keypad5", "for": "spare"},
    {"button": "5", "key": "F5", "for": "save on page 2"}
  ]
}
```

- `keypad` names the keypad. It can be left out.
- `buttons` holds one object for each button, in the order the listing shows them.
- `button` is the name of the button, as text: a number, or a few words. Each button needs a name of
  its own.
- `key` is the key that the button sends, spelled the way Unity spells it, as in the tables above: `F5`,
  `Keypad7`, `LeftShift`, `Mouse3`. A button of a game pad is refused, and so is `None`.
- `for` says what you want the button to do. It can be left out.

Give the command the layout, the game's folder and your settings file. The settings file is needed:
the uses and the free keys depend on the game's controls.

```powershell
python tld_mod_keys.py layout "$env:TEMP\tld-example\keypad.json" "$env:TEMP\tld-example\TheLongDark" --settings $settingsFile
```

```text
Layout: Example Keypad, 5 buttons.
Settings files: 5 in Mods, and tld_hotkeys.json in UserData.
Button | Key     | For            | Used by
1      | F5      | save           | Snapshot Saver saveKey; the game: F5 for QuickSave
2      | F9      | load           | Snapshot Saver loadKey; the game: F9 for Screenshot, fixed in its code
3      | L       | lantern        | CampLantern lightKey
4      | Keypad5 | spare          | nothing
5      | F5      | save on page 2 | Snapshot Saver saveKey; the game: F5 for QuickSave
Buttons with more than one use
1 (F5): 2 uses
2 (F9): 2 uses
5 (F5): 2 uses
Buttons without a use
4 (Keypad5)
Keys on more than one button
F5: 1, 5
Set by a mod that is turned off
3 (L): TrailMarker markKey
Free on the numpad: Keypad0, Keypad1, Keypad2, Keypad3, Keypad4, Keypad6, Keypad7, Keypad8, Keypad9, KeypadPeriod, KeypadDivide, KeypadMultiply, KeypadMinus, KeypadPlus, KeypadEnter, KeypadEquals
Free function keys: F3, F4, F6, F7, F11, F12, F13, F14, F15
Never free: F8, F9, F10. The game reads them in its own code.
Keys that a mod sets in its own code are not shown. No settings file holds them.
```

`Used by` lists the settings of mods that hold the key, and then the game's controls on it, as in the
comparison above. Each setting of a mod counts as one use. The game counts as one use, however many of
its actions share the key. A button with more than one use does several things at once, and a button
without a use does nothing yet. A key can be shared on purpose: the listing says what shares it, and the
command refuses nothing for it. Two buttons can send one key, for example on two pages of a keypad. The
settings of a mod that is turned off are listed apart, under their own heading, and count as no use.

The free keys are the keys of the numpad and the function keys `F1` to `F15` that no button, no setting
of a mod and no control of the game uses. A key that only a mod that is turned off holds is not free
either, so that a free key stays free when you turn that mod on. The three keys that the game reads in
its own code are never free, and a button on one of them counts the game as a use: button 2 above loads
a snapshot and takes a screenshot at the same press.

The layout holds one key for each button. A button that sends a combination such as Ctrl+S cannot be
written in it. The command reads the layout that you write. It cannot read what the keypad's own
software holds, and it does not know the keys that a mod sets in its code.

## The game's own layout for a pad

The game keeps a map for a pad in its own data: which actions each stick, trigger and button does. A
settings file holds no such map. `tld_pad.py layout` lists it. The command reads no file: the maps are
in `tld_pad_data.py`, taken from the game's data, v2.61.

```powershell
python tld_pad.py layout
```

```text
The game's own layout for a pad, game v2.61.
Pad: Xbox One Controller, on the map for a standard gamepad.
Control            | Actions
Left Stick X       | Move_Horizontal, Menu_Primary_MoveHorizontal
Left Stick Y       | Move_Vertical, Menu_Primary_MoveVertical, Scroll
Right Stick X      | Camera_Horizontal
Right Stick Y      | Camera_Vertical
A                  | Continue, Interact, Inventory_Equip, PickUp, SaveJournal, FlyModeAcceptPlacement, Struggle_Tap
B                  | PutBack, Escape, Holster, FlyModeCancelPlacement
X                  | Reload, Delete, BuyNow, FlyModeToggleCoords, Equip, Inventory_Examine, ShowStatsScreen, Overwrite, FeedFire_TakeTorch, ResetAllTimeStats, Options_Confirm, Carry, HarvestCharcoal, Map_World, Menu_HinterlandMailingList
Y                  | Inventory_Drop, ShowAccountPicker, Inventory, FlyModeLockOrientation, Rename, Menu_ToolSelect, Quarter, OpenMap
Left Shoulder      | FlyModeMoveDown, OpenRadial, Inventory_FilterLeft, RotateCounterClockwise
Left Trigger       | FlyModeMoveSlow, AltFire, Container_SelectLeftTable, TabLeft
Right Shoulder     | Sprint, Inventory_FilterRight, FlyModeMoveUp, RotateClockwise
Right Trigger      | Fire, FlyModeMoveFast, Container_SelectRightTable, TabRight
View               | PauseMenu
Menu               | ActionsPanel, Journal
Left Stick Button  | FlyModeToggleEnabled1, Inventory_Sort, AutoWalk
Right Stick Button | FlyModeToggleEnabled2, Crouch, Inventory_AddToSatchel, Menu_SkyboundInsiders, SafehouseCustomize
D-Pad Up           | LightSource, Menu_Secondary_MoveUp
D-Pad Right        | Weapon, Menu_Secondary_MoveRight
D-Pad Down         | Decoy, Menu_Secondary_MoveDown
D-Pad Left         | StartFire, Menu_Secondary_MoveLeft
Without an action: Guide
22 known actions have no control on this pad: Mouse_Horizontal, Mouse_Vertical, Compass, QuickSelectSlot1, QuickSelectSlot2, QuickSelectSlot3, QuickSelectSlot4, Up, Down, Left, Right, SafeCrackLeft, SafeCrackRight, Clothing, FirstAid, QuickSave, QuickLoad, Interact_ScrollDown, Interact_ScrollUp, Crafting, Cooking, TrainStatus
A settings file holds no map for a pad. This is what a pad does when it reaches the game without a layout of Steam.
```

Without a name the listing is for an Xbox One controller. The game has one map for a standard
gamepad, which many pads fit, and the listing gives its controls the names of the pad you ask for:
`xbox` or `xbox360`. `gamepad` shows the same map under the names of the game's input library. Five
pads have a map of their own: `dualshock4`, `dualsense`, `joycons`, `switch` and `procontroller`.

A control can do several actions, each in its own place: in play, in a menu, in the backpack. The
names of the actions are those of `tld_settings.py keys`. `Without an action` names the controls that
the map gives nothing to do, and the line after it names the actions that no control of the pad does.

To look an action up, list by action. Every known action gets a row, with the control that does it:

```powershell
python tld_pad.py layout xbox --by-action
```

This is the game's data. Nobody has compared the listing with a pad in the game yet. A pad that goes
through Steam takes its layout from Steam, and the listing does not know that layout. A later version
of the game can change its maps.

After an update of the game, compare the tables with the installed game: `tld_pad.py check`, with
`--game-dir` and the game folder after it. The command needs the package `UnityPy`, as
`tld_game_names.py check` does, and it only reads. The game folder is the one that holds `tld.exe`.
Without `--game-dir` it comes from the environment variable `TLD_GAME_DIR`. The command prints the game's version, how many maps and actions it read,
and a note for every part of the game's data that it passed over. Then it prints every difference
from `tld_pad_data.py` and from the actions in `tld_keys.py`, or one line that says the game's maps
and actions are the ones in the tables. It ends with exit code 0 only when everything was read and
nothing differs. The tables were read from game v2.61, and against that version the command finds no
difference.

## What a layout of Steam does

A pad that goes through Steam takes its layout from Steam. `tld_steam_layout.py show` reads one layout
file and lists what each control does in each set.

```powershell
python tld_steam_layout.py show "$env:TEMP\tld-example\steam-layout.vdf"
```

```text
Steam layout: Example layout
For: Steam Controller (controller_steamcontroller_gordon)
Set Gameplay
Control                          | Does
Start                            | Inventory
Select                           | PauseMenu
Left bumper                      | mode shift left_trackpad 7
Right bumper                     | Sprint
Left grip                        | Steam CHANGE_PRESET 2 0 0
A                                | Interact
B                                | Crouch
X                                | Inventory, LightSource (long press)
Y                                | key M
Left trigger: full pull          | AltFire
Right trigger: full pull         | Fire
Right trigger: soft pull         | AltFire
Left trackpad: up                | LightSource
Left trackpad: down              | wheel SCROLL_DOWN
Left trackpad: up [mode shift]   | key 1
Left trackpad: down [mode shift] | key 2
Right trackpad                   | MouseCamera (analog)
Right trackpad: click            | Interact
Left stick                       | Move (analog)
Left stick: click                | Sprint
Set Menu, shown as Menus and backpack
Control    | Does
Select     | PauseMenu
A          | Continue
B          | Escape
Left stick | Move (analog)
Switched on with nothing bound: Left trigger
This is what the file holds. Steam uses a layout only while it is the one chosen for the game and the controller.
```

Each set gives the controls a job for one part of the game. In the example, A does `Interact` in
Gameplay and `Continue` in Menu. Steam calls the parts of a pad `switch`, `button_diamond`,
`left_trackpad` and so on. The listing gives the common parts names such as `Left trackpad`. Switches
and face buttons get just the control name, such as `Start` or `A`.

A game action appears by name, such as `Sprint`. The words `key`, `pad`, `mouse` and `wheel` mark a
keyboard key, a pad button, a mouse button and the mouse wheel. `Steam` marks a Steam command.
`mode shift` switches a part to another group of bindings. `(analog)` means the movement of the part
does the action. A plain press has no note. Here a long press of X does `LightSource`, so it gets
`(long press)`. The rows marked `[mode shift]` give the controls while the shift is active. The listing
leaves out groups that are switched off.

With `--set Menu --by-action`, every action the layout names for Menu gets a row with the controls
that do it. An empty cell under `Control` means no control does that action.

```powershell
python tld_steam_layout.py show "$env:TEMP\tld-example\steam-layout.vdf" --set Menu --by-action
```

```text
Steam layout: Example layout
For: Steam Controller (controller_steamcontroller_gordon)
Set Menu, shown as Menus and backpack
Action    | Control
Move      | Left stick
Continue  | A
Escape    | B
PauseMenu | Select
This is what the file holds. Steam uses a layout only while it is the one chosen for the game and the controller.
```

`find` lists the layout chosen for each controller in each account and finds the game's layouts among the
downloads. Give it the folder that holds `steamapps`, usually `C:\Program Files (x86)\Steam` on Windows.
It looks for The Long Dark by default. Use `--game NUMBER` with another game's Steam number to look for
that game. To try it on the invented folder, run

```powershell
python tld_steam_layout.py find "$env:TEMP\tld-example\Steam"
```

```text
Steam folder: %LOCALAPPDATA%\Temp\tld-example\Steam
Game: 305620
Which layout is chosen for the game, by the files of each account:
Account | For                             | Chosen
72      | Steam Deck (controller_neptune) | workshop 410
72      | DualShock 4 (controller_ps4)    | none
none: Steam then uses the default of the game for that controller. These files do not say which layout that is.
Layouts of the game among the downloaded ones:
Number | For                             | Title        | Revision | File
410    | Steam Deck (controller_neptune) | Lookout walk | 2        | %LOCALAPPDATA%\Temp\tld-example\Steam\steamapps\workshop\content\241100\410\610_legacy.bin
411    | DualShock 4 (controller_ps4)    | Cabin menus  | 3        | %LOCALAPPDATA%\Temp\tld-example\Steam\steamapps\workshop\content\241100\411\controller_configuration.vdf
List a layout with: show FILE. A chosen entry names a downloaded layout by its number (workshop), or a template of Steam under controller_base\templates (template).
```

Read across the first table for one account and controller. Account `72` chose `workshop 410` for the Steam
Deck. That number points to `Lookout walk` in the second table. A choice of `template FILE` names a file in
Steam's templates folder. The DualShock 4 has `none` because its choice file has no entry for The Long Dark.
Steam then uses the game's default for that controller. The choice file leaves the identity of that layout
unknown.

Each download row gives the controller, layout title, revision and file. `Lookout walk` names the game
in its URL, and `Cabin menus` names all three of the game's sets. Pass the path under `File` to
`tld_steam_layout.py show` to see what the controls do.

On Windows, one install of Steam showed these locations in December 2026. The paths start at the folder
where Steam is installed.

| Under the Steam folder | Holds |
|---|---|
| `steamapps\workshop\content\241100\NUMBER\` | Downloaded layouts, including a game's official layouts |
| `steamapps\common\Steam Controller Configs\ACCOUNT\config\configset_NAME.vdf` | Choices by game |
| `steamapps\common\Steam Controller Configs\ACCOUNT\config\GAME\` | Layouts the player edited for that game |
| `controller_base\templates\` | Steam's own templates |

A downloaded layout is named `NUMBER_legacy.bin` or `controller_configuration.vdf`. Both are text.
In `configset_NAME.vdf`, `NAME` is a controller type or the number of one device. The file lists each choice
by game number. A game missing from that file has no chosen layout for that controller. The Long Dark has the
number 305620. Its official layouts name the sets Gameplay, Menu and InteractiveDisplay.

Whether Steam Input is switched on for a controller is also unknown. `show` refuses Steam's older form
of a layout. Nobody has compared the listing's part names with the ones the Steam client shows.
Both commands only read files.

## Put an edited save in place, or put a backup back

`tld_save_apply.py` is the only tool here that changes a save file. `apply` puts a file
that `tld_save_edit.py` wrote in place of the live save, after copying the live save to a
backup folder. `restore` puts a backup back. Close the game first.

```powershell
python tld_save_edit.py set-count $save --item GEAR_WoodMatches --count 50 --out "$env:TEMP\sandbox1.edited"
python tld_save_apply.py apply $save --from "$env:TEMP\sandbox1.edited"
```

For the example save, whose folder plays the game's save folder here, `apply` prints:

```text
Save:       sandbox1, 6,606 bytes, last saved by the game at 2026-01-10 09:30:00
Edited:     C:\Users\you\AppData\Local\Temp\sandbox1.edited, 6,583 bytes
Changes:    1 value differs
              m_Dict > global > m_Inventory_Serialized > m_SerializedItems[2] > m_SerializedGear > m_StackableItemSerialized > m_UnitsProxy: 23 -> 50
Checked:    the game is not running
Checked:    both files pass the exact rebuild check
Checked:    the edited file was made from the save as it is now
Backup:     C:\Users\you\TLD-save-backups\sandbox1.backup-20260110-101500, read back and identical
Replaced:   sandbox1 now holds the edited save, read back and identical
To undo:    python tld_save_apply.py restore "C:\Users\you\AppData\Local\Temp\tld-example\sandbox1" --from "C:\Users\you\TLD-save-backups\sandbox1.backup-20260110-101500"
```

The date and the time in the name of a backup are those of your clock, so your backups have
other names than the ones shown here.

`apply` refuses, and changes nothing, unless all of this holds:

1. The game is not running. The tool looks for a running program named `tld` (`tld.exe`
   on Windows).
2. The live save and the edited file both pass `tld_save_codec.py verify`.
3. The edited file was made from the live save as it is now. The game stamps the time on a
   save whenever it writes it, so the tool can tell when the game has saved since the edit
   was made. It then refuses, because putting the file in place would undo what the game
   saved. Make the edit again from the current save.
4. The edited file holds the same entries as the live save (`boot`, `global`, and one for
   each scene), in the same order. `tld_save_edit.py` never adds, removes or moves an entry,
   so a file with other entries did not come from it. The refusal names the entries that
   are missing or extra. A file with no entries at all passes the three checks above, and
   this one stops it.
5. The edited file keeps the last change that `apply` or `restore` made to the save. This
   tool does not touch the time that the game stamped on a save, so check 3 cannot tell
   apart two edited files that were made from the same save. Putting the second one in place
   would undo the first without a word. To catch that, the tool reads the newest backup of
   the save in the backup folder. When the game has not written the save since that backup
   was taken, the backup is the save as it was before the last change, and the edited file
   must still hold that change:
   - An inventory entry that the last change removed is still gone.
   - An entry that it added is still there.
   - A value that it changed is not back at what the backup holds. The value may have
     changed again, and the item that holds it may have been removed.

   The refusal names the first thing that the file would undo. The check cannot know why a
   file lacks the last change, so it also refuses a file that takes a part of it back on
   purpose, and a file that brings back something a `restore` took away. To take the whole
   change back, use `restore`. To put such a file in place as it is, add `--allow-undo`.

Check 5 has limits. It does not run when the backup folder holds no backup of the save,
when the newest one cannot be read, or when the game has written the save since that backup
was taken. It sees only the backup folder in use, so a backup that was moved away, or
another `--backup-dir`, hides the last change from it. It looks one change back and no
further. A list that is longer or shorter than before counts as one value. When the check
has run, the preview says so and names the backup. With `--allow-undo` it names the first
thing that goes.

The example save holds 50 matches now. A second file made from it keeps that change, and a
file that sets the matches back to 23 takes it back:

```powershell
python tld_save_edit.py set-condition $save --item GEAR_Hatchet --condition 100 --out "$env:TEMP\sandbox1.second"
python tld_save_apply.py apply $save --from "$env:TEMP\sandbox1.second" --dry-run
python tld_save_edit.py set-count $save --item GEAR_WoodMatches --count 23 --out "$env:TEMP\sandbox1.undo"
python tld_save_apply.py apply $save --from "$env:TEMP\sandbox1.undo" --dry-run --allow-undo
```

The first dry run prints this line among the others, and the second one the line after it:

```text
Checked:    the edited file keeps the last change made to the save (backup sandbox1.backup-20260110-101500)
```

```text
Undoes:     the last change made to the save, or a part of it, as --allow-undo allows (backup sandbox1.backup-20260110-101500): m_Dict > global > m_Inventory_Serialized > m_SerializedItems[2] > m_SerializedGear > m_StackableItemSerialized > m_UnitsProxy would lose the change from 23 to 50
```

Then it works in this order and stops at the first step that fails:

6. The live save is copied to the backup folder under a new name, and the copy is read back.
7. The edited content is put in place of the live save in one step, and the save is read
   back.

To see the backups of a save and put one back:

```powershell
python tld_save_apply.py backups $save
python tld_save_apply.py restore $save --from "$HOME\TLD-save-backups\sandbox1.backup-20260110-101500"
```

`backups` lists them, newest first. Give `restore` the name that it lists for you. For the
example save the two commands print:

```text
backup                                 bytes  the save as of
sandbox1.backup-20260110-101500        6,606  2026-01-10 09:30:00
1 backup of sandbox1 in C:\Users\you\TLD-save-backups, newest first.
To put one back: python tld_save_apply.py restore "C:\Users\you\AppData\Local\Temp\tld-example\sandbox1" --from "C:\Users\you\TLD-save-backups\BACKUP_NAME"
```

```text
Save:       sandbox1, 6,583 bytes, last saved by the game at 2026-01-10 09:30:00
Restoring:  C:\Users\you\TLD-save-backups\sandbox1.backup-20260110-101500, 6,606 bytes, the save as of 2026-01-10 09:30:00
Checked:    the game is not running
Checked:    that file passes the exact rebuild check and is a copy of sandbox1
Backup:     C:\Users\you\TLD-save-backups\sandbox1.backup-20260110-102000, read back and identical
Replaced:   sandbox1 now holds the restored save, read back and identical
To undo:    python tld_save_apply.py restore "C:\Users\you\AppData\Local\Temp\tld-example\sandbox1" --from "C:\Users\you\TLD-save-backups\sandbox1.backup-20260110-102000"
```

`restore` first backs up whatever the live save holds at that moment, so a restore can be
undone as well. It also works when the live save is damaged or missing. A file is only ever
put in place of the save it came from. The example save holds 23 matches again, and its
backup folder holds two backups.

Backups go to `TLD-save-backups` in your home folder, or to the folder you name with
`--backup-dir`. A backup is named after the save, the date and the time, for example
`sandbox1.backup-20260110-101500`. The folder must be outside the game's save folder,
because Steam Cloud syncs everything under `Hinterland\TheLongDark`. This tool never
deletes or overwrites a backup.

`--dry-run` runs every check, prints what would happen, and changes nothing. `--allow-undo`
lets `apply` put a file in place that takes back the last change to the save, or a part of
it: see check 5 above.

Exit code 0 means done, 1 means refused or stopped with the reason printed, and 2 means a
file was not found or an option was wrong.

Checked in the game (v2.60, changelist 189457), on a survival save:

- `apply` put an edit of Wood Matches from 40 to 50 in place. The game showed 50.
- With the game running, `restore` refused and changed nothing.
- With the game closed, `restore` backed up the game's newer save and put the earlier one
  back. The game showed 40, and the save file was byte for byte the one from before the
  test.

### Put an edited survival profile in place

Close the game and choose the current `profile_survival.` file with the highest numeric suffix.
The following plan uses the invented profile and the copy written by `unlock-feats` above. A dry run
checks both files and shows every changed value before anything is written.

```powershell
python tld_save_apply.py apply $profileFile --from "$env:TEMP\profile.edited" --dry-run
```

```text
Profile:    profile_survival.189457, 1,045 bytes, a profile does not record when the game last saved
Edited:     C:\Users\you\AppData\Local\Temp\profile.edited, 1,031 bytes
Changes:    10 values differ
              m_FeatsSerialized > m_Feat_BookSmartsSerialized > m_HoursResearch: 37 -> 250
              m_FeatsSerialized > m_Feat_EfficientMachineSerialized > m_ElapsedHours: 410.25 -> 12000.0
              m_FeatsSerialized > m_Feat_FireMasterSerialized > m_NumFiresStarted: 0 -> 1000
              m_FeatsSerialized > m_Feat_FreeRunnerSerialized > m_ElapsedKilometers: 12.5 -> 50.0
              m_FeatsSerialized > m_Feat_SnowWalkerSerialized > m_ElapsedKilometers: 243.75 -> 1000.0
              m_FeatsSerialized > m_Feat_StraightToHeartSerialized > m_ItemConsumedCount: 19 -> 250
              m_FeatsSerialized > m_Feat_BlizzardWalkerSerialized > m_BlizzardHoursOutside: 14.25 -> 480.0
              m_FeatsSerialized > m_Feat_MasterHunterSerialized: "false" -> "true"
              m_FeatsSerialized > m_Feat_SettledMindSerialized: "false" -> "true"
              m_FeatsSerialized > m_Feat_CelestialNavigatorSerialized: "false" -> "true"
Checked:    the game is not running
Checked:    both files pass the exact rebuild check
Checked:    only editable feat values differ from the live profile
Would copy: C:\Users\you\TLD-save-backups\profile_survival.189457.backup-20310408-112342
Dry run:    nothing was changed. profile_survival.189457 would be written from the checked file.
```

For a profile, `apply` allows changes to the known feat counters and switches, including a counter
put first in a record that lacked it. Everything else must match the live profile, down to the stored
fractions and field order. If the game has written other progress since the edit, the refusal identifies
a difference. Make the edit again from the current profile. A profile has neither a save name inside it
nor a game time stamp. The file name supplies the build for backup and restore.

```powershell
python tld_save_apply.py apply $profileFile --from "$env:TEMP\profile.edited"
python tld_save_apply.py backups $profileFile
$profileBackup = "$HOME\TLD-save-backups\profile_survival.189457.backup-20310408-112342"
python tld_save_apply.py restore $profileFile --from $profileBackup
```

Use the actual name from `backups` for `$profileBackup`. Its date and time say when the backup was
made. Both `apply` and `restore` check the backup outside the save folder before replacing the live
profile, then read the replacement back. A missing profile can be restored. An existing file at the
profile path must rebuild exactly and hold a profile. A save and a profile cannot replace each other.

A profile backup must keep the exact build-specific name and backup suffix the tool gave it. An unrelated
or renamed file cannot establish its build. The internal changelist can differ from the build in the name.
As with a save, a usable newest backup lets `apply` refuse to undo the last change unless you use
`--allow-undo`. A change to a field outside feat progress makes that backup unsuitable for this check.
If two files differ only in editable progress, their contents alone cannot identify who changed them.

Putting a profile in place has been tested in the game, v2.60. `apply` made its backup and put a profile
that `unlock-feats` had written in place in the game's own folder, and the game loaded it. `restore` then
put the backup back, and the game loaded that profile as well.

### Put edited survival settings in place

Close the game. The current settings file is the `settings_survival.` file with the highest numeric
suffix in `%LOCALAPPDATA%\Hinterland\TheLongDarkNoSync\Survival`. To preview a change, name that
live file and the copy that `set-option` or `set-key` wrote. This example uses the invented
settings and the Journal key change above.

```powershell
python tld_save_apply.py apply $settingsFile --from "$env:TEMP\key.edited" --dry-run
```

```text
Settings:   settings_survival.189457, 1,870 bytes, settings as of 2031-07-19 14:37 UTC
Edited:     C:\Users\you\AppData\Local\Temp\key.edited, 1,861 bytes
Changes:    1 value differs
              Journal: J -> Tab
Checked:    the game is not running
Checked:    both files pass the exact rebuild check
Checked:    only editable options and keyboard bindings differ from the live settings
Would copy: C:\Users\you\TLD-save-backups\settings_survival.189457.backup-20320415-091500
Dry run:    nothing was changed. settings_survival.189457 would be written from the checked file.
```

The plan shows the UTC time in `m_LastValidUtcTicks`, the same time shown by `options`. It lists each
changed option with its path and both values. If the live file leaves out an option, the plan says so.
A changed keyboard binding appears as the action and its old and new keys.

`apply` compares both files. An option may be changed or put in at its place in an existing record.
A changed keyboard map must have the same bindings, field order and text apart from the two key numbers
for each changed action. The mouse map, text options, unknown fields and fields kept by the game must
all match. In the real settings files checked, the UTC ticks differed between any two writes of the
game. If the time or another protected field differs, make the edit again from the current settings. The comparison can identify allowable changes.
It cannot tell which program made two files that differ only in those changes.

```powershell
python tld_save_apply.py apply $settingsFile --from "$env:TEMP\key.edited"
python tld_save_apply.py backups $settingsFile
$settingsBackup = "$HOME\TLD-save-backups\settings_survival.189457.backup-20320415-091500"
python tld_save_apply.py restore $settingsFile --from $settingsBackup
```

Choose the backup that `backups` lists for your file. Keep its name, including the build number, date,
time and any numbered suffix. A settings file has no internal save name. `restore` checks the name of the
backup and that it holds settings. It can put back a missing file. An existing settings file must pass
the exact rebuild check. Both commands read back the backup outside the settings folder before replacing
the live file, then read the replacement back. A dry run performs the checks and leaves the files alone.

As with a profile, `apply` checks the newest usable backup in the chosen folder for an edit it would undo.
It checks each option and each action, including separate bindings in one map. A newer game time or
another difference outside those edits makes that backup unsuitable. To allow an undo named in the
preview, add `--allow-undo`.

Putting settings in place has been tested in the game, v2.60. `apply` made its backup and put an edited
settings file in place in the game's own folder, and the game loaded that file. `restore` then put the
backup back. It first made a backup of the settings as the game had left them, and afterwards the live
file was the same as before the test, byte for byte.

### Several edits, then one apply

An edit command reads one file and writes a new one. So edits can follow each other: give
each command the file that the one before it wrote, and put the last file in place.

```powershell
python tld_save_edit.py set-liters $save --item GEAR_WaterSupplyPotable --liters 2.5 --out "$env:TEMP\sandbox1.step1"
python tld_save_edit.py copy-item "$env:TEMP\sandbox1.step1" --item GEAR_Crackers --out "$env:TEMP\sandbox1.step2"
python tld_save_edit.py remove-item "$env:TEMP\sandbox1.step2" --item GEAR_BirchbarkTea --out "$env:TEMP\sandbox1.step3"
python tld_save_apply.py apply $save --from "$env:TEMP\sandbox1.step3" --dry-run
```

`apply` compares the last file with the live save and lists what differs before it changes
anything. For these three edits, made after the `restore` above, it prints:

```text
Save:       sandbox1, 6,606 bytes, last saved by the game at 2026-01-10 09:30:00
Edited:     C:\Users\you\AppData\Local\Temp\sandbox1.step3, 6,568 bytes
Removed:    1 inventory entry (entry numbers as in the save)
              entry 10, GEAR_BirchbarkTea
Added:      1 inventory entry (entry numbers as in the edited file)
              entry 23, GEAR_Crackers
Changes:    1 other value differs (entry numbers as in the save)
              m_Dict > global > m_Inventory_Serialized > m_SerializedItems[0] > m_SerializedGear > m_WaterSupplySerialized > m_VolumeProxy: 2000000000 -> 2500000000
Checked:    the game is not running
Checked:    both files pass the exact rebuild check
Checked:    the edited file was made from the save as it is now
Checked:    the edited file keeps the last change made to the save (backup sandbox1.backup-20260110-102000)
Dry run:    nothing was changed. Without --dry-run, sandbox1 would be copied to C:\Users\you\TLD-save-backups\sandbox1.backup-20260110-103000 and then replaced.
```

- `Removed` lists the inventory entries that the edited file no longer holds, each under its
  entry number in the live save. `Added` lists the entries that only the edited file holds,
  each under its entry number in that file: the copied crackers were entry 24 after the
  second edit, and they are entry 23 after the third, which took out an entry before them.
  A block is left out when it has nothing to list.
- `Changes` lists every other value that differs. It names an inventory entry by its number
  in the live save, also when an entry before it is gone.
  - A field that only one of the two files holds is listed with its value on that side and
    `(left out)` on the other, as in `m_Points: (left out) -> 40`. That is how a number
    shows up that `set-player` or `set-skill` put in because the game had left it out.
  - When the fields that both files hold are in another order, that is a line of its own.
    Where in its record a new field sits is not shown.
  - A list that is longer or shorter than before is one line with the two lengths, as in
    `2 items -> 0 items` after `cure`. What changed inside such a list is not listed.
- Each block shows ten lines at most and counts the rest.
- The entries of the two inventories are matched by instance number and item name. The name
  counts because `copy-item` can give a copy the number that a removed item had, and that
  is listed as one entry removed and one added. When a number is missing or occurs twice,
  or when the entries that both inventories hold are in another order, the inventories are
  compared position by position. An inventory of another length is then one line under
  `Changes`, and nothing is listed as removed or added.

Things to know about several edits in a row:

- `remove-item` moves every entry number above the removed one down by one. Make it the last
  edit, or run `items` on the file it wrote before the next edit.
- An edit never overwrites a file, so every step needs a file name that is not taken. For a
  second round, use other names or another folder.
- `apply` checks the last file against the live save as it is at that moment. When the game
  has saved since the first edit was made, it refuses, and the edits have to be made again.
- Two files that were each made from the live save cannot be put in place one after the
  other. The second one does not hold what the first one changed, so `apply` refuses it
  (check 5 above). Give each edit the file that the edit before it wrote, as in the example,
  or make the second file once the first is in place.

## Keep the item table current

Run this after a game update or after adding an item mod. It exits with 0 when every
prefab is classified and lists the missing names otherwise.

```powershell
$game = "C:\Program Files (x86)\Steam\steamapps\common\TheLongDark"   # your game folder
python tld_prefab_diff.py `
  --catalog "$game\tld_Data\StreamingAssets\aa\catalog.json" `
  --catalog "$game\tld_dlc\TFTFT\DLC01.json" `
  --catalog "$game\tld_dlc\IronRoad\DLC02.json"

python tld_prefab_diff.py (Get-ChildItem "$env:LOCALAPPDATA\Hinterland\TheLongDark\Survival\sandbox*" -Exclude *.csv).FullName
```

The catalogs are the authoritative list of game items. Saves add the items that mods
define. Add each missing name to `TAXONOMY_LOOKUP`, and to `DLC_PREFABS` or `MOD_PREFABS`
when it is not a base game item.

### Compare with the wiki

`tld_wiki_updater.py` fetches the item lists from the game's Fandom wiki and reports the
wiki items that the item table does not cover. It needs internet access and the
`requests` package (`pip install requests`). It does not change `tld_taxonomy.py`.

```powershell
python tld_wiki_updater.py
python tld_wiki_updater.py --save "$env:LOCALAPPDATA\Hinterland\TheLongDark\Survival\sandbox1"
python tld_wiki_updater.py --patch
```

`--save` also lists the prefabs in that save that the item table lacks. `--patch` writes
the report to `missing_prefabs.json` in this folder. When a wiki category cannot be
fetched, the run exits with 1 and leaves `missing_prefabs.json` as it is.

The wiki ranks last as a source of item names, after the game's catalogs, real saves and
`ItemDictionary.cs`. Wiki pages use display names, so check a new name against a real save
before adding it to the helper's name table.

### Read the names from the game

`tld_game_names.py` reads the name of every item from the game's own files and compares
them with `GAME_NAMES`, the name table in `tld_taxonomy.py`. Run it after a game update. It
only reads the game folder. It needs the `UnityPy` package, which reads Unity's asset
files (`python -m pip install UnityPy`). No other tool here needs that package.

```powershell
$game = "C:\Program Files (x86)\Steam\steamapps\common\TheLongDark"   # your game folder
python tld_game_names.py check --game-dir $game
python tld_game_names.py export "$env:TEMP\tld-names.json" --game-dir $game
```

The game folder is the one that holds `tld.exe`. Without `--game-dir` it comes from the
environment variable `TLD_GAME_DIR`.

`check` ends with 0 when the game's names are the ones in `GAME_NAMES`, and with 1 when a
name is new, different or gone. It lists each of those. For game v2.60 it opens 17 of the
game's bundle files and prints:

```text
Game version: 2.60 189457 S. Parts read: base, DLC01, DLC02.
Prefabs with an item record: 706. With an English name: 695.
All 695 names are the ones in GAME_NAMES in tld_taxonomy.py.
```

It does not change `tld_taxonomy.py`. When names differ, put them into `GAME_NAMES` by hand
and set `GAME_NAMES_VERSION`, in the same file, to the version of the game they come from.

`export` writes what it read to a JSON file: for every prefab the name, the key of the
name, the item record, the condition group and the weight in billionths of a kilogram.
Then come the game's table of condition steps, which holds the words `Fresh`, `Mint` and
`Perfect` and the condition each one starts at, and the items that got no name. It refuses
to write into the game folder.

How the game stores a name, in four steps, is at the top of `tld_game_names.py`.

## Where the item table comes from

Checked against game v2.60 (changelist 189457):

- the game's addressables catalogs: 710 gear prefabs (438 base, 246 DLC01, 26 DLC02)
- `Helpers\ItemDictionary.cs` in this repository: 473 names, current to game v2.27
- real saves, one of them a developer-console `add_all_gear` dump
- five ModComponent packs: FoodPackByTKG, RetroFood, ItemPiles, MoreWood, LitharsRidge

The categories are a grouping for reports. They are not the game's inventory categories.

## Run the tests

```powershell
python -m unittest -v
```

The tests build their own small saves, so they need no game files. One test file,
`test_readme_examples.py`, runs the guide's commands on the example saves, profile, settings file, layouts and
game folder and compares what they print with the outputs shown here. To check your real saves as well, point
`TLD_SAVE_DIR` at their folder first:

```powershell
$env:TLD_SAVE_DIR = "$env:LOCALAPPDATA\Hinterland\TheLongDark\Survival"
python -m unittest -v
```

With `TLD_SAVE_DIR` set, the edit tests also change one count, one condition, one amount of
liquid, one amount of calories and the rounds of one weapon in each real save that has
them, repair every real inventory, take one item out of each, copy one item in each, change
the player's five values, change the points of up to two skills in each, cure each real
save that holds one of the five afflictions, and move the character in each. They also list
the photos in each save, work out the weights of each inventory, and change the shots left in
each inventory camera. That happens in memory only: no file is written. The apply tests copy
each real save into a temporary folder and work on the copy. The reader tests write each real
save's CSV to a temporary folder. Your save folder is only read. Allow ten to fifteen minutes
for the whole run.

The expected compressor output in the tests comes from the C# compressor in this
repository, `Helpers\CLZF.cs`.

The tests for the wiki helper need the `requests` package, as the helper does. Without it
they are skipped, and the run still ends with `OK`. They never reach the wiki: a stand-in
answers in its place, and the report goes to a temporary folder.

The tests for `tld_game_names.py` need neither the game nor `UnityPy`. They build a small
game folder with a catalog in the game's format, and a stand-in plays the package. The tests
for `tld_pad_game.py` work the same way. Seven more tests read a real game folder. They run when `TLD_GAME_DIR` names that folder and `UnityPy`
is installed, and they only read:

```powershell
$env:TLD_GAME_DIR = "C:\Program Files (x86)\Steam\steamapps\common\TheLongDark"
python -m unittest -v test_tld_game_names
```

GitHub runs the same tests on every pull request and on every push to `master`, on
Windows and Linux with Python 3.9 through 3.14. The workflow is
`.github/workflows/tests.yml` at the top of the repository. It installs `requests` for
the wiki helper's tests. It has no real saves, so the checks that need `TLD_SAVE_DIR` are
skipped there, and no game, so the seven tests that need `TLD_GAME_DIR` are skipped too.

## Known gaps

- The Trader report uses metric units and the game's internal names for exchanges, improvements and talks.
  It formats the four wanted-item types used in v2.61 and weights for individual gear. Five other types
  show their names and stored numbers. The report does not tell when the Trader can be reached.
- The Trader trust edit has not been tested in the game.
- The mod key listing skips keys set in code, `MelonPreferences.cfg` and files below the top of `Mods`.
  A value such as the weather stage `Clear` can look like a key. A key spelled in another case is skipped.
  A matching DLL can fail to load. The mouse button pairing has not been tried in the game. `Mouse5`,
  `Mouse6` and game pad buttons have no matching elements in the survival settings file.
- The layout check reads the layout that you write. It cannot read what a keypad's own software holds, and
  a button that sends a combination of keys cannot be written in a layout.
- Of the keys that the game reads in its own code, the comparison and the layout check know three: `F8`,
  `F9` and `F10`, found in the code of v2.61 where it asks for a key by its number. A key that the game
  reads in another way is not known.
- The pad listing shows the game's own maps of v2.61. It does not know a layout of Steam, and it has
  not been compared with a pad in the game.
- The Steam layout listing cannot tell which layout Steam uses when none is chosen, or whether Steam Input
  is switched on for a controller.
- Survival settings edits cover numeric options, switches, word choices and existing keyboard bindings.
  They cannot edit text options or mouse bindings, add a binding to an unbound action, or change a binding
  with a modifier key. The listing uses the action and key names in the game's code.
  Some names on the game's key screen are worded differently.
- `region` stays blank for a scene the reader's table does not know, and for a reused
  interior (such as `TrailerC`) that no door of an outdoor zone leads to, in a save that
  has visited more than one region. No save checked so far has either.
- The names of the two mines that join regions come from the game's wiki, not from the
  game's own text.
- The reader's CSV reports the stored weight in `unit_weight_kg` and `unit_weight_lb`.
  `weights` works out what the game shows for the inventory, including the lower weight
  of partly eaten food. The remaining unknowns are listed under [Carried weight](#carried-weight).
- Powders (flour, salt, oats, gunpowder) store their amount as a weight. It is not read.
- The game's display name is known for 1,014 of the 1,040 prefabs. 695 names come from
  the game's own files, read from v2.60: the base game and both DLCs. 191 come
  from the C# editor, for items that are in none of the game's three survival catalogs, and
  128 from the mod packs. The other 26 show a name made from the prefab name: the game's
  files give them no name asset, or a name key without English text.
- A name is the game's own text, also where it looks wrong or says little. The game calls
  every Polaroid `Polaroid`, and its files give the cattail plant the name of the Technical
  Backpack. The `prefab` column tells such items apart. A player does not see that slip. A
  cattail plant that a console command added showed in the inventory as a `Cat Tail Stalk`,
  and no real save checked holds a cattail plant, in an inventory or in a scene.
- The game's inventory puts a word for the condition in front of a name: `New Beef Jerky`,
  `New Hoodie`, `Perfect Rifle Ammunition`, `Gourmet Acorn Bannock`. These four were read in
  the game, and three more: `Ragged Cotton Toque` at 25%, `Worn Sports Socks` at 53% and
  `Decent Trail Boots` at 86%. A box of film at 100% showed its plain name. The reader shows
  the name without that word.
- Eight names hold a character outside plain ASCII: a typographic apostrophe, as in the
  Spelunker's Lantern, or the u with two dots in the name Rudiger. The CSV holds the
  character. A console that cannot show it prints an escape such as `\u2019` in its place.
- After a game update, `tld_game_names.py check` lists the names that changed. Putting them
  into `GAME_NAMES` is done by hand. The tool is written against game v2.60 and UnityPy
  1.25.4, and it was checked on a copy of the game's files, not yet on Windows against an
  installed game.
- The key of a name is matched without regard to upper and lower case. That rests on three
  film boxes, whose records write the key in another case than the game's text table does,
  and on the game's wiki, which calls them by the table's text. It has not been checked on
  the screen.
- Saves from before 2018 use a different format and are not supported.
- No save checked so far contains text outside plain ASCII. If the game writes such text
  in a form `tld_save_codec.py` does not reproduce, `verify` reports `FAILED` for that save.
- `tld_save_apply.py` knows the game by its Windows program name, `tld.exe`. On other
  systems it looks for a program named `tld`, and that has not been checked against the game.
