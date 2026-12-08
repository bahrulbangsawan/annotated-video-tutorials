# Audio (SOUND=on only)

When `SOUND=off`, every video has 0 audio streams; `probe_videos.py --sound off`
proves it. Nothing below applies.

## Rules

1. **Read the provider's current official API docs before the first call**
   (fetch them; do not rely on memory) for endpoint, model IDs, voice names,
   language support, output format and sample rate. Print the doc URL and the
   model/voice you chose.
   - `elevenlabs`: key in `ELEVENLABS_API_KEY`.
   - `gemini`: Gemini text-to-speech, key in `GEMINI_API_KEY`. If it returns
     raw PCM, wrap it with the documented sample rate, e.g.
     `ffmpeg -f s16le -ar <rate> -ac 1 -i clip.pcm clip.wav`.
2. **Missing key or an auth/quota failure → stop and ask.** Never switch
   provider or fall back to silent on your own. Never print, log or write a
   key to any file: read it from the environment inside the request only
   (e.g. `-H "xi-api-key: $ELEVENLABS_API_KEY"`), and never echo the command
   with the value expanded.
3. **One voice and one model per language** for all its videos. Default
   voice: the provider's default for that language unless `TTS_VOICE` names one.

## Steps

1. **Generate before recording**, one clip per card into
   `audio/<lang>/NN-slug/SS.wav`: `00` = opening, `01..N` = steps,
   `N+1` = closing. Text per card: the step's `narration`, else title + ". " +
   explanation (opening: title + audience + prepare; closing: title + summary
   + next). Write numbers and abbreviations as spoken in `narration`.
2. **Check and normalise**:
   `python3 $AVT/scripts/narration.py prep --script <script> --audio-dir <dir>`
   normalises to about -16 LUFS (true peak -1.5 dB), rejects missing, empty,
   silent, clipped or too-short clips, measures durations with ffprobe and
   writes `audio` and `audioDuration` into the step script.
   `play_take.mjs` then holds each card at least clip + 0.5 s.
3. **Record the take silently** to `videos/<lang>/NN-slug.silent.mp4`
   (agent-browser records no audio).
4. **Mux**:
   `python3 $AVT/scripts/narration.py mux --script ... --timings ... --audio-dir ... --silent videos/<lang>/NN-slug.silent.mp4 --out videos/<lang>/NN-slug.mp4`
   It places each clip at its card's real start from the accepted take, with
   silence between, refuses overlapping clips, copies the video stream
   (`-c:v copy`) and encodes AAC. No music, no sound effects.
5. **Verify** (printed by `mux`): video stream MD5 identical before and after,
   exactly 1 audio stream, duration unchanged, each clip audible at its card.
   `probe_videos.py --sound on` repeats the hash and stream checks for GOAL
   CHECK line 4.
6. Keep both files: `NN-slug.mp4` (narrated) and `NN-slug.silent.mp4`
   (untouched take). Register with
   `manifest_tool.py record ... --sound on --tts-provider ... --tts-model ... --tts-voice ...`.

## Changing narration later

Changing one step's text regenerates only that clip. Re-record the take only
if the new clip is longer than that card's hold in the accepted take
(`end - start` in the timings); otherwise re-run `mux` and bump PATCH.
