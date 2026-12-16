# Roadmap

What gets built, in what order, and where each piece stands. The owner decides the order.
`README.md` in this folder says what the tools do today. This file says what comes next.

Coding agents: do not start an item on your own. Ask the owner which one to take. When a
change finishes or advances an item, update this file in the same commit.

## Build order

The rows stand in build order.

| Block | What it adds | State |
|---|---|---|
| F | Foundations: the tests run on GitHub, the wiki helper has tests, the folder has one decompressor, and coding agents have a context file | Done |
| R | Reader depth: more of what a save holds, read correctly | Built, with carried weight as the game shows it. Open: the weights that no reading in the game has checked yet, and the word for the condition that the game puts in front of a name |
| I | Inventory edits: add an item, remove an item, repair everything, liters, calories, rounds, film in the camera | Built and tested in game |
| P | Player edits: condition, calories, thirst, fatigue, cold, position, cure afflictions, skills | Built and tested in game, `cure` for all five kinds of affliction it knows. The block is closed. More kinds of affliction come later |
| Feats | Feats and profile edits | Built and tested in game: the owner loaded an edited profile and a save with an edited list of feats. One command, `set-feat`, still waits for a profile of its own to be loaded. The detail is below |
| Settings | The settings of the survival game: list and change key bindings and options | Built and tested in game: the reader, which lists every option and every key binding of a settings file, two edits, one option and one keyboard binding, and `apply` for a settings file. The owner put an edited settings file in place, and the game loaded it. Decided by the owner: the tools read the mods' key settings and do not change them. That reading is built, with Controller: `tld_mod_keys.py`. The detail is below |
| Controller | Controller support: the pad options, what the buttons of a pad do, and the layouts of the owner's devices | In progress: the first piece waits for a test in the game. The second, the reading of the mods' key settings, the third, the check of a keypad's layout, and the fourth, a listing of the game's own layout for a pad, are built. The fifth, the layouts kept by Steam, is built: a listing of one layout file, and a search of the folder of Steam for the layouts of the game and for the chosen one. Decided by the owner: it covers the two pad options of the settings file, the bindings of a pad, the layouts of a Steam Controller of the first generation and of an Xbox controller, and the layout of a keypad, and it reads the mods' key settings for that keypad. An app that a pad can drive belongs to block U. The detail is below |
| Trader | The Trader: read his state (trust, contacts, offers, special requests), a report command, and one edit (trust) | In progress. Decided by the owner: it gets the edit of the trust. The report is built: `tld_trader.py report` lists the trust, what the save has opened, the offers with their two prices, special requests and a trade under way, with the limits and unlocks of the game v2.61 from `tld_trader_data.py`. Open: the edit of the trust, a command that compares those tables with an installed game, and US units in the report |
| U | Front end: a standalone desktop client that follows the design of the C# editor | Not started. It comes after the Trader, on top of the tools that exist by then. Asked for by the owner: switching single feats on and off there, and an app that a pad can drive |
| T | Live tracker: where animals, corpses, Tale objects and one-of-a-kind items are as of the last game save, then a watcher that follows new saves | Not started. It comes after the front end |
| Story | The story game: the features of the blocks above, ported to its saves, its profile and its settings | Not started. It comes after the survival blocks, as a port. Open before it starts: the codec does not rebuild the story game's profile and settings files yet, and no story save has been checked |

## Block R in detail

