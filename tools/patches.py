import os
import re

from asm import Asm, Func, cat, new_function

GAMEDATA = "/xcom2-warofthechosen/xcomgame/config/defaultgamedata.ini"
TIME_SCALARS = ("ResearchProject", "BuildItemProject", "BuildFacilityProject", "UpgradeFacilityProject",
                "ClearRoomProject", "ClearRoomProjectFirstRow")
RESOURCE_QUANTITY = 1000


def tactical_cheats(p):
    p.add_bool_defaults("Default__XComTacticalCheatManager", ["bDeadEye", "bXComOnlyDeadEye", "bInvincible"])


def hit_chance_display(p):
    a = Asm(p)
    fn = "X2AbilityToHitCalc_StandardAim.GetHitChance"
    f = Func(p, fn)
    is_ai = "XComGameState_Unit.ControllingPlayerIsAI.ReturnValue"
    player_unit = a.native(129, a.context(a.local(fn + ".UnitState"), a.vfunc("ControllingPlayerIsAI"), is_ai))
    final = a.structmember("X2TacticalGameRulesetDataStructures.ShotBreakdown.FinalHitChance",
                           "X2TacticalGameRulesetDataStructures.ShotBreakdown", a.out(fn + ".m_ShotBreakdown"), True)
    f.insert_before(0x1f68, cat(a.jumpifnot(0x1f68, player_unit), a.let(final, a.int(100))))
    f.commit()


def item_picker(p):
    a = Asm(p)
    fn = "UIInventory_BuildItems.CanBuildItem"
    new_function(p, fn, cat(a.ret(a.true()), a.ret_nothing(fn + ".ReturnValue"), a.eos()))

    fn = "X2ItemTemplateManager.GetBuildableItemTemplates"
    f = Func(p, fn)
    item = a.local(fn + ".ItemTemplate")
    name_str = a.primcast(87, a.context(item, a.inst("X2DataTemplate.DataName"), "X2DataTemplate.DataName"))
    not_alien = a.native(150, a.native(126, name_str, a.str("_WPN"), a.empty(), a.empty(), a.empty()), a.int(0))
    cache = "X2ItemTemplate.ResourceTemplateName"
    not_cache = a.native(254, a.context(item, a.inst(cache), cache), a.namec("None"))
    title = "X2ItemTemplate.FriendlyName"
    has_title = a.native(123, a.context(item, a.inst(title), title), a.str(""))
    listed = a.native(130, a.native(130, not_alien, a.skip(not_cache)), a.skip(has_title))
    f.replace(0x00b7, a.jumpifnot(0x02cf, listed))
    f.commit()

    fn = "UIInventory_BuildItems.ManufactureItem"
    f = Func(p, fn)
    item = a.local(fn + ".ItemTemplate")
    state = a.local(fn + ".ItemState")
    is_resource = a.native(254, a.context(item, a.inst("X2ItemTemplate.ItemCat"), "X2ItemTemplate.ItemCat"),
                           a.namec("resource"))
    set_qty = a.let(a.context(state, a.inst("XComGameState_Item.Quantity"), "XComGameState_Item.Quantity"),
                    a.int(RESOURCE_QUANTITY))
    f.insert_before(0x00d8, cat(a.jumpifnot(0x00d8, is_resource), set_qty))
    f.delete(0x018c)
    f.replace(0x01f9, a.jump(0x0419))
    f.commit()


def skip_first_mission(p):
    a = Asm(p)
    fn = "UIShellDifficulty.OnDifficultyConfirm"
    f = Func(p, fn)
    field = "XComGameState_CampaignSettings.bSkipFirstTactical"
    settings = a.local(fn + ".CampaignSettingsStateObject")
    f.replace(0x0adc, cat(a.letbool(a.context(settings, a.boolvar(a.inst(field)), field), a.true()), a.jump(0x0b69)))
    f.commit()


def shrink_to(text, limit):
    while len(text) > limit:
        m = re.search(r"(?m)^;[^\n]*\n", text)
        assert m, "no comment lines left"
        text = text[:m.start()] + text[m.end():]
    return text


def gamedata_ini(text):
    limit = len(text)
    for key in TIME_SCALARS:
        text, n = re.subn(r"(?m)^(%s_TimeScalar\[\d\]=)[0-9.]+" % key, r"\g<1>0.01", text)
        assert n == 4, (key, n)
    extra = {
        "BuildItemWeaponCategories": ["upgrade"],
        "BuildItemMiscCategories": ["resource", "combatsim"],
    }
    for key, cats in extra.items():
        m = list(re.finditer(r'(?m)^%s="[a-z]+"\r?\n' % key, text))
        assert m, key
        pos = m[-1].end()
        nl = "\r\n" if m[-1].group(0).endswith("\r\n") else "\n"
        text = text[:pos] + "".join('%s="%s"%s' % (key, c, nl) for c in cats) + text[pos:]
    return shrink_to(text, limit)


def apply(p, files, extract_orig):
    tactical_cheats(p)
    hit_chance_display(p)
    item_picker(p)
    if os.environ.get("XCOM2_TEST_SKIP_FIRST_MISSION") == "1":
        skip_first_mission(p)
    raw = extract_orig(GAMEDATA)
    files[GAMEDATA] = gamedata_ini(raw.decode("latin-1")).encode("latin-1")
