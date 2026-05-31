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
}

# POE2 0.5 — class → primary skill pool + ascendancies
CLASS_MAP = {
    "Ranger": {
        "skill_types": ["dex"],
        "ascendancies": ["Deadeye", "Pathfinder", "Amazon"],
        "primary_weapon": "bow",
    },
    "Mercenary": {
        "skill_types": ["dex", "int"],
        "ascendancies": ["Tactician", "Witchhunter", "Gemling Legionnaire"],
        "primary_weapon": "crossbow",
    },
    "Huntress": {
        "skill_types": ["dex"],
        "ascendancies": ["Spirit Walker", "Amazon", "Ritualist"],
        "primary_weapon": "spear",
    },
    "Monk": {
        "skill_types": ["dex", "int"],
        "ascendancies": ["Martial Artist", "Invoker", "Acolyte of Chayula"],
        "primary_weapon": "quarterstaff",
    },
    "Sorceress": {
        "skill_types": ["int"],
        "ascendancies": ["Stormweaver", "Chronomancer", "Archmage"],
        "primary_weapon": "wand/staff",
    },
    "Witch": {
        "skill_types": ["int"],
        "ascendancies": ["Infernalist", "Blood Mage", "Lich"],
        "primary_weapon": "wand/staff",
    },
    "Druid": {
        "skill_types": ["int", "str"],
        "ascendancies": ["Oracle", "Shaman", "Disciple of Varashta"],
        "primary_weapon": "staff",
    },
    "Warrior": {
        "skill_types": ["str"],
        "ascendancies": ["Titan", "Warbringer", "Smith of Kitava"],
        "primary_weapon": "mace",
    },
    "Marauder": {
        "skill_types": ["str"],
        "ascendancies": ["Titan", "Warbringer", "Chieftain"],
        "primary_weapon": "axe/mace",
    },
}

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

def is_damage_skill(name: str, skill: dict) -> bool:
    """Filter out non-damage skills, hidden/internal, and triggered effects."""
    # Exclude hidden internal skills (triggered effects, sub-skills)
    if skill.get("hidden", False):
        return False
    # Must have a display name (no baseTypeName = internal skill)
    if not skill.get("baseTypeName") and not skill.get("description"):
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


def score_skill(name: str, skill: dict):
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

    base_mult = last.get("baseMultiplier", 0.0)
    crit_chance = last.get("critChance", 5.0)
    atk_speed_mod = last.get("attackSpeedMultiplier", 0)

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

    if base_mult > 0:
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
        "damage_score": damage_score,
        "gear_adjusted_score": gear_adj,
        "league_starter_score": starter_score,
        "description": (skill.get("description") or "")[:120],
    }


# ── Analysis ──────────────────────────────────────────────────────────────────

def analyze(data: dict) -> dict:
    print("\n[2/2] Analyzing skills...")

    all_skills: list[dict] = []

    for pool_key, pool_label in [
        ("skills_dex", "dex"),
        ("skills_int", "int"),
        ("skills_str", "str"),
    ]:
        pool = data[pool_key]
        for name, skill in pool.items():
            if not is_damage_skill(name, skill):
                continue
            scored = score_skill(name, skill)
            if scored is None:
                continue
            # Clean up internal Player suffix
            display_name = skill.get("baseTypeName") or name.replace("Player", "").replace("_", " ")
            all_skills.append({
                "id": name,
                "name": display_name,
                "pool": pool_label,
                **scored,
            })

    # ── Global skill ranking ──────────────────────────────────────────────
    ranked_skills = sorted(all_skills, key=lambda s: s["league_starter_score"], reverse=True)

    # ── Per-class best skill ──────────────────────────────────────────────
    class_rankings = []
    for cls_name, cls_info in CLASS_MAP.items():
        eligible_pools = cls_info["skill_types"]
        cls_skills = [s for s in ranked_skills if s["pool"] in eligible_pools]
        if not cls_skills:
            continue
        best = cls_skills[0]
        top5 = cls_skills[:5]
        class_rankings.append({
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

    class_rankings.sort(key=lambda c: c["league_starter_score"], reverse=True)

    # Add rank numbers
    for i, cls in enumerate(class_rankings, 1):
        cls["rank"] = i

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
        },
        "class_rankings": class_rankings,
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
    print(f"  {'Rank':<5} {'Class':<14} {'Best Skill':<28} {'Score'}")
    print(f"{'─'*55}")
    for cls in result["class_rankings"]:
        print(f"  #{cls['rank']:<4} {cls['class']:<14} {cls['best_skill']:<28} {cls['league_starter_score']:.3f}")
    print(f"{'─'*55}")
    print("\nFull breakdown saved to poe2_rankings.json")


if __name__ == "__main__":
    main()
