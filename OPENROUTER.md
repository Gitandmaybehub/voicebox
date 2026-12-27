# Voicebox OpenRouter

![OpenRouter settings](docs/openrouter-settings.png)

This fork of [jamiepine/voicebox](https://github.com/jamiepine/voicebox) adds OpenRouter cloud voice cloning to Voicebox's existing profiles, generation history, downloads, retries, and queue. The upstream README (with a short fork note at the top) and MIT license are preserved.

## Use it

1. Open **Voicebox OpenRouter**.
2. Open **Settings → OpenRouter**, paste your OpenRouter API key, choose your default voice model from the weekly rankings, click **Save**, then click **Check**.
3. **HeyGen Voice Turbo (Free)** (`heygen/heygen-voice-1-turbo:free`) is the initial default; changing rankings never replace your saved selection.
4. Create a cloned voice profile. Upload or record clear samples of your own voice. OpenRouter profiles allow up to **3 minutes total** (180 seconds), including 0.2-second pauses between samples. Local voice engines keep their 30-second sample limit. Reference text is optional for OpenRouter. If supplied, it must match the recording exactly.
5. In Generate, **OpenRouter (cloud clone)** is selected by default (or choose it from the engine menu). Select your cloned profile, pick any available cloning model if you want to override your default, enter your script, and generate. Download the completed audio from history.

Every recording in the selected profile is combined in chronological order into one 24 kHz WAV reference file with 0.2-second gaps between clips. The 3-minute limit is checked before generation; an overlong profile returns an error without dropping recordings or clipping speech. A transcript is sent only when every sample in the profile has reference text.

The fork checks the selected model's current voice-cloning support on OpenRouter before generating. Free models use the exact `:free` model ID (for example `heygen/heygen-voice-1-turbo:free` or `fish-audio/s2.1-pro-free:free`). If a free model is unavailable, generation stops and never falls back to a paid model. Paid models charge your OpenRouter key. Audio and scripts are sent to OpenRouter and its selected provider only when you generate.

## Weekly model rankings

Settings and Generate show OpenRouter's **15 most popular text-to-speech models for the week**, in descending request order. Model names, IDs, free variants, and voice-cloning support come live from OpenRouter. Current voice-cloning providers in the rankings include **HeyGen** (returned as 44.1 kHz PCM) and **Fish Audio** (returned as MP3).

The app refreshes hourly while the model list is open and checks again when you return to it after an hour. **Refresh** checks immediately. The latest successful list is saved locally (`cache/openrouter-catalog.json` in the app data folder); if OpenRouter is unavailable, the app shows the saved rankings with a stale notice instead of inventing rankings. Your saved selection stays available under **Current selection** if it falls outside the top 15. Refreshing never changes your model or starts a generation.

All 15 ranked models are shown. Models without current reference-audio cloning support are labeled **No voice cloning** and disabled for this cloning flow. Availability is checked again before generation. Free and paid versions appear as separate entries, and a free selection never falls back to a paid model.

Source: [OpenRouter weekly speech rankings](https://openrouter.ai/rankings/speech?view=week), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The app displays when it fetched the data. The provider's `week` view is used as published; it is not relabeled as a guaranteed rolling seven-day window.

The integration reads the public JSON feed used by OpenRouter's speech rankings page, joins its permanent IDs to the current speech catalog, sums requests for each distinct variant, and takes the top 15. This public frontend feed is not a versioned API contract, so a future schema change can require an app update. A failed refresh retains the last successful list with a visible message.

References: [weekly rankings feed](https://openrouter.ai/api/frontend/v1/rankings/modality-models?routeSegment=speech&view=week), [speech catalog](https://openrouter.ai/api/frontend/v1/models/find?output_modalities=speech), [voice-cloning guide](https://openrouter.ai/docs/guides/overview/multimodal/tts), and [speech API](https://openrouter.ai/docs/api/api-reference/tts/create-speech).

## Private data

The OpenRouter API key is saved on the server in a user-only file (`openrouter.json`, mode `0600` in a `0700` folder) outside this repository. The UI never receives the saved key. On macOS, the key file lives under `~/Library/Application Support/voicebox-private/` (`~/.local/share/voicebox-private/` on other platforms). Recordings, profiles, cached rankings, and generation history for the native Mac app live under `~/Library/Application Support/io.github.gitandmaybehub.voicebox/`.

The native app's backend listens on localhost (`127.0.0.1`, port `17493`) by default, blocks untrusted `Host` headers (DNS rebinding) unless explicitly listed in `VOICEBOX_ALLOWED_HOSTS` or `VOICEBOX_CORS_ORIGINS`, and blocks cross-site browser writes (`Origin` and `Sec-Fetch-Site` checks). Do not expose the server publicly without adding authenticated access. The fork has its own app name (`Voicebox OpenRouter`) and bundle ID (`io.github.gitandmaybehub.voicebox`) and removes the upstream updater config and artifacts so it does not auto-install upstream updates. Because it shares port `17493` with upstream Voicebox, run only one Voicebox server at a time.

## Build and checks

Use upstream's Python 3.12 setup (`just setup`) and Bun dependencies, then build the desktop app with `bun run build`. The OpenRouter integration needs no local voice model download.

Focused checks (145 backend tests plus frontend typecheck and web build):

```sh
python -m pytest backend/tests/test_openrouter.py backend/tests/test_openrouter_catalog.py backend/tests/test_browser_write_origin.py backend/tests/test_generation_engine_resolution.py backend/tests/test_profile_duplicate_names.py backend/tests/test_profile_delete_cascade.py backend/tests/test_generation_download.py backend/tests/test_task_queue_cancellation.py -q
bun run typecheck
bun run build:web
```

Provider response tests use simulated audio and fake credentials. They verify key storage and redaction, origin write protection, catalog parsing, voice-cloning capability checks, sample combining and 3-minute limits, decoding, saved audio, no automatic free-to-paid fallback, and error handling. They do not measure real voice similarity. [Watch the rankings preview](docs/openrouter-walkthrough.mp4).
