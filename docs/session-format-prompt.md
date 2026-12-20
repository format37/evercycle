# Collecting sessions: the file format, and the prompt for an external agent

A *session* is one piece of live-coded music as a list of complete program states in the order
they were played. Sessions are what the editor learns edits from (docs/kickoff.md, step 3).

How to use this page:

1. Give an external agent the prompt below together with the links to collect from.
2. It returns **one JSON file**. Save it under `data/sessions/incoming/<artist>/`.
3. Put it right, check it and listen to it:

   ```bash
   SA=/home/alex/projects/switchangel     # the artist's function library and sample packs, if any
   python -m evercycle.sessions normalise data/sessions/incoming/<artist>
   python -m evercycle.sessions check     data/sessions/incoming/<artist> --prelude $SA/strudel-scripts/prebake.strudel --packs $SA/breaks $SA/pad $SA/beginningtrance
   python -m evercycle.sessions audition  data/sessions/incoming/<artist> --out data/sessions/audition/<artist> --prelude ... --packs ...
   ```

   - `normalise` rewrites the files in place as valid JSON and keeps the originals in
     `data/sessions/incoming/_as-received/`. A file copied out of a chat window usually arrives
     with the quotes inside code unescaped and links in markdown form; that is repaired without
     touching the code. It also fixes key spelling and drops a state equal to the one before.
   - `check` runs every state through the engine and lists the ones that do not evaluate, and
     the sounds the engine does not have.
   - `audition` renders the states that evaluate into one WAV per session, eight cycles each,
     with a report of what was left out. Samples that exist only on the artist's disk get
     stand-ins (a 909 kick for `tbd`, `dbd`, `cbd`) or stay silent (`top`); the report says which.
4. Fill in `permission` for each session you keep (where the approval is stored).

What the first eight files taught (Switch Angel, collected by Gemini from videos, 20 Dec 2026):
four were usable and four were not. The unusable ones came from short vertical videos in which a
long program scrolls past: the agent returned the visible fragment at each moment, with reading
errors (`detume`, cut-off lines), which is not a program. The prompt now tells the agent to refuse
such sources.

The format in one view:

| Field | Type | Meaning |
|---|---|---|
| `format` | string | always `"evercycle-sessions/1"` |
| `collected` | string | date of collection, `YYYY-MM-DD` |
| `collector` | string | the agent or person that produced the file |
| `sessions` | array | one object per piece |
| `sessions[].id` | string | lower-case letters, digits and hyphens: `artist-title` |
| `sessions[].artist`, `.title` | string | as published |
| `sessions[].source` | object | `url`, `kind` (`video`, `repository`, `post`, `file`), `published` (`YYYY-MM-DD` or null) |
| `sessions[].permission` | string or null | left null by the agent; Alex fills it |
| `sessions[].language` | string | `strudel`, `tidal`, `sonicpi` or `other` |
| `sessions[].dialect` | string | `vanilla`, or what the code needs beyond the stock language |
| `sessions[].style` | string or null | genre in one to four lower-case words, as the artist calls it |
| `sessions[].bpm` | number or null | beats per minute |
| `sessions[].key` | string or null | `Tonic:mode`, such as `A:major` or `C#:minor` |
| `sessions[].setup` | string | code run before the session that is not part of the states |
| `sessions[].sample_sources` | array of strings | every place samples are loaded from |
| `sessions[].unknown_names` | array of strings | functions and sounds that are not stock |
| `sessions[].transcription` | object | `method`, `confidence`, `notes` |
| `sessions[].states` | array | the program at each evaluation, in order |
| `sessions[].states[].t` | integer | seconds from the start of the source |
| `sessions[].states[].code` | string | the **complete** program as evaluated, verbatim |
| `sessions[].states[].note` | string | one line: what changed since the previous state |

---

## Prompt

Copy everything below this line.

You are collecting live-coded music sessions for a research dataset. For each source I give you
(a video, a repository, a post or a file), write down the program exactly as it was at every
moment it was evaluated, and return all of it as one JSON file in the format below. The file will
be read by a program, so the format is strict.

### What to return

- Exactly one JSON file, UTF-8, named `sessions-<artist-or-topic>-<YYYY-MM-DD>.json`, offered as a
  download. Nothing but JSON in it: no comments, no trailing commas.
- If you cannot attach a file, put the whole JSON in **one fenced code block** and nothing else
  in your answer. Outside a code block the text gets rendered: escaped quotes lose their
  backslash, links are rewritten, and `$$`, `*` and `_` in the code are eaten as formatting.

### The format

