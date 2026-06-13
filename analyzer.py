#!/usr/bin/env python3
"""
POE2 Build Damage Analyzer
Fetches real game data from repoe-fork.github.io and ranks skills/builds
by damage output vs gear requirements.

Usage:
  python3 analyzer.py            # Run analysis (uses cached data if present)
  python3 analyzer.py --refresh  # Re-download all data from web first
"""

import json
import math
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime

# ── Config ──────────────────────────────────────────────────────────────────

DATA_DIR = Path(__file__).parent / "data"
OUTPUT_FILE = Path(__file__).parent / "poe2_rankings.json"

DATA_SOURCES = {
    "skills_dex":    "https://repoe-fork.github.io/pob-data/poe2/Skills/act_dex.json",
    "skills_int":    "https://repoe-fork.github.io/pob-data/poe2/Skills/act_int.json",
    "skills_str":    "https://repoe-fork.github.io/pob-data/poe2/Skills/act_str.json",
    "skill_gems":    "https://repoe-fork.github.io/poe2/skill_gems.json",
    "ascendancies":  "https://repoe-fork.github.io/poe2/ascendancies.json",
    "passive_tree":  "https://repoe-fork.github.io/poe2/passive_skill_trees/Default.min.json",
}

# POE2 0.5 — class → primary skill pool + ascendancies
CLASS_MAP = {
    "Ranger": {
        "skill_types": ["dex"],
        "ascendancies": ["Deadeye", "Pathfinder", "Amazon"],
        "primary_weapon": "bow",
        "allowed_crafting_types": ["Bow"],
    },
    "Mercenary": {
        "skill_types": ["dex", "str"],
        "ascendancies": ["Tactician", "Witchhunter", "Gemling Legionnaire"],
        "primary_weapon": "crossbow",
        "allowed_crafting_types": ["Crossbow"],
    },
    "Huntress": {
        "skill_types": ["dex"],
        "ascendancies": ["Spirit Walker", "Amazon", "Ritualist"],
        "primary_weapon": "spear",
        "allowed_crafting_types": ["Spear"],
    },
    "Monk": {
        "skill_types": ["dex", "int"],
        "ascendancies": ["Martial Artist", "Invoker", "Acolyte of Chayula"],
        "primary_weapon": "quarterstaff",
        "allowed_crafting_types": ["Quarterstaff", "Staff"],
    },
    "Sorceress": {
        "skill_types": ["int"],
        "ascendancies": ["Stormweaver", "Chronomancer", "Archmage"],
        "primary_weapon": "wand/staff",
        "allowed_crafting_types": ["Elemental", "Occult"],
    },
    "Witch": {
        "skill_types": ["int"],
        "ascendancies": ["Infernalist", "Blood Mage", "Lich"],
        "primary_weapon": "wand/staff",
        "allowed_crafting_types": ["Occult", "Elemental"],
    },
    "Druid": {
        "skill_types": ["int", "str"],
        "ascendancies": ["Oracle", "Shaman", "Disciple of Varashta"],
        "primary_weapon": "staff",
        "allowed_crafting_types": ["Primal", "Elemental", "Spear"],
    },
    "Warrior": {
        "skill_types": ["str"],
        "ascendancies": ["Titan", "Warbringer", "Smith of Kitava"],
        "primary_weapon": "mace",
        "allowed_crafting_types": ["Mace"],
    },
    "Marauder": {
        "skill_types": ["str"],
        "ascendancies": ["Titan", "Warbringer", "Chieftain"],
        "primary_weapon": "axe/mace",
        "allowed_crafting_types": ["Axe", "Mace"],
    },
}

GENERIC_CRAFTING_TYPES = {"Elemental", "Occult", "Primal"}

ASCENDANCY_PROFILES = {
    "Deadeye": {
        "tags": {"projectile", "chaining", "cold", "lightning", "repeatable"},
        "crafting_types": {"Bow"},
        "clear": 12,
        "boss": 7,
        "defense": 4,
        "mobility": 14,
    },
    "Pathfinder": {
        "tags": {"poison", "chaos", "projectile", "duration", "persistent"},
        "crafting_types": {"Bow"},
        "clear": 6,
        "boss": 4,
        "defense": 12,
        "mobility": 8,
        "economy": 8,
    },
    "Amazon": {
        "tags": {"projectile", "spear", "melee", "critical", "area"},
        "crafting_types": {"Spear", "Bow"},
        "clear": 8,
        "boss": 10,
        "defense": 5,
        "mobility": 8,
    },
    "Tactician": {
        "tags": {"projectile", "lightning", "chaining", "ammunition", "area"},
        "crafting_types": {"Crossbow"},
        "clear": 14,
        "boss": 6,
        "defense": 12,
        "mobility": 10,
    },
    "Witchhunter": {
        "tags": {"projectile", "attack", "fire", "physical", "detonator"},
        "crafting_types": {"Crossbow"},
        "clear": 7,
        "boss": 14,
        "defense": 5,
        "mobility": 6,
    },
    "Gemling Legionnaire": {
        "tags": {"projectile", "attack", "spell", "repeatable"},
        "crafting_types": {"Crossbow"},
        "clear": 6,
        "boss": 6,
        "defense": 8,
        "mobility": 5,
        "economy": 12,
    },
    "Spirit Walker": {
        "tags": {"area", "duration", "wind", "blind", "projectile"},
        "crafting_types": {"Spear"},
        "clear": 12,
        "boss": 7,
        "defense": 12,
        "mobility": 12,
    },
    "Ritualist": {
        "tags": {"physical", "chaos", "duration", "area", "minion"},
        "crafting_types": {"Spear", "Occult"},
        "clear": 5,
        "boss": 9,
        "defense": 10,
        "mobility": 3,
    },
    "Martial Artist": {
        "tags": {"melee", "area", "strike", "quarterstaff"},
        "crafting_types": {"Quarterstaff", "Staff"},
        "clear": 13,
        "boss": 9,
        "defense": 12,
        "mobility": 13,
    },
    "Invoker": {
        "tags": {"cold", "lightning", "fire", "melee", "area", "spell"},
        "crafting_types": {"Quarterstaff", "Elemental"},
        "clear": 9,
        "boss": 9,
        "defense": 8,
        "mobility": 7,
    },
    "Acolyte of Chayula": {
        "tags": {"chaos", "melee", "area", "duration"},
        "crafting_types": {"Quarterstaff", "Occult"},
        "clear": 6,
        "boss": 10,
        "defense": 13,
        "mobility": 5,
    },
    "Stormweaver": {
        "tags": {"lightning", "cold", "projectile", "chaining", "spell", "duration"},
        "crafting_types": {"Elemental"},
        "clear": 15,
        "boss": 9,
        "defense": 7,
        "mobility": 8,
    },
    "Chronomancer": {
        "tags": {"spell", "duration", "area", "cooldown"},
        "crafting_types": {"Elemental", "Occult"},
        "clear": 5,
        "boss": 8,
        "defense": 15,
        "mobility": 10,
    },
    "Archmage": {
        "tags": {"spell", "lightning", "projectile", "chaining"},
        "crafting_types": {"Elemental"},
        "clear": 10,
        "boss": 13,
        "defense": 6,
        "mobility": 4,
        "economy": -6,
    },
    "Infernalist": {
        "tags": {"fire", "ignite", "minion", "chaos", "spell", "area"},
        "crafting_types": {"Occult", "Elemental"},
        "clear": 9,
        "boss": 8,
        "defense": 11,
        "mobility": 5,
    },
    "Blood Mage": {
        "tags": {"spell", "critical", "physical", "lightning", "fire", "area"},
        "crafting_types": {"Occult", "Elemental"},
        "clear": 8,
        "boss": 14,
        "defense": 12,
        "mobility": 3,
    },
    "Lich": {
        "tags": {"chaos", "duration", "spell", "minion", "physical"},
        "crafting_types": {"Occult"},
        "clear": 6,
        "boss": 10,
        "defense": 15,
        "mobility": 3,
    },
    "Oracle": {
        "tags": {"spell", "area", "duration", "cold", "lightning"},
        "crafting_types": {"Primal", "Elemental"},
        "clear": 8,
        "boss": 8,
        "defense": 13,
        "mobility": 4,
    },
    "Shaman": {
        "tags": {"primal", "fire", "area", "duration", "spell", "totem"},
        "crafting_types": {"Primal"},
        "clear": 10,
        "boss": 10,
        "defense": 9,
        "mobility": 3,
    },
    "Disciple of Varashta": {
        "tags": {"chaos", "poison", "duration", "area"},
        "crafting_types": {"Primal", "Occult"},
        "clear": 7,
        "boss": 11,
        "defense": 11,
        "mobility": 4,
    },
    "Titan": {
        "tags": {"melee", "slam", "area", "physical", "stun"},
        "crafting_types": {"Mace"},
        "clear": 5,
        "boss": 15,
        "defense": 16,
        "mobility": -2,
    },
    "Warbringer": {
        "tags": {"warcry", "melee", "area", "physical", "minion"},
        "crafting_types": {"Mace", "Axe"},
        "clear": 7,
        "boss": 9,
        "defense": 14,
        "mobility": 0,
    },
    "Smith of Kitava": {
        "tags": {"fire", "armour", "melee", "area", "physical"},
        "crafting_types": {"Mace"},
        "clear": 8,
        "boss": 10,
        "defense": 15,
        "mobility": -1,
    },
    "Chieftain": {
        "tags": {"fire", "slam", "area", "totem", "ignite"},
        "crafting_types": {"Axe", "Mace"},
        "clear": 8,
        "boss": 10,
        "defense": 14,
        "mobility": -1,
    },
}

