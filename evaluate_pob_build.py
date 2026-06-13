#!/usr/bin/env python3
"""
Evaluate a PathOfBuilding-PoE2 .build JSON export against the local POE2 model.

Usage:
  python3 evaluate_pob_build.py "/path/to/character.build"
  python3 evaluate_pob_build.py "/path/to/character.build" --json
"""

import argparse
import json
import re
from pathlib import Path


ROOT = Path(__file__).parent
RANKINGS_PATH = ROOT / "poe2_rankings.json"
SKILL_GEMS_PATH = ROOT / "data" / "skill_gems.json"
PASSIVE_TREE_PATH = ROOT / "data" / "passive_tree.json"

PLANT_TARGET_ARCHETYPE = "Entangle Plant Storm Oracle"
PLANT_TARGET_SKILLS = ["Entangle", "Thunderstorm", "Thrashing Vines"]

PALSTERON_TARGET_ARCHETYPE = "Grim Pillars Spell Totem Oracle"
PALSTERON_CORE_SKILLS = [
    "Spell Totem",
    "Grim Pillars",
    "Entangle",
    "Elemental Weakness",
    "Frost Bomb",
]
PALSTERON_UTILITY_SKILLS = ["Mana Tempest", "Thunderstorm"]
PALSTERON_CORE_TREE = [
    "Ancestral Bond",
    "Unnamed Heartwood",
    "The Unseen Path",
    "Cower Before the First Ones",
]

ASCENDANCY_MAP = {
    "Druid1": "Oracle",
    "Druid2": "Shaman",
    "Druid3": "Disciple of Varashta",
}


def load_json(path: Path) -> dict:
    with open(path) as f:
        return json.load(f)


def build_gem_indexes(skill_gems: dict) -> tuple[dict, dict]:
    by_item_id = {}
    support_names = {}
    for gem in skill_gems.values():
        item = gem.get("base_item") or {}
        item_id = item.get("id")
        if not item_id:
            continue
        by_item_id[item_id] = gem
        if gem.get("gem_type") == "support":
            support_names[item_id] = item.get("display_name", item_id.rsplit("/", 1)[-1])
    return by_item_id, support_names


def build_passive_index(passive_tree: dict) -> dict:
    return {
        passive.get("id"): passive
        for passive in (passive_tree.get("passives") or {}).values()
        if passive.get("id")
    }


def gem_name(gem: dict, fallback_id: str) -> str:
    return (gem.get("base_item") or {}).get("display_name") or fallback_id.rsplit("/", 1)[-1].replace("SkillGem", "")


def decode_skills(export: dict, gem_by_id: dict, support_names: dict) -> list[dict]:
    decoded = []
    for entry in export.get("skills") or []:
        gem_id = entry.get("id", "")
        gem = gem_by_id.get(gem_id, {})
        supports = []
        for support in entry.get("support_skills") or []:
            support_id = support.get("id", "")
            support_gem = gem_by_id.get(support_id)
            supports.append({
                "id": support_id,
                "name": support_names.get(support_id) or gem_name(support_gem or {}, support_id),
                "is_active_gem": (support_gem or {}).get("gem_type") == "active",
            })
        decoded.append({
            "id": gem_id,
            "name": gem_name(gem, gem_id),
            "gem_type": gem.get("gem_type", "unknown"),
            "tags": gem.get("tags") or [],
            "recommended_support_ids": gem.get("recommended_supports") or [],
            "supports": supports,
        })
    return decoded


def decode_passives(export: dict, passive_by_id: dict) -> list[dict]:
    decoded = []
    for entry in export.get("passives") or []:
        passive_id = entry.get("id")
        passive = passive_by_id.get(passive_id, {"id": passive_id, "name": passive_id, "stats": {}})
        decoded.append({
            "id": passive_id,
            "name": passive.get("name") or passive_id,
            "is_notable": bool(passive.get("is_notable")),
            "is_keystone": bool(passive.get("is_keystone")),
            "stats": passive.get("stats") or {},
        })
    return decoded


def item_text(export: dict) -> str:
    return "\n".join(slot.get("additional_text", "") for slot in export.get("inventory_slots") or [])


def count_pattern(text: str, pattern: str) -> int:
    return len(re.findall(pattern, text, flags=re.I))


