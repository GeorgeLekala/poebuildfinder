#!/usr/bin/env python3
"""
Reads poe2_rankings.json and generates a self-contained HTML report.
Run: python3 visualize.py
Then open poe2_rankings.html in your browser.
"""
import json, webbrowser
from pathlib import Path

SRC  = Path(__file__).parent / "poe2_rankings.json"
DEST = Path(__file__).parent / "poe2_rankings.html"

with open(SRC) as f:
    data = json.load(f)

json_blob = json.dumps(data)

# ── Community-validated build guides for top 5 ascendancies ──────────────────
# Source: Mobalytics 0.5 tier list + community consensus (Fubgun, Ruetoo, etc.)
# "model_note" explains where our raw-data model agrees/diverges and why.

GUIDES = [
    {
        "class_name": "Ranger",
        "ascendancy": "Deadeye",
        "community_tier": "S",
        "pool_color": "green",
        "model_top_skill": "Spear of Solaris",
        "model_score": 4.743,
        "community_skill": "Ice Shot",
        "model_note": "Model ranks Spear of Solaris #1 for DEX (27.15x base mult, score 4.74). Community picks Ice Shot instead — both are in the data, but Spear requires lvl 90 AND building Glory stacks via freeze/shock/ignite, making it a late-game spike not a league starter. Our access penalty (x0.25 for lvl 90) is not steep enough to overcome that 27x multiplier. Ice Shot (12.5x mult, same lvl req) wins in practice because freeze provides free defense the model does not capture.",
        "league": {
            "skill": "Ice Shot",
            "supports": ["Added Cold Damage", "Greater Multiple Projectiles", "Concentrated Effect", "Elemental Focus"],
            "passives": ["Projectile damage cluster", "Cold penetration", "Attack speed nodes near Ranger start", "Evasion for defense"],
            "gear": ["Any bow 200+ pDPS", "Quiver: crit chance or attack speed", "Resist cap on boots/rings", "No uniques needed"],
            "playstyle": "Ice Shot for pack clear — freezes entire screens. Use Snipe for boss single-target. Deadeye Gathering Winds gives free Tailwind on kills. Very high movement speed makes campaign feel effortless.",
            "pros": ["Fast campaign", "Freeze = no retaliation = safe", "High mobility", "Works with any bow"],
            "cons": ["Defenses weak in early maps until freeze caps", "Needs crit investment after campaign"],
        },
        "endgame": {
            "skill": "Ice Shot + Barrage (boss)",
            "key_items": ["Harbinger Bow", "Drillneck quiver", "Atziri's Acuity (crit cap)"],
            "asc_nodes": ["Gathering Winds — Tailwind on kill", "Far Shot — 60% more dmg at distance", "Endless Munitions — +2 projectiles"],
            "evolved": "Swap Ice Shot for Barrage on pinnacle bosses. Stack crit to 95%+ for guaranteed freeze on every hit. Hydrosphere trick: create sphere at boss, Barrage bounces for 2x hits.",
            "ceiling": "Very high — projectile scaling has effectively no ceiling with the right quiver + crit investment.",
        },
    },
    {
        "class_name": "Monk",
        "ascendancy": "Martial Artist",
        "community_tier": "S",
        "pool_color": "green",
        "model_top_skill": "Spear of Solaris",
        "model_score": 4.743,
        "community_skill": "Whirling Assault",
        "model_note": "Model assigns Monk to the shared DEX pool and ranks Spear of Solaris #1 — but Whirling Assault is NOT in the raw gem data at all. It is unlocked exclusively through the Martial Artist ascendancy tree, not as a droppable gem. This is a hard data gap: the model simply cannot see ascendancy-exclusive skills.",
        "league": {
            "skill": "Whirling Assault + Tempest Bell",
            "supports": ["Melee Physical Damage", "Brutality", "Fortify", "Rage"],
            "passives": ["Strength stacking (Vorana keystone path)", "Attack speed", "Armour/Evasion hybrid nodes", "Combo generation"],
            "gear": ["Quarterstaff with high physical DPS", "Belt with Strength", "Rings: Strength + Life", "No uniques required"],
            "playstyle": "Spin through packs with Whirling Assault generating combo points. Drop Tempest Bell on bosses and detonate with Whirling Assault for massive burst. Almost zero button presses for pack clear.",
            "pros": ["Best-in-slot clear speed in 0.5", "Extremely tanky via Vorana keystone (Strength to ES)", "Combo system rewards skilled play", "Works with near-zero gear investment"],
            "cons": ["Quarterstaff is the only viable weapon type", "Tempest Bell positioning is critical for boss burst damage"],
        },
        "endgame": {
            "skill": "Whirling Assault + Tempest Bell + Rain of Arrows (combo builder)",
            "key_items": ["Facebreaker gloves", "Vorana's March boots", "Strength-stacking jewels (2000+ STR target)"],
            "asc_nodes": ["Iron Fist — Strength adds attack damage", "Untouchable — dodge on kill", "Resonance — combo synergy bonus"],
            "evolved": "Facebreaker + Vorana keystone: Strength to ES shield that doubles as damage via Iron Will. Rain of Arrows passively builds combo during clear. Endgame goal: 2000+ Strength for both max damage and near-infinite ES.",
            "ceiling": "Highest ceiling of all S-tier builds. Strength stacking has no soft cap.",
        },
    },
    {
        "class_name": "Mercenary",
        "ascendancy": "Tactician",
        "community_tier": "S",
        "pool_color": "gold",
        "model_rank": 1,
        "model_top_skill": "Requiem",
        "model_score": 90.79,
        "community_skill": "Galvanic Shards (community) / Requiem (model #1)",
        "model_note": "In the updated 0.5 model, Requiem scores 90.79 — the highest composite build score across all 1,497 builds evaluated. Galvanic Shards and Stormblast Bolt are community-confirmed S-tier but absent from the PoB data files (crossbow-specific skill tables), so the model cannot directly compare them. Requiem is fully present in game data: 300–936% attack damage at 400% attack speed with no ammo cost during its 12-second window. The model awards Requiem a top gear_adjusted_score of 96.1, reflecting minimal gear dependency — any crossbow works. Community S-tier for Tactician validates the class, and Requiem is a legitimate alternative to Galvanic Shards that rewards knowledge of its charge mechanic.",
        "league": {
            "skill": "Requiem + Projectile Chain",
            "supports": ["Concentrated Area", "Multishot I", "Elemental Armament I", "Cold Exposure", "Embitter"],
            "passives": ["Cold damage nodes", "Projectile damage cluster near Mercenary start", "Attack speed nodes", "Armour/Evasion hybrid (Polish That Gear path)"],
            "gear": ["Any crossbow — Requiem has no ammo cost during burst window", "Armour/Evasion chest (Tactician scales both)", "Life + cold res rings", "No uniques required — this is the point"],
            "playstyle": "Requiem passively accumulates anguish (3.33/sec) while you use other crossbow skills. At 100 anguish (~30 sec), activate Requiem to enter a 12-second free-fire window: 400% attack speed, 300–936% damage, no ammo consumed, 60% physical-to-cold conversion. Projectile Chain bounces each shot for multi-target coverage. Between Requiem windows, use Permafrost Bolts or Fragmentation Rounds. Tactician's 'A Solid Plan' node halves Spirit reservation — run 4+ buffs easily.",
            "pros": ["#1 model score (90.79) across all 1,497 builds evaluated", "No ammo cost during burst — immune to reload downtime", "60% cold conversion enables freeze stacking", "Works with literally any crossbow — zero gear dependency", "Tactician Spirit economy lets you stack multiple persistent buffs"],
            "cons": ["~30-second ramp time to charge anguish between windows", "Requires learning when to save Requiem for elite/boss encounters", "Weaker than Galvanic Shards for moment-to-moment clear outside burst window"],
        },
        "endgame": {
            "skill": "Requiem + Projectile Chain + Cold Exposure (bossing) / Galvanic Shards (fast clear)",
            "key_items": ["Crossbow with high physical DPS (converts to cold via Requiem)", "Cold conversion helmet enchant", "Freeze-chance rings (cap freeze threshold)", "Dialla's Desire (boosts Supporting Fire side-bar)"],
            "asc_nodes": ["Unleash Hell! — grants Supporting Fire (passive screen-wide minion arrows)", "A Solid Plan — 50% less Spirit reservation, run 4-6 buffs simultaneously", "Polish That Gear — Deflection = 20% Armour, Evasion → Ailment Threshold", "Right Where We Want Them — Pin disables enemies, Projectile Damage builds Pin"],
            "evolved": "Supporting Fire (from Unleash Hell!) rains arrows passively — combine with Requiem burst for overlapping damage. Stack Strength for Supporting Fire damage scaling while cold damage nodes buff Requiem. Late endgame: transition to freeze capping with Execute II support — frozen enemies at low life are instantly killed. A Solid Plan node means you can run Mirage Archer, Herald of Ice, Lingering Illusion, and Grace simultaneously.",
            "ceiling": "Model-predicted best-in-slot starter. Cold freeze ceiling is very high — freeze capped enemies with 936% damage Requiem hits in endgame are comparable to Deadeye Ice Shot burst.",
        },
    },
    {
        "class_name": "Druid",
        "ascendancy": "Spirit Walker",
        "community_tier": "S",
        "pool_color": "mix",
        "model_top_skill": "Incinerate",
        "model_score": 4.360,
        "community_skill": "Twister (Whirling Slash)",
        "model_note": "Model assigns Druid to INT+STR pools and ranks Incinerate #1. But Twister IS in the raw data (DEX pool, 5.29x base mult, confirmed present). The mismatch: Druid's CLASS_MAP maps to int+str pools, so the model never considers DEX skills for Druid. Fixable data mapping issue. Twister also has a low raw multiplier (5.29x) — its real damage comes from the combo explosion mechanic which multiplies effective output 3-5x, but that is not encoded in the raw game files.",
        "league": {
            "skill": "Twister (via Whirling Slash combo)",
            "supports": ["Melee Physical Damage", "Elemental Damage with Attacks", "Fortify", "Faster Attacks"],
            "passives": ["Attack speed (Ranger start side)", "Evasion/ES hybrid", "Cold damage nodes", "Combo duration"],
            "gear": ["Spear with high APS (attacks per second is key)", "Evasion chest", "Freeze duration rings", "Life + resist standard"],
            "playstyle": "Build 3 combo charges then release Twister explosion. Beast companion (wolf) runs ahead at 200% move speed killing stragglers while you loot. Freeze provides safety. Incredibly fast campaign.",
            "pros": ["Fastest campaign of any S-tier build", "Freeze provides free defense", "Wolf companion kills while you loot", "Scales into endgame with almost no changes"],
            "cons": ["Combo mechanic awkward in small arenas", "Struggles on Arbiter (large arena) and some pinnacle fights"],
        },
        "endgame": {
            "skill": "Twister (duration stacked) + Beast Master variant",
            "key_items": ["Unique spear with cold conversion", "Beast companion jewels (300% crit mod)", "Parry shield (boss debuff)"],
            "asc_nodes": ["Beast Bond — companion damage scaling", "Nature's Wrath — cold conversion", "Pack Leader — wolf pack summoning"],
            "evolved": "Fish for Beast companions with 300% crit chance mod. Parry debuffs bosses with crit weakness for massive burst windows. Duration-stacking variant layers Twister clouds for persistent DoT. Beast Master: stand back and let companions do the work.",
            "ceiling": "Very high — beast crit fishing produces absurd burst. Top 2 endgame variant after Monk.",
        },
    },
    {
        "class_name": "Witch",
        "ascendancy": "Infernalist",
        "community_tier": "S",
        "pool_color": "int",
        "model_top_skill": "Incinerate",
        "model_score": 4.360,
        "community_skill": "Essence Drain (league) / CoC Comet (endgame)",
        "model_note": "Incinerate scores 4.36 in our model (0.25s cast, 6% crit). Community starts with Essence Drain — confirmed in data (0.8s cast, 7% crit, 344 mana, model score 3.2). Comet is in data (1.0s cast, 13% crit, 1049 mana) but scores poorly due to massive mana cost. The real Infernalist power — Demon Form transformation and Cast-on-Crit triggers — are ascendancy mechanics with zero presence in the raw gem files.",
        "league": {
            "skill": "Essence Drain + Contagion",
            "supports": ["Void Manipulation", "Controlled Destruction", "Swift Affliction", "Efficacy"],
            "passives": ["Chaos damage / DoT multi", "Spell damage", "Life + mana regen nodes", "Curse effectiveness"],
            "gear": ["Any wand or sceptre with chaos/spell damage", "Life + resist gear", "No uniques needed — most beginner-friendly starter"],
            "playstyle": "Cast Contagion (AoE debuff) then Essence Drain — when the ED target dies, Contagion spreads the DoT to all nearby enemies instantly. No positioning required. Demon Mommy (Infernalist demon form) provides massive damage burst and built-in dash.",
            "pros": ["Most beginner-friendly league start", "Kills off-screen safely via DoT spread", "Great sustain via Infernalist recoup buff", "Multiple endgame build paths (chaos DoT, minions, CoC)"],
            "cons": ["No burst damage — rares and bosses die slowly", "Campaign can feel slow versus the DEX S-tiers"],
        },
        "endgame": {
            "skill": "Cast on Crit Comet",
            "key_items": ["Nebuloch mace (Infernalist interaction)", "High crit wand", "Low Life gear set (35% life reserved for ES buffer)"],
            "asc_nodes": ["Demon Form — transformation with massive multipliers", "Recoup — life-to-ES on hit", "Pyromaniac — ignite explosion chains"],
            "evolved": "Transition to CoC Comet: trigger Comet on every critical strike. Stack crit to 80%+ base. Nebuloch gives unique Infernalist interactions. Low Life variant: reserve 35% life for massive ES buffer plus low-life damage multipliers. Arguably the highest single-target DPS in 0.5 with full investment.",
            "ceiling": "Extreme — CoC Comet at full investment is the highest single-target DPS build in 0.5.",
        },
    },
]