| Item | State |
|---|---|
| Weight, liters and calories for every item | Done. The CSV also gives pounds and US gallons, and `liquids` gives US gallons. They follow the rule that was read off the game's screen: the metric amount is rounded to two decimals, converted, and cut off after two decimals |
| Carried weight as the game shows it | Built: the listing `weights` of `tld_save_edit.py` shows what each inventory item weighs and the weight of all of it, in kilograms and pounds. The rules fit every weight that was read off the game's screen, v2.60. A stack weighs its share of one pack (12 matches, 6 pills, 1 stick). Liquid adds its liters times the weight of a liter (water 1.0, kerosene 0.8, antiseptic 1.4 kg). Food that is partly eaten weighs its share of the calories. Worn clothing shows its full weight and counts 75% in the total. The total adds the weights after each is rounded to two decimals. Film in a camera weighs nothing. Open, and marked "not checked" in the listing: powders, spray paint, quarters and carcasses, rounds in a firearm, tools with a tool belt worn, a rifle with a scabbard worn, food with more calories than a whole one, and liquid whose amount the save does not set or does not write as a whole number. Also open: wet clothing, and which way the game rounds a weight that is exactly halfway between two hundredths |
| The game's display name where a source states it | Done for 1,014 of 1,040 prefabs. The game's own text gives 695 of the names and ranks first. The others come from the C# editor, the mod packs and the wiki. `tld_game_names.py` reads the names from a game folder and says which ones differ from the table, for use after a game update. Open: the word for the condition that the game puts in front of a name |
| A region for every record outside the inventory | Done. In the real saves checked no such record has a blank region |

## Block I in detail

| Item | State |
|---|---|
| Liters: the liquid an inventory item holds | Built. Tested in game |
| Calories of a food item | Built. Tested in game |
| Rounds in a weapon | Built. Tested in game |
| Film in the camera | Built: the camera is treated like a gun, with three numbers: shots left, shots taken, and where the images are. The save keeps them in the camera's own list of rounds, in two photo counters, and in a photo list. `set-rounds` takes the camera, with 0 to 6 shots as the game's own data says. The listing `photos` shows the photos, the two counters, whether the image file is next to the save, the shots left and the kind of film in each camera. Tested in game, v2.60: the game showed the 6 shots that were added to an empty camera, took a color photo with one, and later put the 5 unused shots into the box of color film. That test also showed where a save keeps the kind of film: a number in the camera's record, `m_SelectedAmmoIndex`, left out for color and 1 for black and white. And it showed that the saves of one folder share one image file. Open: `set-rounds` cannot choose the kind of the shots it adds, and that `2` means sepia comes from the game's data alone |
| Repair everything in the inventory | Built. Tested in game. Torches and flares that have burned are left alone, and `set-condition` refuses them too |
| Remove an item | Built. Tested in game |
| Add an item | Built in two steps. `copy-item` adds another one of an item the inventory holds. Tested in game: the game showed both, and one could be dropped while the other stayed. `add-item` adds an item the inventory does not hold, named by its internal name or by the name the game shows. Its record comes from the file of item records, `tld_item_records.jsonl` next to the tool, or from the inventory of another save. The new item is that record with four kinds of value from the save it goes into: an instance number of its own, the clock of that save, and the position and the rotation of its character. `build-records` makes a file of item records from the inventories of saves, one record for each kind of item and without those four kinds of value, and `catalog` lists it with both names of every item. The file in the repository holds 432 kinds of item. `add-item` is tested in game too, v2.60: the game showed seven items that were added from that file, one of them a stack and one a container of liquid. One was dropped and picked up, one was worn and one was eaten, and the save the game wrote afterward held the others as they were added |
| Several edits put in place at once | Built: `apply` lists the inventory entries that an edited file adds or takes away, and every other value under its entry number in the live save |

## Block P in detail

| Item | State |
|---|---|
| Condition, calories, and the bars for thirst, fatigue and cold | Built: `player` lists the five, `set-player` changes them. Tested in game |
| A value the game left out of the save | Built. Tested in game, for the cold and for the points of a skill. The game leaves a number out when it is 0. `set-player` puts it in as the first field of its record, where the game writes it, and checks that record on its own. A missing condition is left alone |
| Skills | Built: `skills` lists the points of the nine skills, and `set-skill` changes the points of one. Tested in game: the game showed 350 points of Cooking as level 5 and 40 points of Archery as the start of level 3. The save holds points and no level, so the tool works in points |
| Cure afflictions | Built for the five kinds that a real save has shown in use or that are stored the same way: hypothermia, sprain pain, sprained ankles, sprained wrists and burns. `afflictions` lists them, and `cure` ends every case. Tested in game for all five. Other afflictions wait for a save that holds one |
| Position | Built: `position` prints the scene and where the character stands, and `set-position` moves the character inside that scene. Tested in game. The tool does not know the ground, so the numbers have to come from a spot that is known to be good |

