# Mobalytics PoE 2 Parity Spec

Benchmark date: June 13, 2026

Reference surfaces reviewed:
- https://mobalytics.gg/poe-2
- https://mobalytics.gg/poe-2/builds
- https://mobalytics.gg/poe-2/starter-builds
- https://mobalytics.gg/poe-2/tier-list
- https://mobalytics.gg/poe-2/planner/builds
- https://mobalytics.gg/poe-2/builds/arctic-wolf-druid-screamheart

## 1. Product Positioning

Mobalytics PoE 2 is not a single build page. It is a compact ARPG product suite with three connected experiences:

1. Discovery:
Build lists, starter lists, tier lists, creators, guides, featured builds, and patch-aware ranking content.

2. Consumption:
Long-form build guide pages with structured sections, multiple build stages, gear sets, gem links, passive trees, atlas trees, reward tracking, and export/import helpers.

3. Authoring:
A desktop-first build planner/editor with variants, priorities, import flows, and publication-oriented content blocks.

Our current local app is a single generated HTML inspector with tabs for `Overview`, `Gear`, `Skills`, `Canvas`, `Damage Lab`, `Builds`, `Generator`, `Passives`, `Optimizer`, and `Raw` in [character_ui.py](/Users/F5234980/Sandbox/POE2/character_ui.py:455). It is useful, but it is not shaped like a guide platform.

## 2. Current Mobalytics Feature Surface

### Global shell

- Game-level top navigation: `Home`, `Profile`, `Build Planner`, `Tier List`, `Starter Builds`, `Builds`, `Guides`, `Creators`
- Global CTA for desktop app
- Theme toggle
- Breadcrumbs on detail pages

### PoE 2 home

- Hero copy positioning the site as the main source for builds, guides, and meta rankings
- Featured builds rail
- Beginner guides rail
- Latest classes rail
- Items / uniques discovery entry points
- Creator / team entry points
- Live Build Tracker promo

### Builds index

- Featured builds section
- Tabs for `Verified Builds`, `Creator Builds`, and `Community Builds`
- Filter groups:
  - Class
  - Ascendancy
  - Build type: `Starter`, `End Game`, `Speed Leveling`
  - Patch / league version
  - Hardcore / SSF flags
  - Sort mode: `Trending`, `Top`, `New`
  - Time range: `Today`, `This week`, `This month`, `All time`
- Build cards with:
  - Art thumbnail
  - Title
  - Author
  - Updated date
  - Class / ascendancy
  - Build tags
  - Favorites
  - Share affordance
  - Trust / source cues such as verified or creator

### Starter builds index

- Same card/discovery pattern as builds index
- League-starter framing and copy
- Filters tuned around starter viability

### Tier list

- Curated tier board with `S`, `A`, `B`, `C`, `D`
- Commentary blocks per tier
- Build links per recommendation
- Community tier list entry point
- Tier list maker entry point
- `Save as Image`

### Creator build detail page

- Breadcrumbs
- Title, class, ascendancy, tags, patch, SSF/HC state, source type
- Author, updated date
- `Track Build`, favorites, share, focus mode
- Sectioned long-form content:
  - Build Overview
  - Strengths and Weaknesses
  - Build Variants
  - Equipment
  - Equipment Priority
  - Skill Gems
  - Gem Priority
  - Passive Tree
  - Atlas Tree
  - Quest Rewards
  - How it Plays
  - How it Works
  - Changelog
  - Video Guide
  - Build Planner Export
  - Path of Building Code
  - Loot Filter
  - Table of Contents
  - Featured Builds
- Variant switching across stages such as early/mid/endgame
- Multiple equipment sets
- Explicit notes under sections
- Quest reward checklist/searchable list
- Copy / download actions for code and filters
- Downloadable build file export

### Build planner / authoring

- Desktop-first editing
- Save draft / reset build
- Class and ascendancy selection
- Patch / league version selection
- HCSSF flags
- Build overview rich text
- Strength / weakness content
- Variants
- Equipment sets and gear priorities
- Skill gems and gem priorities
- Passive tree variants
- Atlas tree
- Quest rewards
- How it Plays / How it Works / Changelog
- Video guide field
- Path of Building import
- Character import
- Loot filter field

## 3. Visual and UX Spec

### Layout grammar

- Dark, app-like ARPG shell rather than a light dashboard
- Main content width is compact rather than ultra-wide; observed detail pages center around a `1000px` main container
- Dense metadata above the fold, not big marketing hero blocks
- Long-form page structure made from stacked content modules
- Heavy use of image-backed cards for discovery pages
- Compact chips / badges carry status and taxonomy
- Detail pages emphasize guided reading over freeform exploration

### Typography

- Compact, utility-first typography
- Roboto-style sans serif presentation in current Mobalytics PoE 2 pages
- Small label text and modest heading sizes
- H1 is not giant; it behaves like a dense content title, not a landing-page hero

### Interaction patterns