def summarize_gear(export: dict) -> dict:
    text = item_text(export)
    boots = "\n".join(
        slot.get("additional_text", "")
        for slot in export.get("inventory_slots") or []
        if slot.get("inventory_id") == "Boots"
    )
    weapon_text = "\n".join(
        slot.get("additional_text", "")
        for slot in export.get("inventory_slots") or []
        if slot.get("inventory_id", "").startswith("Weapon")
    )
    flat_spirit = 0
    increased_spirit = 0
    for line in text.splitlines():
        spirit_base = re.search(r"^Spirit:\s*(\d+)", line, flags=re.I)
        flat_spirit_roll = re.search(r"\+(\d+)\s+to Spirit", line, flags=re.I)
        increased_spirit_roll = re.search(r"(\d+)% increased Spirit", line, flags=re.I)
        if spirit_base:
            flat_spirit += int(spirit_base.group(1))
        if flat_spirit_roll:
            flat_spirit += int(flat_spirit_roll.group(1))
        if increased_spirit_roll:
            increased_spirit += int(increased_spirit_roll.group(1))
    return {
        "spell_skill_level_rolls": count_pattern(text, r"Level of all Spell Skills"),
        "spell_damage_rolls": count_pattern(text, r"Spell Damage"),
        "cast_speed_rolls": count_pattern(text, r"Cast Speed"),
        "mana_rolls": count_pattern(text, r"maximum Mana"),
        "mana_regen_rolls": count_pattern(text, r"Mana Regeneration"),
        "spirit_rolls": count_pattern(text, r"Spirit"),
        "energy_shield_rolls": count_pattern(text, r"Energy Shield"),
        "life_rolls": count_pattern(text, r"maximum Life"),
        "chaos_resistance_rolls": count_pattern(text, r"Chaos Resistance"),
        "rarity_rolls": count_pattern(text, r"increased Rarity"),
        "totem_gear_rolls": count_pattern(text, r"Totem|totems"),
        "flat_spirit_estimate": flat_spirit,
        "increased_spirit_percent": increased_spirit,
        "has_boot_movement_speed": bool(re.search(r"Movement Speed|movement speed", boots, flags=re.I)),
        "has_plus_three_spell_weapon": bool(re.search(r"\+3 to Level of all Spell Skills", weapon_text, flags=re.I)),
        "has_spell_crit_weapon": bool(
            re.search(
                r"increased Critical Hit Chance.*Spells|Spells.*increased Critical Hit Chance|to Critical Hit Chance.*Spells",
                weapon_text,
                flags=re.I,
            )
        ),
        "has_rakiatas_flow": bool(re.search(r"Rakiata'?s Flow", text, flags=re.I)),
    }


def target_model(rankings: dict) -> dict:
    for build in rankings.get("build_rankings") or []:
        if build.get("archetype") == PLANT_TARGET_ARCHETYPE:
            return build
    return {}


def support_quality(skill: dict) -> dict:
    recommended = set(skill.get("recommended_support_ids") or [])
    equipped = {support["id"] for support in skill.get("supports") or []}
    matched = sorted(recommended & equipped)
    unusual = sorted(
        support["name"]
        for support in skill.get("supports") or []
        if support["id"] not in recommended and not support["is_active_gem"]
    )
    return {
        "matched_recommended": len(matched),
        "equipped_supports": len([s for s in skill.get("supports") or [] if not s["is_active_gem"]]),
        "unusual_supports": unusual,
    }


def totem_stat_totals(passives: list[dict]) -> dict:
    totals = {}
    for passive in passives:
        if not (
            "totem" in passive["id"].lower()
            or any("totem" in stat.lower() for stat in passive["stats"])
        ):
            continue
        for stat, value in passive["stats"].items():
            if isinstance(value, (int, float)):
                totals[stat] = round(totals.get(stat, 0) + value, 2)
    return totals