# ── Render guide HTML ─────────────────────────────────────────────────────────

def tier_badge(tier):
    colors = {"S": "#ffd700", "A": "#5b9bd5", "B": "#5bbf8a", "C": "#a07bd5", "D": "#e05252"}
    c = colors.get(tier, "#888")
    return f'<span style="background:{c};color:#000;font-size:0.7rem;font-weight:800;padding:2px 8px;border-radius:3px">{tier}-TIER</span>'

def model_rank_badge(rank):
    icons = {1: "&#127775;", 2: "&#129352;", 3: "&#129353;"}
    icon = icons.get(rank, f"#{rank}")
    bg = {1: "#2a1a00", 2: "#1a1a1a", 3: "#1a0e00"}.get(rank, "#111")
    border = {1: "#c8a84b", 2: "#9a9a9a", 3: "#cd7f32"}.get(rank, "#555")
    color = {1: "#c8a84b", 2: "#c0c0c0", 3: "#cd7f32"}.get(rank, "#aaa")
    label = {1: "MODEL #1", 2: "MODEL #2", 3: "MODEL #3"}.get(rank, f"MODEL #{rank}")
    return f'<span style="background:{bg};color:{color};border:1px solid {border};font-size:0.68rem;font-weight:800;padding:2px 10px;border-radius:3px">{icon} {label}</span>'

