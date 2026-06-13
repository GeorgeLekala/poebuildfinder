#!/usr/bin/env python3
"""
Generate a web UI for a PathOfBuilding-PoE2 .build export.

Usage:
  python3 character_ui.py "/path/to/character.build"
  python3 character_ui.py "/path/to/character.build" --output poe2_character.html
"""

import argparse
import html
import json
import math
import re
from collections import Counter
from pathlib import Path

from evaluate_pob_build import (
    ASCENDANCY_MAP,
    PASSIVE_TREE_PATH,
    RANKINGS_PATH,
    SKILL_GEMS_PATH,
    build_gem_indexes,
    build_passive_index,
    decode_passives,
    decode_skills,
    evaluate_build,
    load_json,
    summarize_gear,
    totem_stat_totals,
)


ROOT = Path(__file__).parent
DEFAULT_BUILD = Path("/Users/F5234980/Downloads/Entangle Oracle Lv65.build")
DEST = ROOT / "poe2_character.html"

SLOT_ORDER = [
    "Weapon1",
    "Weapon2",
    "BodyArmour",
    "Helmet",
    "Gloves",
    "Boots",
    "Amulet",
    "Ring1",
    "Ring2",
    "Belt",
]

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


def parse_item(slot: dict) -> dict:
    text = slot.get("additional_text", "")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    rarity = ""
    name = SLOT_LABELS.get(slot.get("inventory_id"), slot.get("inventory_id", "Item"))
    base = ""
    requirements = []
    implicits = []
    mods = []

    for i, line in enumerate(lines):
        if line.startswith("Rarity:"):
            rarity = line.split(":", 1)[1].strip()
            if i + 1 < len(lines):
                name = lines[i + 1]
            if i + 2 < len(lines):
                base = lines[i + 2]
            continue
        if line.startswith(("Unique ID:", "Item Level:", "LevelReq:", "Quality:", "Sockets:", "Rune:", "Charm Slots:", "Implicits:")):
            requirements.append(line)
            continue
        if line.startswith("{enchant}") or line.startswith("{crafted}") or line.startswith("{desecrated}"):
            mods.append(clean_mod(line))
            continue
        if re.search(r"^\+?\d", line) or "increased" in line or "reduced" in line or "Grants Skill" in line or "Allies" in line or "Gain " in line or "Leech " in line:
            mods.append(clean_mod(line))
        elif line.startswith("{"):
            implicits.append(clean_mod(line))

    return {
        "slot": slot.get("inventory_id", ""),
        "slot_label": SLOT_LABELS.get(slot.get("inventory_id"), slot.get("inventory_id", "Item")),
        "rarity": rarity,
        "name": name,
        "base": base,
        "requirements": requirements,
        "implicits": implicits,
        "mods": mods,
        "raw": text,
    }


def clean_mod(line: str) -> str:
    return re.sub(r"\{[^}]+\}", "", line).strip()


def resistance_summary(items: list[dict]) -> dict:
    totals = Counter()
    sources = {"Fire": [], "Cold": [], "Lightning": [], "Chaos": []}
    for item in items:
        for line in item["raw"].splitlines():
            match = re.search(r"([+-]?\d+)% to (Fire|Cold|Lightning|Chaos) Resistance", line, flags=re.I)
            if match:
                value = int(match.group(1))
                element = match.group(2).capitalize()
                totals[element] += value
                sources[element].append({"slot": item["slot_label"], "value": value})
    return {
        element: {"total": totals[element], "sources": sources[element]}
        for element in ["Fire", "Cold", "Lightning", "Chaos"]
    }


def passive_buckets(passives: list[dict]) -> list[dict]:
    buckets = {
        "Core Keystones": [],
        "Ascendancy": [],
        "Totems": [],
        "Energy Shield / Defense": [],
        "Mana / Spirit": [],
        "Damage / AoE": [],
        "Attributes / Travel": [],
        "Other": [],
    }
    for passive in passives:
        name = passive["name"]
        stats_text = " ".join(passive["stats"].keys()).lower()
        passive_id = passive["id"].lower()
        row = {
            "name": name,
            "id": passive["id"],
            "kind": "keystone" if passive["is_keystone"] else "notable" if passive["is_notable"] else "small",
            "stats": passive["stats"],
        }
        if passive["is_keystone"]:
            buckets["Core Keystones"].append(row)
        elif "ascendancy" in passive_id:
            buckets["Ascendancy"].append(row)
        elif "totem" in passive_id or "totem" in stats_text:
            buckets["Totems"].append(row)
        elif any(term in stats_text for term in ["energy_shield", "resistance", "armour", "evasion", "life"]):
            buckets["Energy Shield / Defense"].append(row)
        elif any(term in stats_text for term in ["mana", "spirit"]):
            buckets["Mana / Spirit"].append(row)
        elif any(term in stats_text for term in ["damage", "area", "critical", "cast_speed", "cold", "lightning", "spell"]):
            buckets["Damage / AoE"].append(row)
        elif any(term in passive_id for term in ["strength", "dexterity", "intelligence", "attribute"]):
            buckets["Attributes / Travel"].append(row)
        else:
            buckets["Other"].append(row)

    return [
        {"name": name, "count": len(nodes), "nodes": nodes}
        for name, nodes in buckets.items()
        if nodes
    ]


def stat_roll_rows(passives: list[dict]) -> list[dict]:
    totals = Counter()
    for passive in passives:
        for stat, value in passive["stats"].items():
            if isinstance(value, (int, float)):
                totals[stat] += value
    priority = [
        "totem_damage_+%",
        "totem_skill_cast_speed_+%",
        "summon_totem_cast_speed_+%",
        "totem_skill_area_of_effect_+%",
        "number_of_additional_totems_allowed",
        "totem_life_+%",
        "damage_+%_while_totem_active",
        "totem_maximum_all_elemental_resistances_%",
    ]
    rows = []
    for stat in priority:
        if stat in totals:
            rows.append({"stat": stat, "value": round(totals[stat], 2), "priority": True})
    for stat, value in totals.most_common(24):
        if stat not in priority:
            rows.append({"stat": stat, "value": round(value, 2), "priority": False})
    return rows[:28]


def support_indexes(skill_gems: dict) -> dict:
    gem_by_id, support_names = build_gem_indexes(skill_gems)
    names = {}
    types = {}
    tags = {}
    recommended = {}
    for item_id, gem in gem_by_id.items():
        item = gem.get("base_item") or {}
        names[item_id] = item.get("display_name") or item_id.rsplit("/", 1)[-1]
        types[item_id] = gem.get("gem_type", "unknown")
        tags[item_id] = gem.get("tags") or []
        recommended[item_id] = gem.get("recommended_supports") or []
    return {
        "names": names,
        "types": types,
        "tags": tags,
        "recommended": recommended,
        "supportNames": support_names,
    }


def passive_index_for_browser(passive_tree: dict) -> dict:
    compact = {}
    for key, passive in (passive_tree.get("passives") or {}).items():
        passive_id = passive.get("id") or key
        compact[passive_id] = {
            "name": passive.get("name") or passive_id,
            "is_notable": bool(passive.get("is_notable")),
            "is_keystone": bool(passive.get("is_keystone")),
            "stats": passive.get("stats") or {},
        }
    return compact


def passive_tree_canvas(passive_tree: dict) -> dict:
    radii = passive_tree.get("orbit_radii") or []
    slots = passive_tree.get("skills_per_orbit") or []
    by_hash = {}
    for key, passive in (passive_tree.get("passives") or {}).items():
        by_hash[int(passive.get("hash") or key)] = passive

    nodes = []
    links = set()
    for group_index, group in enumerate(passive_tree.get("groups") or []):
        group_x = float(group.get("x") or 0)
        group_y = float(group.get("y") or 0)
        for group_passive in group.get("passives") or []:
            node_hash = int(group_passive.get("hash"))
            passive = by_hash.get(node_hash)
            if not passive:
                continue
            radius_index = int(group_passive.get("radius") or 0)
            slot_count = slots[radius_index] if radius_index < len(slots) and slots[radius_index] else 1
            radius = radii[radius_index] if radius_index < len(radii) else 0
            angle = (int(group_passive.get("position_clockwise") or 0) / slot_count) * math.tau - (math.pi / 2)
            x = group_x + radius * math.cos(angle)
            y = group_y + radius * math.sin(angle)
            node_id = passive.get("id") or str(node_hash)
            for target_hash in group_passive.get("connections") or []:
                target = by_hash.get(int(target_hash))
                if target:
                    a, b = sorted([node_id, target.get("id") or str(target_hash)])
                    links.add((a, b))
            nodes.append({
                "id": node_id,
                "hash": node_hash,
                "name": passive.get("name") or node_id,
                "x": round(x, 2),
                "y": round(y, 2),
                "group": group_index,
                "is_notable": bool(passive.get("is_notable")),
                "is_keystone": bool(passive.get("is_keystone")),
                "is_jewel_socket": bool(passive.get("is_jewel_socket")),
                "is_ascendancy": bool(passive.get("ascendancy")),
                "ascendancy": passive.get("ascendancy") or "",
                "stats": passive.get("stats") or {},
            })
    if nodes:
        xs = [node["x"] for node in nodes]
        ys = [node["y"] for node in nodes]
        bounds = {"minX": min(xs), "maxX": max(xs), "minY": min(ys), "maxY": max(ys)}
    else:
        bounds = {"minX": 0, "maxX": 1, "minY": 0, "maxY": 1}
    return {
        "nodes": nodes,
        "links": [{"a": a, "b": b} for a, b in sorted(links)],
        "bounds": bounds,
    }


