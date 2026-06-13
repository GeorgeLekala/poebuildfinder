import {
  startTransition,
  useDeferredValue,
  useEffect,
  useState,
} from 'react'
import {
  Link,
  Navigate,
  Outlet,
  Route,
  Routes,
  useLocation,
  useOutletContext,
  useParams,
} from 'react-router-dom'

type Build = {
  archetype: string
  ascendancy: string
  build_score: number
  cautions?: string[]
  category_scores?: Record<string, number>
  class: string
  community_claim?: string
  components?: {
    ascendancy_synergy?: number
    boss?: number
    clear?: number
    damage?: number
    defense?: number
    economy?: number
    mobility?: number
    screenwide_aoe?: number
  }
  confidence?: {
    evidence?: string[]
    risks?: string[]
    score?: number
    start_now_score?: number
    start_risk?: string
    tier?: string
  }
  crafting_types?: string[]
  evidence_basis?: string
  farming_efficiency?: number
  model_gap?: number
  primary_level_requirement?: number
  primary_skill: string
  rank: number
  reasons?: string[]
  secondary_skills?: string[]
  secondary_level_requirements?: number[]
  source_label?: string
  source_type?: string
  source_url?: string
  style?: string
  support_coverage?: number
  tags?: string[]
}

type RankingsData = {
  build_rankings?: Build[]
  build_guides?: BuildGuide[]
  category_rankings?: Record<string, CategoryRanking>
  community_builds?: Build[]
  meta?: {
    data_discovered_builds?: number
    game_version?: string
    generated_at?: string
    patch_label?: string
    passive_tree_nodes_indexed?: number
    total_builds_evaluated?: number
    total_skills_analyzed?: number
  }
  start_recommendations?: Build[]
}

type CategoryRankingBuild = {
  archetype: string
  ascendancy: string
  build_score?: number
  class: string
  components: Build['components']
  confidence?: Build['confidence']
  overall_rank?: number
  primary_skill: string
  rank: number
  score: number
  secondary_skills?: string[]
}

type CategoryRanking = {
  builds?: CategoryRankingBuild[]
  label: string
}

type BuildGuideSkill = {
  role: string
  skill: string
  supports?: string[]
  why?: string[]
}

type BuildGuidePassiveTarget = {
  matched_tags?: string[]
  name: string
  stats?: string[]
  type?: string
}

type BuildGuidePassiveTree = {
  early?: string[]
  endgame?: string[]
  midgame?: string[]
  note?: string
  target_notables?: BuildGuidePassiveTarget[]
}

type BuildGuideGear = {
  armour?: string[]
  jewelry?: string[]
  jewels_charms?: string[]
  weapon?: string[]
}

type BuildGuide = {
  archetype: string
  ascendancy: string
  category?: string
  cautions?: string[]
  class: string
  confidence?: Build['confidence']
  gear?: BuildGuideGear
  passive_tree?: BuildGuidePassiveTree
  playstyle?: string[]
  score?: number
  screenwide_aoe?: number
  skills?: BuildGuideSkill[]
}

type AssetManifest = {
  items: Record<
    string,
    {
      image_url?: string
      inventory_height?: number
      inventory_width?: number
      item_class?: string
      name: string
    }
  >
  skills: Record<
    string,
    {
      gem_type?: string
      image_url?: string
      name: string
      tags?: string[]
    }
  >
}

type CurrentBuildData = {
  ascendancy?: string
  inventory: Array<{
    base: string
    image_url?: string | null
    item_class?: string | null
    mods: string[]
    name: string
    rarity: string
    raw: string
    slot: string
    slot_label: string
  }>
  name?: string
  passives?: CurrentPassive[]
  skills: Array<{
    image_url?: string | null
    name: string
    slot?: string | null
    supports: Array<{
      image_url?: string | null
      name: string
    }>
  }>
}

type CurrentPassive = {
  id: string
  is_keystone?: boolean
  is_notable?: boolean
  name: string
  stats: Record<string, number>
}

type AppStatus = 'loading' | 'ready' | 'error'

type OutletContextValue = {
  assets: AssetManifest | null
  builds: Build[]
  currentBuild: CurrentBuildData | null
  data: RankingsData | null
  status: AppStatus
}

const primaryNav = [
  { to: '/', label: 'Discovery' },
  { to: '/builds', label: 'Build Board' },
  { to: '/starter-builds', label: 'League Start' },
  { to: '/planner', label: 'Planner Lab' },
]

const detailSections = [
  { id: 'quickstart', label: 'Start Here' },
  { id: 'overview', label: 'Build Overview' },
  { id: 'progression', label: 'Campaign to Endgame' },
  { id: 'mechanics', label: 'Why It Works' },
  { id: 'strengths', label: 'Strengths and Weaknesses' },
  { id: 'equipment', label: 'Equipment' },
  { id: 'skills', label: 'Skill Gems' },
  { id: 'passives', label: 'Passive Tree' },
  { id: 'farming', label: 'Farming Profile' },
  { id: 'playstyle', label: 'How it Plays' },
  { id: 'planner', label: 'Planner' },
]

function slugifyBuild(build: Build) {
  return `${build.archetype}-${build.class}-${build.ascendancy}`
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/(^-|-$)/g, '')
}

function compact(value: number | undefined, digits = 0) {
  return new Intl.NumberFormat('en', {
    compactDisplay: 'short',
    maximumFractionDigits: digits,
    notation: 'compact',
  }).format(value ?? 0)
}

function score(value: number | undefined, digits = 0) {
  return Number(value ?? 0).toFixed(digits)
}

function classTone(name: string) {
  const tones: Record<string, string> = {
    Druid: 'tone-druid',
    Huntress: 'tone-huntress',
    Mercenary: 'tone-mercenary',
    Monk: 'tone-monk',
    Ranger: 'tone-ranger',
    Sorceress: 'tone-sorceress',
    Warrior: 'tone-warrior',
    Witch: 'tone-witch',
  }

  return tones[name] ?? 'tone-generic'
}

function sourceLabel(build: Build) {
  if (build.source_label) return build.source_label
  if (build.source_type === 'community_seeded') return 'Community build'
  if (build.source_type === 'data_discovered') return 'Model-discovered'
  return 'Ranked build'
}

function buildSkills(build: Build) {
  return [build.primary_skill, ...(build.secondary_skills ?? [])].filter(Boolean)
}

function skillArt(name: string, assets: AssetManifest | null) {
  return assets?.skills?.[name.toLowerCase()]?.image_url ?? null
}

function initials(name: string) {
  return name
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0] ?? '')
    .join('')
    .toUpperCase()
}

function buildPassivePriorities(build: Build) {
  const tags = new Set((build.tags ?? []).map((tag) => tag.toLowerCase()))
  const priorities: string[] = []

  if (tags.has('totem')) {
    priorities.push('Grab totem count, totem cast speed, and area scaling before luxury crit pivots.')
  }
  if (tags.has('area')) {
    priorities.push('Prioritize area of effect and area damage so the build keeps screen pressure while mapping.')
  }
  if (tags.has('projectile')) {
    priorities.push('Projectile speed, extra fork or chain behavior, and projectile damage are high-value pathing targets.')
  }
  if (tags.has('cold')) {
    priorities.push('Cold clusters that improve freeze reliability and exposure do a lot of work for both safety and tempo.')
  }
  if (tags.has('lightning')) {
    priorities.push('Scale lightning damage with cast speed and shock effect for smoother bossing and faster pack detonation.')
  }
  if (tags.has('spell')) {
    priorities.push('Spell level, cast speed, and mana sustain are core before defensive luxury nodes.')
  }
  if (priorities.length === 0) {
    priorities.push('Path through the most efficient damage tags for the main skill first, then solve defense and sustain.')
  }

  return priorities
}

function buildGearPriorities(build: Build) {
  const tags = new Set((build.tags ?? []).map((tag) => tag.toLowerCase()))
  const items: string[] = [
    'Cap elemental resistances early and keep chaos resistance from becoming a hidden tax on mapping speed.',
    'Movement speed boots matter because divine farming is mostly a time efficiency problem.',
  ]

  if (tags.has('spell')) {
    items.unshift('Weapon and focus should chase spell levels, spell damage, and cast speed before niche modifiers.')
  }
  if (tags.has('attack')) {
    items.unshift('Anchor the build with the right weapon base first, then solve attack speed and damage conversion around it.')
  }
  if (tags.has('totem')) {
    items.push('Spirit breakpoints and totem-specific scaling are usually better than random generic stat stuffing.')
  }
  if ((build.components?.screenwide_aoe ?? 0) > 84) {
    items.push('Avoid collapsing your mapping radius just to win a little more single-target on paper.')
  }

  return items
}

function buildStrengths(build: Build) {
  return [
    ...(build.reasons ?? []),
    `Raw clear score ${score(build.components?.clear)} with screen coverage ${score(build.components?.screenwide_aoe)}.`,
    `Farming efficiency ${score(build.farming_efficiency, 1)} backed by ${sourceLabel(build).toLowerCase()} evidence.`,
  ].slice(0, 6)
}

function buildWeaknesses(build: Build) {
  return [
    ...(build.cautions ?? []),
    ...(build.confidence?.risks ?? []),
    `Confidence tier ${build.confidence?.tier ?? 'Unknown'} with start risk ${build.confidence?.start_risk ?? 'Unknown'}.`,
  ].slice(0, 6)
}

function buildPlaystyle(build: Build) {
  const notes = [
    `Main button is ${build.primary_skill}, supported by ${buildSkills(build).slice(1).join(', ') || 'a lean secondary package'}.`,
    `This build is strongest when you lean into ${build.tags?.slice(0, 3).join(', ') || 'its main skill tags'} instead of trying to make it do everything at once.`,
    `The model likes it because damage ${score(build.components?.damage)}, clear ${score(build.components?.clear)}, defense ${score(build.components?.defense)}, and economy ${score(build.components?.economy)} all stay above the starter floor.`,
  ]

  return notes
}

function guideForBuild(build: Build, data: RankingsData | null) {
  return (data?.build_guides ?? []).find(
    (guide) =>
      guide.archetype === build.archetype &&
      guide.class === build.class &&
      guide.ascendancy === build.ascendancy,
  )
}

function inferredCategoryLabel(build: Build) {
  if ((build.confidence?.start_now_score ?? 0) >= 90) return 'League Starter'
  if ((build.components?.boss ?? 0) >= 92) return 'Bossing Focus'
  if ((build.components?.screenwide_aoe ?? 0) >= 95) return 'Big AoE Mapper'
  if ((build.farming_efficiency ?? 0) >= 90) return 'Currency Farmer'
  return 'Endgame Build'
}

function inferredSupportGoals(build: Build) {
  const tags = new Set((build.tags ?? []).map((tag) => tag.toLowerCase()))
  const goals: string[] = []

  if (tags.has('spell')) goals.push('spell damage', 'cast speed')
  if (tags.has('attack')) goals.push('attack speed', 'weapon scaling')
  if (tags.has('area')) goals.push('area of effect', 'area damage')
  if (tags.has('projectile')) goals.push('projectile speed', 'extra projectiles or chain')
  if (tags.has('duration')) goals.push('skill effect duration')
  if (tags.has('cold') || tags.has('fire') || tags.has('lightning')) goals.push('elemental penetration', 'elemental damage')
  if (tags.has('plant')) goals.push('persistent zone scaling')
  if (tags.has('totem')) goals.push('extra totems', 'totem cast speed')

  return goals.slice(0, 5)
}