def analyze_totem_oracle(skills: list[dict], passives: list[dict], gear: dict) -> dict:
    skill_names = {skill["name"] for skill in skills}
    active_names = {skill["name"] for skill in skills if skill["gem_type"] == "active"}
    keystones = {p["name"] for p in passives if p["is_keystone"]}
    notables = {p["name"] for p in passives if p["is_notable"]}
    totem_passives = [
        passive for passive in passives
        if "totem" in passive["id"].lower()
        or any("totem" in stat.lower() for stat in passive["stats"])
    ]
    core = {
        "Ancestral Bond": "Ancestral Bond" in keystones,
        "+1 Totem Ascendancy": "Unnamed Heartwood" in notables,
        "Supportive Ancestors": "Supportive Ancestors" in notables,
        "Ancestral Alacrity": "Ancestral Alacrity" in notables,
        "Ancestral Reach": "Ancestral Reach" in notables,
        "Ancestral Conduits": "Ancestral Conduits" in notables,
        "Rustle of the Leaves": "Rustle of the Leaves" in notables,
        "Mighty Trunk": "Mighty Trunk" in notables,
    }
    present_core = [name for name, present in core.items() if present]
    missing_core = [name for name, present in core.items() if not present]

    score = 35
    score += min(25, len(totem_passives))
    score += len(present_core) * 5
    if "Spell Totem" in skill_names:
        score += 8
    if "Grim Pillars" in active_names:
        score += 4
    if gear["totem_gear_rolls"] == 0:
        score -= 8
    if "Entangle" in active_names and "Thrashing Vines" not in active_names:
        score -= 5
    score = round(max(0, min(100, score)), 1)

    risks = []
    if gear["totem_gear_rolls"] == 0:
        risks.append("tree is totem-heavy but gear has no explicit totem rolls")
    if "Thrashing Vines" not in active_names:
        risks.append("missing Thrashing Vines boss layer from the Plant Oracle meta")
    if "Ancestral Bond" in keystones:
        risks.append("Ancestral Bond may invalidate direct-damage assumptions; confirm plants/totems are actually doing the damage")
    if "Spell Totem" not in skill_names:
        risks.append("tree is totem-heavy but no Spell Totem setup is active")

    return {
        "score": score,
        "core_present": present_core,
        "core_missing": missing_core,
        "totem_passive_count": len(totem_passives),
        "totem_stat_totals": totem_stat_totals(passives),
        "risks": risks or ["no major totem-tree risks detected"],
    }


def skill_and_support_names(skills: list[dict]) -> set[str]:
    names = {skill["name"] for skill in skills}
    for skill in skills:
        names.update(support["name"] for support in skill.get("supports") or [])
    return names


def find_skill(skills: list[dict], name: str) -> dict:
    for skill in skills:
        if skill["name"] == name:
            return skill
    return {}