- Filters feel like chips or segmented toggles, not form-heavy sidebars
- Cards are highly clickable and share the same metadata rhythm
- Detail pages favor tabbed or segmented variant switching inside sections
- Priority systems are first-class, not buried in prose
- Export / copy / track actions are close to content

### Content strategy

- Mobalytics writes like a guide platform, not like a simulator
- Every section answers a concrete player question:
  - what it is
  - why it is strong
  - how to gear it
  - what buttons to press
  - how to progress it
  - how to import or track it

## 4. Gap Between Our App and Mobalytics

### What we already have

- Build ingestion from `.build`
- Gear, gems, passives, and ranking data
- Passive tree canvas
- Relative scoring lab
- Build browser and guide-like detail panel
- Generator / optimizer / raw data views

### What we are missing

- Discovery-first landing and build index pages
- Card-based browse experience with creator-style metadata
- Proper long-form guide page structure
- Variants as first-class build stages
- Equipment-set presentation with priority ladders
- Gem sockets and support link visual treatment
- Atlas tree and quest reward UX that feels authored
- Build export / import controls surfaced like a creator guide
- Consistent design system matching the Mobalytics dark ARPG look
- URL-routed multi-page app model
- Authoring workflow / planner UX

## 5. Recommendation: Move Frontend To React

Yes, we should move this frontend to React.

Reason:
- The current app is generated from one Python file into one giant HTML document.
- That structure is fine for a diagnostic inspector, but it will fight us on routing, reusable components, state synchronization, authoring flows, and Mobalytics-style page composition.
- Mobalytics parity needs a real component model and route model.

Recommended stack:
- React
- TypeScript
- Vite
- CSS variables plus modular component styles
- Keep Python for data preparation and build scoring
- Expose the Python outputs as JSON consumed by the React app

## 6. Proposed Product Architecture

### Backend / data layer

- Keep `evaluate_pob_build.py`, `analyzer.py`, and rankings generation as the truth for build analysis
- Add normalized JSON endpoints or static JSON artifacts for:
  - build index
  - build detail
  - creator / source metadata
  - ranking metrics
  - passive tree
  - item / gem / quest reward metadata

### Frontend app routes

- `/`
  - PoE 2 home / featured / guides / categories
- `/builds`
  - Browse all builds
- `/starter-builds`
  - Browse starter-focused builds
- `/tier-list`
  - Curated and model-backed tier list
- `/build/:slug`
  - Long-form build guide
- `/planner/:slug?`
  - Interactive planner / editor
- `/character/:id`
  - Personal imported build view

### Shared components

- App shell
- Game nav
- Filter chip bar
- Build card
- Meta badges
- Section block
- Variant tabs
- Gear grid
- Gem link row
- Passive tree viewer
- Atlas tree viewer
- Priority ladder
- Author card
- Actions bar
- TOC block

## 7. Phase Plan

### Phase 1: Mobalytics look-and-feel parity

- Replace current single-page tabbed UI with routed React app
- Build shell, design tokens, and card system
- Create:
  - home page
  - builds index
  - starter builds index
  - build detail page
- Reuse our existing rankings/build data to populate cards and sections

### Phase 2: Guide depth parity

- Add variants, equipment sets, gem priorities, passive tree sections, quest rewards, export/import actions
- Convert current build-browser copy into proper authored guide sections
- Add shareable slugs and deep links

### Phase 3: Planner parity

- Build a proper planner/editor route
- Move passive canvas into a planner workspace
- Add editable gear, gems, notes, variants, and priorities
- Add import from `.build` and export back to `.build`

### Phase 4: Unique local advantage

- Blend Mobalytics-style authored guides with our model-driven scoring
- Show why the model likes a build in raw terms:
  - clear score
  - AoE score
  - divine-farm score
  - boss score
  - defense score
  - confidence score
- Surface model-discovered builds beside community builds

## 8. Non-Negotiable Spec For Our Rebuild

- Must feel like a browseable build platform, not a debug tool
- Must support both community builds and model-discovered builds
- Must let the user click from list page into a true guide page
- Must keep passive tree and simulator-style functionality
- Must preserve import/export from game build files
- Must support league-start, endgame, and farming views as separate lenses
- Must explain build strength using raw data rather than only creator prose

## 9. Immediate Build Decision

We should not keep extending `poe2_character.html` as the main UX surface if the goal is Mobalytics parity.

We should:
- keep the existing Python analysis pipeline
- keep the current passive tree logic as a reference
- start a new React frontend for the product surface
- pull the current HTML app into the new app only as temporary reference logic

## 10. MVP We Should Build First

The first believable Mobalytics-style version should include:

1. A home page with featured builds, categories, and latest guides
2. A builds page with chips for class, ascendancy, build type, patch, and ranking mode
3. A build detail page with:
   - title / metadata hero
   - overview
   - strengths / weaknesses
   - gear
   - skill gems
   - passive tree
   - how it plays
   - why the data likes it
4. A planner page that embeds our passive tree canvas and build import

That is the smallest version that will actually feel like Mobalytics instead of just borrowing its colors.