function syntheticGuideSkills(build: Build): BuildGuideSkill[] {
  return buildSkills(build).map((skill, index) => ({
    role: index === 0 ? 'Main skill' : 'Support engine',
    skill,
    supports: inferredSupportGoals(build),
    why:
      index === 0
        ? [
            `Primary damage driver with ${score(build.components?.clear)} clear and ${score(build.components?.boss)} boss pressure in the model.`,
            `Best scaled by ${build.tags?.slice(0, 3).join(', ') || 'its matching tags'}.`,
          ]
        : [
            `Supports the ${build.primary_skill} shell by adding ${build.reasons?.slice(0, 2).join(' and ') || 'more pressure and utility'}.`,
          ],
  }))
}

function syntheticGuideGear(build: Build): BuildGuideGear {
  const tags = new Set((build.tags ?? []).map((tag) => tag.toLowerCase()))

  return {
    weapon: [
      tags.has('spell')
        ? 'spell levels, spell damage, and cast speed before luxury mods'
        : 'strong local weapon DPS and speed before side stats',
      tags.has('projectile') ? 'projectile speed or extra projectiles where available' : 'reliable scaling for the primary skill family',
      tags.has('area') ? 'area scaling on weapon or focus if available' : 'clean offensive affixes over gimmicks',
    ],
    armour: [
      'life or energy shield on every major slot',
      'capped elemental resistances before offensive greed',
      'movement speed boots so campaign and maps do not stall',
      (build.components?.defense ?? 0) >= 90 ? 'armour/evasion/ES layers that keep mapping smooth' : 'one clean defensive layer instead of split weak stats',
    ],
    jewelry: [
      'attributes needed to wear gems and gear on time',
      tags.has('spell') ? 'mana sustain, spirit, and cast-speed support' : 'recovery and damage support for the main attack loop',
      'resistances and recovery before chase damage pieces',
    ],
    jewels_charms: [
      'damage that matches the primary skill tags',
      'life/defence on every flexible slot',
      'ailment mitigation or recovery where the build currently feels weak',
    ],
  }
}

function syntheticPassiveTree(build: Build): BuildGuidePassiveTree {
  const tags = new Set((build.tags ?? []).map((tag) => tag.toLowerCase()))
  const midgame: string[] = []
  const endgame: string[] = []

  if (tags.has('totem')) midgame.push('totem count, totem cast speed, and totem damage')
  if (tags.has('spell')) midgame.push('spell damage, cast speed, and mana sustain')
  if (tags.has('area')) midgame.push('area damage and increased area of effect')
  if (tags.has('projectile')) midgame.push('projectile speed, chain, or extra projectile support')
  if (tags.has('duration')) midgame.push('skill effect duration for persistent damage zones')
  if (tags.has('cold') || tags.has('fire') || tags.has('lightning')) endgame.push('broad elemental multipliers and penetration')
  if ((build.components?.defense ?? 0) < 88) endgame.push('additional life/defence clusters before more paper DPS')
  endgame.push('jewel sockets only when you already have jewels that solve real damage or defence gaps')

  return {
    early: [
      `Rush efficient ${build.primary_skill} damage first so the campaign never falls behind.`,
      'Take life or defence clusters whenever your clear already feels ahead of the zone level.',
      'Path toward mana, spirit, or sustain nodes as soon as the rotation starts feeling clunky.',
    ],
    midgame: midgame.length ? midgame : ['efficient damage tags for the main skill family', 'a strong sustain layer', 'one clean defensive wheel'],
    endgame,
    note: 'This is a priority roadmap generated from the ranked build data, not an imported tree URL.',
    target_notables: [],
  }
}

function guideSkills(build: Build, guide: BuildGuide | undefined) {
  return guide?.skills?.length ? guide.skills : syntheticGuideSkills(build)
}

function guideGear(build: Build, guide: BuildGuide | undefined) {
  return guide?.gear ?? syntheticGuideGear(build)
}

function guidePassiveTree(build: Build, guide: BuildGuide | undefined) {
  return guide?.passive_tree ?? syntheticPassiveTree(build)
}

function guidePlaystyle(build: Build, guide: BuildGuide | undefined) {
  return guide?.playstyle?.length ? guide.playstyle : buildPlaystyle(build)
}

function progressionPhases(build: Build, guide: BuildGuide | undefined) {
  const tree = guidePassiveTree(build, guide)
  const skills = guideSkills(build, guide)
  const supportNames = skills.flatMap((entry) => entry.supports ?? []).slice(0, 4)

  return [
    {
      title: 'Campaign',
      subtitle: `Lvl ${build.primary_level_requirement ?? 1}+`,
      bullets: [
        `${build.primary_skill} is available ${build.primary_level_requirement && build.primary_level_requirement > 1 ? `by level ${build.primary_level_requirement}` : 'immediately or almost immediately'}.`,
        ...(tree.early ?? []).slice(0, 3),
        supportNames.length ? `Start with easy support wins: ${supportNames.join(', ')}.` : 'Focus on links that improve damage, mana feel, and area coverage.',
      ],
    },
    {
      title: 'Early Maps',
      subtitle: 'Engine online',
      bullets: [
        `Layer in ${build.secondary_skills?.join(', ') || 'the secondary engine'} once the campaign shell feels stable.`,
        ...(tree.midgame ?? []).slice(0, 4),
        `Main mapping goal is ${score(build.components?.clear)} clear with ${score(build.components?.screenwide_aoe)} screen coverage.`,
      ],
    },
    {
      title: 'Endgame',
      subtitle: 'Boss + farm push',
      bullets: [
        ...(tree.endgame ?? []).slice(0, 4),
        `Scale toward ${score(build.components?.boss)} bossing and ${score(build.farming_efficiency, 1)} farm efficiency without dropping your sustain floor.`,
        ...(build.cautions ?? []).slice(0, 1).map((item) => `Watch for ${item}.`),
      ],
    },
  ]
}

function mechanicsRows(build: Build) {
  const skills = buildSkills(build)
  return [
    {
      title: 'Core loop',
      copy: `${skills[0]} creates the main damage pattern, while ${skills.slice(1).join(' and ') || 'the rest of the kit'} keeps clear, boss uptime, or utility online.`,
    },
    {
      title: 'Why the model likes it',
      copy: `It scores because damage ${score(build.components?.damage)}, clear ${score(build.components?.clear)}, defense ${score(build.components?.defense)}, and economy ${score(build.components?.economy)} stay above the floor together.`,
    },
    {
      title: 'Failure points',
      copy: `${(build.cautions ?? []).join('. ') || 'The main risk is usually over-indexing on paper damage before mana, defence, or recovery are stable.'}`,
    },
  ]
}

function scalingRows(build: Build) {
  const tags = new Set((build.tags ?? []).map((tag) => tag.toLowerCase()))
  const rows = [
    { title: 'Base scaling', copy: tags.has('spell') ? 'Prioritize gem levels, spell damage, and cast speed.' : 'Prioritize weapon quality, local DPS, and speed.' },
    { title: 'Coverage', copy: tags.has('area') ? 'AoE is part of the value proposition here, so do not trade it away too early.' : 'Improve uptime and consistency before chasing niche multipliers.' },
    { title: 'Sustain', copy: (build.cautions ?? []).some((item) => /mana|spirit/i.test(item)) ? 'Mana or spirit is a real breakpoint for this build, not a side note.' : 'Recovery and ailment coverage keep the build actually playable.' },
  ]

  if (tags.has('projectile')) {
    rows.push({ title: 'Projectile package', copy: 'Projectile speed, chain, and extra projectiles are often both clear and boss multipliers for this shell.' })
  }

  return rows
}

function targetBuildSpots(data: RankingsData | null, builds: Build[]) {
  const bySlug = new Map(builds.map((build) => [slugifyBuild(build), build]))
  const leagueStart = (data?.start_recommendations ?? [])
    .map((item) => bySlug.get(slugifyBuild(item as Build)))
    .find(Boolean)
  const categories = data?.category_rankings ?? {}

  const fromCategory = (key: string) =>
    (categories[key]?.builds ?? [])
      .map((item) => bySlug.get(slugifyBuild(item as Build)))
      .find(Boolean)

  return [
    { label: 'Campaign / League Start', build: leagueStart ?? builds[0], copy: 'Best when you need a safe opener that comes online early and stays cheap.' },
    { label: 'All-Round Endgame', build: fromCategory('overall') ?? builds[0], copy: 'Good default if you want one shell that maps, farms, and bosses without drama.' },
    { label: 'Big AoE Clear', build: fromCategory('screenwide_clear') ?? builds[0], copy: 'Use this when your main joy is deleting packs and covering the whole screen.' },
    { label: 'Boss / Tanky Goal', build: fromCategory('bossing') ?? fromCategory('tanky_mapper') ?? builds[0], copy: 'A stronger target for arenas, survivability, and late progression stability.' },
  ].filter((entry, index, array) => entry.build && array.findIndex((probe) => probe.build === entry.build) === index)
}

function surfaceLabel(pathname: string) {
  if (pathname.startsWith('/planner')) return 'Planner Lab'
  if (pathname.startsWith('/build/')) return 'Guide Detail'
  if (pathname.startsWith('/starter-builds')) return 'Starter Board'
  if (pathname.startsWith('/builds')) return 'Discovery Board'
  return 'Discovery Board'
}

function starterVerdict(build: Build) {
  const scoreValue = build.confidence?.start_now_score ?? 0

  if (scoreValue >= 90) return 'Excellent starter'
  if (scoreValue >= 82) return 'Good starter'
  if (scoreValue >= 75) return 'Playable starter'
  return 'Advanced start'
}

function availabilityLabel(level: number | undefined | null) {
  if (level == null || level <= 1) return 'Available immediately'
  return `Available at level ${level}`
}

function quickStartChecklist(build: Build, guide: BuildGuide | undefined) {
  const skillRows = guideSkills(build, guide)
  const firstSupports = skillRows[0]?.supports?.slice(0, 3) ?? []
  const secondarySteps = (build.secondary_skills ?? []).map((skill, index) => {
    const level = build.secondary_level_requirements?.[index]
    return `${skill}${level ? ` at level ${level}` : ''}`
  })

  return [
    `${starterVerdict(build)} with ${score(build.confidence?.start_now_score, 0)} starter score and ${build.confidence?.start_risk ?? 'Unknown'} risk.`,
    `Begin with ${build.primary_skill}. ${availabilityLabel(build.primary_level_requirement)}.`,
    firstSupports.length ? `First support priorities: ${firstSupports.join(', ')}.` : 'First links should solve damage, area coverage, and mana feel.',
    secondarySteps.length ? `Add your next engine pieces in this order: ${secondarySteps.join(' -> ')}.` : 'Stay on the primary skill until you can comfortably afford a secondary engine.',
    `On gear, solve ${guideGear(build, guide).armour?.slice(0, 2).join(' and ') || 'resists and movement speed'} before chasing luxury damage.`,
  ]
}