def analyze_palsteron_totem(skills: list[dict], passives: list[dict], gear: dict) -> dict:
    names = skill_and_support_names(skills)
    passive_names = {passive["name"] for passive in passives}
    spell_totem = find_skill(skills, "Spell Totem")
    spell_totem_supports = {support["name"] for support in spell_totem.get("supports") or []}
    entangle = find_skill(skills, "Entangle")
    entangle_supports = {support["name"] for support in entangle.get("supports") or []}
    totem_passives = [
        passive for passive in passives
        if "totem" in passive["id"].lower()
        or any("totem" in stat.lower() for stat in passive["stats"])
    ]

    core_present = [name for name in PALSTERON_CORE_SKILLS if name in names]
    core_missing = [name for name in PALSTERON_CORE_SKILLS if name not in names]
    utility_present = [name for name in PALSTERON_UTILITY_SKILLS if name in names]
    tree_present = [name for name in PALSTERON_CORE_TREE if name in passive_names]
    tree_missing = [name for name in PALSTERON_CORE_TREE if name not in passive_names]

    skill_score = len(core_present) / len(PALSTERON_CORE_SKILLS) * 34
    if "Grim Pillars" in spell_totem_supports:
        skill_score += 8
    if any("Biting Frost" in support for support in entangle_supports):
        skill_score += 6
    if "Controlled Destruction" in spell_totem_supports:
        skill_score += 4
    if any("Ancestral Urgency" in support for support in spell_totem_supports):
        skill_score += 4

    tree_score = len(tree_present) / len(PALSTERON_CORE_TREE) * 22
    tree_score += min(18, len(totem_passives) * 0.6)

    gear_score = 0
    gear_score += 8 if gear["has_plus_three_spell_weapon"] else min(6, gear["spell_skill_level_rolls"] * 3)
    gear_score += min(6, gear["spell_damage_rolls"] * 3)
    gear_score += min(5, gear["cast_speed_rolls"] * 5)
    gear_score += min(8, gear["mana_rolls"] * 1.5)
    gear_score += min(5, gear["mana_regen_rolls"] * 2.5)
    gear_score += 5 if gear["flat_spirit_estimate"] >= 225 else min(4, gear["flat_spirit_estimate"] / 60)
    gear_score += 4 if gear["has_boot_movement_speed"] else 0
    gear_score += 4 if gear["has_spell_crit_weapon"] else 0

    score = max(0, min(100, skill_score + tree_score + gear_score))
    if not gear["has_boot_movement_speed"]:
        score = min(score, 96)
    if not gear["has_spell_crit_weapon"]:
        score = min(score, 94)
    score = round(score, 1)

    checkpoints = []
    if "Spell Totem" in names:
        checkpoints.append("Verify total Spell Totem level is exactly 14 after +spell-skill gear for the guide breakpoint.")
    if "Elemental Weakness" in names and "Frost Bomb" in names:
        checkpoints.append("Keep Elemental Weakness and Frost Bomb at the guide breakpoint: high enough to work, not overleveled into avoidable mana cost.")
    if "Grim Pillars" in names:
        checkpoints.append("Push Grim Pillars toward the high-level endgame setup; this is the build's main damage object.")
    if gear["flat_spirit_estimate"] >= 225:
        checkpoints.append(
            f"Spirit estimate is strong at {gear['flat_spirit_estimate']} flat before increased Spirit; check final in-game Spirit against 75/150/225/300/375 totem breakpoints."
        )
    else:
        checkpoints.append(f"Spirit estimate is only {gear['flat_spirit_estimate']} flat; more Spirit is usually a direct totem-count upgrade.")

    risks = []
    if core_missing:
        risks.append("missing core skill(s): " + ", ".join(core_missing))
    if "Grim Pillars" not in spell_totem_supports:
        risks.append("Grim Pillars is not socketed under Spell Totem in the export")
    if not any("Biting Frost" in support for support in entangle_supports):
        risks.append("Entangle is missing Biting Frost for the pillar-detoner engine")
    if not gear["has_boot_movement_speed"]:
        risks.append("boots have no movement speed, which is a real divine/hour penalty")
    if not gear["has_spell_crit_weapon"]:
        risks.append("no spell crit weapon detected yet; the level 80 crit swap wants this plus crit damage jewels")
    if gear["has_rakiatas_flow"]:
        risks.append("Rakiata's Flow detected; re-check resistance reduction because inverted resists can punish Elemental Weakness/Frost Bomb")

    return {
        "archetype": PALSTERON_TARGET_ARCHETYPE,
        "score": score,
        "core_present": core_present,
        "core_missing": core_missing,
        "utility_present": utility_present,
        "tree_present": tree_present,
        "tree_missing": tree_missing,
        "spell_totem_supports": sorted(spell_totem_supports),
        "entangle_supports": sorted(entangle_supports),
        "checkpoints": checkpoints,
        "risks": risks or ["no major Palsteron-archetype risks detected"],
    }


