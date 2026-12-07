"""Survival settings in the order the game writes them."""

from typing import Dict, Tuple, Union

# The fields and words come from the game's settings and quality classes in v2.60.
# Settings written by the game give the field order and the forms of the stored values.
# A tuple lists the choices for a word option, with the game's spelling.
Spec = Union[str, Tuple[str, ...]]

TOP_LEVEL: Dict[str, Spec] = {
    "m_ShowTimeOfDaySlider": "switch",
    "m_ShowFrametime": "switch",
    "m_FrameDumperUnlocked": "switch",
    "m_ConsoleUnlocked": "switch",
    "m_MasterVolume": "decimal",
    "m_SoundVolume": "decimal",
    "m_MusicVolume": "decimal",
    "m_VoiceVolume": "decimal",
    "m_PanningRule": ("Speakers", "Headphones"),
    "m_GraphicsMode": ("Fullscreen", "Window", "Borderless"),
    "m_DisplayNumber": "whole",
    "m_Resolution": "record",
    "m_FieldOfView": "decimal",
    "m_Brightness": "decimal",
    "m_PaperWhite": "decimal",
    "m_PeakBrightness": "decimal",
    "m_DoneBrightnessAdjustment": "switch",
    "m_QualityLevelSettingsSerialized": "document",
    "m_VsyncCount": "whole",
    "m_FramerateCap": "whole",
    "m_StandaloneFramerateCapEnabled": "switch",
    "m_StandaloneFramerateCap": "whole",
    "m_Units": ("Metric", "Imperial"),
    "m_AutosaveMinutes": "whole",
    "m_WolfMeterEnabled": "switch",
    "m_ShowStoryPlayerPosition": "switch",
    "m_HudSize": ("Small", "Regular", "Large"),
    "m_HudType": ("Off", "Contextual", "AlwaysOn"),
    "m_SubtitlesState": ("Off", "On", "ClosedCaptioning"),
    "m_Language": "text",
    "m_InvertY": "switch",
    "m_InvertX": "switch",
    "m_LockMouseToScreen": "switch",
    "m_EnableGamepad": "switch",
    "m_MouseSensitivityPercentage": "decimal",
    "m_ZoomSensitivityPercentage": "decimal",
    "m_GamepadCameraSensitivityPercentage": "decimal",
    "m_MouseSmoothing": "switch",
    "m_RewiredKeyboardMap": "map",
    "m_RewiredMouseMap": "map",
    "m_DisableClickHold": "switch",
    "m_ReduceCameraMotion": "switch",
    "m_LargeSubtitles": "switch",
    "m_AccessibleStruggle": "switch",
    "m_AutoWalkEnabled": "switch",
    "m_SwearFilterEnabled": "switch",
    "m_MisophoniaFilterEnabled": "switch",
    "m_SendUserReports": "switch",
    "m_SendTelemetryData": "switch",
    "m_SteamCloudToken": "token",
    "m_LastValidUtcTicks": "kept",
}

RESOLUTION: Dict[str, Spec] = {"width": "whole", "height": "whole"}

QUALITY: Dict[str, Spec] = {
    "m_CurrentQuality": ("Low", "Medium", "High", "Ultra", "Fancy", "XboxOne", "PS4", "Switch", "SwitchBoost",
                         "Custom", "XboxOneX", "PS4Pro", "XboxSeries", "PS5", "XboxSeriesS"),
    "m_QualityCustom": "record",
}

CUSTOM_QUALITY: Dict[str, Spec] = {
    "m_ShadowsEnabled": "switch",
    "m_ShadowQuality": ("Low", "Medium", "High", "Ultra", "ConsoleLow", "Console", "ConsolePro"),
    "m_ShadowResolution": ("Low", "Medium", "High", "VeryHigh"),
    "m_PostFxQuality": ("Low", "Medium", "High", "Ultra", "XboxOne", "PS4", "Switch", "SwitchBoost"),
    "m_AntiAliasingQuality": ("None", "FXAA", "SMAA", "TAA"),
    "m_MotionBlurQuality": ("Off", "Low", "Medium", "High"),
    "m_FootprintsQuality": ("Low", "Medium", "High", "Ultra", "XboxOne", "PS4", "Switch", "SwitchBoost"),
    "m_SSAO": ("Off", "Low", "Medium", "High", "Ultra"),
    "m_Anisotropy": ("Off", "X2", "X4", "X8", "X16"),
    "m_LodBiasQuality": ("Low", "Medium", "High", "Ultra", "Fancy"),
    "m_TerrainLodQuality": ("Low", "Medium", "High", "Ultra"),
    "m_AmbientEffectsEnabled": "switch",
    "m_AdditionalShadowsStructuresEnabled": "switch",
    "m_AdditionalShadowsTerrainEnabled": "switch",
    "m_TerrainBlendingEnabled": "switch",
    "m_MasterTextureLimit": "whole",
    "m_TextureStreamingEnabled": "switch",
    "m_TextureStreamingBudget": "whole",
    "m_RockDrawDistance": "decimal",
    "m_SceneDrawDistance": "decimal",
    "m_ShadowDrawDistance": "decimal",
    "m_TreeDrawDistance": "decimal",
    "m_GroundDetailsDrawDistance": "decimal",
    "m_GroundDetailsDensity": "decimal",
}