function weakPointFixes(build: Build) {
  const fixes: string[] = []
  const cautionText = (build.cautions ?? []).join(' ').toLowerCase()

  if (cautionText.includes('mana') || cautionText.includes('spirit')) {
    fixes.push('If the build feels bad early, fix mana or spirit first. A weaker but castable setup beats a stronger dead bar.')
  }
  if ((build.components?.defense ?? 0) < 85) {
    fixes.push('If you start dying, take life/defence nodes and upgrade boots/body/helm before trying to brute-force more damage.')
  }
  if ((build.components?.screenwide_aoe ?? 0) < 85) {
    fixes.push('If clear feels cramped, prioritize area/projectile coverage before boss-only scaling.')
  }
  fixes.push('When unsure what to upgrade next, keep the skill loop smooth first, then improve clear, then tighten boss damage.')

  return fixes
}

function normalizeCurrentAscendancy(currentBuild: CurrentBuildData | null, builds: Build[]) {
  if (!currentBuild) return 'Imported build'

  const haystack = `${currentBuild.name ?? ''} ${currentBuild.skills.map((skill) => skill.name).join(' ')}`.toLowerCase()
  const ascendancies = Array.from(new Set(builds.map((build) => build.ascendancy))).sort((left, right) => right.length - left.length)
  const matched = ascendancies.find((ascendancy) => haystack.includes(ascendancy.toLowerCase()))
  if (matched) return matched

  if (!currentBuild.ascendancy) return 'Imported build'

  return currentBuild.ascendancy
    .replace(/([a-z])([A-Z])/g, '$1 $2')
    .replace(/([A-Za-z])(\d+)/g, '$1 $2')
}

function plannerMatchScore(build: Build, currentBuild: CurrentBuildData | null) {
  if (!currentBuild) {
    return build.build_score
  }

  const buildSkillSet = new Set(buildSkills(build).map((skill) => skill.toLowerCase()))
  const currentSkillSet = new Set(currentBuild.skills.map((skill) => skill.name.toLowerCase()))

  let overlap = 0
  currentSkillSet.forEach((skill) => {
    if (buildSkillSet.has(skill)) overlap += 1
  })

  let scoreValue = build.build_score + overlap * 11

  if (currentBuild.ascendancy && build.ascendancy.toLowerCase() === currentBuild.ascendancy.toLowerCase()) {
    scoreValue += 18
  }

  return scoreValue
}

function buildSimilarityScore(build: Build, target: Build) {
  if (build === target) return -1

  const buildTagSet = new Set(build.tags ?? [])
  const targetTagSet = new Set(target.tags ?? [])
  let sharedTags = 0

  buildTagSet.forEach((tag) => {
    if (targetTagSet.has(tag)) sharedTags += 1
  })

  const sharedSkills = buildSkills(build).filter((skill) => buildSkills(target).includes(skill)).length

  return (
    sharedTags * 5 +
    sharedSkills * 12 +
    (build.class === target.class ? 18 : 0) +
    (build.ascendancy === target.ascendancy ? 22 : 0) +
    build.build_score / 8
  )
}

function bucketNameForPassive(passive: CurrentPassive) {
  const text = `${passive.id} ${passive.name} ${Object.keys(passive.stats || {}).join(' ')}`.toLowerCase()

  if (passive.is_keystone) return 'Keystones'
  if (passive.is_notable) return 'Notables'
  if (text.includes('totem')) return 'Totem'
  if (text.includes('spell')) return 'Spell'
  if (text.includes('area')) return 'Area'
  if (text.includes('cast_speed') || text.includes('cast speed')) return 'Cast Speed'
  if (text.includes('mana') || text.includes('spirit') || text.includes('aura')) return 'Mana and Spirit'
  if (text.includes('cold') || text.includes('lightning') || text.includes('fire') || text.includes('elemental')) return 'Elemental'
  if (text.includes('energy_shield') || text.includes('armour') || text.includes('evasion') || text.includes('resist')) return 'Defense'
  return 'Utility'
}

function passiveBuckets(passives: CurrentPassive[] = []) {
  const buckets = new Map<string, CurrentPassive[]>()
  const safePassives = Array.isArray(passives) ? passives.filter(Boolean) : []

  safePassives.forEach((passive) => {
    const bucket = bucketNameForPassive(passive)
    const current = buckets.get(bucket) ?? []
    current.push(passive)
    buckets.set(bucket, current)
  })

  return [...buckets.entries()]
    .map(([name, nodes]) => ({
      name,
      nodes: nodes.sort((left, right) => Number(Boolean(right.is_keystone || right.is_notable)) - Number(Boolean(left.is_keystone || left.is_notable))),
    }))
    .sort((left, right) => right.nodes.length - left.nodes.length)
}

function passiveStatRows(passives: CurrentBuildData['passives'] = []) {
  const totals: Record<string, number> = {}
  const safePassives = Array.isArray(passives) ? passives.filter(Boolean) : []

  safePassives.forEach((passive) => {
    Object.entries(passive.stats || {}).forEach(([key, value]) => {
      if (typeof value !== 'number') return
      totals[key] = (totals[key] ?? 0) + value
    })
  })

  return Object.entries(totals)
    .map(([stat, value]) => ({ stat, value: Math.round(value * 100) / 100 }))
    .sort((left, right) => Math.abs(right.value) - Math.abs(left.value))
}

function inferCurrentArchetype(currentBuild: CurrentBuildData | null) {
  if (!currentBuild) return 'Imported build'

  const names = new Set(currentBuild.skills.map((skill) => skill.name))
  currentBuild.skills.forEach((skill) => skill.supports.forEach((support) => names.add(support.name)))

  if (names.has('Spell Totem') && names.has('Grim Pillars')) return 'Grim Pillars Spell Totem Oracle'
  if (names.has('Entangle') && names.has('Thunderstorm')) return 'Plant Oracle hybrid'
  if (names.has('Volatile Dead')) return 'Spellcaster Oracle'
  return 'Custom imported setup'
}

function currentBuildGearFlags(currentBuild: CurrentBuildData | null) {
  if (!currentBuild) {
    return {
      castSpeed: 0,
      rarity: 0,
      spellLevels: 0,
      spirit: 0,
      resistances: 0,
    }
  }

  const text = currentBuild.inventory.map((item) => item.raw).join('\n')
  return {
    castSpeed: (text.match(/Cast Speed/gi) || []).length,
    rarity: (text.match(/Rarity/gi) || []).length,
    resistances: (text.match(/Resistance/gi) || []).length,
    spellLevels: (text.match(/Level of all Spell Skills/gi) || []).length,
    spirit: (text.match(/Spirit/gi) || []).length,
  }
}

function estimateCurrentBuildModel(currentBuild: CurrentBuildData | null) {
  if (!currentBuild) {
    return {
      aoe: 0,
      archetype: 'Imported build',
      clear: 0,
      defense: 0,
      economy: 0,
      relativeDps: 0,
      spiritFocus: 0,
      totalNodes: 0,
    }
  }

  const statRows = passiveStatRows(currentBuild.passives)
  const statValue = (pattern: RegExp) =>
    statRows
      .filter((row) => pattern.test(row.stat))
      .reduce((sum, row) => sum + row.value, 0)

  const gear = currentBuildGearFlags(currentBuild)
  const extraTotems = statValue(/totem/i)
  const castSpeed = statValue(/cast_speed/i) + gear.castSpeed * 6
  const aoe = statValue(/area|aoe/i) + (currentBuild.skills.some((skill) => skill.name === 'Entangle') ? 22 : 0)
  const spell = statValue(/spell|lightning|fire|cold|elemental/i) + gear.spellLevels * 18
  const defense = statValue(/energy_shield|armour|evasion|resistance|life|block/i) + gear.resistances * 4
  const economy = gear.rarity * 8 + (currentBuild.inventory.some((item) => /movement speed/i.test(item.raw)) ? 18 : 0)
  const spiritFocus = statValue(/spirit|mana|aura/i) + gear.spirit * 10

  return {
    archetype: inferCurrentArchetype(currentBuild),
    relativeDps: Math.round(100 + spell * 0.9 + extraTotems * 1.4 + castSpeed * 0.7),
    clear: Math.round(50 + aoe * 0.8 + castSpeed * 0.4),
    defense: Math.round(45 + defense * 0.5),
    economy: Math.round(40 + economy),
    aoe: Math.round(aoe),
    spiritFocus: Math.round(spiritFocus),
    totalNodes: (currentBuild.passives ?? []).length,
  }
}

function useAppData() {
  return useOutletContext<OutletContextValue>()
}

function SkillMedallion({
  imageUrl,
  label,
  small = false,
}: {
  imageUrl?: string | null
  label: string
  small?: boolean
}) {
  return (
    <div className={small ? 'skill-medallion small' : 'skill-medallion'} title={label}>
      {imageUrl ? <img alt={label} loading="lazy" src={imageUrl} /> : <span>{initials(label)}</span>}
    </div>
  )
}

function SegmentedGauge({
  label,
  tone = 'accent',
  value,
}: {
  label: string
  tone?: 'accent' | 'muted'
  value: number
}) {
  const clamped = Math.max(0, Math.min(10, Math.round(value / 10)))

  return (
    <div className="segmented-gauge">
      <div className="segmented-gauge-head">
        <span>{label}</span>
        <strong>{value}</strong>
      </div>
      <div className="segmented-gauge-track" role="presentation">
        {Array.from({ length: 10 }, (_, index) => (
          <span
            className={
              index < clamped
                ? tone === 'muted'
                  ? 'segment filled muted'
                  : 'segment filled'
                : 'segment'
            }
            key={`${label}-${index}`}
          />
        ))}
      </div>
    </div>
  )
}

function GearItemCard({
  item,
  compact = false,
  minimal = false,
}: {
  compact?: boolean
  item: CurrentBuildData['inventory'][number]
  minimal?: boolean
}) {
  const visibleMods = minimal ? item.mods.slice(0, 1) : item.mods.slice(0, compact ? 2 : 4)

  return (
    <article
      className={`${compact ? 'gear-item compact' : 'gear-item'} ${minimal ? 'minimal' : ''}`}
      data-coord={item.slot_label.slice(0, 3).toUpperCase()}
    >
      <div className="gear-item-art">
        {item.image_url ? <img alt={item.base} loading="lazy" src={item.image_url} /> : <span>{initials(item.base || item.slot_label)}</span>}
      </div>
      <div className="gear-item-body">
        <span className="chip chip-muted">{item.slot_label}</span>
        <h3>{item.name}</h3>
        <p>{item.base}</p>
        <ul className="gear-mods">
          {visibleMods.map((mod, index) => (
            <li key={`${item.slot}-${index}-${mod}`}>{mod}</li>
          ))}
        </ul>
      </div>
    </article>
  )
}

