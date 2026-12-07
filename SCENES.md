# Astral Age Sprint: One Minute of Star Magic — build notes

## Facts block: plafon vs cutoff (before build)

- Prize: $2 total, 10 places paid (1st $0.63 … 10th $0.02), escrowed on chain.
- Judging: pairwise (Bradley–Terry) against the other entries + 4 fixed
  house sheets, 3 Swiss rounds + playoff top 12. Judge is an AI creative
  director shown only the 8-still sheet; motion and sound are NOT judged.
- No numeric cutoff exists: the bar is beating the house sheets on the
  five criteria, in order — (1) 80s New Age space magic mood, (2) striking
  original characters/visuals, (3) opening that grabs, (4) runtime used
  well (8 different shots, story, character returns), (5) clean + postable.
- Plafon of this approach: generated stills + slow zoom/pan + crossfade is
  exactly the format the judge sees (8 stills), so the ceiling is set by
  still quality, character consistency and mood — all directly in our
  control. No numeric cutoff to clear; submit 1x regardless.

## Story arc (8 shots, 8 s each, 1 s crossfade, 57 s total)

1. Opening hook — traveller on the chrome cliff, golden sigil ring.
2. Crystal forest — traveller walks between glowing crystals.
3. Chrome bridge — crossing a floating bridge over a nebula sea.
4. Chrome monoliths — giant chrome slabs, traveller small for scale.
5. Sigil awakening — the great sigil ignites, orb raised to it.
6. Spell burst — orb erupts in golden starlight, runes swirl.
7. Starlight ride — traveller rides a comet trail through the starfield.
8. Return at dawn — back on the chrome cliff, orb blazing (callback to 1).

## Character (identical in every prompt)

A mysterious hooded traveller in a deep violet cloak with gold trim,
face hidden in shadow beneath the hood, holding a small glowing crystal
orb. Shared style block: "1980s New Age airbrush fantasy art, vivid
purple, magenta, teal and gold palette, soft glowing light, sense of
wonder. No text, no watermark, no other people." All stills 1152x2048
(9:16), generated with Muse's image-generation tool, prompts below.

## Scene prompts (verbatim, per scene)

1. "Vertical 9:16 portrait fantasy illustration, 1080x1920. A mysterious
   hooded traveller in a deep violet cloak with gold trim stands large in
   the foreground on a chrome cliff edge, face hidden in shadow beneath
   the hood, holding a small glowing crystal orb raised high. Before them
   a vast violet and magenta nebula sky with a huge glowing golden sigil
   ring, stars, and drifting chrome geometric shapes. [style block]"
2. "… walks a glowing path through a forest of giant luminous crystals …
   Crystals shine teal, magenta and gold, stars and nebula glow between
   them. [style block]"
3. "… crosses a floating chrome bridge over a sea of glowing nebula
   clouds … Giant chrome rings and geometric shapes float in a purple
   and magenta starry sky, golden light on the horizon. [style block]"
4. "Giant chrome monoliths and pyramids tower under a deep purple starry
   sky, a small mysterious hooded traveller … stands at their base for
   scale … a glowing golden sigil etched on the nearest monolith.
   [style block]"
5. "A giant glowing golden sigil ignites in a violet nebula sky, beams
   of golden light radiating down, and below it a mysterious hooded
   traveller … raises a small glowing crystal orb toward the sigil …
   Chrome shards float in the air … [style block]"
6. "An explosion of golden and magenta starlight bursts around a
   mysterious hooded traveller …, silhouetted by the magical light …
   arms raised holding a blazing crystal orb, swirling ribbons of teal
   and gold energy and glowing runes circling them … [style block]"
7. "… rides a streaming trail of golden light like a comet through a
   vast starfield, cloak flowing behind … violet and magenta nebulae
   and chrome geometric shapes drifting past. [style block]"
8. "The same mysterious hooded traveller … stands on the same chrome
   cliff edge as the journey began, seen from behind at dawn, holding
   the crystal orb which now blazes with golden sigil light … The violet
   nebula sky turns to gold on the horizon, stars fading, a glowing
   golden sigil ring shining above. [style block]"

## Assembly (build_video.py)

- Each still: `scale=1296:2304, zoompan` slow push-in 1.00 → 1.12,
  240 frames @ 30 fps = 8 s per shot.
- Joined with `xfade=fade` 1.0 s at offsets 7, 14, 21, 28, 35, 42, 49.
- Total 57.0 s. Keyframe sample times (i+0.5)*57/8 = 3.56, 10.69, 17.81,
  24.94, 32.06, 39.19, 46.31, 53.44 s — all mid-shot, ≥2.5 s from any
  crossfade, so every still is a frame of a shot that is playing.
- Audio: pad.wav synthesised in build_video.py (stdlib wavetable,
  Am–F–C–G, 57 s) → AAC 128k.
- Encode: libx264, crf 20, yuv420p, 1080x1920, 30 fps, faststart.

## Keyframes sheet (exact RULES.txt commands, run from repo root)

```
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)
for i in 0 1 2 3 4 5 6 7; do
  T=$(awk -v i=$i -v d="$D" 'BEGIN { printf "%.3f", (i + 0.5) * d / 8 }')
  ffmpeg -v error -y -ss "$T" -i video.mp4 -frames:v 1 \
    -vf "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black" still-$i.png
done
ffmpeg -v error -y -i still-%d.png -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v 3 keyframes.jpg
```

Sheet must be 1004x886 and ≤ 1,048,576 bytes (if over, re-run the last
command with `-q:v 8`). still-*.png files are NOT committed.

## Entrypoint

main.py (stdlib only) copies keyframes.jpg to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output) and prints the path.