## Feats in detail

| Item | State |
|---|---|
| Feat progress in the profile | Built: `feats` of `tld_profile.py` lists the twelve feats that the profile of the survival game holds. Nine have a counter and a limit, and three have a switch. `set-feat` changes one feat, and `unlock-feats` sets every feat that is still locked to its limit. An edit writes a new file and proves its result: the profile rebuilds exactly, and it differs from the original in the values asked for and nowhere else. The fractions that the game keeps beside a counter, records that the tool does not know and the list of badges already shown stay as they are. A profile of an older build, which holds fewer feats, is read as well. `unlock-feats` is tested in game: the game loaded the edited profile, showed every feat as unlocked, gave no notice and kept the values. `set-feat` writes the same fields one feat at a time. No profile that it wrote has been loaded yet, and its output says so |
| The names | The listing shows each feat under the name that the game shows, from the game's own English text. For two feats that is another name altogether than the data name: Big Cat Killer is `MasterHunter`, and Darkwalker is `NightWalker` |
| The limits | All nine limits are confirmed by profiles that the game wrote. Five were reached in play: Book Smarts, Cold Fusion, Free Runner, Snow Walker and Expert Trapper. Four had come from the C# editor: Efficient Machine, Fire Master, Straight to the Heart and Blizzard Walker. The game's own console command for unlocking every feat wrote the same four numbers, and `true` for the three switches, as the tool does |
| Putting an edited profile in place | Built: `apply`, `restore` and `backups` of `tld_save_apply.py` take a survival profile. For a profile, `apply` allows a change to a feat counter or a feat switch and refuses any other difference. That is how it sees that the game has written the profile since the edit was made. A profile holds no name and no time stamp of the game, so `restore` goes by the name of the backup file. Only the owner runs `apply` and `restore` |
| The feats one game uses | Built: `feats` of `tld_save_edit.py` lists the feats that a save has switched on, and `set-feats` replaces that list or clears it. Tested in game: the game loaded a save with an edited list and wrote the same list into its own next saves. When it loaded a save that listed feats the profile had not unlocked, it marked them as unlocked in the profile, all of them except Celestial Navigator. `set-feats` prints a note about that. Open: how many feats a difficulty allows, and whether a running game uses every feat on a longer list |
| A test in the game | Done for `unlock-feats` and `set-feats`, and for `apply` and `restore` of a profile: the owner ran each one, and the game loaded the result. The game's own console unlocked every feat as well, and its profile was compared with the tool's, value by value. Open: a profile that `set-feat` wrote |
| Darkwalker | The game keeps its thirteenth feat as a badge. Its console command for unlocking every feat adds `Badge_NowhereToHide2020Badge1` to the profile's unlocked badges, and the profile holds no feat record for it. The tool does not edit badges. An edit for that badge is not planned until the owner asks for it |
| Feats in the front end | Asked for by the owner: switching single feats on and off in the app. `set-feats` does it for one game, and `set-feat` for the profile. The app has to show that the game unlocks a feat in the profile when it loads a save that lists it. It belongs to block U |

## Settings in detail

