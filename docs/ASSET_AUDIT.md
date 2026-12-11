# Board Companion Asset Audit — Stage 1

## Audit scope and evidence

The checked-out worktree contains only `README.md` as a tracked project file. No application source code, Android project configuration, asset directories, audio files, animation files, or asset manifest are present. The README is an AI Studio landing-page stub and references a remotely hosted banner; that banner is not a local game asset.

Consequently, this audit records the requirements from the supplied brief as a production backlog. It does **not** claim that the listed assets are already integrated, nor can it verify screen dimensions, naming conventions, Android resource density handling, gameplay events, or the presence and interface of `ChiptuneAudioEngine`.

## Existing asset inventory

| Area | Found in this checkout |
|---|---|
| Game icons, covers, backgrounds, characters, UI art | None |
| Animation frames or spritesheets | None |
| Sound effects, music, or audio configuration | None |
| Video | None |
| Android source, resource folders, or asset manifest | None |
| README image | One remote GitHub attachment used as a banner; not an app asset |

## Missing game-specific asset backlog

All entries below are **required by the brief and absent from the available checkout**. Suggested file stems follow the brief's lowercase snake-case examples. Use PNG for transparent pixel sprites and icons; use optimized WebP for opaque covers and backgrounds where supported. Preserve crisp pixel edges with nearest-neighbor scaling.

| Game | Missing asset set (suggested names) | Primary function |
|---|---|---|
| BOOM | `boom_icon.png`, `boom_cover.webp`, `boom_background_arcade.webp`, `boom_bomb.png`, `boom_explosion.png` (spritesheet), countdown/win/fail effects | Identify the game; support arcade presentation, countdown, and outcomes |
| Ticket to Ride | `ticket_to_ride_icon.png`, `ticket_to_ride_cover.webp`, `ticket_to_ride_background.webp`, `ticket_to_ride_train.png` / train frames, `ticket_to_ride_track.png`, map/station/landmark art | Railway identity and travel animation |
| Coup | `coup_icon.png`, `coup_cover.webp`, `coup_background_palace.webp`, noble character cards, crown/card-frame UI, `coup_reveal` effect | Political-intrigue identity and character reveal |
| Santorini | `santorini_icon.png`, `santorini_cover.webp`, `santorini_background_island.webp`, deity sprites, building/tower pieces, build effect | Mythological island identity and construction feedback |
| Impostor | `impostor_icon.png`, `impostor_cover.webp`, `impostor_background_space.webp`, astronaut sprites/silhouettes, secret terminal, detection effect | Sci-fi identity and hidden-identity/detection states |
| The Chameleon | `the_chameleon_icon.png`, `the_chameleon_cover.webp`, `the_chameleon_background_investigation.webp`, chameleon sprite, magnifier, clue-board/footprints, disguise frames | Mystery identity and investigation/disguise feedback |
| Codenames | `codenames_icon.png`, `codenames_cover.webp`, `codenames_background_intel.webp`, agent sprites, code-card frames, terminal/board art, word-discovery effect | Secret-agent identity and clue discovery |
| Decrypto | `decrypto_icon.png`, `decrypto_cover.webp`, `decrypto_background_terminal.webp`, cipher machine, code symbols, terminal UI, encrypt/decrypt frames | Cryptography identity and code-state feedback |
| Coop | `coop_icon.png`, `coop_cover.webp`, `coop_background_operations.webp`, vault, security terminal, alarm UI, mission-complete effect | Cooperative mission identity and objective feedback |
| Twenty Faces | `twenty_faces_icon.png`, `twenty_faces_cover.webp`, `twenty_faces_background.webp`, face portrait set, silhouettes, identity-card frames, elimination/reveal effects | Character selection and elimination/reveal feedback |
| Bunker | `bunker_icon.png`, `bunker_cover.webp`, `bunker_background_wasteland.webp`, bunker door/shelter, survival equipment, disaster-warning effect | Survival identity and hazard warning |
| Stop Jory | `stop_jory_icon.png`, `stop_jory_cover.webp`, `stop_jory_background_investigation.webp`, detective sprite, secret documents, suspect silhouettes, arrest and mission outcome effects | Spy-investigation identity and mission outcomes |
| Werewolf | `werewolf_icon.png`, `werewolf_cover.webp`, `werewolf_background_night.webp`, `werewolf_background_day.webp`, village/forest/moon, werewolf/seer/doctor sprites, night/day transition | Dark-fantasy identity and phase changes |
| Avalon | `avalon_icon.png`, `avalon_cover.webp`, `avalon_background_camelot.webp`, castle, knights, sword, round-table/royal symbols, mission success/failure effects | Arthurian identity and mission outcomes |
| Secret Hitler | `secret_hitler_icon.png`, `secret_hitler_cover.webp`, `secret_hitler_background_parliament.webp`, fictional policy cards, faction symbols, government board | Political-mystery identity and policy/government state; keep historical fiction neutral and avoid glorification |
| OK Bridge | `ok_bridge_icon.png`, `ok_bridge_cover.webp`, `ok_bridge_background_arena.webp`, bridge, two team markers, relay symbols, point animation | Team challenge identity and score feedback |
| Bartender | `bartender_icon.png`, `bartender_cover.webp`, `bartender_background_tavern.webp`, bartender/customer sprites, glass/menu/table props, neon elements, serving/rotation frames | Tavern identity and order-service animation |