def pill_list(items, color="#c8a84b"):
    pills = "".join(
        f'<span style="background:#1e2330;color:{color};border-radius:12px;padding:2px 9px;font-size:0.73rem;white-space:nowrap">{i}</span>'
        for i in items
    )
    return f'<div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:6px">{pills}</div>'

def pro_con(label, items, color):
    sign = "+" if color == "#5bbf8a" else "−"
    rows = "".join(
        f'<div style="font-size:0.77rem;color:var(--text);margin-bottom:3px"><span style="color:{color};margin-right:5px">{sign}</span>{i}</div>'
        for i in items
    )
    return f'<div><div style="font-size:0.68rem;color:var(--muted);text-transform:uppercase;letter-spacing:0.8px;margin-bottom:5px">{label}</div>{rows}</div>'

guides_html = ""
for g in GUIDES:
    pool_clr = {"green": "#5bbf8a", "int": "#5b9bd5", "mix": "#a07bd5", "gold": "#c8a84b"}.get(g["pool_color"], "#5bbf8a")
    model_rank = g.get("model_rank")
    rank_badge_html = model_rank_badge(model_rank) if model_rank else ""
    guides_html += f"""
<div class="guide-card{' featured' if model_rank == 1 else ''}" style="border-top-color:{pool_clr}">
  <div class="guide-header">
    <div style="display:flex;align-items:center;gap:10px;margin-bottom:4px">
      <span style="font-size:1.1rem;font-weight:800;color:var(--accent)">{g["class_name"]}</span>
      <span style="font-size:0.85rem;color:{pool_clr};font-weight:600">{g["ascendancy"]}</span>
      {tier_badge(g["community_tier"])}
      {rank_badge_html}
    </div>
    <div style="font-size:0.75rem;color:var(--muted)">Community pick: <strong style="color:var(--text)">{g["community_skill"]}</strong> &nbsp;&middot;&nbsp; Model top skill: <strong style="color:var(--gold)">{g["model_top_skill"]}</strong> <span>(score {g["model_score"]})</span></div>
  </div>

  <details style="margin-bottom:14px">
    <summary style="cursor:pointer;font-size:0.73rem;color:var(--muted);user-select:none;list-style:none">Why does the model agree/disagree? &#9656;</summary>
    <div style="margin-top:8px;padding:10px 12px;background:#0a0c12;border-radius:6px;font-size:0.76rem;color:var(--muted);line-height:1.65;border-left:3px solid {pool_clr}">{g["model_note"]}</div>
  </details>

  <div class="guide-cols">
    <div class="guide-col" style="border-color:{pool_clr}44">
      <div style="font-size:0.7rem;font-weight:700;text-transform:uppercase;letter-spacing:1px;color:{pool_clr};margin-bottom:10px">League Start</div>
      <div style="font-size:0.95rem;font-weight:700;color:var(--text);margin-bottom:4px">{g["league"]["skill"]}</div>

      <div style="font-size:0.68rem;color:var(--muted);margin-top:10px;margin-bottom:1px;text-transform:uppercase;letter-spacing:0.6px">Support Gems</div>
      {pill_list(g["league"]["supports"], "#e8c96a")}

      <div style="font-size:0.68rem;color:var(--muted);margin-top:10px;margin-bottom:1px;text-transform:uppercase;letter-spacing:0.6px">Passive Tree Focus</div>
      {pill_list(g["league"]["passives"], "#5b9bd5")}

      <div style="font-size:0.68rem;color:var(--muted);margin-top:10px;margin-bottom:4px;text-transform:uppercase;letter-spacing:0.6px">Gear Priority</div>
      <div style="font-size:0.76rem;color:var(--text);line-height:1.7">{" &nbsp;&middot;&nbsp; ".join(g["league"]["gear"])}</div>

      <div style="font-size:0.68rem;color:var(--muted);margin-top:10px;margin-bottom:5px;text-transform:uppercase;letter-spacing:0.6px">Playstyle</div>
      <div style="font-size:0.76rem;color:var(--text);line-height:1.65">{g["league"]["playstyle"]}</div>

      <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:14px">
        {pro_con("Pros", g["league"]["pros"], "#5bbf8a")}
        {pro_con("Cons", g["league"]["cons"], "#e05252")}
      </div>
    </div>

    <div class="guide-col" style="border-color:#c8a84b44">
      <div style="font-size:0.7rem;font-weight:700;text-transform:uppercase;letter-spacing:1px;color:#c8a84b;margin-bottom:10px">Endgame</div>
      <div style="font-size:0.95rem;font-weight:700;color:var(--text);margin-bottom:4px">{g["endgame"]["skill"]}</div>

      <div style="font-size:0.68rem;color:var(--muted);margin-top:10px;margin-bottom:1px;text-transform:uppercase;letter-spacing:0.6px">Key Items</div>
      {pill_list(g["endgame"]["key_items"], "#c8a84b")}

      <div style="font-size:0.68rem;color:var(--muted);margin-top:10px;margin-bottom:1px;text-transform:uppercase;letter-spacing:0.6px">Priority Ascendancy Nodes</div>
      {pill_list(g["endgame"]["asc_nodes"], "#a07bd5")}

      <div style="font-size:0.68rem;color:var(--muted);margin-top:10px;margin-bottom:5px;text-transform:uppercase;letter-spacing:0.6px">Evolved Playstyle</div>
      <div style="font-size:0.76rem;color:var(--text);line-height:1.65">{g["endgame"]["evolved"]}</div>

      <div style="margin-top:14px;padding:10px 12px;background:#1a1400;border-radius:5px;border-left:3px solid #c8a84b">
        <div style="font-size:0.65rem;color:var(--muted);text-transform:uppercase;letter-spacing:0.6px">DPS Ceiling</div>
        <div style="font-size:0.78rem;color:var(--gold);margin-top:3px">{g["endgame"]["ceiling"]}</div>
      </div>
    </div>
  </div>
</div>"""