| Item | State |
|---|---|
| The reader | Built: `options` of `tld_settings.py` lists every field that a settings file holds, in file order, with records and nested documents opened. `keys` lists the bindings of the keyboard map and the mouse map: by action, by key with `--by-key`, with the unbound actions with `--all`, and as stored with `--raw`. The listing needs no table of options, so a file of another build is listed as it is. The value of the one field that can hold a token is never printed. Checked on real settings files of several builds: every option and every binding that the tool prints was compared with a separate reading of the same files, and the two agree |
| The names | The actions, the key codes and the modifier keys carry the numbers and names of the game's own code, v2.60, in `tld_keys.py`, with the one action that v2.61 added, TrainStatus. The game's key screen words some actions differently, and the tool does not know those labels yet. The mouse elements are numbered as real files show them, and three of their names were read off the game's key screen |
| Options a file leaves out | The settings class in the game's code, v2.60, has more fields than a settings file holds. In the real files checked, the fields stand in the order of that class, and a field is missing where its value would be zero, off or the first word of its list. One switch was seen written as off. The test in the game showed it for one option: an edit wrote the first word of a list, the game loaded the file, and the settings it wrote next left the field out. So the game seems to leave an option out while it holds its default. `options` shows what a file holds, and `options --all` adds the options of the two classes that the file leaves out, each with its kind and, for a list, its words |
| Edits | Built and tested in game: `set-option` changes one option, and `set-key` gives the keyboard binding of one action another key. Each writes a new file and proves its result: the file rebuilds exactly, and it differs from the original in the one value, or in the two numbers of the one binding, and nowhere else. `tld_options.py` holds the two classes of the game's code, v2.60: the kind of each option and the words of each list. A switch takes yes or no, a number takes digits, and a word is written in the game's spelling. An option that the file leaves out is put in where the game writes it, and the tool never takes one out. A key map stores a second number for a key next to its key code. Real files show that number for some keys, and one rule fits all of them. Three more keys were written by an edit and taken by the game in the test below. For every other key the number follows that rule and the output says that it is unconfirmed. Checked on copies of real settings files of several builds: every option and every keyboard binding was edited, and each result was the same, byte for byte, as a file built by separate means. Open: the second number of a key that the game has not written by itself, the range the game accepts for a number, mouse bindings, a binding for an action that has none, a binding with a modifier key, and options that hold text |
| Putting an edited settings file in place | Built and tested in game: `apply`, `restore` and `backups` of `tld_save_apply.py` take a settings file. `apply` accepts an edited file only when it differs from the live one in what the settings tool changes: the value of an option that can be edited, such an option put in at its place, and the two numbers of a keyboard binding. Any other difference is refused, and so is a file that lacks an option the live file holds. That is how it sees that the game has written the settings since the edit was made: in the real files checked, the time that the game keeps in the file differed between any two writes. The plan lists each option and each binding that differs. A settings file holds no name of its own, so `restore` goes by the name of the backup file, as for a profile. An edited file that would take back the last change of `apply` or `restore` is refused unless `--allow-undo` is given. Checked in scratch folders on copies of real settings files of several builds: each round of dry run, `apply`, `backups` and `restore` left the expected bytes, and every refusal left the files as they were. The owner ran `apply` and `restore` on the game's own folder: the game loaded the file that `apply` had put in place, and `restore` brought back the settings from before the test, byte for byte. Only the owner runs `apply` and `restore` |
| The mods' key settings | Built with Controller, because the layout of a keypad is checked against those keys: `tld_mod_keys.py keys`. Decided by the owner: the tools read them and do not change them. The detail is under Controller in detail |
| A test in the game | Done, on v2.60: the owner edited four options and three keyboard bindings, put the file in place with `apply`, and started the game. The game loaded the file. The settings it wrote next kept a decimal number, a whole number and a switch that an edit had put in, and left out an option that an edit had set to the first word of its list. The key screen showed the three new keys, a letter, a bracket and a key of the number pad, and each key did its action. No real file had confirmed the number of any of the three. The game wrote the three pairs back as the edit had written them. That does not show that it would have chosen the same second number by itself: an action bound to such a key on the game's own key screen would show it. The time that the game keeps in the file was the time of its write. The size that the file records about itself was not brought up to date. `restore` then put the owner's settings back. Not recorded: what the options screens showed. The reader changes nothing, so there is nothing of it to test in the game |