Each game also needs a shared-format loading/presentation treatment and any phase, timer, vote, reveal, success, or failure state that its actual screens use. Those states must be confirmed against the application source before producing duplicate or unused artwork.

## Missing shared assets

| Asset group | Required set | Suggested formats / target sizes | Intended use |
|---|---|---|---|
| Global visual system | Palette/style reference, pixel borders, card/panel frames, buttons, badges, status icons, dividers, timer illustration | PNG; UI illustrations around 256×256; small icons 32×32 or 64×64 | Consistent Android UI decoration across games |
| Global backgrounds | App/loading background and reusable transition/background treatments | WebP or PNG; target 1280×720 where a landscape source is useful, crop responsively in app | Loading and phase presentation; game-specific scenes remain distinct |
| Game selection | One transparent icon and one landscape cover per each of the 17 games | Icon 128×128 or 256×256 PNG; cover 512×288 WebP/PNG | Game picker; no baked-in title text |
| Shared animation | Splash, selection, introduction, phase transition, timer warning, voting, secret reveal, victory, defeat | Frame animation/spritesheets preferred; 64×64 per frame for character/effect frames | Short functional transitions (about 2–6 seconds), not decorative motion without UI purpose |
| Shared audio | UI click/optional hover, phase start, timer tick/warning, vote start/confirm, secret reveal, success/failure, victory/defeat, game start; optional category BGM | WAV master; Android distribution OGG/Opus; SFX mono around 22050 Hz, music up to 44100 Hz | Offline feedback; music optional and user-mutable |

## Production priority

1. **Unblock integration discovery:** obtain the actual app source and resource tree; identify UI routes/screens, image loading/scaling conventions, offline packaging limits, event names, and the `ChiptuneAudioEngine` API. No safe integration mapping can be made from this checkout alone.
2. **Establish shared standards:** lock pixel grid, outlines, palette usage, transparent padding, filename convention, Android scaling behavior, and asset-size budget. Produce a small common UI kit and loading/transition treatment.
3. **Cover all 17 game-picker entries:** produce the 17 icons and 17 title-free landscape covers as a consistent first usable set; validate legibility at actual phone display sizes.
4. **Build game-specific essentials in the brief's tiers:** start with the listed simple games, then medium, then complex. Prioritize only assets tied to actual screens and actions (for example phase transitions, hidden-information reveal, timer/vote states, and outcomes).
5. **Add animation and audio against confirmed events:** use spritesheets/frame animation for short visual transitions; map each sound to one existing event and verify it does not duplicate engine playback. Keep BGM optional and all packaged resources offline.
6. **Run asset QC/integration checks:** inspect transparency and pixel edges, phone-size readability, image/audio file sizes, Android decode/playback, and all required state coverage.

## Open integration checks

- Confirm whether the app is native Android, a web wrapper, or another stack; the README alone does not establish this.
- Confirm actual game identifiers/routes and which named games and states are implemented.
- Inspect existing resource loading, image scaling, and offline packaging once source is available.
- Locate `ChiptuneAudioEngine`, its event API, supported codecs, and existing sound mapping before adding or routing audio.
- Confirm portrait/landscape layouts and target Android screen-density behavior before finalizing exports.

**Stage 1 outcome:** there are no usable app art/audio assets in the available checkout. The table above is a requirements inventory from the brief, not proof that the full application is missing or that every proposed asset is needed by its current implementation.
