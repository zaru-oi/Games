# Board Companion asset pack

This is the first production tranche following the Stage 1 audit. The original audit is a snapshot from before these files were generated; it correctly records that the supplied checkout had no application source or local game assets at that time. The app source and integration contracts are still unavailable.

## Generated files

- `games/<game-id>/<game>_icon.png`: original transparent pixel-art icon for each of the 17 games, 128×128.
- `games/<game-id>/<game>_cover.png`: original title-free landscape cover for each game, 512×288. The left side leaves space for the app-rendered title.
- `common/ui/ui_kit.png`: pixel button states, panel, card frame, and status badge atlas, 384×192.
- `common/icons/timer.png`: countdown timer icon, 64×64.
- `common/backgrounds/loading_background.png`: reusable dark pixel-art loading background, 320×180.
- `common/animations/*_spritesheet.png`: nine functional horizontal spritesheets (splash, selection, game intro, voting, timer warning, secret reveal, phase transition, victory, defeat), each four 64×64 frames. Suggested playback is 6 fps and a 1.33-second hold on the final frame for a 2-second total cue.
- `audio/common/*.wav`: 13 original UI/gameplay cues.
- `audio/games/<game-id>/*.wav`: 17 original game-specific cues, one per game.
- `audio/music/*.wav`: eight optional original category loops, including victory and defeat.
- `audio/ogg/**/*.ogg`: compressed offline OGG/Vorbis distribution versions of all 38 WAV masters.
- `asset_manifest.json`: names, paths, dimensions, functions, palette, and audio/animation metadata.

All artwork is crisp raster pixel art with nearest-neighbor scaling and no baked-in game-title text. Audio is locally synthesized, mono PCM WAV at 22050 Hz / 16-bit for SFX and 44100 Hz / 16-bit for BGM. SFX peaks are limited to 0.16 and BGM peaks to 0.08 linear amplitude. No external media or copyrighted game audio is used. The complete pack, including WAV masters and OGG distribution files, is approximately 3.5 MB.

## Stage 4 progress — Game-specific sets

Every game now has one 1280×720 background scene, one transparent 64×64 primary sprite, and one 4-frame (256×64) functional effect sheet. The first Simple-game batch is:

| Game | Background | Sprite | Animation |
|---|---|---|---|
| BOOM | `games/boom/boom_background_arcade.png` | `games/boom/boom_sprite_bomb.png` | `games/boom/boom_explosion_spritesheet.png` |
| Ticket to Ride | `games/ticket-to-ride/ticket_to_ride_background_railway.png` | `games/ticket-to-ride/ticket_to_ride_sprite_train.png` | `games/ticket-to-ride/ticket_to_ride_train_moving_spritesheet.png` |
| Coup | `games/coup/coup_background_palace.png` | `games/coup/coup_sprite_noble.png` | `games/coup/coup_identity_reveal_spritesheet.png` |
| Santorini | `games/santorini/santorini_background_island.png` | `games/santorini/santorini_sprite_deity.png` | `games/santorini/santorini_building_spritesheet.png` |
| Impostor | `games/impostor/impostor_background_spaceship.png` | `games/impostor/impostor_sprite_astronaut.png` | `games/impostor/impostor_detection_spritesheet.png` |

The Medium and Complex sets are also generated: The Chameleon, Codenames, Decrypto, Coop, Twenty Faces, Bunker, Stop Jory, Werewolf, Avalon, Secret Hitler, OK Bridge, and Bartender. Their exact filenames, functions, dimensions, and per-game sound cues are listed in `asset_manifest.json`. Game-specific spritesheets use four horizontal 64×64 frames at a suggested 6 fps; hold the final frame as needed for a 2-second event cue. Shared animation sheets cover the nine app-level beats listed above; no standalone video is needed.

## Regeneration

The generator uses only the Python standard library:

```sh
python assets/generate_pixel_assets.py
python assets/build_audio_distribution.py
python assets/validate_assets.py
```

The second command requires `ffmpeg` with `libvorbis`; it writes OGG/Vorbis files and adds their paths and source relationships to the manifest. The QC command requires `ffprobe` (included with standard FFmpeg builds). WAV files remain the editable masters.

## Integration notes

The project checkout contains no Android app code, so these files are not wired into screens or `ChiptuneAudioEngine`. Use `asset_manifest.json` as the lookup source. For Android, package pixel art as non-density-scaled resources (for example `drawable-nodpi`) and disable bitmap filtering when scaling; verify the exact loader and screen crop behavior against the real app before integration. Covers are designed for landscape presentation and may need center-crop/letterbox rules on portrait screens.

Treat WAVs as masters and OGG/Vorbis as Android distribution assets. Before routing audio to an existing engine, inspect that engine's supported formats and event mapping to avoid duplicate playback. Keep music opt-in and do not play both the engine's existing cue and the corresponding asset for the same event.

This pack does not yet include additional character/prop variants, gameplay card sets, detailed game-board illustrations, or video. Those need the actual screens and event/state model so production stays tied to gameplay rather than inventing UI.