# ── Full HTML ─────────────────────────────────────────────────────────────────

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>POE2 Build Analyzer</title>
<style>
  :root {{
    --bg:    #0d0f14; --panel: #161a22; --border: #2a2f3d;
    --gold:  #c8a84b; --red:   #e05252; --blue:   #5b9bd5;
    --green: #5bbf8a; --purple:#a07bd5; --text:   #d4d4d4;
    --muted: #7a8499; --accent:#e8c96a;
  }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ background:var(--bg); color:var(--text); font-family:"Segoe UI",system-ui,sans-serif; font-size:14px; line-height:1.5; }}
  h1 {{ font-size:1.6rem; color:var(--gold); letter-spacing:1px; }}
  h2 {{ font-size:1.05rem; color:var(--accent); margin-bottom:12px; text-transform:uppercase; letter-spacing:1px; }}
  .page {{ max-width:1200px; margin:0 auto; padding:24px 16px; }}
  .header {{ border-bottom:1px solid var(--border); padding-bottom:16px; margin-bottom:24px; display:flex; justify-content:space-between; align-items:flex-end; flex-wrap:wrap; gap:12px; }}
  .meta {{ color:var(--muted); font-size:0.8rem; }} .meta span {{ color:var(--text); }}
  .panel {{ background:var(--panel); border:1px solid var(--border); border-radius:8px; padding:18px; }}
  /* Formula */
  .formula {{ background:#0a0c12; border:1px solid var(--border); border-radius:6px; padding:14px 16px; font-family:"Courier New",monospace; font-size:0.82rem; color:var(--green); margin-bottom:16px; }}
  .formula .label {{ color:var(--muted); font-family:inherit; }} .formula .eq {{ color:var(--accent); }}
  .method-grid {{ display:grid; grid-template-columns:1fr 1fr 1fr; gap:12px; }}
  @media(max-width:700px){{ .method-grid {{ grid-template-columns:1fr; }} }}
  .method-card {{ background:#0d0f14; border:1px solid var(--border); border-radius:6px; padding:12px; }}
  .method-card h4 {{ font-size:0.78rem; color:var(--accent); margin-bottom:6px; }}
  .method-card p {{ font-size:0.76rem; color:var(--muted); line-height:1.6; }}
  .method-card code {{ color:var(--green); font-family:monospace; }}
  /* Bars */
  .bar-row {{ display:flex; align-items:center; gap:10px; margin-bottom:8px; }}
  .bar-label {{ width:140px; flex-shrink:0; font-size:0.82rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
  .bar-track {{ flex:1; background:#1e2330; border-radius:4px; height:20px; }}
  .bar-fill {{ height:100%; border-radius:4px; display:flex; align-items:center; padding-left:6px; font-size:0.72rem; font-weight:600; color:#000; white-space:nowrap; }}
  .bar-val {{ margin-left:6px; font-size:0.78rem; color:var(--muted); flex-shrink:0; width:38px; text-align:right; }}
  .attack {{ background:linear-gradient(90deg,#c8a84b,#e8c96a); }}
  .spell  {{ background:linear-gradient(90deg,#5b9bd5,#7eb8f7); }}
  .rank-badge {{ width:24px; flex-shrink:0; font-size:0.78rem; font-weight:700; color:var(--muted); text-align:center; }}
  .rank-1 {{ color:#ffd700; }} .rank-2 {{ color:#c0c0c0; }} .rank-3 {{ color:#cd7f32; }}
  /* Class cards */
  .class-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(260px,1fr)); gap:14px; margin-bottom:24px; }}
  .class-card {{ background:var(--panel); border:1px solid var(--border); border-radius:8px; padding:14px; position:relative; overflow:hidden; }}
  .class-card::before {{ content:''; position:absolute; top:0; left:0; right:0; height:3px; }}
  .class-card.dex::before {{ background:var(--green); }}
  .class-card.int::before {{ background:var(--blue); }}
  .class-card.str::before {{ background:var(--red); }}
  .class-card.mix::before {{ background:linear-gradient(90deg,var(--green),var(--blue)); }}
  .class-name {{ font-size:1rem; font-weight:700; color:var(--accent); }}
  .class-asc  {{ font-size:0.72rem; color:var(--muted); margin-bottom:10px; }}
  .class-skill {{ font-size:0.88rem; font-weight:600; margin-bottom:4px; }}
  .class-score-row {{ display:flex; gap:12px; margin-top:8px; }}
  .score-box {{ flex:1; background:#0d0f14; border-radius:4px; padding:6px 8px; text-align:center; }}
  .score-box .val {{ font-size:1rem; font-weight:700; color:var(--gold); }}
  .score-box .lbl {{ font-size:0.65rem; color:var(--muted); text-transform:uppercase; letter-spacing:0.5px; }}
  .top-skills {{ margin-top:10px; border-top:1px solid var(--border); padding-top:8px; }}
  .top-skill-row {{ display:flex; justify-content:space-between; font-size:0.75rem; margin-bottom:3px; }}
  .tag {{ display:inline-block; font-size:0.65rem; padding:1px 5px; border-radius:3px; margin-left:4px; vertical-align:middle; }}
  .tag.attack {{ background:#3a2e0a; color:var(--gold); }} .tag.spell {{ background:#0a1f3a; color:var(--blue); }}
  /* Table */
  table {{ width:100%; border-collapse:collapse; font-size:0.8rem; }}
  th {{ text-align:left; color:var(--muted); font-weight:600; text-transform:uppercase; font-size:0.7rem; letter-spacing:0.5px; padding:6px 8px; border-bottom:1px solid var(--border); }}
  td {{ padding:6px 8px; border-bottom:1px solid #1a1e29; }}
  tr:hover td {{ background:#1a1e29; }}
  .tbl-name {{ color:var(--text); font-weight:600; }} .tbl-score {{ color:var(--gold); font-weight:700; }} .tbl-muted {{ color:var(--muted); }}
  .pill {{ display:inline-block; padding:1px 7px; border-radius:10px; font-size:0.68rem; }}
  .pill.dex {{ background:#0d2b1a; color:var(--green); }} .pill.int {{ background:#0d1d35; color:var(--blue); }} .pill.str {{ background:#2d1010; color:var(--red); }}
  /* Tabs */
  .tabs {{ display:flex; gap:2px; margin-bottom:16px; }}
  .tab {{ padding:6px 14px; cursor:pointer; font-size:0.8rem; border-radius:4px 4px 0 0; color:var(--muted); border-bottom:2px solid transparent; }}
  .tab.active {{ color:var(--accent); border-bottom-color:var(--gold); }}
  .tab-panel {{ display:none; }} .tab-panel.active {{ display:block; }}
  /* Build guides */
  .guide-card {{ background:var(--panel); border:1px solid var(--border); border-top:3px solid; border-radius:8px; padding:20px; margin-bottom:18px; }}
  .guide-card.featured {{ border-color:#c8a84b44; box-shadow:0 0 24px #c8a84b18; }}
  .guide-cols {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; }}
  @media(max-width:750px){{ .guide-cols {{ grid-template-columns:1fr; }} }}
  .guide-col {{ background:#0d0f14; border:1px solid; border-radius:6px; padding:14px; }}
  details summary {{ cursor:pointer; list-style:none; }}
  details summary::-webkit-details-marker {{ display:none; }}
  /* Build evaluator */
  .build-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(330px,1fr)); gap:14px; margin-bottom:24px; }}
  .build-card {{ background:var(--panel); border:1px solid var(--border); border-radius:8px; padding:16px; border-top:3px solid var(--gold); }}
  .category-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(260px,1fr)); gap:12px; margin-bottom:24px; }}
  .category-card {{ background:var(--panel); border:1px solid var(--border); border-radius:8px; padding:14px; }}
  .section-note {{ color:var(--muted); font-size:0.78rem; line-height:1.5; margin:-6px 0 14px; }}
  .build-title {{ font-size:1rem; font-weight:800; color:var(--accent); margin-bottom:3px; }}
  .build-sub {{ color:var(--muted); font-size:0.76rem; margin-bottom:10px; }}
  .build-score {{ color:var(--gold); font-size:1.45rem; font-weight:800; line-height:1; }}
  .metric-row {{ display:flex; align-items:center; gap:8px; margin-top:6px; }}
  .metric-label {{ width:58px; color:var(--muted); font-size:0.68rem; text-transform:uppercase; }}
  .metric-track {{ flex:1; height:6px; border-radius:3px; background:#0d0f14; overflow:hidden; }}
  .metric-fill {{ height:100%; border-radius:3px; background:linear-gradient(90deg,var(--green),var(--gold)); }}
  .metric-val {{ width:34px; text-align:right; color:var(--muted); font-size:0.7rem; }}
  .source-badge {{ display:inline-block; border-radius:3px; padding:1px 6px; font-size:0.63rem; font-weight:700; margin-left:6px; }}
  .source-badge.community {{ background:#1a1400; color:var(--gold); border:1px solid #5c4a18; }}
  .source-badge.data {{ background:#071d14; color:var(--green); border:1px solid #164a32; }}
  .confidence-badge {{ display:inline-block; border-radius:3px; padding:2px 7px; font-size:0.63rem; font-weight:800; margin-left:6px; border:1px solid; }}
  .confidence-badge.high {{ background:#071d14; color:var(--green); border-color:#164a32; }}
  .confidence-badge.medium {{ background:#1a1400; color:var(--gold); border-color:#5c4a18; }}
  .confidence-badge.experimental {{ background:#271014; color:var(--red); border-color:#5a1e28; }}
  .confidence-line {{ margin-top:7px; font-size:0.7rem; color:var(--muted); line-height:1.5; }}
  .guide-list {{ display:grid; grid-template-columns:1fr; gap:14px; margin-bottom:24px; }}
  .mini-list {{ margin:6px 0 0; padding-left:17px; color:var(--muted); font-size:0.72rem; line-height:1.55; }}
</style>
</head>
<body>
<div class="page">

<div class="header">
  <div>
    <h1>POE2 Build Damage Analyzer</h1>
    <div class="meta" style="margin-top:6px">
      Patch <span>{data["meta"]["patch_label"]}</span> &nbsp;&middot;&nbsp;
      Game version <span>{data["meta"]["game_version"]}</span> &nbsp;&middot;&nbsp;
      <span>{data["meta"]["total_skills_analyzed"]}</span> skills analyzed &nbsp;&middot;&nbsp;
      <span>{data["meta"].get("total_builds_evaluated", 0)}</span> builds evaluated &nbsp;&middot;&nbsp;
      <span>{data["meta"].get("data_discovered_builds", 0)}</span> data-discovered / <span>{data["meta"].get("community_seeded_builds", 0)}</span> community-seeded &nbsp;&middot;&nbsp;
      Generated <span>{data["meta"]["generated_at"][:10]}</span>
    </div>
  </div>
  <div class="meta" style="text-align:right;font-size:0.72rem">
    Data: <span>repoe-fork.github.io</span> (mined from game files)<br>
    <a href="poe2_character.html" style="color:var(--gold);text-decoration:none;font-weight:700">Open My Character UI</a>
  </div>
</div>

<!-- Formula -->
<div class="panel" style="margin-bottom:20px">
  <h2>Scoring Formula</h2>
  <div class="formula">
<span class="label">Attack: </span>score <span class="eq">=</span> baseMultiplier <span class="eq">&times;</span> speedFactor <span class="eq">&times;</span> critFactor <span class="eq">&times;</span> gearPenalty <span class="eq">&times;</span> cooldownPenalty <span class="eq">&times;</span> accessScore
<br>
<span class="label">Spell:  </span>score <span class="eq">=</span> (8 / castTime) <span class="eq">&times;</span> critFactor <span class="eq">&times;</span> gearPenalty <span class="eq">&times;</span> cooldownPenalty <span class="eq">&times;</span> accessScore
  </div>
  <div class="method-grid">
    <div class="method-card">
      <h4>baseMultiplier</h4>
      <p>Raw weapon damage scaling from game files. A value of <code>10.0</code> = skill deals 10&times; weapon base per hit. Spells lack this &mdash; approximated as <code>8&thinsp;/&thinsp;castTime</code>.</p>
    </div>
    <div class="method-card">
      <h4>speedFactor &amp; critFactor</h4>
      <p><code>speedFactor = 1 + atkSpeedMod / 100</code> (capped &plusmn;100% to exclude flight boosts).<br>
      <code>critFactor = 1 + critChance% &times; 1.5</code> (150% crit multi baseline).</p>
    </div>
    <div class="method-card">
      <h4>Penalties</h4>
      <p><code>gearPenalty</code>: high mana cost &rarr; gear dependent (max &minus;35%).<br>
      <code>cooldownPenalty</code>: &ge;10s&rarr;&times;0.3, &ge;4s&rarr;&times;0.6, &ge;1s&rarr;&times;0.85.<br>
      <code>accessScore = 1 &minus; levelReq / 120</code>.<br>
      <code>exoticPenalty</code>: Rage/Life/Souls cost &rarr;&times;0.7.</p>
    </div>
  </div>
</div>

<!-- Build Rankings -->
<h2 style="margin-bottom:14px">Raw Data Build Rankings</h2>
<p class="section-note">These rankings are generated from skill stats, gem tags, class legality, and ascendancy heuristics only. Online builds are shown separately as an audit, not as ranking input.</p>
<div class="build-grid" id="buildGrid"></div>

<h2 style="margin-bottom:14px">Category Winners</h2>
<p class="section-note">The same raw builds ranked by different goals: big AoE, smooth mapping, bossing, league start, and tankiness.</p>
<div class="category-grid" id="categoryGrid"></div>

<h2 style="margin-bottom:14px">Start Confidence Picks</h2>
<p class="section-note">This ranks builds by confidence, farming efficiency, and score together. It is the “what should I actually start?” layer.</p>
<div class="category-grid" id="startGrid"></div>

<h2 style="margin-bottom:14px">Community Builds Explained</h2>
<p class="section-note">These start from online build guides, then the evaluator rationalizes why they are strong or weak using the same raw metrics.</p>
<div class="build-grid" id="communityBuildGrid"></div>

<h2 style="margin-bottom:14px">Generated Build Guides</h2>
<p class="section-note">These are data-derived guide skeletons. They include gem/support suggestions from RePoE where available, plus passive and gear priorities inferred from the skill tags.</p>
<div class="guide-list" id="guideList"></div>

<!-- Class Rankings -->
<h2 style="margin-bottom:14px">Best Build By Class</h2>
<div class="class-grid" id="classGrid"></div>

<!-- Build Guides -->
<h2 style="margin-bottom:6px">Build Guides — Top Ascendancies</h2>
<p class="section-note" style="margin-bottom:16px">Detailed guides for each top ascendancy. The &#127775; MODEL #1 badge marks the build ranked #1 across all 1,497 evaluated. Community tier reflects Mobalytics 0.5 consensus. League start and endgame paths are separate columns.</p>
{guides_html}

<!-- Skill data panel -->
<div class="panel">
  <div class="tabs">
    <div class="tab active" onclick="switchTab('chart')">Top 20 Skills (chart)</div>
    <div class="tab" onclick="switchTab('table')">Full Skill Table</div>
  </div>
  <div class="tab-panel active" id="tab-chart">
    <h2>Top 20 Skills by League Starter Score</h2>
    <div id="barChart"></div>
  </div>
  <div class="tab-panel" id="tab-table">
    <h2>All Ranked Skills</h2>
    <table>
      <thead><tr>
        <th>#</th><th>Skill</th><th>Pool</th><th>Type</th>
        <th>Base Mult</th><th>Crit %</th><th>Mana</th><th>Cooldown</th>
        <th>Lvl Req</th><th>Dmg Score</th><th>Gear Adj</th><th>Starter</th>
      </tr></thead>
      <tbody id="skillTable"></tbody>
    </table>
  </div>
</div>

</div>
<script>
const DATA = {json_blob};
const classes = DATA.class_rankings;
const mixedBuilds = DATA.build_rankings || [];
const dataBuilds = DATA.data_discovered_builds || mixedBuilds.filter(b => b.source_type === 'data_discovered');
const builds = dataBuilds.length ? dataBuilds : mixedBuilds;
const communityBuilds = DATA.community_builds || builds.filter(b => b.source_type === 'community_seeded');
const categoryRankings = DATA.category_rankings || {{}};
const startRecommendations = DATA.start_recommendations || [];
const buildGuides = DATA.build_guides || [];
const skills  = DATA.top_50_skills;

function sourceBadge(b) {{
  return b.source_type === 'community_seeded'
    ? '<span class="source-badge community">COMMUNITY-SEED</span>'
    : '<span class="source-badge data">DATA-DISCOVERED</span>';
}}

function confidenceClass(conf) {{
  const tier = (conf && conf.tier ? conf.tier : 'Experimental').toLowerCase();
  return tier === 'high' ? 'high' : tier === 'medium' ? 'medium' : 'experimental';
}}

function confidenceBadge(conf) {{
  if (!conf) return '';
  return `<span class="confidence-badge ${{confidenceClass(conf)}}">CONF ${{Number(conf.score || 0).toFixed(0)}} ${{conf.tier || ''}}</span>`;
}}

function renderBuildCards(targetId, list, limit) {{
  const gridEl = document.getElementById(targetId);
  if (!gridEl) return;
  list.slice(0, limit).forEach(b => {{
    const card = document.createElement('div');
    card.className = 'build-card';
    const c = b.components;
    const conf = b.confidence || {{}};
    const source = b.source_url ? `<a href="${{b.source_url}}" style="color:var(--gold);text-decoration:none" target="_blank">${{b.source_label || 'Community source'}}</a>` : '';
    const rawMatch = b.raw_counterpart;
    const rawQuality = rawMatch
      ? (rawMatch.exact_class_ascendancy_package ? 'exact class+skill package' : rawMatch.contains_target_package ? 'contains guide package' : `overlap ${{rawMatch.skill_overlap}}/${{rawMatch.target_skill_count}}`)
      : '';
    const raw = rawMatch ? `<div style="margin-top:7px;font-size:0.7rem;color:var(--muted);line-height:1.5"><strong style="color:var(--text)">Closest raw model:</strong> #${{rawMatch.overall_rank}} overall / #${{rawMatch.data_rank}} data-only - ${{rawMatch.archetype}} (${{rawMatch.build_score.toFixed(1)}}) &nbsp;&middot;&nbsp; ${{rawQuality}}</div>` : '';
    const metrics = [
      ['Clear', c.clear],
      ['AoE', c.screenwide_aoe],
      ['Boss', c.boss],
      ['Defense', c.defense],
      ['Move', c.mobility],
      ['Cost', c.economy],
    ];
    card.innerHTML = `
      <div style="display:flex;justify-content:space-between;gap:12px;align-items:start">
        <div>
          <div class="build-title">#${{b.rank}} ${{b.archetype}}${{sourceBadge(b)}}</div>
          <div class="build-sub">${{b.class}} / ${{b.ascendancy}} &nbsp;&middot;&nbsp; Primary: ${{b.primary_skill}}${{b.secondary_skills.length?' + '+b.secondary_skills.join(' + '):''}}</div>
        </div>
        <div style="text-align:right"><div class="build-score">${{b.build_score.toFixed(1)}}</div><div style="font-size:0.65rem;color:var(--muted);text-transform:uppercase">Build</div>${{confidenceBadge(conf)}}</div>
      </div>
      <div style="font-size:0.73rem;color:var(--muted);margin:8px 0 10px">${{b.style}} &nbsp;&middot;&nbsp; ${{b.evidence_basis || ''}}</div>
      ${{metrics.map(([label,val])=>`<div class="metric-row"><div class="metric-label">${{label}}</div><div class="metric-track"><div class="metric-fill" style="width:${{val}}%"></div></div><div class="metric-val">${{val.toFixed(0)}}</div></div>`).join('')}}
      <div class="confidence-line"><strong style="color:var(--text)">Confidence:</strong> ${{Number(conf.score || 0).toFixed(0)}} / Start risk ${{conf.start_risk || 'Unknown'}} / Start-now ${{Number(conf.start_now_score || 0).toFixed(0)}}<br><strong style="color:var(--text)">Evidence:</strong> ${{(conf.evidence || []).slice(0,3).join(' &middot; ') || 'not enough evidence'}}<br><strong style="color:var(--text)">Risk:</strong> ${{(conf.risks || []).slice(0,3).join(' &middot; ') || 'none'}}</div>
      <div style="margin-top:12px;font-size:0.72rem;color:var(--text);line-height:1.55">${{b.reasons.join(' &middot; ')}}</div>
      ${{raw}}
      ${{b.community_claim?`<div style="margin-top:7px;font-size:0.7rem;color:var(--muted);line-height:1.5"><strong style="color:var(--text)">Community:</strong> ${{b.community_claim}}</div>`:''}}
      ${{b.model_gap?`<div style="margin-top:4px;font-size:0.7rem;color:var(--muted);line-height:1.5"><strong style="color:var(--text)">Model note:</strong> ${{b.model_gap}}</div>`:''}}
      ${{source?`<div style="margin-top:6px;font-size:0.68rem">${{source}}</div>`:''}}
      <div style="margin-top:5px;font-size:0.7rem;color:var(--muted)">Cautions: ${{b.cautions.join(' &middot; ')}}</div>
    `;
    gridEl.appendChild(card);
  }});
}}

renderBuildCards('buildGrid', builds, 12);
renderBuildCards('communityBuildGrid', communityBuilds, 8);

const categoryGrid = document.getElementById('categoryGrid');
Object.entries(categoryRankings).forEach(([key, category]) => {{
  const winner = (category.builds || [])[0];
  if (!winner) return;
  const conf = winner.confidence || {{}};
  const card = document.createElement('div');
  card.className = 'category-card';
  card.innerHTML = `
    <div style="font-size:0.72rem;color:var(--muted);text-transform:uppercase;margin-bottom:4px">${{category.label}}</div>
    <div style="font-weight:800;color:var(--accent);line-height:1.25">${{winner.archetype}}</div>
    <div style="font-size:0.72rem;color:var(--muted);margin-top:4px">${{winner.class}} / ${{winner.ascendancy}}</div>
    <div style="display:flex;gap:8px;margin-top:10px">
      <div class="score-box"><div class="val">${{winner.score.toFixed(1)}}</div><div class="lbl">Cat</div></div>
      <div class="score-box"><div class="val">${{Number(conf.score || 0).toFixed(0)}}</div><div class="lbl">Conf</div></div>
      <div class="score-box"><div class="val">${{(winner.components.screenwide_aoe || 0).toFixed(0)}}</div><div class="lbl">AoE</div></div>
      <div class="score-box"><div class="val">${{(winner.components.clear || 0).toFixed(0)}}</div><div class="lbl">Clear</div></div>
    </div>
    <div style="font-size:0.7rem;color:var(--muted);margin-top:8px">Primary: ${{winner.primary_skill}}${{winner.secondary_skills.length?' + '+winner.secondary_skills.join(' + '):''}}</div>
  `;
  categoryGrid.appendChild(card);
}});

const startGrid = document.getElementById('startGrid');
startRecommendations.forEach(item => {{
  const conf = item.confidence || {{}};
  const card = document.createElement('div');
  card.className = 'category-card';
  const source = item.source_type === 'community_seeded' ? 'Community + model' : 'Raw model';
  card.innerHTML = `
    <div style="font-size:0.72rem;color:var(--muted);text-transform:uppercase;margin-bottom:4px">#${{item.rank}} Start Pick &nbsp;&middot;&nbsp; ${{source}}</div>
    <div style="font-weight:800;color:var(--accent);line-height:1.25">${{item.archetype}}</div>
    <div style="font-size:0.72rem;color:var(--muted);margin-top:4px">${{item.class}} / ${{item.ascendancy}} &nbsp;&middot;&nbsp; Risk ${{conf.start_risk || 'Unknown'}}</div>
    <div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap">
      <div class="score-box"><div class="val">${{Number(conf.start_now_score || 0).toFixed(0)}}</div><div class="lbl">Start</div></div>
      <div class="score-box"><div class="val">${{Number(conf.score || 0).toFixed(0)}}</div><div class="lbl">Conf</div></div>
      <div class="score-box"><div class="val">${{Number(item.farming_efficiency || 0).toFixed(0)}}</div><div class="lbl">Farm</div></div>
      <div class="score-box"><div class="val">${{Number(item.components.screenwide_aoe || 0).toFixed(0)}}</div><div class="lbl">AoE</div></div>
    </div>
    <div style="font-size:0.7rem;color:var(--muted);margin-top:8px">${{(conf.evidence || []).slice(0,2).join(' &middot; ')}}</div>
    <div style="font-size:0.68rem;color:var(--muted);margin-top:5px">Risk: ${{(conf.risks || []).slice(0,2).join(' &middot; ')}}</div>
  `;
  startGrid.appendChild(card);
}});

const guideList = document.getElementById('guideList');
buildGuides.forEach(g => {{
  const card = document.createElement('div');
  card.className = 'guide-card';
  card.style.borderTopColor = 'var(--gold)';
  const skillHtml = (g.skills || []).map(s => `
    <div class="guide-col">
      <strong style="color:var(--text)">${{s.role}}: ${{s.skill}}</strong>
      <ul class="mini-list">${{(s.supports || []).map(x=>`<li>${{x}}</li>`).join('')}}</ul>
    </div>
  `).join('');
  const tree = g.passive_tree || {{}};
  const gear = g.gear || {{}};
  const conf = g.confidence || {{}};
  const targetNodeHtml = (tree.target_notables || []).map(n => `
    <li><strong>${{n.name}}</strong> <span style="color:var(--muted)">(${{(n.matched_tags || []).join(', ')}})</span>${{(n.stats || []).length ? ` - ${{n.stats.join('; ')}}` : ''}}</li>
  `).join('');
  card.innerHTML = `
    <details open>
      <summary>
        <div style="display:flex;justify-content:space-between;gap:12px;align-items:start">
          <div>
            <div class="build-title">${{g.archetype}}</div>
            <div class="build-sub">${{g.category}} &nbsp;&middot;&nbsp; ${{g.class}} / ${{g.ascendancy}} &nbsp;&middot;&nbsp; AoE ${{Number(g.screenwide_aoe || 0).toFixed(0)}} &nbsp;&middot;&nbsp; Confidence ${{Number(conf.score || 0).toFixed(0)}} / Risk ${{conf.start_risk || 'Unknown'}}</div>
          </div>
          <div class="build-score">${{Number(g.score || 0).toFixed(1)}}</div>
        </div>
      </summary>
      <div class="guide-cols" style="margin-top:12px">${{skillHtml}}</div>
      <div class="guide-cols" style="margin-top:12px">
        <div class="guide-col">
          <strong style="color:var(--text)">Passive Tree Priorities</strong>
          ${{targetNodeHtml ? `<div style="font-size:0.68rem;color:var(--muted);margin-top:8px;text-transform:uppercase">Searchable Passive Targets</div><ul class="mini-list">${{targetNodeHtml}}</ul>` : ''}}
          <ul class="mini-list">
            ${{(tree.early || []).map(x=>`<li>Early: ${{x}}</li>`).join('')}}
            ${{(tree.midgame || []).map(x=>`<li>Mid: ${{x}}</li>`).join('')}}
            ${{(tree.endgame || []).map(x=>`<li>Endgame: ${{x}}</li>`).join('')}}
          </ul>
          <div style="font-size:0.68rem;color:var(--muted);margin-top:6px">${{tree.note || ''}}</div>
        </div>
        <div class="guide-col">
          <strong style="color:var(--text)">Gear Priorities</strong>
          <ul class="mini-list">
            <li>Weapon: ${{(gear.weapon || []).join(', ')}}</li>
            <li>Armour: ${{(gear.armour || []).join(', ')}}</li>
            <li>Jewelry: ${{(gear.jewelry || []).join(', ')}}</li>
            <li>Jewels/charms: ${{(gear.jewels_charms || []).join(', ')}}</li>
          </ul>
        </div>
      </div>
      <div class="guide-cols" style="margin-top:12px">
        <div class="guide-col">
          <strong style="color:var(--text)">Playstyle</strong>
          <ul class="mini-list">${{(g.playstyle || []).map(x=>`<li>${{x}}</li>`).join('')}}</ul>
        </div>
        <div class="guide-col">
          <strong style="color:var(--text)">Cautions</strong>
          <ul class="mini-list">${{(g.cautions || []).map(x=>`<li>${{x}}</li>`).join('')}}</ul>
        </div>
      </div>
    </details>
  `;
  guideList.appendChild(card);
}});

function poolClass(cls) {{
  if (['Sorceress','Witch'].includes(cls.class)) return 'int';
  if (['Warrior','Marauder'].includes(cls.class)) return 'str';
  if (['Druid'].includes(cls.class)) return 'mix';
  return 'dex';
}}

const grid = document.getElementById('classGrid');
const maxScore = Math.max(...classes.map(c => c.league_starter_score));
classes.forEach(cls => {{
  const pct = (cls.league_starter_score / maxScore * 100).toFixed(1);
  const pc  = poolClass(cls);
  const top3 = cls.top_5_skills.slice(1, 4);
  const barClr = pc==='int'?'var(--blue)':pc==='str'?'var(--red)':pc==='mix'?'linear-gradient(90deg,var(--green),var(--blue))':'var(--green)';
  const card = document.createElement('div');
  card.className = `class-card ${{pc}}`;
  card.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:start;margin-bottom:4px">
      <div><div class="class-name">#${{cls.rank}} ${{cls.class}}</div><div class="class-asc">${{cls.ascendancies.join(' &middot; ')}}</div></div>
      <div style="font-size:0.7rem;color:var(--muted)">${{cls.primary_weapon}}</div>
    </div>
    <div class="class-skill">${{cls.best_archetype || cls.best_skill}}</div>
    <div style="background:#0d0f14;border-radius:4px;height:6px;margin:8px 0">
      <div style="width:${{pct}}%;height:100%;border-radius:4px;background:${{barClr}}"></div>
    </div>
    <div class="class-score-row">
      <div class="score-box"><div class="val">${{cls.league_starter_score.toFixed(2)}}</div><div class="lbl">Build</div></div>
      <div class="score-box"><div class="val">${{cls.damage_score.toFixed(1)}}</div><div class="lbl">Damage</div></div>
      <div class="score-box"><div class="val">${{cls.gear_adjusted_score.toFixed(1)}}</div><div class="lbl">Farm</div></div>
    </div>
    <div class="top-skills">
      ${{top3.map(s=>`<div class="top-skill-row"><span style="color:var(--text)">${{s.name}}<span class="tag ${{s.type}}">${{s.type}}</span></span><span style="color:var(--muted)">${{s.score}}</span></div>`).join('')}}
    </div>`;
  grid.appendChild(card);
}});

const chart = document.getElementById('barChart');
const top20  = skills.slice(0, 20);
const maxBar = top20[0].league_starter_score;
top20.forEach((s, i) => {{
  const pct = (s.league_starter_score / maxBar * 100).toFixed(1);
  const col = s.skill_type === 'spell' ? 'spell' : 'attack';
  const rank = i + 1;
  const row = document.createElement('div');
  row.className = 'bar-row';
  row.innerHTML = `
    <div class="rank-badge ${{rank<=3?'rank-'+rank:''}}">${{rank}}</div>
    <div class="bar-label" title="${{s.name}}">${{s.name}}</div>
    <div class="bar-track"><div class="bar-fill ${{col}}" style="width:${{pct}}%">${{pct>20?s.league_starter_score.toFixed(2):''}}</div></div>
    <div class="bar-val">${{pct<=20?s.league_starter_score.toFixed(2):''}}</div>
    <span class="pill ${{s.pool}}" style="flex-shrink:0">${{s.pool}}</span>`;
  chart.appendChild(row);
}});

const tbody = document.getElementById('skillTable');
skills.forEach((s, i) => {{
  const tr = document.createElement('tr');
  tr.innerHTML = `
    <td class="tbl-muted">${{i+1}}</td>
    <td><span class="tbl-name">${{s.name}}</span><br><span style="font-size:0.7rem;color:var(--muted)">${{s.description?s.description.slice(0,70)+'...':''}}</span></td>
    <td><span class="pill ${{s.pool}}">${{s.pool}}</span></td>
    <td><span class="tag ${{s.skill_type}}" style="margin:0">${{s.skill_type}}</span></td>
    <td class="tbl-muted">${{s.base_multiplier||'&mdash;'}}</td>
    <td class="tbl-muted">${{s.crit_chance_pct}}%</td>
    <td class="tbl-muted">${{s.mana_cost||'&mdash;'}}</td>
    <td class="tbl-muted">${{s.cooldown_sec?s.cooldown_sec+'s':'&mdash;'}}</td>
    <td class="tbl-muted">${{s.level_requirement||'&mdash;'}}</td>
    <td class="tbl-muted">${{s.damage_score}}</td>
    <td class="tbl-muted">${{s.gear_adjusted_score}}</td>
    <td class="tbl-score">${{s.league_starter_score}}</td>`;
  tbody.appendChild(tr);
}});

function switchTab(name) {{
  document.querySelectorAll('.tab').forEach((t,i) => t.classList.toggle('active', ['chart','table'][i]===name));
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
  document.getElementById('tab-'+name).classList.add('active');
}}
</script>
</body>
</html>"""

DEST.write_text(html)
print(f"✓ HTML written to: {DEST}")
webbrowser.open(DEST.as_uri())
print("Opening in browser...")