## Controller in detail

| Item | State |
|---|---|
| What the owner asked for | Decided: the two pad options of the settings file, the bindings of a pad, the layouts of a Steam Controller of the first generation and of an Xbox controller, the layout of a keypad whose buttons send keys, and an app that a pad can drive. The last one belongs to block U |
| The pad options | The settings class of the game's code, v2.60, has two: `m_EnableGamepad`, a switch, and `m_GamepadCameraSensitivityPercentage`, a decimal number. The options screen in that code has a switch and a slider that match them, and the game's text has the labels Enable Gamepad and Analog Sticks Sensitivity. `set-option` writes both. No real settings file checked holds either one. Why a file can lack an option is under Settings in detail. Open: what a file that leaves them out stands for, the range of the number, and a test in the game |
| How the game reads a pad | From the game's code, v2.60: in two ways. One is its input library, which also reads the keyboard and the mouse. The other is Steam's controller interface, for which the code keeps three sets of actions, named Gameplay, Interface and InteractiveDisplay. The game's own text holds titles for such actions. The code names five kinds of pad for its diagrams: Xbox, Steam, PS4, PS5 and Switch |
| The bindings of a pad | Built, read only: `layout` of `tld_pad.py` lists the game's own layout for a pad, by control or by action. The settings class holds a map for the keyboard and one for the mouse, and none for a pad, so a settings file is not where the layout of a pad is kept. The game keeps it in the data of its input library: one map for a standard gamepad, which Xbox controllers use, and one each for five named pads. `tld_pad_data.py` holds those maps as tables, from the game's data, v2.61. The options screen has a controller diagram, and the game's text holds its labels. `check` of `tld_pad.py` compares those tables and the actions of `tld_keys.py` with an installed game, as `tld_game_names.py check` does for the names of items. It needs the package UnityPy. Against game v2.61 it finds no difference. Open: a comparison with a pad in the game |
| Layouts kept by Steam | Built, read only. Asked for by the owner: the layouts of a Steam Controller of the first generation and of an Xbox controller. Steam keeps the layout that binds a controller to the game's actions, as a text file. Built, read only: `show` of `tld_steam_layout.py` lists what one layout file holds, each control of each set, or each action of a set with its controls. `find` of the same tool looks into the folder where Steam is installed: which layout is chosen for the game for each controller, which layouts the player edited, and which of the downloaded layouts are layouts of the game. The README says where Steam keeps the files. Open: which layout Steam uses when none is chosen, whether Steam Input is switched on for a controller, and checking a layout against the game's actions and keys |
| The mods' key settings | Built, read only: `keys` of `tld_mod_keys.py` lists every key that the settings files at the top of the game's Mods folder hold, and the keys of the hotkey mod, whose file is in the game's UserData folder. A text value counts as a key when it is spelled as one of Unity's names of keys, whatever its field is called. Each settings file is matched by name with its mod's DLL, and the settings of a mod whose DLL is renamed count as turned off: they are listed, and no check counts them. It reports a key that two settings share, and with `--settings`, a key that the keyboard or mouse map of a settings file uses, with the game's actions on it. Not read: keys fixed in a mod's code, `MelonPreferences.cfg`, and files in folders inside Mods. Open: the pairing of Unity's mouse buttons with the elements of the game's mouse map follows the two lists of names and is not tried in the game |
| The layout of a keypad | Built, read only: `layout` of `tld_mod_keys.py` reads a layout that the player writes as a JSON file: a name for the keypad and, for each button, its name, the key it sends and what it is for. It lists each button with the mods' settings and the game's controls that use its key, the buttons with more than one use and those with none, the keys that are on more than one button, the buttons whose key a turned-off mod is set to, and the numpad and function keys that are still free. It needs `--settings`. It and the comparison of `keys` count three keys that the game reads in its own code, v2.61, whatever a settings file holds: F8, F9 and F10, each for one kind of screenshot. Before those three keys joined it, the owner ran the check on an install with mods and the layout of a real keypad, and it printed what was expected. Not read: what a keypad's own software holds, and a button that sends a combination of keys. Not known: a key that the game reads in its code in another way than by its number |
| A test in the game | Open: the two pad options, set on the game's own screen and by `set-option` |