CURATED_ARCHETYPES = [
    {
        "name": "Ballcano Blood Mage",
        "class": "Witch",
        "ascendancy": "Blood Mage",
        "primary_skill_id": "BallLightningPlayer",
        "secondary_skill_ids": ["VolcanoPlayer"],
        "style": "large AoE mapper + bossing setup",
        "bonuses": {"clear": 10, "boss": 12, "defense": 4, "mobility": 0, "economy": -6},
        "source_label": "Mobalytics Ballcano Blood Mage",
        "source_url": "https://mobalytics.gg/poe-2/builds/ballcano-bloodmage-endgame-annihilator",
        "community_claim": "Online guide calls out screenwide Ball Lightning mapping, lingering ignited ground, and Volcano boss damage.",
        "model_gap": "Unique/projectile support interactions such as Sire of Shards are not in raw gem data, so the overlay adds combo scaling.",
    },
    {
        "name": "Archmage Spark Stormweaver",
        "class": "Sorceress",
        "ascendancy": "Stormweaver",
        "primary_skill_id": "SparkPlayer",
        "secondary_skill_ids": ["ArchmagePlayer", "OrbOfStormsPlayer"],
        "style": "screen-wide projectile mapper",
        "bonuses": {"clear": 14, "boss": 8, "defense": 2, "mobility": 5, "economy": -10},
        "source_label": "Mobalytics Spark Stormweaver",
        "source_url": "https://mobalytics.gg/poe-2/builds/animeprincess-stormweaver-sorc-league-starter",
        "community_claim": "Online league-starter guide emphasizes Spark from the first zone, Orb of Storms scaling, strong clear, bosses, and freeze safety.",
        "model_gap": "Archmage, Orb of Storms limits, and later Cast-on-Crit Comet scaling are external engines layered on top of Spark.",
    },
    {
        "name": "Galvanic Shards Tactician",
        "class": "Mercenary",
        "ascendancy": "Tactician",
        "primary_skill_id": "GalvanicShardsPlayer",
        "secondary_skill_ids": ["StormblastBoltsPlayer"],
        "style": "crossbow chain mapper",
        "bonuses": {"damage": 12, "clear": 12, "boss": 15, "defense": 8, "mobility": 8, "economy": 2},
        "source_label": "Mobalytics Tactician builds / community build index",
        "source_url": "https://mobalytics.gg/poe-2/tactician-builds",
        "community_claim": "Current Tactician listings and community starter indexes keep crossbow projectile setups in the league-start conversation.",
        "model_gap": "Raw Galvanic Shards damage is low per hit, but the model boosts it for projectile count, chaining, Stormblast pairing, and Tactician utility.",
    },
    {
        "name": "Whirling Assault Martial Artist",
        "class": "Monk",
        "ascendancy": "Martial Artist",
        "primary_skill_id": "WhirlingAssaultPlayer",
        "secondary_skill_ids": ["TempestBellPlayer"],
        "style": "fast melee AoE farmer",
        "bonuses": {"damage": 26, "clear": 22, "boss": 22, "defense": 12, "mobility": 12, "economy": 3},
        "source_label": "Mobalytics Spin To Win Martial Artist",
        "source_url": "https://mobalytics.gg/poe-2/builds/spin-to-win-titan-whirling-assault",
        "community_claim": "Online guide highlights Whirling Assault speed, damage, tankiness, passive bell spawning, and Tempest Bell rare/boss damage.",
        "model_gap": "The raw Whirling Assault gem is modest; Martial Artist bell generation and Tempest Bell scaling live outside the primary gem record.",
    },
    {
        "name": "Twister Spirit Walker",
        "class": "Huntress",
        "ascendancy": "Spirit Walker",
        "primary_skill_id": "TwisterPlayer",
        "secondary_skill_ids": ["WhirlingSlashPlayer"],
        "style": "duration AoE spear mapper",
        "bonuses": {"clear": 12, "boss": 6, "defense": 10, "mobility": 10, "economy": 3},
        "source_label": "Mobalytics Spirit Walker Twister",
        "source_url": "https://mobalytics.gg/poe-2/profile/siahz/builds/siahz-s-spirit-walker-twister",
        "community_claim": "Community guides list Twister Spirit Walker as a 0.5 league starter built around moving duration AoE.",
        "model_gap": "Twister's real damage comes from repeated hits and Whirling Slash/Whirlwind consumption, which raw base multiplier undersells.",
    },
    {
        "name": "Ice Shot Deadeye",
        "class": "Ranger",
        "ascendancy": "Deadeye",
        "primary_skill_id": "IceShotPlayer",
        "secondary_skill_ids": ["SnipePlayer"],
        "style": "freeze-based bow mapper",
        "bonuses": {"clear": 10, "boss": 5, "defense": 10, "mobility": 12, "economy": 5},
        "source_label": "Mobalytics Ice Shot Deadeye",
        "source_url": "https://mobalytics.gg/poe-2/profile/fubgun/builds/0-5-ice-shot-deadeye-leveling-guide",
        "community_claim": "Online tier lists/guides emphasize fast Ice Shot clear, Snipe single target, and freeze as defense.",
        "model_gap": "Freeze uptime, explosions, and bow gearing are only partially visible in raw gem stats.",
    },
    {
        "name": "Plant Oracle Druid",
        "class": "Druid",
        "ascendancy": "Oracle",
        "primary_skill_id": "EntanglePlayer",
        "secondary_skill_ids": ["ThunderstormPlayer", "ThrashingVinesPlayer"],
        "style": "cheap one-button plant mapper",
        "bonuses": {"damage": 12, "clear": 8, "boss": 15, "defense": 6, "mobility": 4, "economy": 6},
        "source_label": "Boostmatch Druid Oracle guide",
        "source_url": "https://boostmatch.gg/blog/poe-2/articles/poe2-druid-best-build-guide-0-5",
        "community_claim": "Online guide describes Entangle as level-1 primary clear that remains relevant through pinnacle content with Thunderstorm/Thrashing Vines support.",
        "model_gap": "Cast-on-Crit, Drench/Shock, and plant-trigger loops are multi-skill mechanics not captured by Entangle alone.",
    },
]

# Skills to skip — utility, movement, auras, buffs, triggered internals
SKIP_KEYWORDS = [
    "mark", "curse", "brand", "totem", "warcry", "dash", "leap", "blink",
    "portal", "vortex", "stance", "aura", "banner", "mine", "trap",
    "summon", "raise", "animate", "golem", "sentinel", "companion",
    "alchemist", "provision", "flask", "shield", "armour", "ward",
    "barrier", "guard", "dodge", "roll", "molten", "shell",
    "triggered", "fragment", "explosion", "spawned", "nova", "projectile",
    "shockwave", "mirage", "convalescence", "resummon", "blitz", "ballista",
]


# ── Data fetching ─────────────────────────────────────────────────────────────