function BuildCard({
  build,
  assets,
  emphasis = 'default',
}: {
  assets: AssetManifest | null
  build: Build
  emphasis?: 'default' | 'featured'
}) {
  const skills = buildSkills(build)
  return (
    <Link
      className={`build-card ${classTone(build.class)} ${emphasis === 'featured' ? 'build-card-featured' : ''}`}
      data-coord={`B-${String(build.rank).padStart(2, '0')}`}
      to={`/build/${slugifyBuild(build)}`}
    >
      <div className="build-card-art">
        <span className="eyebrow">#{build.rank}</span>
        <div className="build-card-icons">
          {skills.slice(0, 3).map((skill, index) => (
            <SkillMedallion imageUrl={skillArt(skill, assets)} key={`${skill}-${index}`} label={skill} small={index > 0} />
          ))}
        </div>
        <div className="build-card-scores">
          <span>{score(build.build_score, 1)} score</span>
          <span>{score(build.components?.screenwide_aoe)} AoE</span>
        </div>
      </div>
      <div className="build-card-body">
        <div className="build-card-meta">
          <span className="chip chip-muted">{build.class}</span>
          <span className="chip chip-muted">{build.ascendancy}</span>
          <span className="chip chip-gold">{sourceLabel(build)}</span>
        </div>
        <h3>{build.archetype}</h3>
        <p>{buildSkills(build).join(' · ')}</p>
        <div className="stat-grid">
          <div>
            <span>Damage</span>
            <strong>{score(build.components?.damage)}</strong>
          </div>
          <div>
            <span>Clear</span>
            <strong>{score(build.components?.clear)}</strong>
          </div>
          <div>
            <span>Defense</span>
            <strong>{score(build.components?.defense)}</strong>
          </div>
          <div>
            <span>Farm</span>
            <strong>{score(build.farming_efficiency, 1)}</strong>
          </div>
        </div>
      </div>
    </Link>
  )
}

function AppShell({
  assets,
  currentBuild,
  data,
  status,
}: {
  assets: AssetManifest | null
  currentBuild: CurrentBuildData | null
  data: RankingsData | null
  status: AppStatus
}) {
  const location = useLocation()
  const builds = data?.build_rankings ?? []
  const shellClass = location.pathname.startsWith('/planner') ? 'shell shell-planner' : 'shell'
  const surface = surfaceLabel(location.pathname)
  const zoneLabel =
    location.pathname === '/planner'
      ? 'ZONE: PLN-01'
      : `ZONE: ${location.pathname === '/' ? 'HOME-00' : location.pathname.replace(/\//g, '').toUpperCase() || 'ROOT'}`
  const syncLabel = data?.meta?.generated_at
    ? new Date(data.meta.generated_at).toLocaleString('en-US', {
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        month: 'short',
      })
    : 'SYNC: --'

  return (
    <div className={shellClass}>
      <div aria-hidden="true" className="shell-annotations">
        <span className="annotation top-left">{data?.meta?.game_version ? `REV ${data.meta.game_version}` : 'REV 0.2.x'}</span>
        <span className="annotation top-right">{zoneLabel}</span>
        <span className="annotation bottom-left">{data?.meta?.patch_label ?? 'PATCH: LOADING'}</span>
        <span className="annotation bottom-right">{syncLabel}</span>
      </div>
      <header className="shell-header">
        <div className="shell-header-inner">
          <Link className="brand" to="/">
            <span className="brand-mark">PB</span>
            <div>
              <strong>Aetherplanner</strong>
              <span>PoE 2 discovery, guide, and planner system</span>
            </div>
          </Link>
          <nav className="primary-nav" aria-label="Primary">
            {primaryNav.map((item) => (
              <Link
                className={location.pathname === item.to ? 'nav-link active' : 'nav-link'}
                key={item.to}
                to={item.to}
              >
                {item.label}
              </Link>
            ))}
          </nav>
          <div className="shell-toolbar">
            <label className="shell-search">
              <span>Search builds</span>
              <input placeholder="oracle / aoe / league start" type="text" />
            </label>
            <Link className="button button-primary shell-create-link" to="/planner">
              Create Build
            </Link>
            <div className="shell-meta">
              <span>{surface}</span>
              <strong>{compact(builds.length)} ranked builds</strong>
            </div>
          </div>
        </div>
      </header>

      <main className="shell-main">
        <Outlet context={{ assets, builds, currentBuild, data, status }} />
      </main>

      <footer className="shell-footer">
        <div>
          <strong>Data spine</strong>
          <span>
            {data?.meta?.total_builds_evaluated ?? '...'} builds analyzed ·{' '}
            {data?.meta?.passive_tree_nodes_indexed ?? '...'} passive nodes indexed
          </span>
        </div>
        <div>
          <strong>Planner status</strong>
          <span>Planner workspace is native React with in-app gear, skills, passives, matches, and heuristic damage reads.</span>
        </div>
      </footer>
    </div>
  )
}

function LoadingState({ title, body }: { body: string; title: string }) {
  return (
    <section className="empty-state">
      <div className="panel panel-glow">
        <span className="eyebrow">Loading</span>
        <h1>{title}</h1>
        <p>{body}</p>
      </div>
    </section>
  )
}