## Review fixes

A review of the edits and of the `apply` command reported ten findings. Each one was checked
on copies of real saves or in the code, and all ten hold. Nine fixes followed, and all nine
are done. None of them is a new kind of edit, so none adds to what waits for a test in the
game.

| Fix | What it changes | What it leaves open |
|---|---|---|
| Entry table | `apply` refuses a file that does not hold the entries of the live save, by name and in the same order. Before, a file with no entries at all passed every check | |
| Preview fields | The `apply` preview lists a field that was put in or taken out with its value. Before, it gave two lists of field names and no numbers | A list that is longer or shorter than before is still one line with the two lengths |
| Pairing | The `apply` preview matches inventory entries by instance number and item name. Before, a copy that got the number of a removed item was shown as that item with other values | |
| Last change | `apply` refuses a file that would undo the last `apply` or `restore`, which it finds by comparing with the newest backup. `--allow-undo` puts such a file in place all the same. Before, two files made from one save could be put in place one after the other, and the second undid the first without a word | The check looks one change back, needs the backup of that change in the backup folder, and takes a list that is longer or shorter than before as one value |
| Unread documents | Every edit refuses a save that holds a nested document the codec could not open, and the checks for worn clothing and for a rope refuse a record they cannot read. Before, such a record counted as not worn and no rope | Text that is not JSON counts as ordinary text and stops no edit |
| Nested numbers | `remove-item` also checks the instance number of an item inside the entry, such as the canister in a respirator. Before, the entry was removed even when the save still pointed at the item inside it | |
| Liters | `set-liters` refuses to change an amount written with a decimal point or an exponent, which is not how the game writes it, because its unit cannot be known. A new amount with more than nine decimal places is refused however many digits it has | Real saves hold such amounts only where they carry the marks of the C# editor |
| Copy number range | `copy-item` refuses when the instance number for the copy would fall below the lowest number a 32-bit field holds | |
| Dead at zero | `set-player` refuses to change a condition of zero or less, as it already refused a missing one | |

## What holds for every block

- A new kind of edit counts as "not tested in game" until the owner has loaded an edited
  save in the game. In-game tests happen once per block, from a checklist.
- Each block ends with a report to the owner: what was merged, the evidence, what is still
  unproven, and what comes next.

## Nothing of a real save in the repository

The tools are checked on real saves, and nothing of those saves is in this repository, so
that it can be given to other people.

| Item | State |
|---|---|
| The file of item records | Done: a record in the file holds nothing that belongs to the save it comes from. It holds the item as it was: its condition, the count of a stack, fuel, calories |
| The guide, `README.md` | Done. Every output that it shows for a save, a profile or a settings file comes from two invented saves, one invented profile and one invented settings file, which `tld_example_save.py` writes, and `test_readme_examples.py` runs the commands of the guide and compares |
| This file, the comments in the code and the tests | Done: no count taken from real saves, no date of a test, and invented numbers in the tests |
| The readings from the game | They stay, by their nature: what the game showed for a weight or a volume. They are in two tables of the guide and in the weight test that rebuilds the inventory they were read from |

## Stretch goals

Far out. Nothing here is scheduled.

- **Try to repair a damaged save.** Where the reader stands today, from a test with
  deliberately damaged copies of real saves: it refuses most of them, reads about a quarter
  and names the locations it could not read, reads about one in six correctly, and read one
  with a wrong character and no warning. A save carries no checksum. A first step would be to
  salvage every location that still reads and to say what is lost.

## Not planned

- The three cheat switches of the C# editor.