def build_payload(build_file: Path) -> dict:
    export = load_json(build_file)
    skill_gems = load_json(SKILL_GEMS_PATH)
    passive_tree = load_json(PASSIVE_TREE_PATH)
    rankings = load_json(RANKINGS_PATH)
    gem_by_id, support_names = build_gem_indexes(skill_gems)
    passive_by_id = build_passive_index(passive_tree)
    skills = decode_skills(export, gem_by_id, support_names)
    passives = decode_passives(export, passive_by_id)
    items = [parse_item(slot) for slot in export.get("inventory_slots") or []]
    item_by_slot = {item["slot"]: item for item in items}
    return {
        "source_file": str(build_file),
        "export": export,
        "evaluation": evaluate_build(export, skill_gems, passive_tree, rankings),
        "skills": skills,
        "passives": passives,
        "items": [item_by_slot.get(slot) for slot in SLOT_ORDER if slot in item_by_slot]
        + [item for item in items if item["slot"] not in SLOT_ORDER],
        "gear_flags": summarize_gear(export),
        "resistances": resistance_summary(items),
        "passive_buckets": passive_buckets(passives),
        "passive_stats": stat_roll_rows(passives),
        "totem_stats": totem_stat_totals(passives),
    }


def render(build_file: Path, output: Path) -> None:
    skill_gems = load_json(SKILL_GEMS_PATH)
    passive_tree = load_json(PASSIVE_TREE_PATH)
    payload = build_payload(build_file)
    browser_indexes = {
        "skills": support_indexes(skill_gems),
        "passives": passive_index_for_browser(passive_tree),
        "tree": passive_tree_canvas(passive_tree),
        "rankings": load_json(RANKINGS_PATH).get("build_rankings", [])[:80],
        "ascendancyMap": ASCENDANCY_MAP,
        "slotLabels": SLOT_LABELS,
        "slotOrder": SLOT_ORDER,
    }
    html_text = HTML_TEMPLATE.replace("__PAYLOAD__", json.dumps(payload)).replace(
        "__INDEXES__", json.dumps(browser_indexes)
    )
    output.write_text(html_text)