```json
{
  "format": "evercycle-sessions/1",
  "collected": "2026-12-20",
  "collector": "name and version of the agent",
  "sessions": [
    {
      "id": "switch-angel-trance-voice-control-test-01",
      "artist": "Switch Angel",
      "title": "Trance Voice Control Test 01",
      "source": {
        "url": "https://www.youtube.com/watch?v=q7YPRuG2RUk",
        "kind": "video",
        "published": null
      },
      "permission": null,
      "language": "strudel",
      "dialect": "voice-control layer with custom functions",
      "style": "trance",
      "bpm": 136,
      "key": "A:major",
      "setup": "stack(\n  setBpm(136),\n  setScale(\"A:major\")\n)",
      "sample_sources": [],
      "unknown_names": ["setBpm", "setScale", "scaleDegree", "synthenv"],
      "transcription": {
        "method": "on-screen-text",
        "confidence": "medium",
        "notes": "evaluation moments taken from the code being highlighted in the editor"
      },
      "states": [
        {
          "t": 15,
          "code": "1$ scaleDegree(\"<0 4 0 1 0 8>*16\") ## synthenv(.5)",
          "note": "pattern 1: scale degree cycle with an envelope"
        },
        {
          "t": 25,
          "code": "1$ scaleDegree(\"<0 4 0 1 0 8>*16\") ## synthenv(.5)\n  ## pan(rand)",
          "note": "pattern 1: random panning"
        },
        {
          "t": 51,
          "code": "1$ scaleDegree(\"<0 4 0 1 0 8>*16\") ## synthenv(.5)\n  ## pan(rand)\n2$ scaleDegree(\"<-14@4 -10@2 -9@2>\") ## supersaw",
          "note": "pattern 2: bass cycle on a supersaw"
        }
      ]
    }
  ]
}
```

### Rules for `states`

1. A state is the **complete program that was playing** after an evaluation: every pattern, not
   only the line that changed, and not a diff.
2. Include every evaluation, in order. `t` is whole seconds from the start of the source and
   must increase from state to state. Do not include text that was being typed but not yet run.
3. Two neighbouring states must differ. If an evaluation changed nothing, leave it out.
4. Copy the code **verbatim**: same names, numbers, quotes, brackets, line breaks and
   indentation. Do not correct it, tidy it, translate it to another syntax, or complete it.
5. If part of a state cannot be read with confidence, leave that state out and say so in
   `transcription.notes`. Never invent a state, and never fill a gap with what seems likely.
   If the whole program is never visible at once (a long buffer scrolling in a short video), the
   source is not usable: return no session for it and say why. A fragment of a program is not a
   state, even when it is all that was on screen.
6. If a source has only finished code and no history (a published tune), give one state with
   `"t": 0`. That is a valid session.
7. `note` says in one line what changed since the previous state, in plain words, naming the
   pattern: "pattern 2: add segment(16)", "pattern 1: envelope .5 to .6", "add a hi-hat pattern".

### Rules for the other fields

- `id`: lower-case letters, digits and hyphens only, built from artist and title; unique in the file.
- `source.kind`: `video`, `repository`, `post` or `file`. `source.published`: `YYYY-MM-DD` or null.
- `permission`: always null. It is filled in later.
- `language`: `strudel`, `tidal`, `sonicpi` or `other`.
- `dialect`: `vanilla` when the code uses only the stock language. Otherwise say in a few words
  what it needs: a named prebake or library, a voice-control layer, custom functions.
- `style`: the genre as the artist names it, lower case, one to four words; null if not stated.
- `bpm`: a number when the code or the artist states it (`setcpm(140/4)` means 140); otherwise null.
- `key`: `Tonic:mode`, tonic as a capital letter with an optional `#` or `b`, mode in lower case
  (`A:major`, `C#:minor`, `F:dorian`); null when it is not stated and not obvious from the code.
- `setup`: code that ran before the first state and stays in force (tempo, scale, sample loading,
  function definitions), verbatim. Empty string if there is none or it is not visible.
- `sample_sources`: every argument of a `samples(...)` call and every sample pack the artist
  names, as written (`"github:user/repo"`, a URL, a pack name). Empty array if none is visible.
- `unknown_names`: functions, methods and sound names in the code that you cannot find in the
  language's own documentation. Guessing is fine here; it is a hint for the person checking.
- `transcription.method`: `author-file` (code published by the artist), `on-screen-text` (read
  from the screen of a recording), `speech` (taken from what was said) or `reconstructed`
  (pieced together from several of these). `transcription.confidence`: `high`, `medium` or `low`.
  `transcription.notes`: anything the checker should know, or an empty string.

### JSON details

- Inside strings write a line break as `\n`, a double quote as `\"` and a backslash as `\\`.
  Single quotes and backticks need no escaping.
- Use `null` for unknown values, never an empty string, except where a rule above says empty string.
- Numbers are numbers: `"bpm": 136`, not `"136"`.
- Several sources go into the one `sessions` array of the same file.

### Before you return the file, check

- It parses as JSON.
- Every session has all the fields shown above, and at least one state.
- In every session `t` increases and no two neighbouring `code` values are equal.
- Every `code` is a whole program, and nothing in it was added by you.