def evaluate_build(export: dict, skill_gems: dict, passive_tree: dict, rankings: dict) -> dict:
    gem_by_id, support_names = build_gem_indexes(skill_gems)
    passive_by_id = build_passive_index(passive_tree)
    skills = decode_skills(export, gem_by_id, support_names)
    passives = decode_passives(export, passive_by_id)
    gear = summarize_gear(export)
    model = target_model(rankings)
    totem_oracle = analyze_totem_oracle(skills, passives, gear)
    palsteron_totem = analyze_palsteron_totem(skills, passives, gear)

    active_skill_names = {skill["name"] for skill in skills if skill["gem_type"] == "active"}
    all_skill_names = skill_and_support_names(skills)
    target_present = [name for name in PLANT_TARGET_SKILLS if name in active_skill_names]
    target_missing = [name for name in PLANT_TARGET_SKILLS if name not in active_skill_names]

    totem_passives = [
        passive for passive in passives
        if "totem" in passive["id"].lower()
        or any("totem" in stat.lower() for stat in passive["stats"])
    ]
    keystones = [p["name"] for p in passives if p["is_keystone"]]
    notables = [p["name"] for p in passives if p["is_notable"]]

    skill_alignment = len(target_present) / len(PLANT_TARGET_SKILLS)
    support_scores = {
        skill["name"]: support_quality(skill)
        for skill in skills
        if skill["name"] in {"Entangle", "Thunderstorm", "Thrashing Vines"}
    }
    average_support_fit = 0.0
    if support_scores:
        average_support_fit = sum(
            min(1.0, item["matched_recommended"] / max(1, item["equipped_supports"]))
            for item in support_scores.values()
        ) / len(support_scores)

    gear_score = 0
    gear_score += min(20, gear["spell_skill_level_rolls"] * 8)
    gear_score += min(12, gear["spell_damage_rolls"] * 4)
    gear_score += min(10, gear["cast_speed_rolls"] * 5)
    gear_score += min(12, gear["mana_rolls"] * 2)
    gear_score += min(10, gear["mana_regen_rolls"] * 5)
    gear_score += min(10, gear["chaos_resistance_rolls"] * 3)
    gear_score += 8 if gear["has_boot_movement_speed"] else 0
    gear_score = min(100, gear_score)

    passive_score = 80
    if len(totem_passives) >= 20:
        passive_score -= 18
    elif len(totem_passives) >= 10:
        passive_score -= 10
    if "Ancestral Bond" in keystones:
        passive_score -= 8
    if "Wildsurge Incantation" in keystones:
        passive_score += 4

    alignment_score = round(
        skill_alignment * 40
        + average_support_fit * 15
        + min(1.0, gear_score / 80) * 25
        + max(0, passive_score) / 100 * 20,
        1,
    )

    findings = []
    if palsteron_totem["score"] >= alignment_score + 10:
        findings.append(f"Primary match is {PALSTERON_TARGET_ARCHETYPE}, not the generic Plant Storm model.")
    if target_missing and palsteron_totem["score"] < 80:
        findings.append("Missing target engine skill(s): " + ", ".join(target_missing))
    if len(totem_passives) >= 20 and palsteron_totem["score"] < 80:
        findings.append("Passive tree is heavily totem-invested; this is drifting from the clean Plant Storm model.")
    if "Ancestral Bond" in keystones and "Spell Totem" not in all_skill_names:
        findings.append("Ancestral Bond is allocated; verify your direct Entangle/Thunderstorm damage still behaves as intended.")
    if not gear["has_boot_movement_speed"]:
        findings.append("Boots have no movement speed roll, which hurts mapping efficiency.")
    if gear["has_plus_three_spell_weapon"]:
        findings.append("+3 all spell skills weapon is a strong carry item for this setup.")
    if gear["mana_rolls"] >= 4 and gear["mana_regen_rolls"] >= 1:
        findings.append("Mana base is good, which directly addresses the model's biggest risk flag.")

    next_steps = []
    if palsteron_totem["score"] >= 80:
        next_steps.append("Follow the Grim Pillars Spell Totem Oracle path: Spell Totem level breakpoint, Grim Pillars level, Spirit breakpoints, then crit swap.")
    elif "Thrashing Vines" in target_missing:
        next_steps.append("Add Thrashing Vines to complete the model's Entangle + Thunderstorm + Thrashing Vines engine.")
    if not gear["has_boot_movement_speed"]:
        next_steps.append("Upgrade boots with movement speed before pushing divine/hour farming.")
    if len(totem_passives) >= 20 and palsteron_totem["score"] < 80:
        next_steps.append("Decide whether this is Totem Oracle or Plant Oracle; if Plant Oracle, refund some totem clusters into plant/area/spell/mana nodes.")
    if (
        "Concentrated Area" in [s["name"] for skill in skills for s in skill["supports"]]
        and "Entangle" in active_skill_names
        and palsteron_totem["score"] < 80
    ):
        next_steps.append("Test Entangle without Concentrated Area if clear feels narrow; it boosts damage but costs coverage.")

    return {
        "name": export.get("name"),
        "ascendancy_code": export.get("ascendancy"),
        "ascendancy": ASCENDANCY_MAP.get(export.get("ascendancy"), export.get("ascendancy")),
        "alignment_score": alignment_score,
        "primary_match": PALSTERON_TARGET_ARCHETYPE if palsteron_totem["score"] >= alignment_score else PLANT_TARGET_ARCHETYPE,
        "palsteron_totem": palsteron_totem,
        "target_model": {
            "archetype": model.get("archetype", PLANT_TARGET_ARCHETYPE),
            "raw_rank": model.get("source_rank"),
            "build_score": model.get("build_score"),
            "confidence": model.get("confidence", {}),
            "components": model.get("components", {}),
        },
        "target_present": target_present,
        "target_missing": target_missing,
        "active_skills": [
            {"name": skill["name"], "supports": [support["name"] for support in skill["supports"]]}
            for skill in skills
            if skill["gem_type"] == "active" or skill["name"] in {"Spell Totem"}
        ],
        "support_fit": support_scores,
        "keystones": keystones,
        "notables": notables,
        "totem_passive_count": len(totem_passives),
        "totem_oracle": totem_oracle,
        "gear": gear,
        "findings": findings,
        "next_steps": next_steps,
    }