HTML_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>POE2 Character Visualizer</title>
<style>
:root {
  --bg:#090b10; --panel:#121722; --panel2:#171d2a; --line:#293142;
  --text:#e5e7eb; --muted:#8a93a6; --gold:#d2ac55; --green:#66c58a;
  --red:#e56a6a; --blue:#72a7e8; --purple:#a98cf4; --ink:#07090d;
}
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--text); font:14px/1.45 system-ui,-apple-system,Segoe UI,sans-serif; }
button,input { font:inherit; }
.app { max-width:1360px; margin:0 auto; padding:18px; }
.topbar { display:flex; gap:16px; align-items:flex-end; justify-content:space-between; border-bottom:1px solid var(--line); padding-bottom:16px; margin-bottom:18px; }
h1 { margin:0; color:var(--gold); font-size:1.45rem; letter-spacing:.02em; }
.sub { color:var(--muted); font-size:.82rem; margin-top:5px; }
.actions { display:flex; gap:8px; align-items:center; flex-wrap:wrap; }
.file { border:1px solid var(--line); background:var(--panel); color:var(--muted); border-radius:6px; padding:7px 10px; max-width:360px; }
.btn { border:1px solid #58451a; background:#1b1608; color:var(--gold); border-radius:6px; padding:8px 11px; cursor:pointer; text-decoration:none; }
.tabs { display:flex; gap:6px; flex-wrap:wrap; margin-bottom:16px; }
.tab { border:1px solid var(--line); background:var(--panel); color:var(--muted); border-radius:6px; padding:8px 12px; cursor:pointer; }
.tab.active { color:var(--gold); border-color:#6d5520; background:#1a1508; }
.view { display:none; }
.view.active { display:block; }
.grid { display:grid; grid-template-columns:repeat(12,1fr); gap:14px; }
.card { background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:14px; min-width:0; }
.span-3 { grid-column:span 3; } .span-4 { grid-column:span 4; } .span-5 { grid-column:span 5; } .span-6 { grid-column:span 6; } .span-7 { grid-column:span 7; } .span-8 { grid-column:span 8; } .span-12 { grid-column:span 12; }
@media(max-width:980px){ .span-3,.span-4,.span-5,.span-6,.span-7,.span-8 { grid-column:span 12; } .topbar { align-items:flex-start; flex-direction:column; } }
.label { color:var(--muted); font-size:.68rem; text-transform:uppercase; letter-spacing:.08em; }
.value { font-weight:800; color:var(--text); }
.score { font-size:2.2rem; color:var(--gold); line-height:1; font-weight:900; }
.pill { display:inline-flex; align-items:center; gap:4px; border:1px solid var(--line); background:#0d111a; color:var(--muted); border-radius:999px; padding:2px 8px; font-size:.72rem; margin:2px 3px 2px 0; }
.pill.good { color:var(--green); border-color:#1f5a38; background:#07150e; }
.pill.warn { color:var(--gold); border-color:#6d5520; background:#171204; }
.pill.bad { color:var(--red); border-color:#64272a; background:#19090b; }
.metric { display:grid; grid-template-columns:82px 1fr 42px; align-items:center; gap:8px; margin-top:8px; }
.track { height:7px; border-radius:99px; background:#080b11; overflow:hidden; border:1px solid #1d2431; }
.fill { height:100%; border-radius:99px; background:linear-gradient(90deg,var(--green),var(--gold)); }
.small { color:var(--muted); font-size:.78rem; }
.list { margin:8px 0 0; padding-left:18px; color:var(--muted); }
.list li { margin:4px 0; }
.item-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(260px,1fr)); gap:12px; }
.item { background:var(--panel2); border:1px solid var(--line); border-radius:8px; padding:12px; min-height:180px; }
.item .slot { color:var(--gold); font-size:.72rem; text-transform:uppercase; letter-spacing:.08em; }
.item .name { margin-top:5px; font-weight:800; font-size:1rem; color:var(--text); }
.item .base { color:var(--muted); font-size:.8rem; }
.mods { margin-top:10px; display:grid; gap:4px; }
.mod { color:#cfd4df; font-size:.78rem; }
.mod.good { color:var(--green); }
.mod.warn { color:var(--gold); }
.mod.bad { color:var(--red); }
.skill-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(310px,1fr)); gap:12px; }
.skill { background:var(--panel2); border:1px solid var(--line); border-radius:8px; padding:12px; }
.skill-title { display:flex; justify-content:space-between; gap:8px; align-items:start; }
.skill-name { font-weight:900; color:var(--text); }
.supports { display:flex; gap:6px; flex-wrap:wrap; margin-top:10px; }
.support { border:1px solid #2c3548; background:#0b1018; border-radius:5px; color:#cbd5e1; padding:4px 7px; font-size:.74rem; }
.support.active { border-color:#5c4a18; color:var(--gold); }
.tree-cloud { display:grid; grid-template-columns:repeat(auto-fill,minmax(260px,1fr)); gap:12px; }
.bucket { background:var(--panel2); border:1px solid var(--line); border-radius:8px; padding:12px; }
.bucket-head { display:flex; justify-content:space-between; gap:8px; color:var(--gold); font-weight:800; }
.nodes { display:flex; flex-wrap:wrap; gap:6px; margin-top:10px; }
.node { border:1px solid var(--line); border-radius:999px; padding:3px 8px; background:#0a0e15; color:var(--muted); font-size:.72rem; }
.node.notable { color:var(--blue); border-color:#284e7e; }
.node.keystone { color:var(--gold); border-color:#6d5520; background:#171204; }
.bar-list { display:grid; gap:8px; }
.stat-row { display:grid; grid-template-columns:minmax(160px,1fr) 1fr 64px; gap:10px; align-items:center; }
.res-grid { display:grid; grid-template-columns:repeat(4,1fr); gap:10px; }
@media(max-width:700px){ .res-grid { grid-template-columns:repeat(2,1fr); } }
.res { background:#0d111a; border:1px solid var(--line); border-radius:8px; padding:12px; }
.res .num { font-size:1.4rem; color:var(--gold); font-weight:900; }
.code { font-family:ui-monospace,SFMono-Regular,Menlo,monospace; color:#a8b3c7; font-size:.76rem; }
.footer { color:var(--muted); font-size:.72rem; margin-top:18px; padding-top:12px; border-top:1px solid var(--line); }
.planner-layout { display:grid; grid-template-columns:minmax(0,1fr) 340px; gap:14px; min-height:720px; }
.canvas-panel { position:relative; min-height:720px; padding:0; overflow:hidden; }
#treeCanvas { display:block; width:100%; height:720px; background:radial-gradient(circle at 50% 50%,#111827 0,#080a0f 70%); cursor:crosshair; }
.canvas-tools { position:absolute; top:10px; left:10px; right:10px; display:flex; gap:8px; align-items:center; flex-wrap:wrap; pointer-events:none; }
.canvas-tools > * { pointer-events:auto; }
.search { border:1px solid var(--line); background:#0b1018; color:var(--text); border-radius:6px; padding:8px 10px; min-width:240px; }
.side-panel { display:grid; gap:12px; align-content:start; }
.kv { display:flex; justify-content:space-between; gap:12px; border-bottom:1px solid #202838; padding:6px 0; }
.node-detail { min-height:92px; }
.gen-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(280px,1fr)); gap:12px; }
.idea { background:var(--panel2); border:1px solid var(--line); border-radius:8px; padding:12px; }
.idea-title { color:var(--text); font-weight:900; }
.damage-big { font-size:2rem; color:var(--gold); font-weight:900; line-height:1; }
.build-browser { display:grid; grid-template-columns:360px minmax(0,1fr); gap:14px; }
.build-list { display:grid; gap:10px; max-height:calc(100vh - 230px); overflow:auto; padding-right:4px; }
.build-pick { text-align:left; width:100%; border:1px solid var(--line); background:var(--panel2); color:var(--text); border-radius:8px; padding:12px; cursor:pointer; }
.build-pick:hover, .build-pick.active { border-color:#6d5520; box-shadow:0 0 0 1px #6d552055 inset; }
.build-pick-title { font-weight:900; color:var(--text); line-height:1.2; }
.build-pick-meta { color:var(--muted); font-size:.74rem; margin-top:4px; }
.build-hero { background:linear-gradient(135deg,#171d2a,#0c1119); border:1px solid var(--line); border-radius:8px; padding:18px; }
.ratings { display:grid; grid-template-columns:repeat(auto-fit,minmax(120px,1fr)); gap:10px; margin-top:14px; }
.rating { background:#0b1018; border:1px solid var(--line); border-radius:8px; padding:10px; }
.rating strong { color:var(--gold); font-size:1.25rem; }
.guide-section { background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:14px; }
.guide-layout { display:grid; grid-template-columns:1fr 1fr; gap:12px; margin-top:12px; }
.click-card { cursor:pointer; }
@media(max-width:1050px){ .build-browser { grid-template-columns:1fr; } .guide-layout { grid-template-columns:1fr; } }
@media(max-width:1050px){ .planner-layout { grid-template-columns:1fr; } .side-panel { grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); } }
</style>
</head>
<body>
<div class="app">
  <div class="topbar">
    <div>
      <h1 id="title">POE2 Character Visualizer</h1>
      <div class="sub" id="subtitle"></div>
    </div>
    <div class="actions">
      <input class="file" type="file" id="fileInput" accept=".build,.json,application/json">
      <button class="btn" id="reloadBtn">Reload embedded build</button>
      <a class="btn" href="poe2_rankings.html">Rankings</a>
    </div>
  </div>

  <div class="tabs">
    <button class="tab active" data-view="overview">Overview</button>
    <button class="tab" data-view="gear">Gear</button>
    <button class="tab" data-view="skills">Skills</button>
    <button class="tab" data-view="canvas">Canvas</button>
    <button class="tab" data-view="lab">Damage Lab</button>
    <button class="tab" data-view="builds">Builds</button>
    <button class="tab" data-view="generator">Generator</button>
    <button class="tab" data-view="passives">Passives</button>
    <button class="tab" data-view="optimizer">Optimizer</button>
    <button class="tab" data-view="raw">Raw</button>
  </div>

  <section class="view active" id="view-overview"></section>
  <section class="view" id="view-gear"></section>
  <section class="view" id="view-skills"></section>
  <section class="view" id="view-canvas"></section>
  <section class="view" id="view-lab"></section>
  <section class="view" id="view-builds"></section>
  <section class="view" id="view-generator"></section>
  <section class="view" id="view-passives"></section>
  <section class="view" id="view-optimizer"></section>
  <section class="view" id="view-raw"></section>

  <div class="footer">PoB-PoE2 reference: ImportTab imports items/skills separately from passive tree. This UI consumes the flattened .build JSON export produced by that flow.</div>
</div>

<script>
const EMBEDDED = __PAYLOAD__;
const INDEXES = __INDEXES__;
let state = structuredClone(EMBEDDED);
let allocated = new Set((state.export.passives || []).map(p => p.id));
let canvasView = null;
let hoveredNode = null;
let selectedNode = null;
let canvasReady = false;
let selectedBuildRank = (INDEXES.rankings && INDEXES.rankings[0] && INDEXES.rankings[0].rank) || 1;
const treeNodes = INDEXES.tree.nodes;
const treeNodeById = new Map(treeNodes.map(n => [n.id, n]));
const treeLinks = INDEXES.tree.links;

function esc(v) {
  return String(v ?? '').replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
}

function cleanMod(line) {
  return String(line || '').replace(/\{[^}]+\}/g, '').trim();
}

function gemName(id) {
  return INDEXES.skills.names[id] || String(id || '').split('/').pop().replace('SkillGem', '').replace('SupportGem', '');
}

function decodeSkills(exportData) {
  return (exportData.skills || []).map(entry => {
    const supports = (entry.support_skills || []).map(s => {
      const id = s.id || '';
      return { id, name: gemName(id), is_active_gem: INDEXES.skills.types[id] === 'active' };
    });
    return {
      id: entry.id || '',
      name: gemName(entry.id || ''),
      gem_type: INDEXES.skills.types[entry.id] || 'unknown',
      tags: INDEXES.skills.tags[entry.id] || [],
      supports,
    };
  });
}

function decodePassives(exportData) {
  return (exportData.passives || []).map(entry => {
    const p = INDEXES.passives[entry.id] || { name: entry.id, stats: {}, is_notable: false, is_keystone: false };
    return { id: entry.id, name: p.name || entry.id, stats: p.stats || {}, is_notable: !!p.is_notable, is_keystone: !!p.is_keystone };
  });
}

function syncAllocatedFromState() {
  allocated = new Set((state.export.passives || []).map(p => p.id));
}

function selectedPassives() {
  return [...allocated].map(id => {
    const p = INDEXES.passives[id] || treeNodeById.get(id) || { name: id, stats: {} };
    return { id, name: p.name || id, stats: p.stats || {}, is_notable: !!p.is_notable, is_keystone: !!p.is_keystone };
  });
}

function statTotals(passives = selectedPassives()) {
  const totals = {};
  passives.forEach(p => Object.entries(p.stats || {}).forEach(([k, v]) => {
    if (typeof v === 'number') totals[k] = (totals[k] || 0) + v;
  }));
  return totals;
}

function inferCurrentArchetype(skills = state.skills) {
  const names = new Set(skills.map(s => s.name));
  skills.forEach(s => (s.supports || []).forEach(sup => names.add(sup.name)));
  if (names.has('Spell Totem') && names.has('Grim Pillars')) return 'Grim Pillars Spell Totem Oracle';
  if (names.has('Entangle') && names.has('Thunderstorm')) return 'Entangle Plant Storm Oracle';
  return state.evaluation?.primary_match || 'Custom Build';
}

function estimateDamageModel(passives = selectedPassives(), gear = state.gear_flags, skills = state.skills) {
  const totals = statTotals(passives);
  const names = new Set(skills.map(s => s.name));
  skills.forEach(s => (s.supports || []).forEach(sup => names.add(sup.name)));
  const isTotem = names.has('Spell Totem') || names.has('Grim Pillars') || Object.keys(totals).some(k => k.includes('totem'));
  const base = names.has('Grim Pillars') ? 118 : names.has('Entangle') ? 92 : names.has('Thunderstorm') ? 86 : 70;
  const totemDamage = (totals['totem_damage_+%'] || 0) + (totals['damage_+%_while_totem_active'] || 0);
  const genericDamage = Object.entries(totals)
    .filter(([k]) => !/leech|permyriad|taken|threshold/i.test(k))
    .filter(([k]) => /(^|_)damage_\+%|spell_damage_\+%|cold_damage_\+%|lightning_damage_\+%|area_damage_\+%/.test(k))
    .reduce((a, [, v]) => a + Number(v || 0), 0);
  const castSpeed = (totals['totem_skill_cast_speed_+%'] || 0) + (totals['summon_totem_cast_speed_+%'] || 0) * 0.12 + (totals['cast_speed_+%'] || 0) + gear.cast_speed_rolls * 8;
  const aoe = (totals['totem_skill_area_of_effect_+%'] || 0) + (totals['area_of_effect_+%'] || 0);
  const extraTotems = (totals['number_of_additional_totems_allowed'] || 0) + (allocated.has('Ancestral Bond') ? 2 : 0) + (allocated.has('AscendancyDruid1Notable6') || allocated.has('Unnamed Heartwood') ? 1 : 0);
  const totemMult = isTotem ? Math.max(1, 1 + extraTotems * 0.55) : 1;
  const gearMult = 1 + gear.spell_skill_level_rolls * 0.18 + (gear.has_plus_three_spell_weapon ? 0.25 : 0) + gear.spell_damage_rolls * 0.08;
  const speedMult = 1 + Math.max(0, castSpeed) / 100;
  const damageMult = 1 + Math.max(0, genericDamage + (isTotem ? totemDamage : 0)) / 100;
  const relativeDps = Math.round(base * damageMult * speedMult * gearMult * totemMult);
  const clear = Math.round(Math.min(100, 45 + aoe * 0.55 + (names.has('Grim Pillars') ? 24 : 0) + (names.has('Thunderstorm') ? 14 : 0)));
  const defense = Math.round(Math.min(100, 40 + (gear.energy_shield_rolls * 2.4) + (gear.chaos_resistance_rolls * 2.5) + ((totals['totem_life_+%'] || 0) * 0.2)));
  const economy = Math.round(Math.min(100, 55 + (gear.has_plus_three_spell_weapon ? 8 : 0) + (gear.flat_spirit_estimate >= 225 ? 12 : 0) - (!gear.has_boot_movement_speed ? 8 : 0)));
  const metaScore = Math.round(Math.min(100, relativeDps / 18 + clear * 0.22 + defense * 0.18 + economy * 0.12));
  return { archetype: inferCurrentArchetype(skills), relativeDps, clear, defense, economy, metaScore, totals, extraTotems, castSpeed: Math.round(castSpeed), aoe: Math.round(aoe), gearMult: Math.round(gearMult * 100) / 100 };
}

function nodeWeight(node, model = estimateDamageModel()) {
  const stats = node.stats || {};
  let score = 0;
  for (const [stat, value] of Object.entries(stats)) {
    const v = Number(value || 0);
    if (/leech|permyriad|taken|threshold/i.test(stat)) score += 0;
    else if (/totem_damage|damage_\+%_while_totem_active/.test(stat)) score += v * 1.1;
    else if (/totem_skill_cast_speed|cast_speed|summon_totem_cast_speed/.test(stat)) score += v * 0.9;
    else if (/area_of_effect|totem_skill_area/.test(stat)) score += v * 0.75;
    else if (/additional_totems_allowed/.test(stat)) score += v * 45;
    else if (/maximum_all_elemental_resistances|energy_shield|resistance|totem_life/.test(stat)) score += v * 0.45;
    else if (/damage|critical|spell|cold|lightning/.test(stat)) score += v * 0.55;
    else if (/mana|spirit/.test(stat)) score += v * 0.22;
  }
  if (node.is_notable) score += 12;
  if (node.is_keystone && /Ancestral Bond|Wildsurge|Chaos Inoculation/.test(node.name)) score += 24;
  return Math.round(score * 10) / 10;
}

function isLegalNode(node) {
  return !node.ascendancy || node.ascendancy === state.export.ascendancy;
}

function parseItem(slot) {
  const text = slot.additional_text || '';
  const lines = text.split(/\n/).map(x => x.trim()).filter(Boolean);
  let rarity = '', name = INDEXES.slotLabels[slot.inventory_id] || slot.inventory_id || 'Item', base = '';
  const requirements = [], mods = [];
  lines.forEach((line, i) => {
    if (line.startsWith('Rarity:')) {
      rarity = line.split(':').slice(1).join(':').trim();
      name = lines[i + 1] || name;
      base = lines[i + 2] || '';
    } else if (/^(Unique ID:|Item Level:|LevelReq:|Quality:|Sockets:|Rune:|Charm Slots:|Implicits:)/.test(line)) {
      requirements.push(line);
    } else if (/^\+?\d|increased|reduced|Grants Skill|Allies|Gain |Leech |\{/.test(line)) {
      mods.push(cleanMod(line));
    }
  });
  return { slot: slot.inventory_id || '', slot_label: INDEXES.slotLabels[slot.inventory_id] || slot.inventory_id || 'Item', rarity, name, base, requirements, mods, raw: text };
}

function resistanceSummary(items) {
  const res = {
    Fire: { total: 0, sources: [] },
    Cold: { total: 0, sources: [] },
    Lightning: { total: 0, sources: [] },
    Chaos: { total: 0, sources: [] },
  };
  items.forEach(item => {
    String(item.raw || '').split(/\n/).forEach(line => {
      const m = line.match(/([+-]?\d+)% to (Fire|Cold|Lightning|Chaos) Resistance/i);
      if (!m) return;
      const value = Number(m[1]);
      const element = m[2][0].toUpperCase() + m[2].slice(1).toLowerCase();
      res[element].total += value;
      res[element].sources.push({ slot: item.slot_label, value });
    });
  });
  return res;
}

function summarizeGear(exportData) {
  const text = (exportData.inventory_slots || []).map(s => s.additional_text || '').join('\n');
  const boots = (exportData.inventory_slots || []).filter(s => s.inventory_id === 'Boots').map(s => s.additional_text || '').join('\n');
  const weapons = (exportData.inventory_slots || []).filter(s => String(s.inventory_id || '').startsWith('Weapon')).map(s => s.additional_text || '').join('\n');
  const count = pattern => (text.match(new RegExp(pattern, 'gi')) || []).length;
  let flatSpirit = 0, incSpirit = 0;
  text.split(/\n/).forEach(line => {
    let m = line.match(/^Spirit:\s*(\d+)/i); if (m) flatSpirit += Number(m[1]);
    m = line.match(/\+(\d+)\s+to Spirit/i); if (m) flatSpirit += Number(m[1]);
    m = line.match(/(\d+)% increased Spirit/i); if (m) incSpirit += Number(m[1]);
  });
  return {
    spell_skill_level_rolls: count('Level of all Spell Skills'),
    spell_damage_rolls: count('Spell Damage'),
    cast_speed_rolls: count('Cast Speed'),
    mana_rolls: count('maximum Mana'),
    mana_regen_rolls: count('Mana Regeneration'),
    spirit_rolls: count('Spirit'),
    energy_shield_rolls: count('Energy Shield'),
    life_rolls: count('maximum Life'),
    chaos_resistance_rolls: count('Chaos Resistance'),
    rarity_rolls: count('increased Rarity'),
    flat_spirit_estimate: flatSpirit,
    increased_spirit_percent: incSpirit,
    has_boot_movement_speed: /Movement Speed|movement speed/i.test(boots),
    has_plus_three_spell_weapon: /\+3 to Level of all Spell Skills/i.test(weapons),
    has_spell_crit_weapon: /increased Critical Hit Chance.*Spells|Spells.*increased Critical Hit Chance|to Critical Hit Chance.*Spells/i.test(weapons),
    has_rakiatas_flow: /Rakiata'?s Flow/i.test(text),
  };
}

function palsteronEval(exportData, skills, passives, gear) {
  const skillNames = new Set(skills.map(s => s.name));
  skills.forEach(s => (s.supports || []).forEach(sup => skillNames.add(sup.name)));
  const passiveNames = new Set(passives.map(p => p.name));
  const coreSkills = ['Spell Totem', 'Grim Pillars', 'Entangle', 'Elemental Weakness', 'Frost Bomb'];
  const coreTree = ['Ancestral Bond', 'Unnamed Heartwood', 'The Unseen Path', 'Cower Before the First Ones'];
  const spellTotem = skills.find(s => s.name === 'Spell Totem') || { supports: [] };
  const entangle = skills.find(s => s.name === 'Entangle') || { supports: [] };
  const stLinks = new Set(spellTotem.supports.map(s => s.name));
  const entLinks = new Set(entangle.supports.map(s => s.name));
  const totemPassives = passives.filter(p => p.id.toLowerCase().includes('totem') || Object.keys(p.stats || {}).some(k => k.toLowerCase().includes('totem')));
  const present = coreSkills.filter(x => skillNames.has(x));
  const treePresent = coreTree.filter(x => passiveNames.has(x));
  let score = present.length / coreSkills.length * 34 + treePresent.length / coreTree.length * 22 + Math.min(18, totemPassives.length * .6);
  if (stLinks.has('Grim Pillars')) score += 8;
  if ([...entLinks].some(x => x.includes('Biting Frost'))) score += 6;
  if (stLinks.has('Controlled Destruction')) score += 4;
  if ([...stLinks].some(x => x.includes('Urgent Totems') || x.includes('Ancestral Urgency'))) score += 4;
  if (gear.has_plus_three_spell_weapon) score += 8;
  score += Math.min(6, gear.spell_damage_rolls * 3) + Math.min(5, gear.cast_speed_rolls * 5) + Math.min(8, gear.mana_rolls * 1.5) + Math.min(5, gear.mana_regen_rolls * 2.5);
  score += gear.flat_spirit_estimate >= 225 ? 5 : Math.min(4, gear.flat_spirit_estimate / 60);
  if (gear.has_boot_movement_speed) score += 4;
  if (gear.has_spell_crit_weapon) score += 4;
  if (!gear.has_boot_movement_speed) score = Math.min(score, 96);
  if (!gear.has_spell_crit_weapon) score = Math.min(score, 94);
  return {
    score: Math.round(Math.max(0, Math.min(100, score)) * 10) / 10,
    core_present: present,
    core_missing: coreSkills.filter(x => !skillNames.has(x)),
    tree_present: treePresent,
    tree_missing: coreTree.filter(x => !passiveNames.has(x)),
    spell_totem_supports: [...stLinks],
    entangle_supports: [...entLinks],
    risks: [
      !gear.has_boot_movement_speed ? 'boots have no movement speed, which is a real divine/hour penalty' : '',
      !gear.has_spell_crit_weapon ? 'no spell crit weapon detected yet; the level 80 crit swap wants this plus crit damage jewels' : '',
    ].filter(Boolean),
  };
}

function enrichFromExport(exportData, sourceFile) {
  const skills = decodeSkills(exportData);
  const passives = decodePassives(exportData);
  const itemsBySlot = new Map((exportData.inventory_slots || []).map(slot => [slot.inventory_id, parseItem(slot)]));
  const items = INDEXES.slotOrder.filter(s => itemsBySlot.has(s)).map(s => itemsBySlot.get(s)).concat([...itemsBySlot.entries()].filter(([s]) => !INDEXES.slotOrder.includes(s)).map(([, item]) => item));
  const gear = summarizeGear(exportData);
  const pal = palsteronEval(exportData, skills, passives, gear);
  return {
    source_file: sourceFile || 'browser-loaded file',
    export: exportData,
    skills,
    passives,
    items,
    gear_flags: gear,
    resistances: resistanceSummary(items),
    passive_buckets: bucketPassives(passives).map(b => ({ name: b.name, count: b.nodes.length, nodes: b.nodes.map(n => ({ ...n, kind: n.is_keystone ? 'keystone' : n.is_notable ? 'notable' : 'small' })) })),
    passive_stats: statRows(passives),
    evaluation: {
      name: exportData.name || 'Loaded build',
      ascendancy_code: exportData.ascendancy,
      ascendancy: INDEXES.ascendancyMap[exportData.ascendancy] || exportData.ascendancy || 'Unknown',
      primary_match: 'Grim Pillars Spell Totem Oracle',
      palsteron_totem: pal,
      findings: [
        `Primary match is Grim Pillars Spell Totem Oracle.`,
        !gear.has_boot_movement_speed ? 'Boots have no movement speed roll, which hurts mapping efficiency.' : '',
        gear.has_plus_three_spell_weapon ? '+3 all spell skills weapon is a strong carry item for this setup.' : '',
        gear.mana_rolls >= 4 ? 'Mana base is good.' : '',
      ].filter(Boolean),
      next_steps: ['Verify Spell Totem total level 14 after +skill gear.', 'Push Grim Pillars level and Spirit breakpoints.', !gear.has_boot_movement_speed ? 'Upgrade boots with movement speed.' : '', !gear.has_spell_crit_weapon ? 'Prepare spell crit weapon and crit damage jewels for the level 80 crit swap.' : ''].filter(Boolean),
    },
  };
}

function metric(label, value) {
  const v = Math.max(0, Math.min(100, Number(value || 0)));
  return `<div class="metric"><div class="label">${esc(label)}</div><div class="track"><div class="fill" style="width:${v}%"></div></div><div class="small">${v.toFixed(0)}</div></div>`;
}

function renderAll() {
  const ev = state.evaluation;
  const pal = ev.palsteron_totem;
  document.getElementById('title').textContent = state.export.name || state.name || 'POE2 Character Visualizer';
  document.getElementById('subtitle').innerHTML = `${esc(ev.ascendancy)} (${esc(ev.ascendancy_code)}) &middot; ${esc(state.passives.length)} passives &middot; ${esc(state.skills.length)} skill groups &middot; ${esc(state.items.length)} gear slots &middot; ${esc(state.source_file)}`;
  renderOverview();
  renderGear();
  renderSkills();
  renderCanvas();
  renderLab();
  renderBuildBrowser();
  renderGenerator();
  renderPassives();
  renderOptimizer();
  document.getElementById('view-raw').innerHTML = `<div class="card"><pre class="code">${esc(JSON.stringify(state.export, null, 2))}</pre></div>`;
}

function renderOverview() {
  const ev = state.evaluation, pal = ev.palsteron_totem, gear = state.gear_flags;
  const res = state.resistances || {};
  const resHtml = ['Fire','Cold','Lightning','Chaos'].map(k => {
    const item = res[k] || { total: 0, sources: [] };
    return `<div class="res"><div class="label">${k} Res</div><div class="num">${item.total || 0}%</div><div class="small">${(item.sources || []).map(s => `${esc(s.slot)} ${s.value > 0 ? '+' : ''}${s.value}`).join(' / ') || 'none'}</div></div>`;
  }).join('');
  document.getElementById('view-overview').innerHTML = `
    <div class="grid">
      <div class="card span-4">
        <div class="label">Primary Match</div>
        <div class="value" style="font-size:1.2rem;margin-top:4px">${esc(ev.primary_match)}</div>
        <div style="display:flex;align-items:end;justify-content:space-between;margin-top:14px">
          <div><div class="score">${pal.score}</div><div class="label">Alignment</div></div>
          <div style="text-align:right"><span class="pill good">${esc(ev.ascendancy)}</span><span class="pill warn">${gear.flat_spirit_estimate} Spirit est.</span></div>
        </div>
        ${metric('Totem tree', state.evaluation.totem_oracle ? state.evaluation.totem_oracle.score : 99)}
        ${metric('Palsteron fit', pal.score)}
      </div>
      <div class="card span-4">
        <div class="label">Core Package</div>
        <div style="margin-top:8px">${pal.core_present.map(x => `<span class="pill good">${esc(x)}</span>`).join('')}</div>
        <div style="margin-top:10px">${(pal.core_missing || []).map(x => `<span class="pill bad">${esc(x)}</span>`).join('')}</div>
        <div class="label" style="margin-top:14px">Core Tree</div>
        <div style="margin-top:8px">${pal.tree_present.map(x => `<span class="pill good">${esc(x)}</span>`).join('')}</div>
      </div>
      <div class="card span-4">
        <div class="label">Immediate Action</div>
        <ul class="list">${(ev.next_steps || []).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
        <div class="label" style="margin-top:12px">Risks</div>
        <ul class="list">${(pal.risks || []).map(x => `<li>${esc(x)}</li>`).join('') || '<li>No major risks detected.</li>'}</ul>
      </div>
      <div class="card span-12"><div class="res-grid">${resHtml}</div></div>
    </div>`;
}

function modClass(mod) {
  if (/Level of all Spell Skills|Spell Damage|Cast Speed|Spirit|Mana Regeneration|maximum Mana|Energy Shield|Resistance|Movement Speed/i.test(mod)) return 'good';
  if (/Accuracy|Attack Damage|Physical Attack|Fire Damage/i.test(mod)) return 'warn';
  return '';
}

function renderGear() {
  document.getElementById('view-gear').innerHTML = `<div class="item-grid">${state.items.map(item => `
    <div class="item">
      <div class="slot">${esc(item.slot_label)} &middot; ${esc(item.rarity || '')}</div>
      <div class="name">${esc(item.name)}</div>
      <div class="base">${esc(item.base)}</div>
      <div class="mods">${(item.mods || []).map(m => `<div class="mod ${modClass(m)}">${esc(m)}</div>`).join('')}</div>
      ${(item.requirements || []).length ? `<div class="small" style="margin-top:10px">${item.requirements.slice(0,4).map(esc).join(' / ')}</div>` : ''}
    </div>`).join('')}</div>`;
}

function renderSkills() {
  document.getElementById('view-skills').innerHTML = `<div class="skill-grid">${state.skills.map(skill => `
    <div class="skill">
      <div class="skill-title"><div><div class="skill-name">${esc(skill.name)}</div><div class="small">${esc(skill.gem_type)} &middot; ${(skill.tags || []).slice(0,5).map(esc).join(', ')}</div></div><span class="pill">${(skill.supports || []).length} links</span></div>
      <div class="supports">${(skill.supports || []).map(s => `<span class="support ${s.is_active_gem ? 'active' : ''}">${esc(s.name)}</span>`).join('') || '<span class="small">No supports</span>'}</div>
    </div>`).join('')}</div>`;
}

function renderCanvas() {
  document.getElementById('view-canvas').innerHTML = `
    <div class="planner-layout">
      <div class="card canvas-panel">
        <canvas id="treeCanvas"></canvas>
        <div class="canvas-tools">
          <input id="nodeSearch" class="search" placeholder="Search passives: totem, spell, Ancestral...">
          <button class="btn" id="fitTree">Fit</button>
          <button class="btn" id="zoomIn">+</button>
          <button class="btn" id="zoomOut">-</button>
          <button class="btn" id="clearPlanner">Clear</button>
          <button class="btn" id="restorePlanner">Restore Build</button>
          <button class="btn" id="downloadPlan">Download .build</button>
        </div>
      </div>
      <div class="side-panel">
        <div class="card">
          <div class="label">Planner Score</div>
          <div class="damage-big" id="canvasScore">-</div>
          <div class="small" id="canvasSummary"></div>
          <div id="canvasMetrics" style="margin-top:10px"></div>
        </div>
        <div class="card node-detail" id="nodeDetail">
          <div class="label">Selected Node</div>
          <div class="small" style="margin-top:8px">Click a node on the canvas to inspect, allocate, or refund it.</div>
        </div>
        <div class="card">
          <div class="label">Best Nearby / Unallocated Nodes</div>
          <div id="nodeSuggestions" style="margin-top:8px"></div>
        </div>
      </div>
    </div>`;
  canvasReady = true;
  setupTreeCanvas();
  updatePlannerPanels();
}

function setupTreeCanvas() {
  const canvas = document.getElementById('treeCanvas');
  if (!canvas) return;
  const bounds = INDEXES.tree.bounds;
  const resize = () => {
    const rect = canvas.getBoundingClientRect();
    canvas.width = Math.max(600, Math.floor(rect.width * devicePixelRatio));
    canvas.height = Math.floor(720 * devicePixelRatio);
    drawTree();
  };
  const fit = () => {
    const rect = canvas.getBoundingClientRect();
    const w = bounds.maxX - bounds.minX || 1;
    const h = bounds.maxY - bounds.minY || 1;
    const scale = Math.min(rect.width / w, 720 / h) * 0.9;
    canvasView = {
      scale,
      x: rect.width / 2 - ((bounds.minX + bounds.maxX) / 2) * scale,
      y: 720 / 2 - ((bounds.minY + bounds.maxY) / 2) * scale,
    };
  };
  fit();
  resize();
  window.addEventListener('resize', resize, { passive: true });
  document.getElementById('fitTree').onclick = () => { fit(); drawTree(); };
  document.getElementById('zoomIn').onclick = () => zoomCanvas(1.18);
  document.getElementById('zoomOut').onclick = () => zoomCanvas(0.84);
  document.getElementById('clearPlanner').onclick = () => { allocated = new Set(); commitAllocations(); };
  document.getElementById('restorePlanner').onclick = () => { syncAllocatedFromState(); commitAllocations(false); };
  document.getElementById('downloadPlan').onclick = downloadPlannedBuild;
  document.getElementById('nodeSearch').addEventListener('input', drawTree);

  let dragging = false, last = null;
  canvas.addEventListener('pointerdown', event => { dragging = true; last = { x: event.clientX, y: event.clientY, moved: false }; canvas.setPointerCapture(event.pointerId); });
  canvas.addEventListener('pointermove', event => {
    if (dragging && last) {
      const dx = event.clientX - last.x, dy = event.clientY - last.y;
      if (Math.abs(dx) + Math.abs(dy) > 2) last.moved = true;
      canvasView.x += dx;
      canvasView.y += dy;
      last.x = event.clientX;
      last.y = event.clientY;
      drawTree();
    } else {
      hoveredNode = nearestNode(event);
      drawTree();
    }
  });
  canvas.addEventListener('pointerup', event => {
    const wasMove = last && last.moved;
    dragging = false;
    if (!wasMove) {
      const node = nearestNode(event);
      if (node) {
        selectedNode = node;
        if (allocated.has(node.id)) allocated.delete(node.id);
        else allocated.add(node.id);
        commitAllocations();
      }
    }
  });
  canvas.addEventListener('wheel', event => {
    event.preventDefault();
    zoomCanvas(event.deltaY < 0 ? 1.08 : 0.92, event.offsetX, event.offsetY);
  }, { passive: false });
}

function zoomCanvas(factor, cx, cy) {
  const canvas = document.getElementById('treeCanvas');
  if (!canvas || !canvasView) return;
  const rect = canvas.getBoundingClientRect();
  const x = cx ?? rect.width / 2;
  const y = cy ?? rect.height / 2;
  const worldX = (x - canvasView.x) / canvasView.scale;
  const worldY = (y - canvasView.y) / canvasView.scale;
  canvasView.scale = Math.max(0.012, Math.min(0.22, canvasView.scale * factor));
  canvasView.x = x - worldX * canvasView.scale;
  canvasView.y = y - worldY * canvasView.scale;
  drawTree();
}

function worldToScreen(node) {
  return { x: node.x * canvasView.scale + canvasView.x, y: node.y * canvasView.scale + canvasView.y };
}

function nearestNode(event) {
  const canvas = document.getElementById('treeCanvas');
  if (!canvas || !canvasView) return null;
  const rect = canvas.getBoundingClientRect();
  const px = event.clientX - rect.left;
  const py = event.clientY - rect.top;
  let best = null, bestD = 18;
  for (const node of treeNodes) {
    const p = worldToScreen(node);
    const d = Math.hypot(p.x - px, p.y - py);
    if (d < bestD) { best = node; bestD = d; }
  }
  return best;
}

function drawTree() {
  const canvas = document.getElementById('treeCanvas');
  if (!canvas || !canvasView) return;
  const ctx = canvas.getContext('2d');
  const dpr = devicePixelRatio || 1;
  const width = canvas.width / dpr;
  const height = canvas.height / dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, width, height);
  const query = (document.getElementById('nodeSearch')?.value || '').trim().toLowerCase();
  const matches = new Set();
  if (query) {
    treeNodes.forEach(node => {
      const hay = `${node.name} ${node.id} ${Object.keys(node.stats || {}).join(' ')}`.toLowerCase();
      if (hay.includes(query)) matches.add(node.id);
    });
  }
  ctx.lineWidth = 1;
  for (const link of treeLinks) {
    const a = treeNodeById.get(link.a), b = treeNodeById.get(link.b);
    if (!a || !b) continue;
    const pa = worldToScreen(a), pb = worldToScreen(b);
    if ((pa.x < -60 && pb.x < -60) || (pa.y < -60 && pb.y < -60) || (pa.x > width + 60 && pb.x > width + 60) || (pa.y > height + 60 && pb.y > height + 60)) continue;
    const on = allocated.has(a.id) && allocated.has(b.id);
    ctx.strokeStyle = on ? 'rgba(210,172,85,.75)' : 'rgba(77,89,115,.28)';
    ctx.beginPath(); ctx.moveTo(pa.x, pa.y); ctx.lineTo(pb.x, pb.y); ctx.stroke();
  }
  for (const node of treeNodes) {
    const p = worldToScreen(node);
    if (p.x < -30 || p.y < -30 || p.x > width + 30 || p.y > height + 30) continue;
    const on = allocated.has(node.id), isMatch = matches.has(node.id);
    const r = node.is_keystone ? 7 : node.is_notable ? 5.5 : node.is_jewel_socket ? 5 : 3.1;
    ctx.beginPath();
    ctx.arc(p.x, p.y, isMatch ? r + 4 : r, 0, Math.PI * 2);
    ctx.fillStyle = on ? '#d2ac55' : node.is_keystone ? '#4c3410' : node.is_notable ? '#1c3e66' : '#1a2435';
    ctx.fill();
    ctx.strokeStyle = isMatch ? '#f5d77b' : on ? '#fff0b8' : node.is_keystone ? '#d2ac55' : node.is_notable ? '#72a7e8' : '#3a455c';
    ctx.lineWidth = isMatch ? 2 : 1;
    ctx.stroke();
  }
  const focus = hoveredNode || selectedNode;
  if (focus) {
    const p = worldToScreen(focus);
    ctx.fillStyle = '#e5e7eb';
    ctx.font = '12px system-ui';
    ctx.fillText(focus.name, p.x + 10, p.y - 10);
  }
}

function commitAllocations(updateState = true) {
  if (updateState) {
    state.export.passives = [...allocated].map(id => ({ id }));
  }
  state.passives = selectedPassives();
  state.passive_buckets = bucketPassives(state.passives).map(b => ({ name: b.name, count: b.nodes.length, nodes: b.nodes.map(n => ({ ...n, kind: n.is_keystone ? 'keystone' : n.is_notable ? 'notable' : 'small' })) }));
  state.passive_stats = statRows(state.passives);
  updatePlannerPanels();
  renderLab();
  renderGenerator();
  renderPassives();
  renderOptimizer();
  drawTree();
}

function downloadPlannedBuild() {
  state.export.passives = [...allocated].map(id => ({ id }));
  const blob = new Blob([JSON.stringify(state.export, null, 2)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  const base = (state.export.name || 'poe2-planned-build').replace(/[^a-z0-9._-]+/gi, '_');
  a.download = base.endsWith('.build') ? base : `${base}.planned.build`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

function updatePlannerPanels() {
  const model = estimateDamageModel();
  const scoreEl = document.getElementById('canvasScore');
  if (!scoreEl) return;
  scoreEl.textContent = model.metaScore;
  document.getElementById('canvasSummary').textContent = `${model.archetype} · ${allocated.size} allocated nodes · ${model.relativeDps} relative DPS`;
  document.getElementById('canvasMetrics').innerHTML = [
    metric('DPS', Math.min(100, model.relativeDps / 18)),
    metric('Clear', model.clear),
    metric('Defense', model.defense),
    metric('Economy', model.economy),
  ].join('');
  const node = selectedNode;
  document.getElementById('nodeDetail').innerHTML = node ? `
    <div class="label">Selected Node</div>
    <div class="value" style="margin-top:6px">${esc(node.name)}</div>
    <div style="margin-top:6px"><span class="pill ${allocated.has(node.id) ? 'good' : 'warn'}">${allocated.has(node.id) ? 'Allocated' : 'Unallocated'}</span><span class="pill">Weight ${nodeWeight(node)}</span></div>
    <ul class="list">${Object.entries(node.stats || {}).map(([k,v]) => `<li><span class="code">${esc(k)}</span>: ${esc(v)}</li>`).join('') || '<li>No numeric stats.</li>'}</ul>
  ` : `<div class="label">Selected Node</div><div class="small" style="margin-top:8px">Click a node on the canvas to inspect, allocate, or refund it.</div>`;
  const suggestions = bestNodeSuggestions(8);
  document.getElementById('nodeSuggestions').innerHTML = suggestions.map(n => `<button class="pill warn" data-node="${esc(n.id)}">${esc(n.name)} · ${n.weight}</button>`).join('');
  document.querySelectorAll('[data-node]').forEach(btn => {
    btn.onclick = () => {
      const id = btn.getAttribute('data-node');
      selectedNode = treeNodeById.get(id);
      allocated.add(id);
      commitAllocations();
    };
  });
}

function bestNodeSuggestions(limit = 10) {
  return treeNodes
    .filter(node => !allocated.has(node.id) && isLegalNode(node))
    .map(node => ({ ...node, weight: nodeWeight(node) }))
    .filter(node => node.weight > 0)
    .sort((a, b) => b.weight - a.weight)
    .slice(0, limit);
}

function renderLab() {
  const model = estimateDamageModel();
  const totals = model.totals;
  const damageRows = [
    ['Relative DPS', model.relativeDps],
    ['Meta Score', model.metaScore],
    ['Clear', model.clear],
    ['Defense', model.defense],
    ['Economy', model.economy],
    ['Extra Totem Weight', model.extraTotems],
    ['Cast Speed Total', `${model.castSpeed}%`],
    ['AoE Total', `${model.aoe}%`],
    ['Gear Multiplier', `${model.gearMult}x`],
  ];
  const topStats = Object.entries(totals).sort((a,b) => Math.abs(b[1]) - Math.abs(a[1])).slice(0, 18);
  document.getElementById('view-lab').innerHTML = `
    <div class="grid">
      <div class="card span-4">
        <div class="label">Live Damage Model</div>
        <div class="damage-big" style="margin-top:8px">${model.relativeDps}</div>
        <div class="small">${esc(model.archetype)} · relative DPS, not exact PoB simulation</div>
        ${metric('Meta', model.metaScore)}
        ${metric('Clear', model.clear)}
        ${metric('Defense', model.defense)}
        ${metric('Economy', model.economy)}
      </div>
      <div class="card span-4">
        <div class="label">Current Multipliers</div>
        <div style="margin-top:8px">${damageRows.map(([k,v]) => `<div class="kv"><span class="small">${esc(k)}</span><strong>${esc(v)}</strong></div>`).join('')}</div>
      </div>
      <div class="card span-4">
        <div class="label">Top Allocated Stat Totals</div>
        <div class="bar-list" style="margin-top:10px">${topStats.map(([k,v]) => `<div class="kv"><span class="small code">${esc(k)}</span><strong>${esc(Math.round(v * 100) / 100)}</strong></div>`).join('')}</div>
      </div>
      <div class="card span-12">
        <div class="label">What This Lab Can And Cannot Measure</div>
        <ul class="list">
          <li>Measures relative strength from allocated passive stats, totem count signals, cast speed, AoE, spell levels, Spirit, and gear flags.</li>
          <li>Good for comparing build experiments inside this planner.</li>
          <li>Not yet a full PoB combat engine: it does not simulate every hit table, ailment threshold, enemy config, stage count, or exact skill gem level math.</li>
        </ul>
      </div>
    </div>`;
}

function allCurrentSkillNames() {
  const names = new Set(state.skills.map(s => s.name));
  state.skills.forEach(s => (s.supports || []).forEach(sup => names.add(sup.name)));
  return names;
}

function selectedBuild() {
  return (INDEXES.rankings || []).find(b => Number(b.rank) === Number(selectedBuildRank)) || (INDEXES.rankings || [])[0] || {};
}

function buildSkillPackage(build) {
  return [build.primary_skill].concat(build.secondary_skills || []).filter(Boolean);
}

function buildPassivePriorities(build) {
  const tags = new Set((build.tags || []).map(x => String(x).toLowerCase()));
  const priorities = [];
  if (tags.has('totem')) priorities.push('Totem damage, totem cast speed, extra totem limit, totem AoE');
  if (tags.has('area')) priorities.push('Area of effect and area damage clusters');
  if (tags.has('projectile')) priorities.push('Projectile speed, chain/fork behavior, projectile damage');
  if (tags.has('cold')) priorities.push('Cold damage, freeze buildup, exposure support');
  if (tags.has('lightning')) priorities.push('Lightning damage, shock chance/effect, cast speed');
  if (tags.has('fire')) priorities.push('Fire damage, ignite/detonation payoff, exposure');
  if (tags.has('spell')) priorities.push('Spell level, spell damage, cast speed, mana sustain');
  if (tags.has('attack')) priorities.push('Weapon DPS, attack speed, accuracy, conversion');
  if (!priorities.length) priorities.push('Scale the primary skill tags first, then solve defense and mana');
  return priorities;
}

function buildGearPriorities(build) {
  const tags = new Set((build.tags || []).map(x => String(x).toLowerCase()));
  const gear = ['Cap elemental resistances and keep chaos resistance respectable'];
  if (tags.has('spell')) gear.unshift('+levels to relevant spell skills, spell damage, cast speed');
  if (tags.has('attack')) gear.unshift('High weapon DPS base matching the skill weapon type');
  if (tags.has('totem')) gear.push('Spirit breakpoints and any totem-specific scaling available');
  if (tags.has('projectile')) gear.push('Projectile modifiers where available');
  if (build.components?.screenwide_aoe >= 85) gear.push('Do not overuse concentrated-area tradeoffs while mapping');
  gear.push('Movement speed boots for divine/hour efficiency');
  return gear;
}

function compareBuildToCurrent(build) {
  const current = allCurrentSkillNames();
  const pack = buildSkillPackage(build);
  const overlap = pack.filter(skill => current.has(skill));
  const classMatch = build.class === 'Druid' && state.evaluation.ascendancy === build.ascendancy;
  const ascMatch = state.evaluation.ascendancy === build.ascendancy;
  let verdict = 'Different archetype';
  if (overlap.length === pack.length && ascMatch) verdict = 'Very close to current build';
  else if (overlap.length && ascMatch) verdict = 'Same ascendancy, partial skill overlap';
  else if (ascMatch) verdict = 'Same ascendancy, different skill package';
  else if (classMatch) verdict = 'Same class family';
  return { overlap, missing: pack.filter(skill => !current.has(skill)), verdict };
}

function ratingBlock(label, value) {
  const v = Number(value || 0);
  return `<div class="rating"><div class="label">${esc(label)}</div><strong>${v.toFixed(0)}</strong>${metric(label, v)}</div>`;
}

function renderBuildBrowser(filterText = '') {
  const builds = (INDEXES.rankings || []).filter(b => {
    const q = filterText.trim().toLowerCase();
    if (!q) return true;
    return `${b.archetype} ${b.class} ${b.ascendancy} ${b.primary_skill} ${(b.secondary_skills || []).join(' ')} ${(b.tags || []).join(' ')}`.toLowerCase().includes(q);
  });
  const build = selectedBuild();
  document.getElementById('view-builds').innerHTML = `
    <div class="build-browser">
      <div class="card">
        <div class="label">Build Browser</div>
        <input id="buildSearch" class="search" style="width:100%;margin:10px 0" placeholder="Search builds: oracle, totem, aoe, spear...">
        <div class="build-list" id="buildList">
          ${builds.slice(0,80).map(b => renderBuildPick(b)).join('')}
        </div>
      </div>
      <div id="buildDetail">${renderBuildDetail(build)}</div>
    </div>`;
  const input = document.getElementById('buildSearch');
  input.value = filterText;
  input.addEventListener('input', () => renderBuildBrowser(input.value));
  document.querySelectorAll('[data-build-rank]').forEach(btn => {
    btn.addEventListener('click', () => {
      selectedBuildRank = Number(btn.getAttribute('data-build-rank'));
      renderBuildBrowser(document.getElementById('buildSearch')?.value || '');
    });
  });
  document.querySelectorAll('[data-jump-generator]').forEach(btn => {
    btn.addEventListener('click', () => switchView('generator'));
  });
}

function renderBuildPick(build) {
  const active = Number(build.rank) === Number(selectedBuildRank) ? ' active' : '';
  const conf = build.confidence?.score ?? 0;
  return `
    <button class="build-pick${active}" data-build-rank="${esc(build.rank)}">
      <div class="build-pick-title">#${esc(build.rank)} ${esc(build.archetype)}</div>
      <div class="build-pick-meta">${esc(build.class)} / ${esc(build.ascendancy)} · score ${Number(build.build_score || 0).toFixed(1)} · conf ${Number(conf).toFixed(0)} · AoE ${Number(build.components?.screenwide_aoe || 0).toFixed(0)}</div>
      <div style="margin-top:6px">${buildSkillPackage(build).map(s => `<span class="pill good">${esc(s)}</span>`).join('')}</div>
    </button>`;
}

function renderBuildDetail(build) {
  if (!build || !build.archetype) return `<div class="card">No build selected.</div>`;
  const pack = buildSkillPackage(build);
  const cmp = compareBuildToCurrent(build);
  const conf = build.confidence || {};
  const cats = build.category_scores || {};
  const comps = build.components || {};
  const source = build.source_url ? `<a class="btn" href="${esc(build.source_url)}" target="_blank">Open Source</a>` : '';
  return `
    <div class="build-hero">
      <div style="display:flex;justify-content:space-between;gap:14px;align-items:start;flex-wrap:wrap">
        <div>
          <div class="label">Build Guide</div>
          <h2 style="margin:6px 0 4px;color:var(--text);font-size:1.5rem">${esc(build.archetype)}</h2>
          <div class="small">${esc(build.class)} / ${esc(build.ascendancy)} · ${esc(build.style || 'generated build')} · ${esc(build.source_type || 'data')}</div>
          <div style="margin-top:10px">${pack.map(s => `<span class="pill good">${esc(s)}</span>`).join('')}</div>
        </div>
        <div style="text-align:right">
          <div class="damage-big">${Number(build.build_score || 0).toFixed(1)}</div>
          <div class="label">Build Score</div>
          <div style="margin-top:8px">${source}<button class="btn" data-jump-generator="${esc(build.rank)}">Use As Study Target</button></div>
        </div>
      </div>
      <div class="ratings">
        ${ratingBlock('Damage', comps.damage)}
        ${ratingBlock('Clear', comps.clear)}
        ${ratingBlock('AoE', comps.screenwide_aoe)}
        ${ratingBlock('Boss', comps.boss)}
        ${ratingBlock('Defense', comps.defense)}
        ${ratingBlock('Economy', comps.economy)}
      </div>
    </div>
    <div class="guide-layout">
      <div class="guide-section">
        <div class="label">Why It Is Strong</div>
        <ul class="list">${(build.reasons || []).map(x => `<li>${esc(x)}</li>`).join('') || '<li>Raw model found a high composite score.</li>'}</ul>
      </div>
      <div class="guide-section">
        <div class="label">Risks / Cautions</div>
        <ul class="list">${(build.cautions || conf.risks || []).map(x => `<li>${esc(x)}</li>`).join('') || '<li>No major risks recorded.</li>'}</ul>
      </div>
      <div class="guide-section">
        <div class="label">Skill Setup</div>
        <ul class="list">
          <li><strong>Main:</strong> ${esc(build.primary_skill || 'Unknown')}</li>
          ${(build.secondary_skills || []).map((s, i) => `<li><strong>Support engine ${i + 1}:</strong> ${esc(s)}</li>`).join('')}
          <li><strong>Tags:</strong> ${(build.tags || []).slice(0,12).map(t => `<span class="pill">${esc(t)}</span>`).join('')}</li>
        </ul>
      </div>
      <div class="guide-section">
        <div class="label">Passive Priorities</div>
        <ul class="list">${buildPassivePriorities(build).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
      </div>
      <div class="guide-section">
        <div class="label">Gear Priorities</div>
        <ul class="list">${buildGearPriorities(build).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
      </div>
      <div class="guide-section">
        <div class="label">Compare To My Current Build</div>
        <div style="margin-top:8px"><span class="pill ${cmp.overlap.length ? 'good' : 'warn'}">${esc(cmp.verdict)}</span></div>
        <div class="small" style="margin-top:8px">Overlap: ${cmp.overlap.map(x => `<span class="pill good">${esc(x)}</span>`).join('') || 'none'}</div>
        <div class="small" style="margin-top:8px">Missing: ${cmp.missing.map(x => `<span class="pill warn">${esc(x)}</span>`).join('') || 'none'}</div>
      </div>
      <div class="guide-section">
        <div class="label">Confidence</div>
        <div class="damage-big" style="font-size:1.6rem;margin-top:6px">${Number(conf.score || 0).toFixed(0)}</div>
        <div class="small">Tier ${esc(conf.tier || 'Unknown')} · Start risk ${esc(conf.start_risk || 'Unknown')} · Start-now ${Number(conf.start_now_score || 0).toFixed(0)}</div>
        <ul class="list">${(conf.evidence || []).slice(0,6).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
      </div>
      <div class="guide-section">
        <div class="label">Category Scores</div>
        <div style="margin-top:8px">
          ${Object.entries(cats).map(([k,v]) => `<div class="kv"><span class="small">${esc(k.replaceAll('_',' '))}</span><strong>${Number(v || 0).toFixed(1)}</strong></div>`).join('')}
        </div>
      </div>
    </div>`;
}

function simulateAddNodes(nodes) {
  const old = new Set(allocated);
  nodes.forEach(n => allocated.add(n.id));
  const model = estimateDamageModel();
  allocated = old;
  return model;
}

function generateMetaIdeas() {
  const current = estimateDamageModel();
  const bestNodes = bestNodeSuggestions(16);
  const byTheme = {
    'Totem Damage Stack': /totem_damage|damage_\+%_while_totem_active|additional_totems_allowed/,
    'Totem Speed Clear': /totem_skill_cast_speed|summon_totem_cast_speed|area_of_effect|totem_skill_area/,
    'Crit Endgame Pivot': /critical|crit|spell_damage|cast_speed/,
    'Tanky ES Mapper': /energy_shield|maximum_all_elemental_resistances|resistance|totem_life/,
    'Mana / Spirit Stabilizer': /mana|spirit/,
  };
  const ideas = [];
  for (const [theme, rx] of Object.entries(byTheme)) {
    const nodes = treeNodes
      .filter(n => !allocated.has(n.id) && isLegalNode(n) && Object.keys(n.stats || {}).some(k => rx.test(k)))
      .map(n => ({ ...n, weight: nodeWeight(n) }))
      .filter(n => n.weight > 0)
      .sort((a,b) => b.weight - a.weight)
      .slice(0, 8);
    const sim = simulateAddNodes(nodes.slice(0, 5));
    ideas.push({ theme, nodes, sim, delta: sim.relativeDps - current.relativeDps, clearDelta: sim.clear - current.clear, defenseDelta: sim.defense - current.defense });
  }
  const rawBuilds = (INDEXES.rankings || []).slice(0, 12).map(b => ({
    rank: b.rank,
    theme: b.archetype,
    source: `${b.class} / ${b.ascendancy}`,
    score: b.build_score,
    clear: b.components?.clear || 0,
    aoe: b.components?.screenwide_aoe || 0,
    confidence: b.confidence?.score || 0,
    skills: [b.primary_skill].concat(b.secondary_skills || []).filter(Boolean),
    reason: (b.reasons || []).slice(0, 2).join(' · '),
  }));
  return { ideas: ideas.sort((a,b) => (b.delta + b.clearDelta + b.defenseDelta) - (a.delta + a.clearDelta + a.defenseDelta)), rawBuilds, bestNodes };
}

function renderGenerator() {
  const { ideas, rawBuilds, bestNodes } = generateMetaIdeas();
  document.getElementById('view-generator').innerHTML = `
    <div class="grid">
      <div class="card span-12">
        <div class="label">Meta Experiment Generator</div>
        <div class="small" style="margin-top:6px">These are not copied online builds. They are generated from your current allocation plus raw node/build scoring. Use them as hypotheses, then test on the canvas.</div>
      </div>
      <div class="card span-12">
        <div class="label">Generated Passive Experiments</div>
        <div class="gen-grid" style="margin-top:10px">${ideas.map((idea, idx) => `
          <div class="idea">
            <div class="idea-title">${esc(idea.theme)}</div>
            <div class="small" style="margin-top:4px">Simulated: DPS ${idea.delta >= 0 ? '+' : ''}${idea.delta}, Clear ${idea.clearDelta >= 0 ? '+' : ''}${idea.clearDelta}, Defense ${idea.defenseDelta >= 0 ? '+' : ''}${idea.defenseDelta}</div>
            <div style="margin-top:8px">${idea.nodes.slice(0,6).map(n => `<button class="pill warn" data-node="${esc(n.id)}">${esc(n.name)} · ${n.weight}</button>`).join('')}</div>
            <button class="btn" style="margin-top:10px" data-apply-idea="${idx}">Apply Top 5</button>
          </div>`).join('')}</div>
      </div>
      <div class="card span-5">
        <div class="label">Best Single Nodes</div>
        <div style="margin-top:8px">${bestNodes.slice(0,12).map(n => `<button class="pill warn" data-node="${esc(n.id)}">${esc(n.name)} · ${n.weight}</button>`).join('')}</div>
      </div>
      <div class="card span-7">
        <div class="label">Raw Model Archetypes To Study</div>
        <div class="gen-grid" style="margin-top:10px">${rawBuilds.map(b => `
          <div class="idea click-card" data-open-build="${esc(b.rank)}">
            <div class="idea-title">${esc(b.theme)}</div>
            <div class="small">${esc(b.source)} · Score ${Number(b.score || 0).toFixed(1)} · Conf ${Number(b.confidence || 0).toFixed(0)} · AoE ${Number(b.aoe || 0).toFixed(0)}</div>
            <div style="margin-top:7px">${b.skills.map(s => `<span class="pill good">${esc(s)}</span>`).join('')}</div>
            <div class="small" style="margin-top:7px">${esc(b.reason || 'raw data candidate')}</div>
            <button class="btn" style="margin-top:10px" data-open-build="${esc(b.rank)}">Open Guide</button>
          </div>`).join('')}</div>
      </div>
    </div>`;
  document.querySelectorAll('[data-node]').forEach(btn => {
    btn.onclick = () => {
      const id = btn.getAttribute('data-node');
      selectedNode = treeNodeById.get(id);
      allocated.add(id);
      commitAllocations();
    };
  });
  document.querySelectorAll('[data-apply-idea]').forEach(btn => {
    btn.onclick = () => {
      const idea = ideas[Number(btn.getAttribute('data-apply-idea'))];
      (idea.nodes || []).slice(0,5).forEach(n => allocated.add(n.id));
      commitAllocations();
    };
  });
  document.querySelectorAll('[data-open-build]').forEach(btn => {
    btn.onclick = event => {
      event.stopPropagation();
      selectedBuildRank = Number(btn.getAttribute('data-open-build'));
      renderBuildBrowser();
      switchView('builds');
    };
  });
}

function bucketPassives(passives) {
  const names = ['Core Keystones','Ascendancy','Totems','Energy Shield / Defense','Mana / Spirit','Damage / AoE','Attributes / Travel','Other'];
  const buckets = Object.fromEntries(names.map(n => [n, []]));
  passives.forEach(p => {
    const stats = Object.keys(p.stats || {}).join(' ').toLowerCase();
    const id = String(p.id || '').toLowerCase();
    if (p.is_keystone) buckets['Core Keystones'].push(p);
    else if (id.includes('ascendancy')) buckets['Ascendancy'].push(p);
    else if (id.includes('totem') || stats.includes('totem')) buckets.Totems.push(p);
    else if (/energy_shield|resistance|armour|evasion|life/.test(stats)) buckets['Energy Shield / Defense'].push(p);
    else if (/mana|spirit/.test(stats)) buckets['Mana / Spirit'].push(p);
    else if (/damage|area|critical|cast_speed|cold|lightning|spell/.test(stats)) buckets['Damage / AoE'].push(p);
    else if (/strength|dexterity|intelligence|attribute/.test(id)) buckets['Attributes / Travel'].push(p);
    else buckets.Other.push(p);
  });
  return names.map(name => ({ name, nodes: buckets[name] })).filter(b => b.nodes.length);
}

function statRows(passives) {
  const totals = {};
  passives.forEach(p => Object.entries(p.stats || {}).forEach(([k,v]) => { if (typeof v === 'number') totals[k] = (totals[k] || 0) + v; }));
  return Object.entries(totals).sort((a,b) => Math.abs(b[1]) - Math.abs(a[1])).slice(0,28).map(([stat,value]) => ({ stat, value }));
}

function renderPassives() {
  const buckets = state.passive_buckets || bucketPassives(state.passives);
  const rows = state.passive_stats || statRows(state.passives);
  const max = Math.max(1, ...rows.map(r => Math.abs(r.value)));
  document.getElementById('view-passives').innerHTML = `
    <div class="grid">
      <div class="card span-7"><div class="tree-cloud">${buckets.map(bucket => `
        <div class="bucket"><div class="bucket-head"><span>${esc(bucket.name)}</span><span>${bucket.count || bucket.nodes.length}</span></div>
        <div class="nodes">${bucket.nodes.map(n => `<span class="node ${n.kind || (n.is_keystone ? 'keystone' : n.is_notable ? 'notable' : 'small')}" title="${esc(Object.entries(n.stats || {}).map(([k,v]) => `${k}: ${v}`).join('\\n'))}">${esc(n.name)}</span>`).join('')}</div></div>`).join('')}</div></div>
      <div class="card span-5"><div class="label">Top Passive Stat Totals</div><div class="bar-list" style="margin-top:10px">${rows.map(r => {
        const pct = Math.abs(r.value) / max * 100;
        return `<div class="stat-row"><div class="small">${esc(r.stat)}</div><div class="track"><div class="fill" style="width:${pct}%"></div></div><div class="small" style="text-align:right">${esc(r.value)}</div></div>`;
      }).join('')}</div></div>
    </div>`;
}

function renderOptimizer() {
  const ev = state.evaluation, pal = ev.palsteron_totem, gear = state.gear_flags;
  const checks = [
    ['Core skills online', pal.core_missing.length === 0, `${pal.core_present.length}/5 present`],
    ['Core tree online', pal.tree_missing.length === 0, `${pal.tree_present.length}/4 present`],
    ['Spirit breakpoint', gear.flat_spirit_estimate >= 225, `${gear.flat_spirit_estimate} flat Spirit before ${gear.increased_spirit_percent}% increased`],
    ['Movement speed boots', gear.has_boot_movement_speed, 'Needed for divine/hour mapping'],
    ['+3 spell weapon', gear.has_plus_three_spell_weapon, 'Strong current carry item'],
    ['Crit-swap weapon', gear.has_spell_crit_weapon, 'Needed later with crit damage jewels'],
    ['Rakiata mode', gear.has_rakiatas_flow, 'If equipped, remove/rethink resistance reduction'],
  ];
  document.getElementById('view-optimizer').innerHTML = `
    <div class="grid">
      <div class="card span-6"><div class="label">Checklist</div><ul class="list">${checks.map(([name, ok, note]) => `<li><span class="pill ${ok ? 'good' : 'warn'}">${ok ? 'OK' : 'TODO'}</span> <strong>${esc(name)}</strong> - ${esc(note)}</li>`).join('')}</ul></div>
      <div class="card span-6"><div class="label">Findings</div><ul class="list">${(ev.findings || []).map(x => `<li>${esc(x)}</li>`).join('')}</ul><div class="label" style="margin-top:12px">Next Steps</div><ul class="list">${(ev.next_steps || []).map(x => `<li>${esc(x)}</li>`).join('')}</ul></div>
      <div class="card span-12"><div class="label">Spell Totem Links</div><div style="margin-top:8px">${(pal.spell_totem_supports || []).map(x => `<span class="pill good">${esc(x)}</span>`).join('')}</div><div class="label" style="margin-top:12px">Entangle Links</div><div style="margin-top:8px">${(pal.entangle_supports || []).map(x => `<span class="pill good">${esc(x)}</span>`).join('')}</div></div>
    </div>`;
}

function switchView(view) {
  document.querySelectorAll('.tab').forEach(b => b.classList.toggle('active', b.dataset.view === view));
  document.querySelectorAll('.view').forEach(v => v.classList.toggle('active', v.id === `view-${view}`));
  if (view === 'canvas') {
    setTimeout(() => {
      const fitButton = document.getElementById('fitTree');
      if (fitButton) fitButton.click();
      const canvas = document.getElementById('treeCanvas');
      if (!canvas || !canvasView) return;
      const rect = canvas.getBoundingClientRect();
      canvas.width = Math.max(600, Math.floor(rect.width * devicePixelRatio));
      canvas.height = Math.floor(720 * devicePixelRatio);
      drawTree();
    }, 0);
  }
}

document.querySelectorAll('.tab').forEach(btn => btn.addEventListener('click', () => {
  switchView(btn.dataset.view);
}));

document.getElementById('reloadBtn').addEventListener('click', () => {
  state = structuredClone(EMBEDDED);
  syncAllocatedFromState();
  renderAll();
});

document.getElementById('fileInput').addEventListener('change', async event => {
  const file = event.target.files && event.target.files[0];
  if (!file) return;
  const parsed = JSON.parse(await file.text());
  state = enrichFromExport(parsed, file.name);
  syncAllocatedFromState();
  renderAll();
});

renderAll();
</script>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("build_file", type=Path, nargs="?", default=DEFAULT_BUILD)
    parser.add_argument("--output", type=Path, default=DEST)
    args = parser.parse_args()
    render(args.build_file, args.output)
    print(f"HTML written to: {args.output}")


if __name__ == "__main__":
    main()
