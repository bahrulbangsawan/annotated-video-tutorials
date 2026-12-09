# Audio (SOUND=on only)

When `SOUND=off`, every video has 0 audio streams; `probe_videos.py --sound off`
proves it. Nothing below applies.

## Rules

1. **Read the provider's current official API docs before the first call**
   (fetch them; do not rely on memory) for endpoint, model IDs, voice names,
   language support, output format and sample rate. Print the doc URL and the
   model/voice you chose.
   - `elevenlabs`: key in `ELEVENLABS_API_KEY`.
   - `gemini`: Gemini text-to-speech, key in `GEMINI_API_KEY` (or
     `GOOGLE_API_KEY`). If it returns
     raw PCM, wrap it with the documented sample rate, e.g.
     `ffmpeg -f s16le -ar <rate> -ac 1 -i clip.pcm clip.wav`.
2. **Missing key or an auth/quota failure → stop and ask.** Never switch
   provider or fall back to silent on your own. Never print, log or write a
   key to any file. Make every provider call through `keys.py run`, which
   injects the key from wherever the human put it and masks it in the output;
   single quotes keep your own shell from expanding it:

   ```bash
   python3 $AVT/scripts/keys.py run --provider elevenlabs -- sh -c \
     'curl -sS -X POST "<endpoint from the docs>" -H "xi-api-key: $ELEVENLABS_API_KEY" \
      -H "Content-Type: application/json" -d @OUTPUT_DIR/.work/tts/03-01.json -o OUTPUT_DIR/audio/en/03-add-user/01.raw'
   ```
3. **One voice and one model per language** for all its videos. Default
   voice: the provider's default for that language unless `TTS_VOICE` names one.
   The voice is written in `PLAN.md` and approved with it.
4. **HD sound.** Request the provider's highest quality output (for example
   44.1 or 48 kHz PCM/WAV rather than low-bitrate MP3). Clips are stored as
   48 kHz 16-bit mono WAV; the final track is AAC 256 kbps at 48 kHz, about
   -16 LUFS integrated, true peak below -1.5 dB. Listen to one clip per voice
   before generating the rest: clean start and end, no clicks, no robotic
   artefacts, names and numbers pronounced right.
5. **The human sets the key, in one of three places** (first match wins):
   1. their shell environment (`export ELEVENLABS_API_KEY=...` in the shell
      profile, then restart the agent);
   2. the project's env file, gitignored: `.env.local`,
      `.env.development.local`, `.env.development`, `.env` or `.dev.vars`
      (Cloudflare Workers projects already use `.dev.vars`);
   3. `~/.config/annotated-video-tutorials/.env`, shared by every project and
      every agent.

   Never inside this skill's folder: `npx skills add` and `skills update`
   overwrite it, each agent has its own copy, and project installs
   (`.claude/skills`, `.agents/skills`) are often committed. Never ask them to
   paste the key into the chat. Check with
   `python3 $AVT/scripts/keys.py check --provider elevenlabs`: it says where
   the key was found and warns when that file is not gitignored, without
   printing the value. `keys.py where` lists every place it looks.

## Steps

1. **Generate in Stage 4, after the wording is final**, one clip per card into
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
   Add `--sync-out OUTPUT_DIR/.work/sync/<lang>/NN-slug.json` to keep the
   sync table as evidence.
5. **Verify** (printed by `mux`): video stream MD5 identical before and after,
   exactly 1 audio stream, duration unchanged, each clip audible at its card,
   and the **sync table**:

   ```
   card        card on  voice on  drift  voice off  action  next card  sync
   opening        0.76      0.76  -0.00       3.76       -       7.99  OK
   name           7.99      7.99  +0.00      10.99   18.84      20.44  OK
   ```

   For every card the voice must start within 0.20 s of the card appearing
   (measured from the muxed audio with silencedetect), finish before the
   step's action starts, and finish before the next card. That is what "the
   sound follows the spotlight every second" means: the viewer hears the
   instruction while its card is on screen, then sees it done. `SYNC FAILED`
   means the holds or the clips are wrong: fix the script or the clip and
   record the take again; never move audio by hand.
6. **Listen** to at least one whole video per language with the picture: the
   voice matches each card, no gap feels dead, nothing is cut off.
   `probe_videos.py --sound on` repeats the hash and stream checks for GOAL
   CHECK line 4; the saved sync tables are its SYNC proof.
7. Keep both files: `NN-slug.mp4` (narrated) and `NN-slug.silent.mp4`
   (untouched take). Register with
   `manifest_tool.py record ... --sound on --tts-provider ... --tts-model ... --tts-voice ...`.

## Changing narration later

Changing one step's text regenerates only that clip. Re-record the take only
if the new clip is longer than that card's hold in the accepted take
(`end - start` in the timings); otherwise re-run `mux` and bump PATCH.