def fetch_url(url: str) -> dict:
    print(f"  Downloading: {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "POE2-Analyzer/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_or_fetch(key: str, url: str, force_refresh: bool) -> dict:
    cache_path = DATA_DIR / f"{key}.json"
    if not force_refresh and cache_path.exists():
        with open(cache_path) as f:
            return json.load(f)
    data = fetch_url(url)
    DATA_DIR.mkdir(exist_ok=True)
    with open(cache_path, "w") as f:
        json.dump(data, f)
    return data


def load_all_data(force_refresh: bool) -> dict:
    print("\n[1/2] Loading game data...")
    result = {}
    for key, url in DATA_SOURCES.items():
        result[key] = load_or_fetch(key, url, force_refresh)
        status = "downloaded" if force_refresh or not (DATA_DIR / f"{key}.json").exists() else "cached"
        print(f"  ✓ {key} ({status})")
    return result


# ── Skill scoring ─────────────────────────────────────────────────────────────

def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def build_gem_index(skill_gems: dict) -> dict:
    """Map granted skill ids to active gem metadata."""
    index = {}
    for gem in skill_gems.values():
        if gem.get("gem_type") != "active":
            continue
        display_name = (gem.get("base_item") or {}).get("display_name")
        if not display_name or display_name.startswith("[DNT"):
            continue
        compact = {
            "gem_id": (gem.get("base_item") or {}).get("id"),
            "display_name": display_name,
            "crafting_level": gem.get("crafting_level", 0),
            "crafting_types": gem.get("crafting_types") or [],
            "tags": gem.get("tags") or [],
            "recommended_supports": gem.get("recommended_supports") or [],
        }
        for skill_id in gem.get("grants_skills") or []:
            current = index.get(skill_id)
            # Prefer entries that expose a crafting category; they are usually the real gem.
            if current is None or (compact["crafting_types"] and not current["crafting_types"]):
                index[skill_id] = compact
    return index


def build_support_index(skill_gems: dict) -> dict:
    index = {}
    for gem in skill_gems.values():
        if gem.get("gem_type") != "support":
            continue
        base = gem.get("base_item") or {}
        gem_id = base.get("id")
        display_name = base.get("display_name")
        if gem_id and display_name and not display_name.startswith("[DNT"):
            index[gem_id] = {
                "name": display_name,
                "tags": gem.get("tags") or [],
            }
    return index


def resolve_supports(gem_meta: dict, support_index: dict, limit: int = 5) -> list[str]:
    supports = []
    for support_id in (gem_meta or {}).get("recommended_supports") or []:
        support = support_index.get(support_id)
        if support and support["name"] not in supports:
            supports.append(support["name"])
        if len(supports) >= limit:
            break
    return supports


def flatten_stats(skill: dict) -> list[tuple[str, float]]:
    stats = []
    for stat_set in skill.get("statSets", []) or []:
        for name, value in stat_set.get("constantStats", []) or []:
            if isinstance(value, (int, float)):
                stats.append((name, value))
    return stats


def collect_features(skill: dict, gem_meta: dict = None) -> dict:
    tags = set((gem_meta or {}).get("tags") or [])
    crafting_types = set((gem_meta or {}).get("crafting_types") or [])
    flags = set()
    stats = flatten_stats(skill)
    stat_names = set()
    max_radius = 0
    max_projectiles = 0
    max_chains = 0
    duration_ms = 0
    hit_frequency_ms = 0
    can_move = False

    for stat_set in skill.get("statSets", []) or []:
        flags.update(k for k, v in (stat_set.get("baseFlags") or {}).items() if v)
        stat_names.update(stat_set.get("stats") or [])
        if "can_perform_skill_while_moving" in (stat_set.get("stats") or []):
            can_move = True

    for name, value in stats:
        stat_names.add(name)
        if "area_of_effect_radius" in name:
            max_radius = max(max_radius, value)
        if name == "base_number_of_projectiles":
            max_projectiles = max(max_projectiles, value)
        if name == "number_of_chains":
            max_chains = max(max_chains, value)
        if name == "base_skill_effect_duration":
            duration_ms = max(duration_ms, value)
        if "hit_frequency_ms" in name:
            hit_frequency_ms = value if not hit_frequency_ms else min(hit_frequency_ms, value)

    desc = (skill.get("description") or "").lower()
    lowered_tags = {t.lower() for t in tags}
    keywords = {
        "freeze": "freeze" in desc or "cold" in lowered_tags,
        "chill": "chill" in desc,
        "shock": (
            "lightning" in lowered_tags
            or "shocked" in desc
            or "shocking" in desc
            or " shock " in f" {desc} "
        ),
        "ignite": "ignite" in desc or "fire" in lowered_tags,
        "blind": "blind" in desc,
        "pin": "pin" in desc,
        "slow": "slow" in desc,
        "stun": "stun" in desc,
        "hinder": "hinder" in desc,
        "knockback": "knockback" in desc,
        "conditional": any(x in desc for x in [
            "requires", "consumes", "glory", "charges", "detonator",
            "corpse", "combo", "infusion", "cull threshold",
        ]) or "conditional" in lowered_tags,
        "payoff": "payoff" in lowered_tags or "consume" in desc or "consumes" in desc,
        "detonator": "detonator" in lowered_tags or "detonator" in desc,
        "combo": "combo" in desc,
        "bell": "bell" in desc,
        "mana_scaling": "maximum mana" in desc and ("extra" in desc or "additional" in desc),
        "whirlwind": "whirlwind" in desc,
        "twister": "twister" in desc,
        "wind": "wind" in lowered_tags or "wind" in desc,
        "consume_freeze": "consume freeze" in desc or ("consume" in desc and ("freeze" in desc or "frozen" in desc)),
        "infusion": "infusion" in desc,
        "reload": "reload" in desc or "ammunition" in lowered_tags,
        "channeling": "channelling" in lowered_tags or "channel" in desc,
        "duration": "duration" in lowered_tags or duration_ms > 0,
        "sustained": "sustained" in lowered_tags or hit_frequency_ms > 0,
        "repeatable": "repeatable" in lowered_tags,
        "melee": "melee" in lowered_tags or "melee" in flags,
        "projectile": "projectile" in lowered_tags or "projectile" in flags,
        "area": "area" in lowered_tags or "area" in flags or max_radius > 0,
        "chain": "chaining" in lowered_tags or max_chains > 0 or "chain" in desc,
        "spell": "spell" in lowered_tags or "spell" in flags,
        "attack": "attack" in lowered_tags or "attack" in flags,
        "movement": can_move or any(x in desc for x in ["dash", "leap", "advance", "jump"]),
    }

    return {
        "tags": sorted(tags),
        "crafting_types": sorted(crafting_types),
        "weapon_types": sorted((skill.get("weaponTypes") or {}).keys()),
        "flags": sorted(flags),
        "stat_names": sorted(stat_names),
        "max_radius": max_radius,
        "max_projectiles": max_projectiles,
        "max_chains": max_chains,
        "duration_ms": duration_ms,
        "hit_frequency_ms": hit_frequency_ms,
        "can_move": can_move,
        "keywords": keywords,
    }


def is_damage_skill(name: str, skill: dict, gem_meta: dict = None) -> bool:
    """Filter out non-damage skills, hidden/internal, and triggered effects."""
    # Exclude hidden internal skills (triggered effects, sub-skills)
    if skill.get("hidden", False) and not gem_meta:
        return False
    # Must have a display name (no baseTypeName = internal skill)
    if not skill.get("baseTypeName") and not skill.get("description") and not gem_meta:
        return False
    name_lower = name.lower()
    for kw in SKIP_KEYWORDS:
        if kw in name_lower:
            return False
    levels = skill.get("levels", [])
    if not levels:
        return False
    # Must be manually cast (castTime > 0 rules out instant/triggered)
    cast_time = skill.get("castTime", 1.0) or 0
    if cast_time == 0:
        return False
    last = levels[-1] if levels else {}
    has_damage = (
        last.get("baseMultiplier", 0) > 0
        or last.get("critChance", 0) > 0
    )
    # Exclude pure utility (only spiritReservation or cooldown)
    only_utility = set(last.keys()) <= {"levelRequirement", "spiritReservationFlat", "cooldown", "storedUses"}
    return has_damage and not only_utility


def is_synergy_support_skill(name: str, skill: dict, gem_meta: dict = None) -> bool:
    """Keep active non-damage gems that can materially change a build package."""
    if skill.get("hidden", False) and not gem_meta:
        return False
    if not gem_meta:
        return False
    name_lower = name.lower()
    if any(kw in name_lower for kw in SKIP_KEYWORDS):
        return False
    levels = skill.get("levels", [])
    if not levels:
        return False
    cast_time = skill.get("castTime", 1.0) or 0
    if cast_time == 0:
        return False

    tags = {t.lower() for t in (gem_meta or {}).get("tags") or []}
    desc = (skill.get("description") or "").lower()
    support_tags = {"buff", "persistent", "duration", "sustained", "conditional", "payoff", "area"}
    support_text = [
        "extra", "additional", "maximum mana", "combo", "bell", "consume",
        "infusion", "remnant", "while active", "deal extra", "damage",
    ]
    return bool(tags & support_tags) and any(text in desc for text in support_text)


def score_skill(name: str, skill: dict, gem_meta: dict = None):
    """
    Compute a damage score from raw game data.

    For attack skills:  score = baseMultiplier × speedFactor × critFactor
    For spell skills:   score = critFactor × costEfficiency (no baseMultiplier in data)

    Then applies:
      - gear_penalty  : high mana cost = more gear dependent
      - access_score  : high level requirement = worse league starter
    """
    levels = skill.get("levels", [])
    if not levels:
        return None

    last = levels[-1]
    lvl_req = last.get("levelRequirement", 0)
    first_level_req = min(
        (level.get("levelRequirement", 0) for level in levels if level.get("levelRequirement", 0) > 0),
        default=0,
    )

    base_mult = last.get("baseMultiplier", 0.0)
    crit_chance = last.get("critChance", 5.0)
    atk_speed_mod = last.get("attackSpeedMultiplier", 0)
    has_direct_damage = (
        last.get("baseMultiplier", 0) > 0
        or last.get("critChance", 0) > 0
    )
    utility_support = is_synergy_support_skill(name, skill, gem_meta) and not has_direct_damage

    mana_cost = 0
    cost = last.get("cost", {})
    has_exotic_cost = False
    if isinstance(cost, dict):
        mana_cost = cost.get("Mana", cost.get("ManaPerMinute", 0) / 60)
        # Rage, Life, Souls etc. = exotic cost = gear/mechanic dependent
        exotic_keys = set(cost.keys()) - {"Mana", "ManaPerMinute"}
        has_exotic_cost = bool(exotic_keys)

    cooldown = last.get("cooldown", 0.0) or 0.0

    # ── Raw damage score ──────────────────────────────────────────────────
    cast_time = skill.get("castTime", 1.0) or 1.0
    # Cap cast_time floor to 0.5s — channeling tick intervals are not real cast times
    cast_time = max(cast_time, 0.5)

    if utility_support:
        desc = (skill.get("description") or "").lower()
        raw_score = 1.0
        if "maximum mana" in desc or "extra" in desc or "additional" in desc:
            raw_score += 1.2
        if "combo" in desc or "bell" in desc:
            raw_score += 1.0
        if "consume" in desc or "infusion" in desc or "remnant" in desc:
            raw_score += 0.6
        skill_type_label = "utility"
    elif base_mult > 0:
        # Attack skill — weapon-scaling
        # Cap attackSpeedMultiplier to ±100% to prevent flight/movement boosts distorting score
        capped_speed = max(min(atk_speed_mod, 100), -80)
        speed_factor = 1.0 + (capped_speed / 100.0)
        speed_factor = max(speed_factor, 0.2)
        crit_factor = 1.0 + (crit_chance / 100.0) * 1.5
        raw_score = base_mult * speed_factor * crit_factor
        skill_type_label = "attack"
    else:
        # Pure spell — no baseMultiplier in PoB data; score from crit + cast time
        # Reference: a standard attack scores ~8-12 at max level
        crit_factor = 1.0 + (crit_chance / 100.0) * 1.5
        raw_score = (8.0 / cast_time) * crit_factor
        skill_type_label = "spell"

    # ── Cooldown penalty ──────────────────────────────────────────────────
    # Skills with long cooldowns can't be used as primary damage dealers
    if cooldown >= 10:
        cooldown_penalty = 0.3      # near-unusable as main skill
    elif cooldown >= 4:
        cooldown_penalty = 0.6      # situational
    elif cooldown >= 1:
        cooldown_penalty = 0.85     # usable but limited
    else:
        cooldown_penalty = 1.0      # no penalty

    # ── Exotic cost penalty ───────────────────────────────────────────────
    # Rage / Life / Souls require specific builds to sustain
    exotic_penalty = 0.7 if has_exotic_cost else 1.0

    # ── Gear requirement penalty ──────────────────────────────────────────
    # Higher mana cost → relies more on mana pool gear
    if mana_cost > 0:
        gear_penalty = 1.0 - min(mana_cost / 600.0, 0.35)
    else:
        gear_penalty = 1.0

    # ── League start access score ─────────────────────────────────────────
    # Lower level requirement = usable earlier = better starter
    if lvl_req > 0:
        access_score = 1.0 - (lvl_req / 120.0)
    else:
        access_score = 1.0

    damage_score = round(raw_score, 3)
    gear_adj = round(raw_score * gear_penalty * exotic_penalty, 3)
    starter_score = round(raw_score * gear_penalty * exotic_penalty * cooldown_penalty * access_score, 3)

    return {
        "skill_type": skill_type_label,
        "base_multiplier": base_mult,
        "crit_chance_pct": crit_chance,
        "attack_speed_modifier_pct": atk_speed_mod,
        "mana_cost": round(mana_cost, 1),
        "cooldown_sec": cooldown,
        "has_exotic_cost": has_exotic_cost,
        "level_requirement": lvl_req,
        "availability_level": first_level_req,
        "damage_score": damage_score,
        "gear_adjusted_score": gear_adj,
        "league_starter_score": starter_score,
        "crafting_level": (gem_meta or {}).get("crafting_level", 0),
        "description": (skill.get("description") or "")[:120],
    }


# ── Build scoring ─────────────────────────────────────────────────────────────

def normalize_to_100(value: float, max_value: float) -> float:
    if max_value <= 0:
        return 0.0
    return clamp(100.0 * math.log1p(value) / math.log1p(max_value))


def skill_tag_set(skill: dict) -> set:
    features = skill.get("features", {})
    return set(features.get("tags", [])) | set(features.get("flags", []))


def skill_crafting_set(skill: dict) -> set:
    features = skill.get("features", {})
    crafting = set(features.get("crafting_types", []))
    crafting.update(features.get("weapon_types", []))
    return crafting


def is_legal_for_class(skill: dict, cls_info: dict) -> bool:
    crafting = skill_crafting_set(skill)
    allowed = set(cls_info.get("allowed_crafting_types", []))
    pool_ok = skill["pool"] in set(cls_info.get("skill_types", []))

    if crafting & allowed:
        return True

    # Elemental/Occult/Primal are broad gem categories rather than weapon locks.
    if crafting and crafting <= GENERIC_CRAFTING_TYPES:
        return bool(crafting & allowed)

    # Some weapon-granted or unique skills have no craft type. Keep them only
    # when the stat pool aligns with a matching broad caster/attack profile.
    if not crafting:
        keywords = skill["features"]["keywords"]
        allowed_generic = bool(allowed & GENERIC_CRAFTING_TYPES)
        if keywords["spell"]:
            return pool_ok and allowed_generic
        return pool_ok

    return False


def is_primary_build_skill(skill: dict) -> bool:
    if skill.get("skill_type") == "utility":
        return False
    tags = {t.lower() for t in skill.get("tags", [])}
    if skill["id"].endswith("BuffPlayer"):
        return False
    if tags & {"aura", "herald"}:
        return False
    if "buff" in tags and ("persistent" in tags or skill["base_multiplier"] == 0):
        return False
    return True


def is_secondary_build_skill(skill: dict) -> bool:
    tags = {t.lower() for t in skill.get("tags", [])}
    if tags & {"aura", "herald"}:
        return False
    if skill["cooldown_sec"] >= 12:
        return False
    return True


def is_usable_secondary_for_class(skill: dict, cls_info: dict) -> bool:
    if is_legal_for_class(skill, cls_info):
        return True

    tags = {t.lower() for t in skill_tag_set(skill)}
    crafting = skill_crafting_set(skill)
    weapon_types = set(skill.get("features", {}).get("weapon_types", []))
    allowed = set(cls_info.get("allowed_crafting_types", []))
    pool_ok = skill["pool"] in set(cls_info.get("skill_types", []))

    if weapon_types and not (crafting & allowed):
        return False

    # Spell utility/off-family spell tech can be splashed by caster-adjacent
    # classes, but weapon skills remain tied to the weapon family.
    if "spell" in tags and (pool_ok or crafting <= GENERIC_CRAFTING_TYPES):
        return True

    return False


def ascendancy_bonus(ascendancy: str, skill: dict) -> dict:
    profile = ASCENDANCY_PROFILES.get(ascendancy, {})
    tags = {t.lower() for t in skill_tag_set(skill)}
    crafting = set(skill_crafting_set(skill))
    preferred_tags = {t.lower() for t in profile.get("tags", set())}
    preferred_crafting = set(profile.get("crafting_types", set()))
    tag_hits = len(tags & preferred_tags)
    craft_hit = 1 if crafting & preferred_crafting else 0
    synergy = min(16, tag_hits * 3 + craft_hit * 5)
    return {
        "clear": profile.get("clear", 0) + synergy * 0.35,
        "boss": profile.get("boss", 0) + synergy * 0.30,
        "defense": profile.get("defense", 0) + synergy * 0.20,
        "mobility": profile.get("mobility", 0) + synergy * 0.15,
        "economy": profile.get("economy", 0),
        "synergy": synergy,
    }


def compute_skill_components(skill: dict, max_gear_score: float) -> dict:
    f = skill["features"]
    k = f["keywords"]
    damage = normalize_to_100(skill["gear_adjusted_score"], max_gear_score)

    screenwide_aoe = 12
    if k["area"]:
        screenwide_aoe += 14
    if f["max_radius"] >= 18:
        screenwide_aoe += 12
    if f["max_radius"] >= 24:
        screenwide_aoe += 10
    if f["max_radius"] >= 32:
        screenwide_aoe += 12
    if k["duration"]:
        screenwide_aoe += 10
    if k["sustained"]:
        screenwide_aoe += 12
    if k["repeatable"]:
        screenwide_aoe += 6
    if k["projectile"]:
        screenwide_aoe += min(10, max(4, f["max_projectiles"]))
    if k["chain"]:
        screenwide_aoe += 8
    if f["hit_frequency_ms"] and f["hit_frequency_ms"] <= 350:
        screenwide_aoe += 8
    if not k["area"] and not k["duration"] and not k["sustained"]:
        screenwide_aoe = min(screenwide_aoe, 55)
    if k["melee"] and not k["area"]:
        screenwide_aoe -= 10
    if k["conditional"]:
        screenwide_aoe -= 6
    if k["reload"]:
        screenwide_aoe -= 8
    if k["channeling"]:
        screenwide_aoe -= 10

    clear = 34
    if k["area"]:
        clear += 16
    if k["projectile"]:
        clear += 10
    if k["chain"]:
        clear += 14
    if k["duration"]:
        clear += 8
    if k["sustained"]:
        clear += 10
    if k["repeatable"]:
        clear += 7
    if f["max_projectiles"] >= 3:
        clear += min(18, f["max_projectiles"] * 2)
    if f["max_radius"] >= 18:
        clear += 8
    if f["max_radius"] >= 28:
        clear += 8
    if f["hit_frequency_ms"] and f["hit_frequency_ms"] <= 350:
        clear += 8
    if k["melee"] and not k["area"]:
        clear -= 10
    if skill["cooldown_sec"] >= 4:
        clear -= 12
    if k["conditional"]:
        clear -= 8
    if k["reload"]:
        clear -= 8
    if k["channeling"]:
        clear -= 18

    boss = damage * 0.72 + 18
    if k["sustained"]:
        boss += 8
    if k["duration"]:
        boss += 5
    if f["hit_frequency_ms"] and f["hit_frequency_ms"] <= 350:
        boss += 10
    if f["max_projectiles"] >= 5:
        boss += 5
    if skill["cooldown_sec"] >= 4:
        boss -= 8
    if k["conditional"]:
        boss -= 6

    defense = 42
    cc_hits = sum(1 for name in ["freeze", "chill", "blind", "pin", "slow", "stun", "hinder", "knockback"] if k[name])
    defense += min(28, cc_hits * 7)
    if k["projectile"] or k["spell"]:
        defense += 7
    if k["melee"]:
        defense -= 5
    if f["can_move"] or k["movement"]:
        defense += 8
    if skill["mana_cost"] > 500:
        defense -= 5

    mobility = 38
    if f["can_move"] or k["movement"]:
        mobility += 24
    if k["projectile"] or k["spell"]:
        mobility += 6
    if k["channeling"]:
        mobility -= 22
    if k["melee"] and not k["movement"]:
        mobility -= 4

    economy = 82
    if skill["mana_cost"] > 500:
        economy -= 20
    elif skill["mana_cost"] > 250:
        economy -= 10
    if skill["has_exotic_cost"]:
        economy -= 14
    if k["conditional"]:
        economy -= 10
    if k["reload"]:
        economy -= 7
    if k["channeling"]:
        economy -= 8
    if skill["crafting_level"] > 10:
        economy -= 8
    if skill["crafting_level"] <= 3:
        economy += 5
    if skill["cooldown_sec"] >= 4:
        economy -= 8

    return {
        "damage": round(clamp(damage), 1),
        "clear": round(clamp(clear), 1),
        "screenwide_aoe": round(clamp(screenwide_aoe), 1),
        "boss": round(clamp(boss), 1),
        "defense": round(clamp(defense), 1),
        "mobility": round(clamp(mobility), 1),
        "economy": round(clamp(economy), 1),
    }


def weighted_build_score(components: dict) -> float:
    score = (
        components["clear"] * 0.22
        + components["screenwide_aoe"] * 0.16
        + components["damage"] * 0.13
        + components["boss"] * 0.15
        + components["defense"] * 0.17
        + components["mobility"] * 0.10
        + components["economy"] * 0.07
    )
    return round(clamp(score), 2)


def category_scores(components: dict) -> dict:
    return {
        "overall": round(clamp(components["clear"] * 0.22
            + components["screenwide_aoe"] * 0.16
            + components["damage"] * 0.13
            + components["boss"] * 0.15
            + components["defense"] * 0.17
            + components["mobility"] * 0.10
            + components["economy"] * 0.07), 2),
        "screenwide_clear": round(clamp(components["screenwide_aoe"] * 0.55
            + components["clear"] * 0.25
            + components["mobility"] * 0.12
            + components["economy"] * 0.08), 2),
        "smooth_mapping": round(clamp(components["screenwide_aoe"] * 0.30
            + components["clear"] * 0.25
            + components["mobility"] * 0.22
            + components["defense"] * 0.13
            + components["economy"] * 0.10), 2),
        "bossing": round(clamp(components["boss"] * 0.45
            + components["damage"] * 0.32
            + components["defense"] * 0.16
            + components["economy"] * 0.07), 2),
        "league_start": round(clamp(components["economy"] * 0.34
            + components["defense"] * 0.20
            + components["clear"] * 0.18
            + components["screenwide_aoe"] * 0.12
            + components["mobility"] * 0.10
            + components["damage"] * 0.06), 2),
        "tanky_mapper": round(clamp(components["defense"] * 0.35
            + components["screenwide_aoe"] * 0.20
            + components["clear"] * 0.18
            + components["mobility"] * 0.15
            + components["economy"] * 0.12), 2),
    }


def build_reason_text(skill: dict, components: dict, ascendancy: str) -> list[str]:
    f = skill["features"]
    k = f["keywords"]
    reasons = []
    if components["clear"] >= 80:
        reasons.append("excellent clear profile")
    elif components["clear"] >= 68:
        reasons.append("good map clear")
    if components.get("screenwide_aoe", 0) >= 82:
        reasons.append("screenwide AoE coverage")
    elif components.get("screenwide_aoe", 0) >= 68:
        reasons.append("large-area coverage")
    if k["area"] and k["projectile"]:
        reasons.append("area + projectile scaling")
    elif k["area"]:
        reasons.append("large AoE scaling")
    elif k["projectile"]:
        reasons.append("projectile scaling")
    if k["chain"]:
        reasons.append("chain behavior for dense packs")
    if k["freeze"] or k["blind"] or k["pin"]:
        reasons.append("built-in crowd control")
    if components["boss"] >= 80:
        reasons.append("strong boss damage")
    if components["mobility"] >= 75:
        reasons.append("fast farming movement")
    if ascendancy in ASCENDANCY_PROFILES:
        reasons.append(f"{ascendancy} synergy")
    return reasons[:4]


def build_cautions(skill: dict) -> list[str]:
    k = skill["features"]["keywords"]
    cautions = []
    if k["conditional"]:
        cautions.append("conditional setup required")
    if k["reload"]:
        cautions.append("reload/ammunition rhythm")
    if k["channeling"]:
        cautions.append("channeling can reduce safety")
    if skill["mana_cost"] > 500:
        cautions.append("high mana sustain requirement")
    elif skill["mana_cost"] > 250:
        cautions.append("moderate mana sustain requirement")
    if skill["cooldown_sec"] >= 4:
        cautions.append("cooldown limits primary-skill use")
    if not cautions:
        cautions.append("no major data-model caution")
    return cautions[:3]


def support_coverage(skills: list[dict]) -> float:
    if not skills:
        return 0.0
    supported = sum(1 for skill in skills if skill.get("recommended_supports"))
    return round(supported / len(skills), 2)


def confidence_tier(score: float) -> str:
    if score >= 88:
        return "High"
    if score >= 74:
        return "Medium"
    return "Experimental"


def start_risk_label(score: float, risks: list[str]) -> str:
    if score >= 88 and len(risks) <= 2:
        return "Low"
    if score >= 74:
        return "Medium"
    return "High"


def build_confidence(build: dict) -> dict:
    """Estimate how likely a high-scoring build is to survive real league-start play."""
    components = build.get("components", {})
    cautions = build.get("cautions") or []
    score = 55.0
    evidence = []
    risks = []

    skill_count = 1 + len(build.get("secondary_skill_ids") or [])
    if skill_count >= 3:
        score += 8
        evidence.append("complete three-skill package exists in local RePoE data")
    elif skill_count == 2:
        score += 5
        evidence.append("two-skill package exists in local RePoE data")
    else:
        score += 2
        evidence.append("primary skill exists in local RePoE data")

    raw_match = build.get("raw_counterpart") or {}
    community_validations = build.get("community_validations") or []
    if build.get("source_type") == "community_seeded":
        score += 8
        evidence.append("community guide seed exists")
        if raw_match.get("exact_class_ascendancy_package"):
            score += 14
            evidence.append("raw model independently found exact class, ascendancy, and skill package")
        elif raw_match.get("contains_target_package"):
            score += 9
            evidence.append("raw model independently contains the guide skill package")
    elif community_validations:
        exact = any(v.get("exact_class_ascendancy_package") for v in community_validations)
        score += 14 if exact else 9
        evidence.append("community guide independently converges on this raw package")
    elif build.get("style") == "generated multi-skill package":
        score -= 9
        risks.append("multi-skill package is model-generated and not externally validated")

    if build.get("support_coverage", 0) >= 0.75:
        score += 5
        evidence.append("recommended support gems are present for most skills")
    elif build.get("support_coverage", 0) <= 0.25:
        score -= 4
        risks.append("support-gem confidence is thin")

    if build.get("primary_level_requirement", 99) <= 4:
        score += 8
        evidence.append("main skill is available immediately or very early")
    elif build.get("primary_level_requirement", 99) <= 16:
        score += 4
        evidence.append("main skill comes online during early campaign")
    else:
        score -= 5
        risks.append("main skill may come online late")

    max_secondary_req = max(build.get("secondary_level_requirements") or [0])
    if max_secondary_req and max_secondary_req <= 32:
        score += 3
        evidence.append("secondary engine comes online before late campaign")
    elif max_secondary_req > 52:
        score -= 4
        risks.append("secondary engine may need late campaign/endgame gems")

    if build.get("farming_efficiency", 0) >= 94:
        score += 8
        evidence.append("elite farming-efficiency score")
    elif build.get("farming_efficiency", 0) >= 88:
        score += 5
        evidence.append("strong farming-efficiency score")

    if components.get("screenwide_aoe", 0) >= 90 and components.get("clear", 0) >= 90:
        score += 6
        evidence.append("screenwide clear profile is excellent")
    if components.get("clear", 0) >= 85 and components.get("boss", 0) >= 80 and components.get("defense", 0) >= 75:
        score += 8
        evidence.append("clear, bossing, and defense all pass the starter floor")
    if components.get("economy", 0) >= 80:
        score += 5
        evidence.append("low-cost/economy profile is strong")
    elif components.get("economy", 0) < 55:
        score -= 7
        risks.append("gear/economy score is weak")

    if components.get("defense", 0) < 70:
        score -= 8
        risks.append("defense score is below starter comfort")
    if components.get("mobility", 0) < 55:
        score -= 5
        risks.append("mobility may feel slow for farming")

    caution_penalties = {
        "conditional setup required": 5,
        "reload/ammunition rhythm": 6,
        "channeling can reduce safety": 6,
        "high mana sustain requirement": 8,
        "moderate mana sustain requirement": 4,
        "cooldown limits primary-skill use": 7,
    }
    for caution in cautions:
        penalty = caution_penalties.get(caution, 0)
        if penalty:
            score -= penalty
            risks.append(caution)

    if build.get("model_gap"):
        score -= 8
        risks.append("model has an explicit data-gap note")

    has_external_validation = build.get("source_type") == "community_seeded" or bool(community_validations)
    if not has_external_validation and build.get("style") == "generated multi-skill package":
        score = min(score, 82)
        if "multi-skill package is model-generated and not externally validated" not in risks:
            risks.append("multi-skill package is model-generated and not externally validated")
    elif not has_external_validation and build.get("source_type") == "data_discovered":
        score = min(score, 86)
        risks.append("no external validation yet")

    if risks:
        score = min(score, 96 if len(risks) <= 2 else 90)

    score = round(clamp(score), 1)
    start_now_score = round(clamp(
        score * 0.45
        + build.get("farming_efficiency", 0) * 0.25
        + build.get("build_score", 0) * 0.20
        + build.get("category_scores", {}).get("league_start", 0) * 0.10
    ), 1)
    return {
        "score": score,
        "tier": confidence_tier(score),
        "start_risk": start_risk_label(score, risks),
        "start_now_score": start_now_score,
        "evidence": evidence[:6],
        "risks": risks[:5] or ["no major confidence risks detected"],
    }


def apply_confidence(build: dict) -> dict:
    build["confidence"] = build_confidence(build)
    return build


def score_build_candidate(cls_name: str, cls_info: dict, ascendancy: str, skill: dict, max_gear_score: float) -> dict:
    components = compute_skill_components(skill, max_gear_score)
    bonus = ascendancy_bonus(ascendancy, skill)
    for key in ["clear", "boss", "defense", "mobility", "economy"]:
        components[key] = round(clamp(components[key] + bonus[key]), 1)
    components["screenwide_aoe"] = round(clamp(components["screenwide_aoe"] + bonus["clear"] * 0.45), 1)
    components["ascendancy_synergy"] = round(bonus["synergy"], 1)
    build_score = weighted_build_score(components)
    scores = category_scores(components)
    scores["overall"] = build_score

    return {
        "class": cls_name,
        "ascendancy": ascendancy,
        "archetype": f"{skill['name']} {ascendancy}",
        "primary_skill": skill["name"],
        "primary_skill_id": skill["id"],
        "primary_level_requirement": skill.get("availability_level", skill.get("level_requirement", 0)),
        "primary_max_level_requirement": skill.get("level_requirement", 0),
        "secondary_skills": [],
        "secondary_skill_ids": [],
        "secondary_level_requirements": [],
        "style": "generated candidate",
        "curated": False,
        "source_type": "data_discovered",
        "source_rank": None,
        "evidence_basis": "Generated from RePoE skill stats, gem tags, class legality, and ascendancy heuristics.",
        "build_score": build_score,
        "farming_efficiency": round(clamp(
            components["clear"] * 0.35
            + components["screenwide_aoe"] * 0.30
            + components["mobility"] * 0.20
            + components["economy"] * 0.15
        ), 1),
        "category_scores": scores,
        "support_coverage": support_coverage([skill]),
        "components": components,
        "crafting_types": sorted(skill_crafting_set(skill)),
        "tags": sorted(skill_tag_set(skill)),
        "reasons": build_reason_text(skill, components, ascendancy),
        "cautions": build_cautions(skill),
    }


SYNERGY_TAGS = {
    "area", "duration", "sustained", "repeatable", "projectile", "chain",
    "chaining", "plant", "storm", "lightning", "cold", "fire", "physical",
    "chaos", "poison", "minion", "spell", "attack", "melee", "ammunition",
    "detonator", "freeze", "chill", "shock", "ignite", "pin", "slow",
    "payoff", "combo", "bell", "mana_scaling", "whirlwind", "twister",
    "wind", "consume_freeze", "infusion", "orb", "remnant",
}

GENERIC_SYNERGY_TAGS = {"area", "duration", "sustained", "repeatable", "spell", "attack", "melee", "physical"}
FAMILY_CRAFTING_TYPES = {
    "Bow", "Crossbow", "Spear", "Quarterstaff", "Staff", "Mace", "Axe",
    "Elemental", "Occult", "Primal",
}


def synergy_signature(skill: dict) -> set[str]:
    tags = {t.lower() for t in skill_tag_set(skill)}
    tags.update(k for k, enabled in skill["features"]["keywords"].items() if enabled)
    return tags


def shared_family(primary: dict, secondary: dict) -> bool:
    return bool(skill_crafting_set(primary) & skill_crafting_set(secondary) & FAMILY_CRAFTING_TYPES)


def has_any(tags: set[str], names: set[str]) -> bool:
    return bool(tags & names)


def pair_synergy_score(primary: dict, secondary: dict, ascendancy: str) -> tuple[float, list[str]]:
    p_tags = synergy_signature(primary)
    s_tags = synergy_signature(secondary)
    p_crafting = skill_crafting_set(primary)
    s_crafting = skill_crafting_set(secondary)
    common = (p_tags & s_tags) & SYNERGY_TAGS
    core_common = common - GENERIC_SYNERGY_TAGS
    generic_common = common & GENERIC_SYNERGY_TAGS
    reasons = []
    score = len(core_common) * 3.2 + len(generic_common) * 0.8

    family_match = shared_family(primary, secondary)
    if family_match:
        score += 10
        reasons.append("shared gem family")
    elif p_crafting and s_crafting:
        score -= 4

    if core_common:
        reasons.append("shared " + "/".join(sorted(core_common)[:3]) + " scaling")

    if ("plant" in p_tags and has_any(s_tags, {"storm", "lightning", "shock"})) or (
        "plant" in s_tags and has_any(p_tags, {"storm", "lightning", "shock"})
    ):
        score += 14 if family_match or "storm" in p_tags or "storm" in s_tags else 6
        reasons.append("plant/storm interaction")
    if "plant" in p_tags and "plant" in s_tags:
        score += 10
        reasons.append("stacked plant duration")
    if has_any(p_tags, {"projectile"}) and has_any(s_tags, {"chain", "chaining"}):
        score += 8
        reasons.append("projectile chain clear")
    elif has_any(s_tags, {"projectile"}) and has_any(p_tags, {"chain", "chaining"}):
        score += 8
        reasons.append("projectile chain clear")
    if has_any(p_tags | s_tags, {"freeze", "chill", "cold"}) and has_any(p_tags | s_tags, {"consume_freeze", "payoff"}):
        score += 9
        reasons.append("freeze payoff")
    if has_any(p_tags | s_tags, {"freeze", "chill"}) and "area" in (p_tags | s_tags):
        score += 5
        reasons.append("area control layer")
    if "detonator" in (p_tags | s_tags) and has_any(p_tags | s_tags, {"fire", "ignite", "ammunition"}):
        score += 5
        reasons.append("detonation payoff")
    if has_any(p_tags | s_tags, {"twister", "whirlwind", "wind"}) and "wind" in p_tags and "wind" in s_tags:
        score += 11
        reasons.append("wind/twister engine")
    if ("bell" in p_tags and has_any(s_tags, {"melee", "strike", "combo"})) or (
        "bell" in s_tags and has_any(p_tags, {"melee", "strike", "combo"})
    ):
        score += 12
        reasons.append("combo bell payoff")
    if ("mana_scaling" in p_tags and has_any(s_tags, {"spell", "lightning"})) or (
        "mana_scaling" in s_tags and has_any(p_tags, {"spell", "lightning"})
    ):
        score += 12
        reasons.append("mana-scaling spell engine")
    if "ammunition" in p_tags and "ammunition" in s_tags and has_any(p_tags | s_tags, {"lightning", "detonator"}):
        score += 8
        reasons.append("crossbow ammunition engine")

    profile = ASCENDANCY_PROFILES.get(ascendancy, {})
    preferred = {t.lower() for t in profile.get("tags", set())}
    ascendancy_hits = len(s_tags & preferred)
    if ascendancy_hits:
        score += min(8, ascendancy_hits * 2)
        reasons.append(f"{ascendancy} secondary synergy")

    return score, reasons


def mechanic_package_analysis(primary: dict, secondaries: list[dict]) -> dict:
    all_skills = [primary] + secondaries
    all_tags = set()
    secondary_tags = set()
    for skill in all_skills:
        all_tags.update(synergy_signature(skill))
    for skill in secondaries:
        secondary_tags.update(synergy_signature(skill))

    family_matches = sum(1 for skill in secondaries if shared_family(primary, skill))
    bonuses = {
        "damage": family_matches * 1.5,
        "clear": family_matches * 1.0,
        "boss": family_matches * 1.5,
        "defense": 0,
        "mobility": 0,
        "economy": family_matches * 2.0,
    }
    patterns = []
    reasons = []
    confidence = 0.92 + min(0.06, family_matches * 0.02)

    full_plant_storm = (
        "plant" in synergy_signature(primary)
        and any("plant" in synergy_signature(skill) for skill in secondaries)
        and any(has_any(synergy_signature(skill), {"storm", "lightning", "shock"}) for skill in secondaries)
    )
    if "plant" in all_tags and has_any(all_tags, {"storm", "lightning", "shock"}):
        plant_storm_strength = 1.0 if full_plant_storm else 0.45
        bonuses.update({
            "damage": bonuses["damage"] + 6 * plant_storm_strength,
            "clear": bonuses["clear"] + 5 * plant_storm_strength,
            "screenwide_aoe": bonuses.get("screenwide_aoe", 0) + 12 * plant_storm_strength,
            "boss": bonuses["boss"] + 8 * plant_storm_strength,
            "defense": bonuses["defense"] + 3 * plant_storm_strength,
            "mobility": bonuses["mobility"] + 3 * plant_storm_strength,
            "economy": bonuses["economy"] + 3 * plant_storm_strength,
        })
        patterns.append("plant_storm")
        reasons.append("plant/storm engine" if full_plant_storm else "partial plant/storm overlap")

    if has_any(all_tags, {"projectile"}) and has_any(all_tags, {"chain", "chaining"}):
        bonuses["clear"] += 6
        bonuses["screenwide_aoe"] = bonuses.get("screenwide_aoe", 0) + 4
        bonuses["mobility"] += 2
        patterns.append("projectile_chain")
        reasons.append("projectile chaining")

    if has_any(all_tags, {"fire", "ignite"}) and "detonator" in all_tags:
        bonuses["damage"] += 5
        bonuses["boss"] += 6
        patterns.append("ignite_detonation")
        reasons.append("fire/detonation payoff")

    if has_any(all_tags, {"cold", "freeze", "chill"}) and has_any(all_tags, {"payoff", "consume_freeze"}):
        bonuses["damage"] += 4
        bonuses["boss"] += 5
        bonuses["defense"] += 4
        patterns.append("freeze_payoff")
        reasons.append("freeze payoff")

    if has_any(all_tags, {"twister", "whirlwind"}) and "wind" in all_tags:
        bonuses["clear"] += 6
        bonuses["screenwide_aoe"] = bonuses.get("screenwide_aoe", 0) + 10
        bonuses["boss"] += 4
        bonuses["defense"] += 4
        bonuses["mobility"] += 6
        patterns.append("wind_twister")
        reasons.append("wind/twister engine")

    if "bell" in all_tags and has_any(all_tags, {"combo", "melee", "strike"}):
        bonuses["damage"] += 8
        bonuses["boss"] += 9
        bonuses["defense"] += 2
        patterns.append("combo_bell")
        reasons.append("combo bell payoff")

    if "mana_scaling" in all_tags and has_any(all_tags, {"spell", "lightning"}):
        bonuses["damage"] += 8
        bonuses["boss"] += 6
        bonuses["clear"] += 4
        bonuses["economy"] -= 6
        patterns.append("mana_spell")
        reasons.append("mana-scaling spell engine")

    if "ammunition" in all_tags and has_any(all_tags, {"lightning", "detonator"}):
        bonuses["clear"] += 5
        bonuses["screenwide_aoe"] = bonuses.get("screenwide_aoe", 0) + 2
        bonuses["boss"] += 4
        patterns.append("crossbow_ammunition")
        reasons.append("crossbow ammunition engine")

    return {
        "bonuses": bonuses,
        "patterns": patterns,
        "reasons": reasons,
        "confidence_multiplier": round(min(1.0, confidence), 2),
    }


def package_pair_diversity(primary: dict, first: dict, second: dict) -> float:
    p_tags = synergy_signature(primary)
    a_tags = synergy_signature(first)
    b_tags = synergy_signature(second)
    score = 0.0
    if shared_family(primary, first) and shared_family(primary, second):
        score += 12
    if "plant" in p_tags:
        has_plant_secondary = "plant" in a_tags or "plant" in b_tags
        has_storm_secondary = has_any(a_tags | b_tags, {"storm", "lightning", "shock"})
        if has_plant_secondary and has_storm_secondary:
            score += 28
        elif has_storm_secondary:
            score += 8
        elif has_plant_secondary:
            score += 4
    if has_any(a_tags | b_tags | p_tags, {"projectile"}) and has_any(a_tags | b_tags | p_tags, {"chain", "chaining"}):
        score += 6
    if has_any(a_tags | b_tags | p_tags, {"twister", "whirlwind"}) and "wind" in (a_tags | b_tags | p_tags):
        score += 8
    if "bell" in (a_tags | b_tags) and has_any(p_tags, {"melee", "strike"}):
        score += 8
    if "mana_scaling" in (a_tags | b_tags) and has_any(p_tags, {"spell", "lightning"}):
        score += 8
    return score


def generated_package_name(primary: dict, secondaries: list[dict], ascendancy: str) -> str:
    tags = set()
    for skill in [primary] + secondaries:
        tags.update(synergy_signature(skill))

    if "plant" in tags and ("storm" in tags or "lightning" in tags):
        theme = "Plant Storm"
    elif "projectile" in tags and ("chain" in tags or "chaining" in tags):
        theme = "Projectile Chain"
    elif "fire" in tags and ("ignite" in tags or "detonator" in tags):
        theme = "Ignite Detonation"
    elif "cold" in tags or "freeze" in tags or "chill" in tags:
        theme = "Cold Control"
    elif "area" in tags and "duration" in tags:
        theme = "Area Duration"
    else:
        theme = "Synergy"
    return f"{primary['name']} {theme} {ascendancy}"


def score_synergy_package(
    cls_name: str,
    cls_info: dict,
    ascendancy: str,
    primary: dict,
    secondary_pool: list[dict],
    max_gear_score: float,
):
    scored_secondaries = []
    for secondary in secondary_pool:
        if secondary["id"] == primary["id"]:
            continue
        if secondary["mana_cost"] > 1200 or secondary["cooldown_sec"] >= 8:
            continue
        pair_score, pair_reasons = pair_synergy_score(primary, secondary, ascendancy)
        if pair_score < 14:
            continue
        secondary_components = compute_skill_components(secondary, max_gear_score)
        utility = (
            secondary_components["clear"] * 0.34
            + secondary_components["boss"] * 0.25
            + secondary_components["defense"] * 0.18
            + secondary_components["mobility"] * 0.13
            + secondary_components["economy"] * 0.10
        )
        scored_secondaries.append((pair_score + utility * 0.10, pair_score, secondary, pair_reasons))

    scored_secondaries.sort(key=lambda item: item[0], reverse=True)
    if len(scored_secondaries) >= 2:
        top_options = scored_secondaries[:14]
        pair_options = [
            (first[0] + second[0] + package_pair_diversity(primary, first[2], second[2]), first, second)
            for i, first in enumerate(top_options)
            for second in top_options[i + 1:]
        ]
        best_score, first, second = max(pair_options, key=lambda item: item[0])
        selected = [first, second]
    else:
        best_score = scored_secondaries[0][0] if scored_secondaries else 0
        selected = scored_secondaries[:1]
    if not selected:
        return None

    candidate = score_build_candidate(cls_name, cls_info, ascendancy, primary, max_gear_score)
    secondary_skills = [item[2] for item in selected]
    secondary_components = [compute_skill_components(skill, max_gear_score) for skill in secondary_skills]
    candidate["components"] = merge_secondary_components(candidate["components"], secondary_components)

    total_pair_score = sum(item[1] for item in selected)
    package_bonus = {
        "clear": min(8, total_pair_score / 8),
        "screenwide_aoe": min(10, total_pair_score / 10),
        "boss": min(8, total_pair_score / 7),
        "defense": min(5, total_pair_score / 15),
        "mobility": min(4, total_pair_score / 18),
    }
    package_analysis = mechanic_package_analysis(primary, secondary_skills)
    for key, value in package_analysis["bonuses"].items():
        package_bonus[key] = package_bonus.get(key, 0) + value
    candidate["components"] = apply_component_bonus(candidate["components"], package_bonus)
    uncapped_score = weighted_build_score(candidate["components"])
    # Multi-skill packages are hypotheses until validated by a real guide or
    # play data. Keep the raw synergy signal, but discount the final rank.
    candidate["uncertainty_adjusted_from"] = uncapped_score
    candidate["build_score"] = round(clamp(uncapped_score * package_analysis["confidence_multiplier"]), 2)
    candidate["farming_efficiency"] = round(clamp(
        candidate["components"]["clear"] * 0.35
        + candidate["components"]["screenwide_aoe"] * 0.30
        + candidate["components"]["mobility"] * 0.20
        + candidate["components"]["economy"] * 0.15
    ), 1)
    candidate["category_scores"] = category_scores(candidate["components"])
    candidate["category_scores"]["overall"] = candidate["build_score"]
    candidate["archetype"] = generated_package_name(primary, secondary_skills, ascendancy)
    candidate["secondary_skills"] = [skill["name"] for skill in secondary_skills]
    candidate["secondary_skill_ids"] = [skill["id"] for skill in secondary_skills]
    candidate["secondary_level_requirements"] = [
        skill.get("availability_level", skill.get("level_requirement", 0))
        for skill in secondary_skills
    ]
    candidate["support_coverage"] = support_coverage([primary] + secondary_skills)
    candidate["style"] = "generated multi-skill package"
    candidate["source_type"] = "data_discovered"
    candidate["evidence_basis"] = (
        "Automatically assembled from raw skill stats, shared tags, class legality, and ascendancy synergy."
    )
    candidate["synergy_score"] = round(total_pair_score, 1)
    candidate["pair_selection_score"] = round(best_score, 1)
    if package_analysis["patterns"]:
        candidate["detected_pattern"] = "+".join(package_analysis["patterns"])

    synergy_reasons = []
    for _, _, _, reasons in selected:
        for reason in reasons:
            if reason not in synergy_reasons:
                synergy_reasons.append(reason)
    synergy_reasons = package_analysis["reasons"] + synergy_reasons
    candidate["reasons"] = (build_reason_text(primary, candidate["components"], ascendancy) + synergy_reasons)[:6]
    return candidate


def apply_component_bonus(components: dict, bonuses: dict) -> dict:
    result = dict(components)
    for key, value in bonuses.items():
        if key in result:
            result[key] = round(clamp(result[key] + value), 1)
    return result


def merge_secondary_components(primary_components: dict, secondary_components: list[dict]) -> dict:
    merged = dict(primary_components)
    for secondary in secondary_components:
        for key in ["damage", "clear", "screenwide_aoe", "boss", "defense", "mobility", "economy"]:
            merged[key] = round(clamp(max(merged[key], merged[key] * 0.82 + secondary[key] * 0.28)), 1)
    return merged


def score_curated_archetype(archetype: dict, skill_by_id: dict, max_gear_score: float):
    primary = skill_by_id.get(archetype["primary_skill_id"])
    if not primary:
        return None
    cls_name = archetype["class"]
    cls_info = CLASS_MAP[cls_name]
    ascendancy = archetype["ascendancy"]
    candidate = score_build_candidate(cls_name, cls_info, ascendancy, primary, max_gear_score)

    secondaries = [skill_by_id[sid] for sid in archetype.get("secondary_skill_ids", []) if sid in skill_by_id]
    secondary_components = [compute_skill_components(skill, max_gear_score) for skill in secondaries]
    candidate["components"] = merge_secondary_components(candidate["components"], secondary_components)
    candidate["components"] = apply_component_bonus(candidate["components"], archetype.get("bonuses", {}))
    candidate["build_score"] = weighted_build_score(candidate["components"])
    candidate["farming_efficiency"] = round(clamp(
        candidate["components"]["clear"] * 0.35
        + candidate["components"]["screenwide_aoe"] * 0.30
        + candidate["components"]["mobility"] * 0.20
        + candidate["components"]["economy"] * 0.15
    ), 1)
    candidate["category_scores"] = category_scores(candidate["components"])
    candidate["category_scores"]["overall"] = candidate["build_score"]
    candidate["archetype"] = archetype["name"]
    candidate["style"] = archetype["style"]
    candidate["curated"] = True
    candidate["source_type"] = "community_seeded"
    candidate["source_rank"] = None
    candidate["evidence_basis"] = (
        "Seeded from a community build guide, then scored against the same raw RePoE-derived metrics."
    )
    candidate["source_label"] = archetype.get("source_label")
    candidate["source_url"] = archetype.get("source_url")
    candidate["community_claim"] = archetype.get("community_claim")
    candidate["model_gap"] = archetype.get("model_gap")
    candidate["secondary_skills"] = [s["name"] for s in secondaries]
    candidate["secondary_skill_ids"] = [s["id"] for s in secondaries]
    candidate["secondary_level_requirements"] = [
        s.get("availability_level", s.get("level_requirement", 0))
        for s in secondaries
    ]
    candidate["support_coverage"] = support_coverage([primary] + secondaries)
    candidate["reasons"] = build_reason_text(primary, candidate["components"], ascendancy)
    candidate["cautions"] = build_cautions(primary)
    return candidate


def build_skill_id_set(build: dict) -> set[str]:
    ids = {build.get("primary_skill_id")}
    ids.update(build.get("secondary_skill_ids") or [])
    return {sid for sid in ids if sid}


def raw_alignment_score(community_build: dict, raw_build: dict) -> tuple[float, dict]:
    target = build_skill_id_set(community_build)
    found = build_skill_id_set(raw_build)
    overlap = len(target & found)
    union = len(target | found) or 1
    jaccard = overlap / union
    score = jaccard * 100
    if community_build["class"] == raw_build["class"]:
        score += 8
    if community_build["ascendancy"] == raw_build["ascendancy"]:
        score += 12
    if community_build["primary_skill_id"] == raw_build["primary_skill_id"]:
        score += 20
    exact = (
        community_build["class"] == raw_build["class"]
        and community_build["ascendancy"] == raw_build["ascendancy"]
        and target == found
    )
    contains_target = target <= found
    return score, {
        "skill_overlap": overlap,
        "target_skill_count": len(target),
        "raw_skill_count": len(found),
        "jaccard": round(jaccard, 3),
        "contains_target_package": contains_target,
        "exact_skill_package": target == found,
        "exact_class_ascendancy_package": exact,
    }


def attach_raw_counterparts(ranked: list[dict]) -> list[dict]:
    raw_builds = [b for b in ranked if b.get("source_type") == "data_discovered"]
    alignments = []
    for community in [b for b in ranked if b.get("source_type") == "community_seeded"]:
        best = None
        best_score = -1
        best_details = {}
        for raw in raw_builds:
            score, details = raw_alignment_score(community, raw)
            if score > best_score:
                best = raw
                best_score = score
                best_details = details
        if best:
            community["raw_counterpart"] = {
                "archetype": best["archetype"],
                "overall_rank": best["rank"],
                "data_rank": best["source_rank"],
                "build_score": best["build_score"],
                **best_details,
            }
            best.setdefault("community_validations", []).append({
                "community_archetype": community["archetype"],
                "community_source": community.get("source_label"),
                **best_details,
            })
            alignments.append({
                "community_archetype": community["archetype"],
                "community_source": community.get("source_label"),
                "raw_archetype": best["archetype"],
                "raw_overall_rank": best["rank"],
                "raw_data_rank": best["source_rank"],
                "raw_build_score": best["build_score"],
                **best_details,
            })
    return alignments


def build_category_rankings(builds: list[dict]) -> dict:
    labels = {
        "overall": "Overall Farmer",
        "screenwide_clear": "Big AoE / Screenwide Clear",
        "smooth_mapping": "Smooth Divine Mapper",
        "bossing": "Boss Killer",
        "league_start": "League Starter / Low Cost",
        "tanky_mapper": "Tanky Mapper",
    }
    rankings = {}
    for key, label in labels.items():
        ranked = sorted(
            builds,
            key=lambda b: b.get("category_scores", {}).get(key, b.get("build_score", 0)),
            reverse=True,
        )
        rankings[key] = {
            "label": label,
            "builds": [
                {
                    "rank": i,
                    "overall_rank": build.get("rank"),
                    "archetype": build["archetype"],
                    "class": build["class"],
                    "ascendancy": build["ascendancy"],
                    "score": build.get("category_scores", {}).get(key, build.get("build_score", 0)),
                    "build_score": build.get("build_score"),
                    "confidence": build.get("confidence", {}),
                    "primary_skill": build.get("primary_skill"),
                    "secondary_skills": build.get("secondary_skills", []),
                    "components": build.get("components", {}),
                    "detected_pattern": build.get("detected_pattern"),
                }
                for i, build in enumerate(ranked[:8], 1)
            ],
        }
    return rankings


def build_start_recommendations(builds: list[dict]) -> list[dict]:
    ranked = sorted(
        builds,
        key=lambda b: b.get("confidence", {}).get("start_now_score", 0),
        reverse=True,
    )
    return [
        {
            "rank": i,
            "overall_rank": build.get("rank"),
            "source_rank": build.get("source_rank"),
            "archetype": build["archetype"],
            "class": build["class"],
            "ascendancy": build["ascendancy"],
            "source_type": build.get("source_type"),
            "source_label": build.get("source_label"),
            "source_url": build.get("source_url"),
            "build_score": build.get("build_score"),
            "farming_efficiency": build.get("farming_efficiency"),
            "confidence": build.get("confidence", {}),
            "components": build.get("components", {}),
            "primary_skill": build.get("primary_skill"),
            "secondary_skills": build.get("secondary_skills", []),
            "reasons": build.get("reasons", []),
            "cautions": build.get("cautions", []),
        }
        for i, build in enumerate(ranked[:8], 1)
    ]


def evaluate_builds(skills: list[dict]) -> list[dict]:
    max_gear_score = max((s["gear_adjusted_score"] for s in skills), default=1.0)
    candidates = []
    skill_by_id = {s["id"]: s for s in skills}

    for cls_name, cls_info in CLASS_MAP.items():
        eligible_skills = [
            skill for skill in skills
            if is_primary_build_skill(skill) and is_legal_for_class(skill, cls_info)
        ]
        secondary_pool = [
            skill for skill in skills
            if is_secondary_build_skill(skill) and is_usable_secondary_for_class(skill, cls_info)
        ]
        for ascendancy in cls_info["ascendancies"]:
            for skill in eligible_skills:
                candidates.append(score_build_candidate(cls_name, cls_info, ascendancy, skill, max_gear_score))
                synergy_candidate = score_synergy_package(
                    cls_name,
                    cls_info,
                    ascendancy,
                    skill,
                    secondary_pool,
                    max_gear_score,
                )
                if synergy_candidate:
                    candidates.append(synergy_candidate)

    curated = [
        c for c in (
            score_curated_archetype(archetype, skill_by_id, max_gear_score)
            for archetype in CURATED_ARCHETYPES
        )
        if c
    ]
    candidates.extend(curated)

    # Keep the strongest instance of each exact class/ascendancy/archetype tuple.
    unique = {}
    for candidate in candidates:
        key = (candidate["class"], candidate["ascendancy"], candidate["archetype"])
        if key not in unique or candidate["build_score"] > unique[key]["build_score"]:
            unique[key] = candidate

    ranked = sorted(unique.values(), key=lambda c: c["build_score"], reverse=True)
    for i, candidate in enumerate(ranked, 1):
        candidate["rank"] = i

    for source_type in ["data_discovered", "community_seeded"]:
        filtered = [c for c in ranked if c.get("source_type") == source_type]
        for i, candidate in enumerate(filtered, 1):
            candidate["source_rank"] = i

    return ranked


def best_build_by_class(build_rankings: list[dict]) -> list[dict]:
    best = {}
    for build in build_rankings:
        if build["class"] not in best:
            best[build["class"]] = {
                "rank": 0,
                "class": build["class"],
                "ascendancies": CLASS_MAP[build["class"]]["ascendancies"],
                "primary_weapon": CLASS_MAP[build["class"]]["primary_weapon"],
                "best_skill": build["primary_skill"],
                "best_ascendancy": build["ascendancy"],
                "best_archetype": build["archetype"],
                "league_starter_score": build["build_score"],
                "damage_score": build["components"]["damage"],
                "gear_adjusted_score": build["farming_efficiency"],
                "top_5_skills": [],
            }

    for cls_name, cls in best.items():
        cls_builds = [b for b in build_rankings if b["class"] == cls_name][:5]
        cls["top_5_skills"] = [
            {
                "name": b["archetype"],
                "score": b["build_score"],
                "type": "build",
            }
            for b in cls_builds
        ]

    ranked = sorted(best.values(), key=lambda c: c["league_starter_score"], reverse=True)
    for i, cls in enumerate(ranked, 1):
        cls["rank"] = i
    return ranked


def combined_build_tags(build: dict, skill_by_id: dict) -> set[str]:
    tags = set(build.get("tags", []))
    for skill_id in [build.get("primary_skill_id")] + (build.get("secondary_skill_ids") or []):
        skill = skill_by_id.get(skill_id)
        if skill:
            tags.update(skill_tag_set(skill))
    return {t.lower() for t in tags}


PASSIVE_TAG_TOKENS = {
    "area": ["area of effect", "area damage", "presence area", "aoe"],
    "projectile": ["projectile", "arrow", "bolt"],
    "duration": ["duration", "persistent", "reapply", "ground"],
    "lightning": ["lightning", "shock", "electrocute", "instilling lightning"],
    "fire": ["fire", "ignite", "burning"],
    "cold": ["cold", "freeze", "frozen", "chill"],
    "chaos": ["chaos", "wither"],
    "poison": ["poison"],
    "physical": ["physical", "bleed", "stun", "armour break"],
    "attack": ["attack", "accuracy", "weapon damage", "martial"],
    "spell": ["spell", "cast speed", "gem level"],
    "crit": ["critical", "crit"],
    "bow": ["bow", "arrow"],
    "crossbow": ["crossbow", "ammunition", "ammo", "reload", "bolt"],
    "spear": ["spear", "lance"],
    "staff": ["staff", "quarterstaff"],
    "mace": ["mace", "slam", "two handed melee", "warcry"],
    "minion": ["minion", "companion"],
    "defense": ["life", "energy shield", "evasion", "armour", "resistance", "ailment threshold", "block", "ward"],
    "mobility": ["movement speed", "action speed", "attack and cast speed", "attack speed", "cast speed"],
    "economy": ["flask", "mana", "cost efficiency", "reservation"],
}


PASSIVE_TAG_WEIGHTS = {
    "area": 14,
    "projectile": 14,
    "duration": 9,
    "lightning": 11,
    "fire": 11,
    "cold": 11,
    "chaos": 11,
    "poison": 12,
    "physical": 10,
    "bow": 13,
    "crossbow": 13,
    "spear": 13,
    "staff": 13,
    "mace": 13,
    "crit": 7,
    "attack": 6,
    "spell": 6,
    "minion": 10,
    "defense": 4,
    "mobility": 3,
    "economy": 3,
}


SPECIFIC_PASSIVE_TAGS = {
    "area", "projectile", "duration", "lightning", "fire", "cold", "chaos",
    "poison", "physical", "bow", "crossbow", "spear", "staff", "mace", "minion",
}


CRAFT_TO_PASSIVE_TAG = {
    "Bow": "bow",
    "Crossbow": "crossbow",
    "Spear": "spear",
    "Quarterstaff": "staff",
    "Staff": "staff",
    "Mace": "mace",
    "Axe": "mace",
    "Elemental": "spell",
    "Occult": "spell",
    "Primal": "spell",
}


def passive_stat_summary(stats: dict, limit: int = 3) -> list[str]:
    summary = []
    for stat, value in list((stats or {}).items())[:limit]:
        label = stat.replace("_", " ").replace("+ %", "+%").replace("- %", "-%")
        summary.append(f"{label}: {value}")
    return summary


def passive_node_text(passive: dict) -> str:
    stats = passive.get("stats") or {}
    bits = [
        passive.get("name", ""),
        passive.get("flavour_text", ""),
        " ".join(passive.get("reminder_text") or []),
        " ".join(stats.keys()),
        " ".join(str(v) for v in stats.values()),
    ]
    return " ".join(bits).replace("_", " ").lower()


def passive_token_matches(text: str, token: str) -> bool:
    if " " in token:
        return token in text
    return f" {token} " in f" {text} "


def build_passive_index(passive_tree: dict) -> list[dict]:
    """Extract searchable notables/keystones from RePoE passive-tree data."""
    passives = (passive_tree or {}).get("passives") or {}
    index = []
    for passive in passives.values():
        if not isinstance(passive, dict):
            continue
        name = passive.get("name") or ""
        if not name or name.isupper():
            continue
        if passive.get("is_atlas_root") or passive.get("is_icon_only") or passive.get("is_jewel_socket"):
            continue
        if not (passive.get("is_notable") or passive.get("is_keystone")):
            continue

        text = passive_node_text(passive)
        matched_tags = {
            tag
            for tag, tokens in PASSIVE_TAG_TOKENS.items()
            if any(passive_token_matches(text, token) for token in tokens)
        }
        if not matched_tags:
            continue
        index.append({
            "name": name,
            "type": "keystone" if passive.get("is_keystone") else "notable",
            "tags": sorted(matched_tags),
            "self_condition": any(token in text for token in ["self poison", "self bleed", "on self", "while ignited", "while frozen"]),
            "stats": passive_stat_summary(passive.get("stats") or {}),
        })
    return index


def desired_passive_tags(build: dict, skill_by_id: dict) -> set[str]:
    tags = combined_build_tags(build, skill_by_id)
    desired = set()
    for tag in [
        "area", "projectile", "duration", "lightning", "fire", "cold", "chaos",
        "poison", "physical", "attack", "spell", "crit", "minion",
    ]:
        if tag in tags:
            desired.add(tag)

    for craft in build.get("crafting_types") or []:
        passive_tag = CRAFT_TO_PASSIVE_TAG.get(craft)
        if passive_tag:
            desired.add(passive_tag)

    pattern = build.get("detected_pattern") or ""
    if "plant_storm" in pattern:
        desired.update({"area", "duration", "lightning", "poison"})
    if "projectile_chain" in pattern:
        desired.update({"projectile", "crit"})
    if "ignite_detonation" in pattern:
        desired.update({"fire", "area"})
    if "wind_twister" in pattern:
        desired.update({"area", "duration", "mobility"})
    if "crossbow_ammunition" in pattern:
        desired.update({"crossbow", "projectile", "economy"})

    components = build.get("components", {})
    if components.get("screenwide_aoe", 0) >= 80:
        desired.update({"area", "duration"})
    if components.get("defense", 0) >= 75:
        desired.add("defense")
    if components.get("mobility", 0) >= 70:
        desired.add("mobility")
    if components.get("economy", 0) >= 70:
        desired.add("economy")

    return desired or {"attack", "spell", "defense"}


def passive_tree_targets(build: dict, skill_by_id: dict, passive_index: list[dict], limit: int = 8) -> list[dict]:
    if not passive_index:
        return []
    desired = desired_passive_tags(build, skill_by_id)
    ranked = []
    for node in passive_index:
        node_tags = set(node["tags"])
        matched = sorted(node_tags & desired)
        if not matched:
            continue
        if not (node_tags & desired & SPECIFIC_PASSIVE_TAGS) and len(matched) < 3:
            continue
        score = sum(PASSIVE_TAG_WEIGHTS.get(tag, 5) for tag in matched)
        if node["type"] == "notable":
            score += 2
        if "defense" in matched and len(matched) == 1:
            score -= 3
        if node.get("self_condition"):
            score -= 8
        if node["name"].lower() in {"small passive", "passive"}:
            continue
        ranked.append((score, len(node_tags), node["name"], {
            "name": node["name"],
            "type": node["type"],
            "matched_tags": matched,
            "stats": node["stats"],
        }))

    ranked.sort(key=lambda item: (item[0], -item[1], item[2]), reverse=True)
    chosen = []
    seen = set()
    for _, _, _, node in ranked:
        if node["name"] in seen:
            continue
        seen.add(node["name"])
        chosen.append(node)
        if len(chosen) >= limit:
            break
    return chosen


def guide_support_fallback(skill: dict) -> list[str]:
    tags = {t.lower() for t in skill.get("tags", [])}
    supports = []
    if "area" in tags:
        supports.append("Magnified Effect / area support")
    if "projectile" in tags:
        supports.append("Scattershot / projectile support")
    if "duration" in tags or "sustained" in tags:
        supports.append("Persistence / duration support")
    if "attack" in tags:
        supports.append("Martial Tempo / attack speed support")
    if "spell" in tags:
        supports.append("Arcane Tempo / cast speed support")
    if "cold" in tags:
        supports.append("Cold Exposure / cold support")
    if "lightning" in tags:
        supports.append("Lightning Infusion / shock support")
    if "fire" in tags:
        supports.append("Fire Infusion / ignite support")
    if not supports:
        supports.append("highest matching damage support")
    return supports[:5]


def guide_skill_setups(build: dict, skill_by_id: dict) -> list[dict]:
    setups = []
    skill_ids = [build.get("primary_skill_id")] + (build.get("secondary_skill_ids") or [])
    labels = ["Main skill"] + ["Support engine"] * max(0, len(skill_ids) - 1)
    for label, skill_id in zip(labels, skill_ids):
        skill = skill_by_id.get(skill_id)
        if not skill:
            continue
        supports = skill.get("recommended_supports") or guide_support_fallback(skill)
        setups.append({
            "role": label,
            "skill": skill["name"],
            "supports": supports[:5],
            "why": build_reason_text(skill, compute_skill_components(skill, 1), build.get("ascendancy", ""))[:3],
        })
    return setups


def passive_tree_plan(build: dict, skill_by_id: dict, passive_index: list[dict] = None) -> dict:
    tags = combined_build_tags(build, skill_by_id)
    family = ", ".join(build.get("crafting_types") or ["matching weapon"])
    target_notables = passive_tree_targets(build, skill_by_id, passive_index or [])
    offensive = []
    if "projectile" in tags:
        offensive.append("projectile damage, projectile speed, extra projectiles or chain")
    if "area" in tags:
        offensive.append("area damage and increased area of effect")
    if "duration" in tags or "sustained" in tags:
        offensive.append("skill duration and persistent damage")
    if "attack" in tags:
        offensive.append(f"{family} attack damage, attack speed, accuracy, and crit")
    if "spell" in tags:
        offensive.append("spell damage, cast speed, gem levels, and crit")
    if "cold" in tags:
        offensive.append("freeze buildup, cold damage, and exposure")
    if "lightning" in tags:
        offensive.append("shock chance, shock magnitude, and lightning penetration")
    if "fire" in tags or "ignite" in tags:
        offensive.append("fire damage, ignite chance, and exposure")
    if not offensive:
        offensive.append("damage nodes matching the main skill tags")

    return {
        "early": [
            "Take efficient damage nodes for the main skill family first.",
            "Add life/defence and resist wheels whenever damage feels ahead of survivability.",
            "Path toward movement speed or action speed if mapping feels sluggish.",
        ],
        "midgame": offensive[:4] + [
            "Add ailment or crowd-control nodes that match the build pattern.",
            "Pick jewel sockets only when you have jewels with relevant damage plus life/defence.",
        ],
        "endgame": [
            "Scale the strongest pattern shown by the model: " + (build.get("detected_pattern") or "primary skill scaling") + ".",
            "Round out capped resistances, ailment mitigation, and recovery before pushing damage.",
            "Prefer broad multipliers that help both the main skill and secondary engine.",
        ],
        "target_notables": target_notables,
        "note": (
            "Passive targets are real notable/keystone names from RePoE tree data; route/pathing is still a priority plan, not an exported tree URL."
            if target_notables
            else "This is a data-derived passive priority plan, not an exported passive-tree URL."
        ),
    }


def gear_plan(build: dict, skill_by_id: dict) -> dict:
    tags = combined_build_tags(build, skill_by_id)
    weapon = CLASS_MAP[build["class"]]["primary_weapon"]
    weapon_stats = []
    if "attack" in tags:
        weapon_stats.extend(["highest possible weapon DPS", "attack speed", "crit chance", "accuracy"])
    if "spell" in tags:
        weapon_stats.extend(["+levels to matching spell skills", "spell damage", "cast speed", "crit chance"])
    if "projectile" in tags:
        weapon_stats.append("projectile speed or extra projectiles where available")
    if "area" in tags:
        weapon_stats.append("area of effect or area damage")
    if "ammunition" in tags:
        weapon_stats.extend(["reload speed", "extra bolts/rounds where available"])

    jewelry = ["life", "resistances", "attributes needed for gems"]
    if "mana_scaling" in tags or any(skill_by_id.get(sid, {}).get("mana_cost", 0) > 500 for sid in [build.get("primary_skill_id")] + (build.get("secondary_skill_ids") or [])):
        jewelry.extend(["maximum mana", "mana regeneration", "reduced skill cost"])
    if "cold" in tags:
        jewelry.append("cold damage / freeze buildup")
    if "lightning" in tags:
        jewelry.append("lightning damage / shock magnitude")
    if "fire" in tags:
        jewelry.append("fire damage / ignite chance")

    return {
        "weapon": [f"use a strong {weapon} base"] + weapon_stats[:6],
        "armour": ["life or energy shield", "capped elemental resistances", "movement speed on boots", "ailment mitigation"],
        "jewelry": jewelry[:8],
        "jewels_charms": ["damage for the detected pattern", "life/defence", "recovery or ailment avoidance"],
    }


def playstyle_plan(build: dict) -> list[str]:
    skills = [build.get("primary_skill")] + (build.get("secondary_skills") or [])
    steps = []
    if len(skills) >= 2:
        steps.append(f"Open packs with {skills[0]}, then maintain {', '.join(skills[1:])} as the damage engine.")
    else:
        steps.append(f"Use {skills[0]} as the main clear and single-target skill.")
    if "reload/ammunition rhythm" in build.get("cautions", []):
        steps.append("Keep reload windows short; avoid standing still between ammunition cycles.")
    if "conditional setup required" in build.get("cautions", []):
        steps.append("Do not judge damage from the first hit only; the setup needs its condition/payoff active.")
    if build.get("components", {}).get("screenwide_aoe", 0) >= 80:
        steps.append("Lean into dense maps because the build gains value from overlapping area coverage.")
    else:
        steps.append("Use positioning and pack density to let projectile/chain mechanics carry clear.")
    return steps


def build_guide(build: dict, skill_by_id: dict, passive_index: list[dict] = None, category_label: str = None) -> dict:
    return {
        "archetype": build["archetype"],
        "category": category_label or "Raw data build",
        "class": build["class"],
        "ascendancy": build["ascendancy"],
        "score": build["build_score"],
        "screenwide_aoe": build["components"].get("screenwide_aoe"),
        "confidence": build.get("confidence", {}),
        "skills": guide_skill_setups(build, skill_by_id),
        "passive_tree": passive_tree_plan(build, skill_by_id, passive_index),
        "gear": gear_plan(build, skill_by_id),
        "playstyle": playstyle_plan(build),
        "cautions": build.get("cautions", []),
    }


def generate_build_guides(category_rankings: dict, builds: list[dict], skill_by_id: dict, passive_index: list[dict] = None) -> list[dict]:
    guides = []
    seen = set()
    build_lookup = {build["archetype"]: build for build in builds}
    for category_key in ["overall", "screenwide_clear", "smooth_mapping", "bossing", "league_start"]:
        category = category_rankings.get(category_key, {})
        label = category.get("label", category_key)
        for summary in category.get("builds", [])[:3]:
            key = summary["archetype"]
            if key in seen:
                continue
            seen.add(key)
            full = build_lookup.get(key)
            if full:
                guides.append(build_guide(full, skill_by_id, passive_index, label))
    return guides


# ── Analysis ──────────────────────────────────────────────────────────────────

def analyze(data: dict) -> dict:
    print("\n[2/2] Analyzing skills...")

    all_skills: list[dict] = []
    gem_index = build_gem_index(data.get("skill_gems", {}))
    support_index = build_support_index(data.get("skill_gems", {}))
    passive_index = build_passive_index(data.get("passive_tree", {}))

    for pool_key, pool_label in [
        ("skills_dex", "dex"),
        ("skills_int", "int"),
        ("skills_str", "str"),
    ]:
        pool = data[pool_key]
        for name, skill in pool.items():
            gem_meta = gem_index.get(name)
            if not (is_damage_skill(name, skill, gem_meta) or is_synergy_support_skill(name, skill, gem_meta)):
                continue
            scored = score_skill(name, skill, gem_meta)
            if scored is None:
                continue
            features = collect_features(skill, gem_meta)
            # Prefer real gem display names over internal skill ids.
            display_name = (
                (gem_meta or {}).get("display_name")
                or skill.get("baseTypeName")
                or name.replace("Player", "").replace("_", " ")
            )
            all_skills.append({
                "id": name,
                "name": display_name,
                "pool": pool_label,
                "gem_id": (gem_meta or {}).get("gem_id"),
                "recommended_supports": resolve_supports(gem_meta, support_index),
                "crafting_types": features["crafting_types"],
                "tags": features["tags"],
                "features": features,
                **scored,
            })

    # ── Global skill ranking ──────────────────────────────────────────────
    ranked_skills = sorted(all_skills, key=lambda s: s["league_starter_score"], reverse=True)

    # ── Per-class raw skill ranking (kept for debugging the model) ─────────
    raw_class_rankings = []
    for cls_name, cls_info in CLASS_MAP.items():
        eligible_pools = cls_info["skill_types"]
        cls_skills = [
            s for s in ranked_skills
            if s["pool"] in eligible_pools and is_legal_for_class(s, cls_info)
        ]
        if not cls_skills:
            continue
        best = cls_skills[0]
        top5 = cls_skills[:5]
        raw_class_rankings.append({
            "class": cls_name,
            "ascendancies": cls_info["ascendancies"],
            "primary_weapon": cls_info["primary_weapon"],
            "best_skill": best["name"],
            "best_skill_id": best["id"],
            "league_starter_score": best["league_starter_score"],
            "damage_score": best["damage_score"],
            "gear_adjusted_score": best["gear_adjusted_score"],
            "top_5_skills": [
                {"name": s["name"], "score": s["league_starter_score"], "type": s["skill_type"]}
                for s in top5
            ],
        })

    raw_class_rankings.sort(key=lambda c: c["league_starter_score"], reverse=True)

    # Add rank numbers
    for i, cls in enumerate(raw_class_rankings, 1):
        cls["rank"] = i

    build_rankings = evaluate_builds(all_skills)
    community_alignment = attach_raw_counterparts(build_rankings)
    for build in build_rankings:
        apply_confidence(build)
    data_build_rankings = [b for b in build_rankings if b.get("source_type") == "data_discovered"]
    category_rankings = build_category_rankings(data_build_rankings)
    start_recommendations = build_start_recommendations(build_rankings)
    skill_by_id = {s["id"]: s for s in all_skills}
    guides = generate_build_guides(category_rankings, data_build_rankings, skill_by_id, passive_index)
    class_rankings = best_build_by_class(data_build_rankings)

    return {
        "meta": {
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "game_version": "4.5.0.2.2",
            "patch_label": "POE2 0.5 — Return of the Ancients",
            "data_source": "repoe-fork.github.io/pob-data/poe2",
            "scoring_method": (
                "Attack: baseMultiplier × speedFactor × critFactor | "
                "Spell: (8/castTime) × critFactor | "
                "Final: raw × gearPenalty × accessScore"
            ),
            "total_skills_analyzed": len(all_skills),
            "total_builds_evaluated": len(build_rankings),
            "data_discovered_builds": len([b for b in build_rankings if b.get("source_type") == "data_discovered"]),
            "community_seeded_builds": len([b for b in build_rankings if b.get("source_type") == "community_seeded"]),
            "passive_tree_nodes_indexed": len(passive_index),
        },
        "class_rankings": class_rankings,
        "raw_class_rankings": raw_class_rankings,
        "build_rankings": build_rankings[:100],
        "data_discovered_builds": data_build_rankings[:100],
        "category_rankings": category_rankings,
        "start_recommendations": start_recommendations,
        "build_guides": guides[:8],
        "community_builds": [b for b in build_rankings if b.get("curated")],
        "community_alignment": community_alignment,
        "top_50_skills": ranked_skills[:50],
    }


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    force_refresh = "--refresh" in sys.argv

    if force_refresh:
        print("⟳  Refresh mode: re-downloading all data from web.")
    else:
        cached = [k for k in DATA_SOURCES if (DATA_DIR / f"{k}.json").exists()]
        if cached:
            print(f"Using cached data for: {', '.join(cached)}")
            print("Run with --refresh to re-download.")

    raw = load_all_data(force_refresh)
    result = analyze(raw)

    with open(OUTPUT_FILE, "w") as f:
        json.dump(result, f, indent=2)

    print(f"\n✓ Results written to: {OUTPUT_FILE}")
    print(f"  Skills analyzed : {result['meta']['total_skills_analyzed']}")
    print(f"\n{'─'*55}")
    print(f"  {'Rank':<5} {'Class':<14} {'Best Build':<34} {'Score'}")
    print(f"{'─'*55}")
    for cls in result["class_rankings"]:
        print(f"  #{cls['rank']:<4} {cls['class']:<14} {cls['best_archetype']:<34} {cls['league_starter_score']:.3f}")
    print(f"{'─'*55}")
    print("\nFull breakdown saved to poe2_rankings.json")


if __name__ == "__main__":
    main()
