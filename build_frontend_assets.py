#!/usr/bin/env python3
"""
Generate frontend asset manifests for item and skill imagery.

Prerequisite:
  curl -L --max-time 20 https://repoe-fork.github.io/poe2/base_items.min.json -o /tmp/poe2_base_items.min.json

Usage:
  python3 build_frontend_assets.py
"""

from __future__ import annotations

import json
from pathlib import Path

from evaluate_pob_build import build_gem_indexes, build_passive_index, decode_passives, decode_skills, load_json


ROOT = Path(__file__).parent
CURRENT_BUILD = Path("/Users/F5234980/Downloads/Entangle Oracle Lv65.build")
BASE_ITEMS_JSON = Path("/tmp/poe2_base_items.min.json")
SKILL_GEMS_JSON = ROOT / "data" / "skill_gems.json"
PASSIVE_TREE_JSON = ROOT / "data" / "passive_tree.json"
FRONTEND_DATA = ROOT / "frontend" / "public" / "data"
REPOE_ROOT = "https://repoe-fork.github.io/poe2/"

SLOT_LABELS = {
    "Weapon1": "Weapon",
    "Weapon2": "Offhand",
    "BodyArmour": "Body",
    "Helmet": "Helmet",
    "Gloves": "Gloves",
    "Boots": "Boots",
    "Amulet": "Amulet",
    "Ring1": "Ring 1",
    "Ring2": "Ring 2",
    "Belt": "Belt",
}


def art_url(dds_file: str | None) -> str | None:
    if not dds_file or not dds_file.startswith("Art/"):
        return None
    return f"{REPOE_ROOT}{dds_file[:-4]}.webp" if dds_file.lower().endswith(".dds") else f"{REPOE_ROOT}{dds_file}"


def parse_item(slot: dict) -> dict:
    text = slot.get("additional_text", "")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    rarity = ""
    name = SLOT_LABELS.get(slot.get("inventory_id"), slot.get("inventory_id", "Item"))
    base = ""
    mods: list[str] = []
    reading_mods = False

    for index, line in enumerate(lines):
        if line.startswith("Rarity:"):
            rarity = line.split(":", 1)[1].strip()
            if index + 1 < len(lines):
                name = lines[index + 1]
            if index + 2 < len(lines):
                base = lines[index + 2]
            continue

        if line.startswith(("Unique ID:", "Item Level:", "LevelReq:", "Quality:", "Sockets:", "Rune:", "Charm Slots:", "Implicits:")):
            continue

        if line.startswith("{") or line.startswith("Requirements:"):
            continue

        if line in {name, base, rarity}:
            continue

        reading_mods = True
        if reading_mods:
            mods.append(line)

    return {
        "slot": slot.get("inventory_id", ""),
        "slot_label": SLOT_LABELS.get(slot.get("inventory_id"), slot.get("inventory_id", "Item")),
        "rarity": rarity,
        "name": name,
        "base": base,
        "mods": mods,
        "raw": text,
    }


def build_item_index() -> dict:
    if not BASE_ITEMS_JSON.exists():
        raise SystemExit(
            "Missing /tmp/poe2_base_items.min.json. Download it first with:\n"
            "curl -L --max-time 20 https://repoe-fork.github.io/poe2/base_items.min.json -o /tmp/poe2_base_items.min.json"
        )

    base_items = json.loads(BASE_ITEMS_JSON.read_text())
    item_index: dict[str, dict] = {}
    for metadata in base_items.values():
        name = metadata.get("name")
        visual = metadata.get("visual_identity") or {}
        image_url = art_url(visual.get("dds_file"))
        if not name or not image_url:
            continue
        item_index[name.lower()] = {
            "name": name,
            "item_class": metadata.get("item_class"),
            "image_url": image_url,
            "inventory_width": metadata.get("inventory_width"),
            "inventory_height": metadata.get("inventory_height"),
        }
    return item_index


def build_skill_index() -> dict:
    skill_gems = load_json(SKILL_GEMS_JSON)
    skill_index: dict[str, dict] = {}
    for metadata in skill_gems.values():
        display_name = (metadata.get("base_item") or {}).get("display_name")
        image_url = art_url(metadata.get("icon_dds_file")) or art_url(metadata.get("ui_image"))
        if display_name and image_url:
            skill_index[display_name.lower()] = {
                "name": display_name,
                "image_url": image_url,
                "gem_type": metadata.get("gem_type"),
                "tags": metadata.get("tags") or [],
            }
    return skill_index


def build_current_build_payload(skill_index: dict, item_index: dict) -> dict:
    export = json.loads(CURRENT_BUILD.read_text())
    gem_by_id, support_names = build_gem_indexes(load_json(SKILL_GEMS_JSON))
    passive_by_id = build_passive_index(load_json(PASSIVE_TREE_JSON))
    skills = decode_skills(export, gem_by_id, support_names)
    passives = decode_passives(export, passive_by_id)

    parsed_items = []
    for slot in export.get("inventory_slots") or []:
        item = parse_item(slot)
        art = item_index.get(item["base"].lower()) if item["base"] else None
        item["image_url"] = art.get("image_url") if art else None
        item["item_class"] = art.get("item_class") if art else None
        parsed_items.append(item)

    parsed_skills = []
    for skill in skills:
        skill_art = skill_index.get(skill["name"].lower())
        supports = []
        for support in skill.get("supports") or []:
            support_art = skill_index.get(support["name"].lower())
            supports.append(
                {
                    "name": support["name"],
                    "image_url": support_art.get("image_url") if support_art else None,
                }
            )
        parsed_skills.append(
            {
                "name": skill["name"],
                "image_url": skill_art.get("image_url") if skill_art else None,
                "slot": skill.get("slot"),
                "supports": supports,
            }
        )

    return {
        "name": export.get("name"),
        "ascendancy": export.get("ascendancy"),
        "inventory": parsed_items,
        "skills": parsed_skills,
        "passives": passives,
    }


def main() -> None:
    FRONTEND_DATA.mkdir(parents=True, exist_ok=True)
    item_index = build_item_index()
    skill_index = build_skill_index()

    manifest = {
        "items": item_index,
        "skills": skill_index,
    }
    (FRONTEND_DATA / "asset_manifest.json").write_text(json.dumps(manifest, separators=(",", ":")))

    current_build = build_current_build_payload(skill_index, item_index)
    (FRONTEND_DATA / "current_build.json").write_text(json.dumps(current_build, separators=(",", ":")))

    print(f"Wrote {FRONTEND_DATA / 'asset_manifest.json'}")
    print(f"Wrote {FRONTEND_DATA / 'current_build.json'}")


if __name__ == "__main__":
    main()