def markdown_report(result: dict) -> str:
    lines = [
        f"# {result['name']}",
        "",
        f"Ascendancy: {result['ascendancy']} ({result['ascendancy_code']})",
        f"Primary match: {result['primary_match']}",
        f"Grim Pillars Spell Totem Oracle alignment: {result['palsteron_totem']['score']}/100",
        f"Plant Oracle alignment: {result['alignment_score']}/100",
        "",
        "## Target Model",
        f"{result['target_model']['archetype']} | raw rank #{result['target_model'].get('raw_rank')} | "
        f"build {result['target_model'].get('build_score')} | "
        f"confidence {result['target_model'].get('confidence', {}).get('score')}",
        "",
        "## Skills",
        "Plant-model skills present: " + (", ".join(result["target_present"]) or "none"),
        "Plant-model skills missing: " + (", ".join(result["target_missing"]) or "none"),
        "",
    ]
    for skill in result["active_skills"]:
        lines.append(f"- {skill['name']}: {', '.join(skill['supports']) or 'no supports'}")

    lines.extend(["", "## Tree And Gear"])
    lines.append(f"Keystones: {', '.join(result['keystones']) or 'none'}")
    lines.append(f"Totem passive count: {result['totem_passive_count']}")
    lines.append(
        f"Totem Oracle optimization: {result['totem_oracle']['score']}/100 "
        f"(core present: {', '.join(result['totem_oracle']['core_present']) or 'none'})"
    )
    lines.append(
        "Gear flags: "
        + ", ".join(f"{k}={v}" for k, v in result["gear"].items())
    )

    lines.extend(["", "## Palsteron / Grim Pillars Checks"])
    lines.append("Core skills present: " + (", ".join(result["palsteron_totem"]["core_present"]) or "none"))
    lines.append("Core skills missing: " + (", ".join(result["palsteron_totem"]["core_missing"]) or "none"))
    lines.append("Utility skills present: " + (", ".join(result["palsteron_totem"]["utility_present"]) or "none"))
    lines.append("Core tree present: " + (", ".join(result["palsteron_totem"]["tree_present"]) or "none"))
    lines.append("Core tree missing: " + (", ".join(result["palsteron_totem"]["tree_missing"]) or "none"))
    lines.append("Spell Totem links: " + (", ".join(result["palsteron_totem"]["spell_totem_supports"]) or "none"))
    lines.extend(f"- {item}" for item in result["palsteron_totem"]["checkpoints"])
    lines.extend(f"- Risk: {item}" for item in result["palsteron_totem"]["risks"])

    lines.extend(["", "## Findings"])
    lines.extend(f"- {item}" for item in result["findings"])
    lines.extend(["", "## Next Steps"])
    lines.extend(f"- {item}" for item in result["next_steps"])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("build_file", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    export = load_json(args.build_file)
    result = evaluate_build(
        export,
        load_json(SKILL_GEMS_PATH),
        load_json(PASSIVE_TREE_PATH),
        load_json(RANKINGS_PATH),
    )
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(markdown_report(result))


if __name__ == "__main__":
    main()
