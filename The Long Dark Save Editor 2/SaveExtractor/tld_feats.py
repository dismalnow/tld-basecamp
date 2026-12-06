"""The names and progress records of the survival feats."""

from __future__ import annotations

import difflib
from dataclasses import dataclass
from typing import Dict, Sequence, Tuple


@dataclass(frozen=True)
class Feat:
    name: str
    shown: str
    counter: str = ""
    unit: str = ""
    limit: int = 0
    whole: bool = False
    confirmed: bool = True
    accumulator: str = ""

    @property
    def field(self) -> str:
        if self.name == "ExpertTrapper":
            return "m_Feat_ExpertTrappererialized"   # the spelling in the game
        return f"m_Feat_{self.name}Serialized"


# The shown names are the game's own English text, v2.60. For two feats that is another name altogether
# than the data name: the game shows MasterHunter as Big Cat Killer, and NightWalker as Darkwalker.
# Every limit is confirmed by a profile that the game wrote. Four of them had come from the C# editor and
# stood here as unconfirmed until the game's own console unlocked those feats and wrote the same numbers.
PROFILE_FEATS: Tuple[Feat, ...] = (
    Feat("BookSmarts", "Book Smarts", "m_HoursResearch", "hours of research", 250, whole=True),
    Feat("ColdFusion", "Cold Fusion", "m_ElapsedDays", "days", 100, accumulator="m_HoursAccumulator"),
    Feat("EfficientMachine", "Efficient Machine", "m_ElapsedHours", "hours", 12000,
         accumulator="m_HoursAccumulator"),
    Feat("FireMaster", "Fire Master", "m_NumFiresStarted", "fires started", 1000, whole=True),
    Feat("FreeRunner", "Free Runner", "m_ElapsedKilometers", "kilometers", 50,
         accumulator="m_MetersAccumulator"),
    Feat("SnowWalker", "Snow Walker", "m_ElapsedKilometers", "kilometers", 1000,
         accumulator="m_MetersAccumulator"),
    Feat("ExpertTrapper", "Expert Trapper", "m_RabbitSnaredCount", "rabbits snared", 100, whole=True),
    Feat("StraightToHeart", "Straight to the Heart", "m_ItemConsumedCount", "items consumed", 250,
         whole=True, accumulator="m_ItemConsumedAccumulator"),
    Feat("BlizzardWalker", "Blizzard Walker", "m_BlizzardHoursOutside", "hours outside in blizzards", 480,
         accumulator="m_BlizzardHoursOutsideAccumulator"),
    Feat("MasterHunter", "Big Cat Killer"),
    Feat("SettledMind", "Settled Mind"),
    Feat("CelestialNavigator", "Celestial Navigator"),
)
BY_FIELD: Dict[str, Feat] = {feat.field: feat for feat in PROFILE_FEATS}
GAME_FEATS: Dict[str, str] = {feat.name: feat.shown for feat in PROFILE_FEATS}
GAME_FEATS["NightWalker"] = "Darkwalker"


def feat_name(text: str, names: Sequence[str]) -> str:
    """Return the game's spelling, or suggest the closest name among the choices."""
    choices = {name.lower(): name for name in names}
    key = text.lower()
    if key in choices:
        return choices[key]
    close = difflib.get_close_matches(key, choices, n=1, cutoff=0.0)[0]
    raise ValueError(f"There is no feat named {text}. Did you mean {choices[close]}? "
                     f"The feats are {', '.join(names)}")