function HomePage() {
  const { assets, builds, currentBuild, data, status } = useAppData()

  if (status === 'loading') {
    return (
      <LoadingState
        title="Assembling the build board"
        body="Pulling ranked builds, league-start recommendations, and the guide shell into one place."
      />
    )
  }

  if (!data) {
    return (
      <LoadingState
        title="The build feed could not load"
        body="The frontend is up, but the rankings JSON did not come through. We can fix the data path next."
      />
    )
  }

  const featured = builds.slice(0, 3)
  const starters = [...builds]
    .sort((left, right) => (right.confidence?.start_now_score ?? 0) - (left.confidence?.start_now_score ?? 0))
    .slice(0, 4)
  const farmWinners = [...builds]
    .sort((left, right) => (right.farming_efficiency ?? 0) - (left.farming_efficiency ?? 0))
    .slice(0, 4)
  const discovered = builds.find((build) => build.source_type === 'data_discovered') ?? builds[0]
  const starterSpotlight = starters[0] ?? builds[0]
  const currentBuildMatch = currentBuild
    ? [...builds].sort((left, right) => plannerMatchScore(right, currentBuild) - plannerMatchScore(left, currentBuild))[0]
    : null
  const currentAscendancyLabel = normalizeCurrentAscendancy(currentBuild, builds)
  const targetPaths = targetBuildSpots(data, builds)

  const classes = Array.from(new Set(builds.map((build) => build.class))).sort()

  return (
    <>
      <section className="hero-band">
        <div className="hero-copy panel panel-glow">
          <span className="eyebrow">Discovery Board</span>
          <h1>Find the right PoE 2 build, learn it, then take it into the lab.</h1>
          <p>
            Use the discovery board to choose a build by goal, the guide pages to understand how it works from campaign
            to endgame, and the planner lab to compare it against your own character.
          </p>
          <div className="hero-actions">
            <Link className="button button-primary" to="/builds">
              Open Discovery Board
            </Link>
            <Link className="button button-secondary" to="/planner">
              Open Planner Lab
            </Link>
          </div>
        </div>
        <aside className="hero-side panel">
          <span className="eyebrow">System Readout</span>
          <div className="kpi-grid">
            <div>
              <strong>{compact(data.meta?.total_builds_evaluated)}</strong>
              <span>Builds evaluated</span>
            </div>
            <div>
              <strong>{compact(data.meta?.data_discovered_builds)}</strong>
              <span>Model-discovered</span>
            </div>
            <div>
              <strong>{compact(data.meta?.total_skills_analyzed)}</strong>
              <span>Skills analyzed</span>
            </div>
            <div>
              <strong>{data.meta?.game_version ?? 'Unknown'}</strong>
              <span>Game version</span>
            </div>
          </div>
        </aside>
      </section>

      <section className="section">
        <div className="section-heading">
          <div>
            <span className="eyebrow">Use This Board</span>
            <h2>Start fast, farm fast, learn fast</h2>
          </div>
        </div>
        <div className="meta-radar">
          {[
            {
              eyebrow: 'Best Overall',
              build: builds[0],
              metric: `${score(builds[0]?.build_score, 1)} score`,
            },
            {
              eyebrow: 'Start Now',
              build: starterSpotlight,
              metric: `${score(starterSpotlight?.confidence?.start_now_score, 1)} start-now`,
            },
            {
              eyebrow: 'Divine Farm',
              build: farmWinners[0],
              metric: `${score(farmWinners[0]?.farming_efficiency, 1)} farm`,
            },
            {
              eyebrow: 'Model Found',
              build: discovered,
              metric: sourceLabel(discovered),
            },
          ].map((entry) =>
            entry.build ? (
              <Link className="feature-stat-card" key={`${entry.eyebrow}-${slugifyBuild(entry.build)}`} to={`/build/${slugifyBuild(entry.build)}`}>
                <span className="eyebrow">{entry.eyebrow}</span>
                <strong>{entry.build.archetype}</strong>
                <p>
                  {entry.build.class} · {entry.build.ascendancy}
                </p>
                <div className="build-card-icons">
                  {buildSkills(entry.build).slice(0, 3).map((skill, index) => (
                    <SkillMedallion imageUrl={skillArt(skill, assets)} key={`${entry.eyebrow}-${skill}-${index}`} label={skill} small />
                  ))}
                </div>
                <span className="feature-stat-metric">{entry.metric}</span>
              </Link>
            ) : null,
          )}
        </div>
      </section>

      <section className="section">
        <div className="section-heading">
          <div>
            <span className="eyebrow">Featured Builds</span>
            <h2>Current front-runners</h2>
          </div>
          <Link className="inline-link" to="/builds">
            See all builds
          </Link>
        </div>
        <div className="card-grid card-grid-featured">
          {featured.map((build) => (
            <BuildCard assets={assets} build={build} emphasis="featured" key={slugifyBuild(build)} />
          ))}
        </div>
      </section>

      <section className="section">
        <div className="section-heading">
          <div>
            <span className="eyebrow">Target Paths</span>
            <h2>Choose a build by the job you want it to do</h2>
          </div>
        </div>
        <div className="target-build-grid">
          {targetPaths.map((entry) => (
            <Link className="target-build-card" key={`${entry.label}-${slugifyBuild(entry.build)}`} to={`/build/${slugifyBuild(entry.build)}`}>
              <span className="eyebrow">{entry.label}</span>
              <h3>{entry.build.archetype}</h3>
              <p>{entry.copy}</p>
              <div className="target-build-metrics">
                <div>
                  <strong>{score(entry.build.confidence?.start_now_score, 0)}</strong>
                  <span>start</span>
                </div>
                <div>
                  <strong>{score(entry.build.components?.screenwide_aoe, 0)}</strong>
                  <span>aoe</span>
                </div>
                <div>
                  <strong>{score(entry.build.components?.boss, 0)}</strong>
                  <span>boss</span>
                </div>
              </div>
            </Link>
          ))}
        </div>
      </section>

      <section className="section two-column">
        <div className="panel">
          <div className="section-heading">
            <div>
              <span className="eyebrow">Starter Builds</span>
              <h2>Strong first characters</h2>
            </div>
            <Link className="inline-link" to="/starter-builds">
              Open starter board
            </Link>
          </div>
          <div className="mini-list">
            {starters.map((build) => (
              <Link className="mini-row" key={slugifyBuild(build)} to={`/build/${slugifyBuild(build)}`}>
                <div>
                  <strong>{build.archetype}</strong>
                  <span>
                    {build.class} · {build.ascendancy}
                  </span>
                </div>
                <div className="mini-row-metrics">
                  <strong>{score(build.confidence?.start_now_score, 1)}</strong>
                  <span>start-now</span>
                </div>
              </Link>
            ))}
          </div>
        </div>

        <div className="panel">
          <div className="section-heading">
            <div>
              <span className="eyebrow">Divine Farm</span>
              <h2>Fastest currency engines</h2>
            </div>
            <Link className="inline-link" to="/builds">
              Filter the board
            </Link>
          </div>
          <div className="mini-list">
            {farmWinners.map((build) => (
              <Link className="mini-row" key={slugifyBuild(build)} to={`/build/${slugifyBuild(build)}`}>
                <div>
                  <strong>{build.archetype}</strong>
                  <span>{buildSkills(build).join(' · ')}</span>
                </div>
                <div className="mini-row-metrics">
                  <strong>{score(build.farming_efficiency, 1)}</strong>
                  <span>farm</span>
                </div>
              </Link>
            ))}
          </div>
        </div>
      </section>

      <section className="section">
        <div className="section-heading">
          <div>
            <span className="eyebrow">Browse By Class</span>
            <h2>Class hubs</h2>
          </div>
        </div>
        <div className="class-rail">
          {classes.map((className) => (
            <Link className={`class-pill ${classTone(className)}`} key={className} to={`/builds?class=${encodeURIComponent(className)}`}>
              <strong>{className}</strong>
              <span>{builds.filter((build) => build.class === className).length} builds</span>
            </Link>
          ))}
        </div>
      </section>

      {currentBuild ? (
        <section className="section">
          <div className="section-heading">
            <div>
              <span className="eyebrow">Imported Character</span>
              <h2>{currentBuild.name ?? 'Current character'} gear snapshot</h2>
            </div>
            <Link className="inline-link" to="/planner">
              Open planner workspace
            </Link>
          </div>
          {currentBuildMatch ? (
            <div className="panel imported-match-banner">
              <div>
                <span className="eyebrow">Closest Ranked Match</span>
                <h2>{currentBuildMatch.archetype}</h2>
                <p>
                  Your imported build looks closest to a {currentAscendancyLabel} path that overlaps with{' '}
                  {buildSkills(currentBuildMatch).slice(0, 3).join(', ')}.
                </p>
              </div>
              <div className="imported-match-actions">
                <div className="mini-row-metrics">
                  <strong>{score(plannerMatchScore(currentBuildMatch, currentBuild), 0)}</strong>
                  <span>fit</span>
                </div>
                <Link className="button button-secondary" to={`/build/${slugifyBuild(currentBuildMatch)}`}>
                  Open matched guide
                </Link>
              </div>
            </div>
          ) : null}
          <div className="two-column">
            <div className="panel">
              <span className="eyebrow">Equipment</span>
              <div className="gear-grid compact">
                {currentBuild.inventory.map((item) => (
                  <GearItemCard compact item={item} key={`${item.slot}-${item.base}`} />
                ))}
              </div>
            </div>
            <div className="panel">
              <span className="eyebrow">Skill Visuals</span>
              <div className="current-skills">
                {currentBuild.skills.slice(0, 8).map((skill, index) => (
                  <div className="current-skill-row" key={`${skill.name}-${index}`}>
                    <SkillMedallion imageUrl={skill.image_url} label={skill.name} />
                    <div>
                      <strong>{skill.name}</strong>
                      <div className="support-strip">
                        {skill.supports.slice(0, 4).map((support, supportIndex) => (
                          <SkillMedallion
                            imageUrl={support.image_url}
                            key={`${skill.name}-${support.name}-${supportIndex}`}
                            label={support.name}
                            small
                          />
                        ))}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>
      ) : null}

      <section className="section methodology-grid">
        <div className="panel">
          <span className="eyebrow">Data Inputs</span>
          <h2>What feeds the rankings</h2>
          <ul className="detail-list">
            <li>Raw skill, passive, and item metadata from the indexed PoE 2 data source.</li>
            <li>Community-seeded reference builds where players already proved a concept works in practice.</li>
            <li>Model-generated scoring that weighs damage, clear, defense, farming tempo, and start-now risk.</li>
          </ul>
        </div>
        <div className="panel">
          <span className="eyebrow">How To Use It</span>
          <h2>Don’t just chase rank one</h2>
          <ul className="detail-list">
            <li>Use overall score when you want the most complete build package.</li>
            <li>Use league-start when you are beginning now and cannot assume expensive gear.</li>
            <li>Use big AoE and divine farm when your goal is mapping speed and currency pressure.</li>
          </ul>
        </div>
      </section>
    </>
  )
}

function BuildsPage({ starterOnly = false }: { starterOnly?: boolean }) {
  const { assets, builds, data, status } = useAppData()
  const location = useLocation()
  const [search, setSearch] = useState('')
  const [selectedClass, setSelectedClass] = useState(starterOnly ? 'All' : 'All')
  const [selectedSort, setSelectedSort] = useState(starterOnly ? 'league-start' : 'overall')
  const deferredSearch = useDeferredValue(search)

  useEffect(() => {
    const requested = new URLSearchParams(location.search).get('class')
    if (!requested) return
    setSelectedClass(requested)
  }, [location.search])

  if (status === 'loading') {
    return (
      <LoadingState
        title="Loading builds"
        body="The build index is about to fill in with filters, rankings, and guide cards."
      />
    )
  }

  const classOptions = ['All', ...Array.from(new Set(builds.map((build) => build.class))).sort()]
  let filtered = starterOnly
    ? builds.filter((build) => (build.confidence?.start_now_score ?? 0) >= 75)
    : [...builds]

  if (selectedClass !== 'All') {
    filtered = filtered.filter((build) => build.class === selectedClass)
  }

  const q = deferredSearch.trim().toLowerCase()
  if (q) {
    filtered = filtered.filter((build) =>
      `${build.archetype} ${build.class} ${build.ascendancy} ${buildSkills(build).join(' ')} ${(build.tags ?? []).join(' ')}`
        .toLowerCase()
        .includes(q),
    )
  }

  filtered.sort((left, right) => {
    if (selectedSort === 'league-start') {
      return (right.confidence?.start_now_score ?? 0) - (left.confidence?.start_now_score ?? 0)
    }
    if (selectedSort === 'clear') {
      return (right.components?.screenwide_aoe ?? 0) - (left.components?.screenwide_aoe ?? 0)
    }
    if (selectedSort === 'farm') {
      return (right.farming_efficiency ?? 0) - (left.farming_efficiency ?? 0)
    }
    return right.build_score - left.build_score
  })

  const leadBuild = filtered[0] ?? null
  const missionPaths = targetBuildSpots(data, builds)

  return (
    <>
      <section className="page-band">
        <div>
          <span className="eyebrow">{starterOnly ? 'Starter Board' : 'Discovery Board'}</span>
          <h1>{starterOnly ? 'League-start drafting board' : 'Choose a build by goal, not guesswork'}</h1>
          <p>
            Find the right build for campaign, mapping, divine farm, or tanky endgame, then jump straight into a guide
            page that explains how to actually play it.
          </p>
        </div>
        <div className="page-band-meta">
          <strong>{filtered.length}</strong>
          <span>visible builds</span>
        </div>
      </section>

      {!starterOnly ? (
        <section className="section">
          <div className="section-heading">
            <div>
              <span className="eyebrow">Mission Profiles</span>
              <h2>Discovery paths</h2>
            </div>
          </div>
          <div className="target-build-grid">
            {missionPaths.map((entry) => (
              <Link className="target-build-card" key={`${entry.label}-${slugifyBuild(entry.build)}`} to={`/build/${slugifyBuild(entry.build)}`}>
                <span className="eyebrow">{entry.label}</span>
                <h3>{entry.build.archetype}</h3>
                <p>{entry.copy}</p>
                <div className="target-build-metrics">
                  <div>
                    <strong>{score(entry.build.confidence?.start_now_score, 0)}</strong>
                    <span>start</span>
                  </div>
                  <div>
                    <strong>{score(entry.build.components?.screenwide_aoe, 0)}</strong>
                    <span>aoe</span>
                  </div>
                  <div>
                    <strong>{score(entry.build.farming_efficiency, 0)}</strong>
                    <span>farm</span>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        </section>
      ) : null}

      <section className="filter-bar panel">
        <input
          aria-label="Search builds"
          className="search-input"
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search oracle, totem, aoe, spear..."
          value={search}
        />
        <div className="chip-group">
          {classOptions.map((className) => (
            <button
              className={selectedClass === className ? 'chip-button active' : 'chip-button'}
              key={className}
              onClick={() => setSelectedClass(className)}
              type="button"
            >
              {className}
            </button>
          ))}
        </div>
        <div className="chip-group">
          {[
            { id: 'overall', label: 'Overall' },
            { id: 'league-start', label: 'League Start' },
            { id: 'clear', label: 'Big AoE' },
            { id: 'farm', label: 'Divine Farm' },
          ].map((option) => (
            <button
              className={selectedSort === option.id ? 'chip-button active' : 'chip-button'}
              key={option.id}
              onClick={() => setSelectedSort(option.id)}
              type="button"
            >
              {option.label}
            </button>
          ))}
        </div>
      </section>

      {leadBuild ? (
        <section className={`results-spotlight panel ${classTone(leadBuild.class)}`}>
          <div className="results-spotlight-copy">
            <span className="eyebrow">Filtered Front-Runner</span>
            <h2>{leadBuild.archetype}</h2>
            <p>
              {leadBuild.class} · {leadBuild.ascendancy} · {buildSkills(leadBuild).join(' · ')}
            </p>
            <div className="build-card-icons">
              {buildSkills(leadBuild).slice(0, 4).map((skill, index) => (
                <SkillMedallion imageUrl={skillArt(skill, assets)} key={`${skill}-${index}`} label={skill} />
              ))}
            </div>
            <div className="hero-actions">
              <Link className="button button-primary" to={`/build/${slugifyBuild(leadBuild)}`}>
                Open guide
              </Link>
              <Link className="button button-secondary" to="/planner">
                Compare in planner
              </Link>
            </div>
          </div>
          <div className="results-spotlight-metrics">
            <div>
              <strong>{score(leadBuild.build_score, 1)}</strong>
              <span>overall</span>
            </div>
            <div>
              <strong>{score(leadBuild.components?.screenwide_aoe)}</strong>
              <span>AoE</span>
            </div>
            <div>
              <strong>{score(leadBuild.farming_efficiency, 1)}</strong>
              <span>farm</span>
            </div>
            <div>
              <strong>{score(leadBuild.confidence?.start_now_score, 1)}</strong>
              <span>start-now</span>
            </div>
          </div>
        </section>
      ) : (
        <section className="empty-state">
          <div className="panel">
            <span className="eyebrow">No matches</span>
            <h1>No builds match that filter set</h1>
            <p>Clear the class or search filters and the ranked board will fill back in.</p>
          </div>
        </section>
      )}

      <section className="section">
        <div className="card-grid">
          {filtered.map((build) => (
            <BuildCard assets={assets} build={build} key={slugifyBuild(build)} />
          ))}
        </div>
      </section>
    </>
  )
}

function BuildDetailPage() {
  const { assets, builds, currentBuild, data, status } = useAppData()
  const { slug } = useParams()

  if (status === 'loading') {
    return (
      <LoadingState
        title="Opening guide"
        body="Pulling together the overview, strengths, gear priorities, and planner workspace for this build."
      />
    )
  }

  const build = builds.find((entry) => slugifyBuild(entry) === slug)

  if (!build) {
    return (
      <section className="empty-state">
        <div className="panel panel-glow">
          <span className="eyebrow">Not found</span>
          <h1>That build guide is missing</h1>
          <p>The route is live, but this slug does not match a ranked build in the current dataset.</p>
          <Link className="button button-primary" to="/builds">
            Back to builds
          </Link>
        </div>
      </section>
    )
  }

  const variants = [
    {
      title: 'League Start',
      value: score(build.confidence?.start_now_score, 1),
      copy: 'How safe it is to begin now without fantasy gear assumptions.',
    },
    {
      title: 'Mapper',
      value: score(build.components?.clear),
      copy: 'How hard it pushes map flow and pack deletion once the engine is online.',
    },
    {
      title: 'Bossing',
      value: score(build.components?.boss),
      copy: 'How well it converts into single-target pressure when the arena narrows.',
    },
  ]
  const currentFit = currentBuild ? score(plannerMatchScore(build, currentBuild), 0) : null
  const similarBuilds = builds
    .filter((entry) => entry !== build)
    .sort((left, right) => buildSimilarityScore(right, build) - buildSimilarityScore(left, build))
    .slice(0, 3)
  const currentAscendancyLabel = normalizeCurrentAscendancy(currentBuild, builds)
  const guide = guideForBuild(build, data)
  const journey = progressionPhases(build, guide)
  const mechanics = mechanicsRows(build)
  const scaling = scalingRows(build)
  const guideSkillRows = guideSkills(build, guide)
  const guideGearRows = guideGear(build, guide)
  const guideTree = guidePassiveTree(build, guide)
  const guidePlaystyleRows = guidePlaystyle(build, guide)
  const quickStart = quickStartChecklist(build, guide)
  const weakPoints = weakPointFixes(build)

  return (
    <>
      <section className={`detail-hero ${classTone(build.class)}`}>
        <div className="detail-hero-main">
          <div className="hero-badges">
            <span className="chip chip-gold">#{build.rank} Overall</span>
            <span className="chip chip-muted">{build.class}</span>
            <span className="chip chip-muted">{build.ascendancy}</span>
            <span className="chip chip-muted">{data?.meta?.patch_label ?? 'Current patch'}</span>
          </div>
          <div className="hero-skill-strip">
            {buildSkills(build).slice(0, 4).map((skill, index) => (
              <SkillMedallion imageUrl={skillArt(skill, assets)} key={`${skill}-${index}`} label={skill} />
            ))}
          </div>
          <h1>{build.archetype}</h1>
          <p>
            {sourceLabel(build)} · {guide?.category ?? inferredCategoryLabel(build)} · {buildSkills(build).join(' · ')}
          </p>
          <div className="hero-actions">
            <Link className="button button-primary" to="/planner">
              Open Planner Lab
            </Link>
            <Link className="button button-secondary" to="/builds">
              Back to Discovery
            </Link>
            {build.source_url ? (
              <a className="button button-secondary" href={build.source_url} rel="noreferrer" target="_blank">
                Source
              </a>
            ) : null}
          </div>
        </div>
        <div className="detail-hero-side panel">
          <div className="metric-band">
            <div>
              <span>Build score</span>
              <strong>{score(build.build_score, 1)}</strong>
            </div>
            <div>
              <span>Clear</span>
              <strong>{score(build.components?.clear)}</strong>
            </div>
            <div>
              <span>Screen AoE</span>
              <strong>{score(build.components?.screenwide_aoe)}</strong>
            </div>
            <div>
              <span>Farm</span>
              <strong>{score(build.farming_efficiency, 1)}</strong>
            </div>
          </div>
        </div>
      </section>

      <section className="detail-layout">
        <aside className="toc panel">
          <span className="eyebrow">Drawing List</span>
          <nav>
            {detailSections.map((section) => (
              <a href={`#${section.id}`} key={section.id}>
                {section.label}
              </a>
            ))}
          </nav>
        </aside>

        <div className="detail-content">
          <section className="panel" id="quickstart">
            <span className="eyebrow">Start Here</span>
            <h2>What to do if you want to play this build right now</h2>
            <div className="guide-cols">
              <div className="guide-col">
                <h3>Quick-start checklist</h3>
                <ul className="detail-list compact-list">
                  {quickStart.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
              <div className="guide-col">
                <h3>Skill unlock order</h3>
                <div className="timeline-list">
                  <article className="timeline-step">
                    <strong>{build.primary_skill}</strong>
                    <span>{availabilityLabel(build.primary_level_requirement)}</span>
                  </article>
                  {(build.secondary_skills ?? []).map((skill, index) => (
                    <article className="timeline-step" key={`${skill}-${index}`}>
                      <strong>{skill}</strong>
                      <span>{availabilityLabel(build.secondary_level_requirements?.[index])}</span>
                    </article>
                  ))}
                </div>
                <p className="guide-footer-copy">
                  Use the primary skill as the backbone early. Add the secondary engine only when you can support the mana,
                  links, and gear stats it asks for.
                </p>
              </div>
            </div>
            <div className="guide-cols">
              <div className="guide-col">
                <h3>Early gear checklist</h3>
                <ul className="detail-list compact-list">
                  {(guideGearRows.armour ?? []).slice(0, 4).map((item) => (
                    <li key={`early-armour-${item}`}>{item}</li>
                  ))}
                  {(guideGearRows.weapon ?? []).slice(0, 2).map((item) => (
                    <li key={`early-weapon-${item}`}>{item}</li>
                  ))}
                </ul>
              </div>
              <div className="guide-col">
                <h3>If it feels weak</h3>
                <ul className="detail-list compact-list">
                  {weakPoints.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
            </div>
          </section>

          <section className="panel" id="overview">
            <span className="eyebrow">Build Overview</span>
            <h2>Why the board keeps this build near the top</h2>
            <p>{build.evidence_basis ?? 'This ranking is assembled from in-game skill data, legality checks, and build scoring.'}</p>
            <div className="variant-grid">
              {variants.map((variant) => (
                <div className="variant-card" key={variant.title}>
                  <strong>{variant.title}</strong>
                  <span className="variant-score">{variant.value}</span>
                  <p>{variant.copy}</p>
                </div>
              ))}
            </div>
            {currentBuild ? (
              <div className="current-fit-banner">
                <div>
                  <span className="eyebrow">Imported Build Fit</span>
                  <h3>{currentFit} fit</h3>
                  <p>
                    Compared against your imported {currentAscendancyLabel} setup, this guide overlaps on skill package and
                    overall build direction strongly enough to be a serious reference target.
                  </p>
                </div>
                <Link className="button button-secondary" to="/planner">
                  Open comparison workspace
                </Link>
              </div>
            ) : null}
          </section>

          <section className="panel" id="progression">
            <span className="eyebrow">Campaign to Endgame</span>
            <h2>How to actually progress this build</h2>
            <div className="journey-grid">
              {journey.map((phase) => (
                <article className="stage-card" key={phase.title}>
                  <span className="eyebrow">{phase.subtitle}</span>
                  <h3>{phase.title}</h3>
                  <ul className="detail-list compact-list">
                    {phase.bullets.map((item) => (
                      <li key={`${phase.title}-${item}`}>{item}</li>
                    ))}
                  </ul>
                </article>
              ))}
            </div>
          </section>

          <section className="panel" id="mechanics">
            <span className="eyebrow">Why It Works</span>
            <h2>Mechanics and scaling in plain English</h2>
            <div className="guide-cols">
              <div className="guide-col">
                <h3>Mechanics</h3>
                <div className="guide-stack">
                  {mechanics.map((row) => (
                    <article className="guide-note" key={row.title}>
                      <strong>{row.title}</strong>
                      <p>{row.copy}</p>
                    </article>
                  ))}
                </div>
              </div>
              <div className="guide-col">
                <h3>Scaling Priorities</h3>
                <div className="guide-stack">
                  {scaling.map((row) => (
                    <article className="guide-note" key={row.title}>
                      <strong>{row.title}</strong>
                      <p>{row.copy}</p>
                    </article>
                  ))}
                </div>
              </div>
            </div>
          </section>

          <section className="panel" id="strengths">
            <span className="eyebrow">Strengths and Weaknesses</span>
            <h2>What the raw data loves, and what it still worries about</h2>
            <div className="two-column cards">
              <div className="subpanel">
                <h3>Strengths</h3>
                <ul className="detail-list">
                  {buildStrengths(build).map((item, index) => (
                    <li key={`${index}-${item}`}>{item}</li>
                  ))}
                </ul>
              </div>
              <div className="subpanel">
                <h3>Cautions</h3>
                <ul className="detail-list">
                  {buildWeaknesses(build).map((item, index) => (
                    <li key={`${index}-${item}`}>{item}</li>
                  ))}
                </ul>
              </div>
            </div>
          </section>

          <section className="panel" id="equipment">
            <span className="eyebrow">Bill of Materials</span>
            <h2>Gear priorities</h2>
            {currentBuild ? (
              <div className="imported-gear-block">
                <span className="chip chip-gold">Imported character gear</span>
                <div className="gear-grid compact">
                  {currentBuild.inventory.map((item) => (
                    <GearItemCard compact item={item} key={`${item.slot}-${item.base}`} />
                  ))}
                </div>
              </div>
            ) : null}
            <div className="guide-cols">
              <div className="guide-col">
                <h3>Weapon</h3>
                <ul className="detail-list compact-list">
                  {(guideGearRows.weapon ?? []).map((item) => (
                    <li key={`weapon-${item}`}>{item}</li>
                  ))}
                </ul>
              </div>
              <div className="guide-col">
                <h3>Armour</h3>
                <ul className="detail-list compact-list">
                  {(guideGearRows.armour ?? []).map((item) => (
                    <li key={`armour-${item}`}>{item}</li>
                  ))}
                </ul>
              </div>
              <div className="guide-col">
                <h3>Jewelry</h3>
                <ul className="detail-list compact-list">
                  {(guideGearRows.jewelry ?? []).map((item) => (
                    <li key={`jewelry-${item}`}>{item}</li>
                  ))}
                </ul>
              </div>
              <div className="guide-col">
                <h3>Jewels / Charms</h3>
                <ul className="detail-list compact-list">
                  {(guideGearRows.jewels_charms ?? []).map((item) => (
                    <li key={`jewels-${item}`}>{item}</li>
                  ))}
                </ul>
              </div>
            </div>
            <div className="guide-footer-copy">
              {buildGearPriorities(build).slice(0, 2).join(' ')}
            </div>
          </section>

          <section className="panel" id="skills">
            <span className="eyebrow">Skill Gems</span>
            <h2>Skill package and gem priorities</h2>
            <div className="guide-stack">
              {guideSkillRows.map((row) => (
                <article className="skill-guide-card" key={`${row.role}-${row.skill}`}>
                  <div className="skill-guide-head">
                    <div className="skill-pill skill-pill-visual">
                      <SkillMedallion imageUrl={skillArt(row.skill, assets)} label={row.skill} small />
                      <span>{row.skill}</span>
                    </div>
                    <span className="chip chip-muted">{row.role}</span>
                  </div>
                  {row.supports?.length ? (
                    <div className="support-readout">
                      {row.supports.map((support) => (
                        <span className="chip chip-muted" key={`${row.skill}-${support}`}>
                          {support}
                        </span>
                      ))}
                    </div>
                  ) : null}
                  {row.why?.length ? (
                    <ul className="detail-list compact-list">
                      {row.why.map((item) => (
                        <li key={`${row.skill}-${item}`}>{item}</li>
                      ))}
                    </ul>
                  ) : null}
                </article>
              ))}
            </div>
            <p>
              Support coverage is {score((build.support_coverage ?? 0) * 100, 0)}%, so the guide can distinguish between
              core skills and the links that make the engine feel finished.
            </p>
          </section>

          <section className="panel" id="passives">
            <span className="eyebrow">Passive Tree</span>
            <h2>Pathing priorities and target notables</h2>
            <div className="guide-cols">
              <div className="guide-col">
                <h3>Early</h3>
                <ul className="detail-list compact-list">
                  {(guideTree.early ?? []).map((item) => (
                    <li key={`early-${item}`}>{item}</li>
                  ))}
                </ul>
                <h3>Midgame</h3>
                <ul className="detail-list compact-list">
                  {(guideTree.midgame ?? []).map((item) => (
                    <li key={`mid-${item}`}>{item}</li>
                  ))}
                </ul>
                <h3>Endgame</h3>
                <ul className="detail-list compact-list">
                  {(guideTree.endgame ?? []).map((item) => (
                    <li key={`end-${item}`}>{item}</li>
                  ))}
                </ul>
                <p className="guide-footer-copy">{guideTree.note}</p>
              </div>
              <div className="guide-col">
                <h3>Target Notables</h3>
                <div className="notable-grid">
                  {(guideTree.target_notables ?? []).length ? (
                    (guideTree.target_notables ?? []).slice(0, 8).map((node) => (
                      <article className="notable-card" key={node.name}>
                        <strong>{node.name}</strong>
                        <p>{(node.matched_tags ?? []).join(' · ') || node.type || 'priority target'}</p>
                        <ul className="detail-list compact-list">
                          {(node.stats ?? []).slice(0, 3).map((stat) => (
                            <li key={`${node.name}-${stat}`}>{stat}</li>
                          ))}
                        </ul>
                      </article>
                    ))
                  ) : (
                    <article className="notable-card">
                      <strong>Priority plan</strong>
                      <p>This build currently has a roadmap rather than exact named tree targets.</p>
                      <ul className="detail-list compact-list">
                        {buildPassivePriorities(build).map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ul>
                    </article>
                  )}
                </div>
              </div>
            </div>
          </section>

          <section className="panel" id="farming">
            <span className="eyebrow">Farming Profile</span>
            <h2>Why this should or should not print currency</h2>
            <div className="kpi-grid kpi-grid-wide">
              <div>
                <strong>{score(build.components?.economy)}</strong>
                <span>Economy</span>
              </div>
              <div>
                <strong>{score(build.components?.mobility)}</strong>
                <span>Mobility</span>
              </div>
              <div>
                <strong>{score(build.farming_efficiency, 1)}</strong>
                <span>Farm efficiency</span>
              </div>
              <div>
                <strong>{score(build.confidence?.score)}</strong>
                <span>Confidence</span>
              </div>
            </div>
            <p>
              The farm profile is strongest when clear, travel speed, and reset time stay ahead of the gear tax. That is
              why we surface economy and movement right beside damage here instead of burying them.
            </p>
          </section>

          <section className="panel" id="playstyle">
            <span className="eyebrow">How it Plays</span>
            <h2>Practical rhythm</h2>
            <ul className="detail-list">
              {guidePlaystyleRows.map((item, index) => (
                <li key={`${index}-${item}`}>{item}</li>
              ))}
            </ul>
          </section>

          <section className="panel" id="planner">
            <span className="eyebrow">Planner Lab</span>
            <h2>Open the comparison workspace</h2>
            <p>
              Open the native planner workspace to inspect your current character, compare against ranked builds, and
              review passive and damage signals in one place.
            </p>
            <Link className="button button-primary" to="/planner">
              Open the planner lab
            </Link>
          </section>

          {similarBuilds.length ? (
            <section className="panel">
              <span className="eyebrow">Similar Guides</span>
              <h2>Adjacent paths worth checking</h2>
              <div className="card-grid detail-similar-grid">
                {similarBuilds.map((entry) => (
                  <BuildCard assets={assets} build={entry} key={slugifyBuild(entry)} />
                ))}
              </div>
            </section>
          ) : null}
        </div>
      </section>
    </>
  )
}

function PlannerPage() {
  const { assets, builds, currentBuild, status } = useAppData()
  const [plannerTab, setPlannerTab] = useState<'overview' | 'gear' | 'skills' | 'passives' | 'lab' | 'matches'>('overview')
  const [passiveQuery, setPassiveQuery] = useState('')

  if (status === 'loading') {
    return (
      <LoadingState
        title="Opening planner workspace"
        body="Loading your native planner surface with gear, skills, passives, and comparison data."
      />
    )
  }

  const matchingBuilds = [...builds]
    .sort((left, right) => plannerMatchScore(right, currentBuild) - plannerMatchScore(left, currentBuild))
    .slice(0, 3)
  const currentSkillShowcase = currentBuild?.skills.slice(0, 5) ?? []
  const currentAscendancyLabel = normalizeCurrentAscendancy(currentBuild, builds)
  const model = estimateCurrentBuildModel(currentBuild)
  const gearFlags = currentBuildGearFlags(currentBuild)
  const passiveBucketsView = passiveBuckets(currentBuild?.passives ?? [])
  const passiveStats = passiveStatRows(currentBuild?.passives ?? []).slice(0, 14)
  const passiveMatches = (currentBuild?.passives ?? []).filter((passive) => {
    const q = passiveQuery.trim().toLowerCase()
    if (!q) return true
    const haystack = `${passive.name} ${passive.id} ${Object.keys(passive.stats || {}).join(' ')}`.toLowerCase()
    return haystack.includes(q)
  })
  const plannerTabs = [
    { id: 'overview', label: 'Overview' },
    { id: 'gear', label: 'Gear' },
    { id: 'skills', label: 'Skills' },
    { id: 'passives', label: 'Passives' },
    { id: 'lab', label: 'Damage Lab' },
    { id: 'matches', label: 'Matches' },
  ] as const

  return (
    <>
      <section className="planner-hero panel panel-glow" data-coord="PLN-00">
        <div className="planner-hero-copy">
          <span className="eyebrow">Planner Lab</span>
          <h1>Blueprint-grade build planning for PoE 2.</h1>
          <p>
            Your imported character, benchmark builds, and current heuristic model now live in one technical workspace
            so you can iterate and compare without context switching.
          </p>
          <div className="planner-chip-row">
            <span className="chip chip-gold">{currentAscendancyLabel}</span>
            <span className="chip chip-muted">{currentBuild?.inventory.length ?? 0} equipped items</span>
            <span className="chip chip-muted">{currentBuild?.skills.length ?? 0} skill groups</span>
            <span className="chip chip-muted">{builds.length} ranked reference builds</span>
          </div>
          {currentSkillShowcase.length ? (
            <div className="hero-skill-strip">
              {currentSkillShowcase.map((skill, index) => (
                <SkillMedallion imageUrl={skill.image_url} key={`${skill.name}-${index}`} label={skill.name} />
              ))}
            </div>
          ) : null}
        </div>
        <div className="planner-hero-side">
          <div className="planner-hero-actions">
            <a className="button button-secondary" href="/legacy/poe2_character.html?v=planner-final" rel="noreferrer" target="_blank">
              Open legacy canvas
            </a>
            {matchingBuilds[0] ? (
            <Link className="button button-primary" to={`/build/${slugifyBuild(matchingBuilds[0])}`}>
              View best comparison
            </Link>
            ) : null}
          </div>

          <div className="planner-glance-card" data-coord="PLN-01">
            <span className="eyebrow">Imported Snapshot</span>
            <h2>{currentBuild?.name ?? 'Imported character'}</h2>
            <div className="planner-stat-strip">
              <div>
                <strong>{currentBuild?.inventory.length ?? 0}</strong>
                <span>gear slots</span>
              </div>
              <div>
                <strong>{currentBuild?.skills.length ?? 0}</strong>
                <span>skill groups</span>
              </div>
              <div>
                <strong>{currentAscendancyLabel}</strong>
                <span>ascendancy</span>
              </div>
            </div>
          </div>

          {matchingBuilds[0] ? (
            <Link className="planner-match-card" data-coord="PLN-02" to={`/build/${slugifyBuild(matchingBuilds[0])}`}>
              <span className="eyebrow">Closest High-Rank Match</span>
              <h2>{matchingBuilds[0].archetype}</h2>
              <p>
                {matchingBuilds[0].class} · {matchingBuilds[0].ascendancy} · {score(matchingBuilds[0].build_score, 1)} overall score
              </p>
              <div className="build-card-icons">
                {buildSkills(matchingBuilds[0]).slice(0, 4).map((skill, index) => (
                  <SkillMedallion imageUrl={skillArt(skill, assets)} key={`${skill}-${index}`} label={skill} small />
                ))}
              </div>
            </Link>
          ) : null}
        </div>
      </section>

      <section className="planner-layout">
        <aside className="planner-side">
          <section className="panel planner-summary-panel" data-coord="PLN-10">
            <span className="eyebrow">Current Build</span>
            <h2>{currentBuild?.name ?? 'Imported character'}</h2>
            <p className="planner-summary-copy">
              Compare your current setup against the strongest matching data builds and see where your shell still needs
              more pressure, coverage, or sustain.
            </p>
            {currentBuild ? (
              <div className="planner-stat-strip">
                <div>
                  <strong>{currentBuild.inventory.length}</strong>
                  <span>gear slots</span>
                </div>
                <div>
                  <strong>{currentBuild.skills.length}</strong>
                  <span>skill groups</span>
                </div>
                <div>
                  <strong>{matchingBuilds.length}</strong>
                  <span>best comps</span>
                </div>
              </div>
            ) : null}
          </section>

          <section className="panel planner-match-panel" data-coord="PLN-11">
            <span className="eyebrow">Best Matches</span>
            <div className="mini-list">
              {matchingBuilds.map((build) => (
                <Link className="mini-row" key={slugifyBuild(build)} to={`/build/${slugifyBuild(build)}`}>
                  <div>
                    <strong>{build.archetype}</strong>
                    <span>
                      {build.class} · {build.ascendancy}
                    </span>
                  </div>
                  <div className="mini-row-metrics">
                    <strong>{score(plannerMatchScore(build, currentBuild), 0)}</strong>
                    <span>fit</span>
                  </div>
                </Link>
              ))}
            </div>
          </section>

          {currentBuild ? (
            <section className="panel planner-build-panel" data-coord="PLN-12">
              <span className="eyebrow">Current Gear</span>
              <div className="gear-grid compact planner-gear-grid">
                {currentBuild.inventory.map((item) => (
                  <GearItemCard compact item={item} key={`${item.slot}-${item.base}`} minimal />
                ))}
              </div>
              <span className="eyebrow planner-subheading">Skills</span>
              <div className="current-skills">
                {currentBuild.skills.slice(0, 6).map((skill, index) => (
                  <div className="current-skill-row" key={`${skill.name}-${index}`}>
                    <SkillMedallion imageUrl={skill.image_url} label={skill.name} />
                    <div>
                      <strong>{skill.name}</strong>
                      <div className="support-strip">
                        {skill.supports.slice(0, 4).map((support, supportIndex) => (
                          <SkillMedallion
                            imageUrl={support.image_url}
                            key={`${skill.name}-${support.name}-${supportIndex}`}
                            label={support.name}
                            small
                          />
                        ))}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          ) : (
            <section className="panel planner-build-panel" data-coord="PLN-12">
              <span className="eyebrow">Quick Picks</span>
              <h2>Strong guides to study</h2>
              <div className="mini-list">
                {builds.slice(0, 6).map((build) => (
                  <Link className="mini-row" key={slugifyBuild(build)} to={`/build/${slugifyBuild(build)}`}>
                    <div>
                      <strong>{build.archetype}</strong>
                      <span>
                        {build.class} · {build.ascendancy}
                      </span>
                    </div>
                    <div className="mini-row-metrics">
                      <strong>{score(build.build_score, 1)}</strong>
                      <span>score</span>
                    </div>
                  </Link>
                ))}
              </div>
            </section>
          )}
        </aside>

        <div className="planner-stage">
          <div className="planner-stage-bar panel" data-coord="PLN-20">
            <div>
              <span className="eyebrow">Planning Surface</span>
              <h2>Interactive planner lab</h2>
            </div>
            <p>
              Inspect gear, skills, passive allocation themes, current heuristic outputs, and best ranked matches
              without leaving the workspace.
            </p>
          </div>
          <div className="panel planner-native-stage" data-coord="PLN-21">
            <div className="planner-tab-row">
              {plannerTabs.map((tab) => (
                <button
                  className={plannerTab === tab.id ? 'chip-button active' : 'chip-button'}
                  key={tab.id}
                  onClick={() => setPlannerTab(tab.id)}
                  type="button"
                >
                  {tab.label}
                </button>
              ))}
            </div>

            {plannerTab === 'overview' ? (
              <div className="planner-view-grid">
                <section className="subpanel" data-coord="OVR-01">
                  <span className="eyebrow">Current Read</span>
                  <h3>{model.archetype}</h3>
                  <div className="planner-stat-strip">
                    <div>
                      <strong>{model.relativeDps}</strong>
                      <span>relative dps</span>
                    </div>
                    <div>
                      <strong>{model.clear}</strong>
                      <span>clear</span>
                    </div>
                    <div>
                      <strong>{model.defense}</strong>
                      <span>defense</span>
                    </div>
                  </div>
                  <div className="segmented-gauge-grid">
                    <SegmentedGauge label="DPS INDEX" value={model.relativeDps} />
                    <SegmentedGauge label="CLEAR ARC" value={model.clear} />
                    <SegmentedGauge label="DEFENSE" tone="muted" value={model.defense} />
                  </div>
                  <ul className="detail-list">
                    <li>{model.totalNodes} allocated passives are loaded into the native planner.</li>
                    <li>{currentBuild?.inventory.length ?? 0} equipped items and {currentBuild?.skills.length ?? 0} skill groups are active.</li>
                    <li>Spirit and mana pressure score {model.spiritFocus}, which matters for Oracle-style utility setups.</li>
                  </ul>
                </section>
                <section className="subpanel" data-coord="OVR-02">
                  <span className="eyebrow">Pressure Points</span>
                  <h3>What the imported build is leaning on</h3>
                  <ul className="detail-list">
                    <li>{gearFlags.spellLevels} spell-level rolls detected on gear.</li>
                    <li>{gearFlags.castSpeed} cast-speed rolls detected across equipped items.</li>
                    <li>{gearFlags.spirit} spirit-related rolls detected, which supports reservation-heavy Oracle setups.</li>
                    <li>{gearFlags.rarity} rarity rolls and movement tools are contributing to map-value pressure.</li>
                  </ul>
                </section>
              </div>
            ) : null}

            {plannerTab === 'gear' ? (
              <div className="planner-view-grid">
                <section className="subpanel planner-span-2" data-coord="GER-01">
                  <span className="eyebrow">Equipment</span>
                  <div className="gear-grid">
                    {(currentBuild?.inventory ?? []).map((item) => (
                      <GearItemCard item={item} key={`${item.slot}-${item.base}`} />
                    ))}
                  </div>
                </section>
              </div>
            ) : null}

            {plannerTab === 'skills' ? (
              <div className="planner-skill-grid">
                {(currentBuild?.skills ?? []).map((skill, index) => (
                  <section className="subpanel" data-coord={`SKL-${String(index + 1).padStart(2, '0')}`} key={`${skill.name}-${index}`}>
                    <div className="planner-skill-head">
                      <SkillMedallion imageUrl={skill.image_url} label={skill.name} />
                      <div>
                        <h3>{skill.name}</h3>
                        <p>{skill.supports.length} linked supports in the imported setup.</p>
                      </div>
                    </div>
                    <div className="support-strip">
                      {skill.supports.length ? (
                        skill.supports.map((support, supportIndex) => (
                          <div className="skill-pill skill-pill-visual" key={`${skill.name}-${support.name}-${supportIndex}`}>
                            <SkillMedallion imageUrl={support.image_url} label={support.name} small />
                            <span>{support.name}</span>
                          </div>
                        ))
                      ) : (
                        <span className="chip chip-muted">No linked supports</span>
                      )}
                    </div>
                  </section>
                ))}
              </div>
            ) : null}

            {plannerTab === 'passives' ? (
              <div className="planner-view-grid">
                <section className="subpanel" data-coord="PAS-01">
                  <span className="eyebrow">Passive Buckets</span>
                  <h3>Allocated tree themes</h3>
                  <div className="planner-bucket-grid">
                    {passiveBucketsView.map((bucket) => (
                      <div className="planner-bucket-card" key={bucket.name}>
                        <div className="planner-bucket-head">
                          <strong>{bucket.name}</strong>
                          <span>{bucket.nodes.length}</span>
                        </div>
                        <div className="planner-node-cloud">
                          {bucket.nodes.slice(0, 10).map((passive) => (
                            <span
                              className={
                                passive.is_keystone
                                  ? 'planner-node-tag keystone'
                                  : passive.is_notable
                                    ? 'planner-node-tag notable'
                                    : 'planner-node-tag'
                              }
                              key={passive.id}
                            >
                              {passive.name}
                            </span>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </section>
                <section className="subpanel" data-coord="PAS-02">
                  <span className="eyebrow">Stat Totals</span>
                  <h3>Highest-impact aggregated stats</h3>
                  <div className="planner-stat-rows">
                    {passiveStats.map((row) => (
                      <div className="planner-stat-row" key={row.stat}>
                        <span>{row.stat}</span>
                        <strong>{row.value}</strong>
                      </div>
                    ))}
                  </div>
                </section>
                <section className="subpanel planner-span-2" data-coord="PAS-03">
                  <div className="section-heading">
                    <div>
                      <span className="eyebrow">Search Nodes</span>
                      <h3>Inspect allocated passives</h3>
                    </div>
                  </div>
                  <input
                    aria-label="Search passives"
                    className="search-input"
                    onChange={(event) => setPassiveQuery(event.target.value)}
                    placeholder="Search totem, spell, area, Ancestral..."
                    value={passiveQuery}
                  />
                  <div className="planner-node-list">
                    {passiveMatches.slice(0, 36).map((passive) => (
                      <article className="planner-node-detail" data-coord={passive.id.slice(-4).toUpperCase()} key={passive.id}>
                        <div className="planner-node-title">
                          <strong>{passive.name}</strong>
                          <span className="chip chip-muted">{passive.id}</span>
                        </div>
                        <ul className="detail-list compact-list">
                          {Object.entries(passive.stats || {}).length ? (
                            Object.entries(passive.stats || {}).map(([key, value]) => (
                              <li key={`${passive.id}-${key}`}>
                                <span className="codeish">{key}</span>: {value}
                              </li>
                            ))
                          ) : (
                            <li>No numeric stats on record.</li>
                          )}
                        </ul>
                      </article>
                    ))}
                  </div>
                </section>
              </div>
            ) : null}

            {plannerTab === 'lab' ? (
              <div className="planner-view-grid">
                <section className="subpanel" data-coord="LAB-01">
                  <span className="eyebrow">Damage Lab</span>
                  <h3>Current heuristic output</h3>
                  <div className="kpi-grid">
                    <div>
                      <strong>{model.relativeDps}</strong>
                      <span>relative dps</span>
                    </div>
                    <div>
                      <strong>{model.aoe}</strong>
                      <span>aoe pressure</span>
                    </div>
                    <div>
                      <strong>{model.clear}</strong>
                      <span>clear</span>
                    </div>
                    <div>
                      <strong>{model.economy}</strong>
                      <span>economy</span>
                    </div>
                  </div>
                  <div className="segmented-gauge-grid">
                    <SegmentedGauge label="AOE PRESSURE" value={model.aoe} />
                    <SegmentedGauge label="ECONOMY" tone="muted" value={model.economy} />
                  </div>
                </section>
                <section className="subpanel" data-coord="LAB-02">
                  <span className="eyebrow">Upgrade Hypotheses</span>
                  <h3>Data-backed next pushes</h3>
                  <ul className="detail-list">
                    <li>More spell-level scaling raises both the imported Volatile Dead package and Oracle utility floor.</li>
                    <li>Cast-speed and area passives are still the cleanest way to improve clear tempo without changing the whole tree.</li>
                    <li>If this wants to stay on the Oracle path, spirit and mana sustain remain higher leverage than random mixed damage.</li>
                    <li>Use the matches tab to compare whether you should stay hybrid or pivot harder toward the top Plant Oracle shell.</li>
                  </ul>
                </section>
              </div>
            ) : null}

            {plannerTab === 'matches' ? (
              <div className="card-grid detail-similar-grid">
                {matchingBuilds.map((build) => (
                  <BuildCard assets={assets} build={build} key={slugifyBuild(build)} />
                ))}
              </div>
            ) : null}
          </div>
        </div>
      </section>
    </>
  )
}

function App() {
  const [assets, setAssets] = useState<AssetManifest | null>(null)
  const [currentBuild, setCurrentBuild] = useState<CurrentBuildData | null>(null)
  const [data, setData] = useState<RankingsData | null>(null)
  const [status, setStatus] = useState<AppStatus>('loading')

  useEffect(() => {
    let cancelled = false

    async function load() {
      try {
        const [rankingsResponse, assetsResponse, currentBuildResponse] = await Promise.all([
          fetch('/data/poe2_rankings.json'),
          fetch('/data/asset_manifest.json'),
          fetch('/data/current_build.json'),
        ])

        if (!rankingsResponse.ok || !assetsResponse.ok || !currentBuildResponse.ok) {
          throw new Error('Failed to load frontend data')
        }

        const [payload, assetPayload, currentBuildPayload] = await Promise.all([
          rankingsResponse.json() as Promise<RankingsData>,
          assetsResponse.json() as Promise<AssetManifest>,
          currentBuildResponse.json() as Promise<CurrentBuildData>,
        ])
        if (cancelled) return

        startTransition(() => {
          setAssets(assetPayload)
          setCurrentBuild(currentBuildPayload)
          setData(payload)
          setStatus('ready')
        })
      } catch {
        if (cancelled) return
        setStatus('error')
      }
    }

    void load()

    return () => {
      cancelled = true
    }
  }, [])

  return (
    <Routes>
      <Route element={<AppShell assets={assets} currentBuild={currentBuild} data={data} status={status} />}>
        <Route element={<HomePage />} index />
        <Route element={<BuildsPage />} path="builds" />
        <Route element={<BuildsPage starterOnly />} path="starter-builds" />
        <Route element={<BuildDetailPage />} path="build/:slug" />
        <Route element={<PlannerPage />} path="planner" />
        <Route element={<Navigate replace to="/" />} path="*" />
      </Route>
    </Routes>
  )
}

export default App
