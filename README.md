# POTS phone test kit

Bench test for the museum "lift the handset, hear a story" exhibit: an Asterisk server in Docker, plus a Grandstream HT801 and your phone. Design and sources are in the wiki: `projects/pots-modem-phone/` (`_index.md`, `sources.md`). Nothing here has been tried with a real HT801 yet.

## What was verified (on a Mac, no HT801)
- The image builds (Ubuntu 24.04, Asterisk 20.6 from apt) and starts.
- One SIP endpoint `ht801` loads; no trunks, no outbound routes.
- Extensions 100 to 104 run and play all the WAV files; an unknown number such as 5551212 gets a congestion tone and hangs up.
- Not verified: registration with a real HT801, audio reaching a handset, ringing, rotary and push-button phones, Docker Desktop NAT with real RTP.

## Quick start
1. `cp .env.example .env` and edit: `HOST_IP` (this computer's LAN address, reserve it on your router) and `SIP_PASSWORD`.
2. `python3 -I tools/make_audio.py`, then render the voice (`python3 -I tools/render_voice.py`, ElevenLabs "Nick 2", needs `ELEVENLABS_API_KEY`, spends credits; or the free macOS stand-in `tools/make_story.sh` for the narration only, copy `story.wav` to `outro.wav` to test) and `python3 -I tools/make_pickup.py` to create placeholder sounds in `audio/`, including `pickup.wav` (narration, then the modem tones, then a spoken conclusion). Replace them with real recordings later (`tools/convert.sh file.mp3 story`).
3. `docker compose up -d --build`
4. In the HT801 web page (address from your router, admin password on the sticker underneath, per an Amazon reviewer), set the FXS port: SIP User ID and Authenticate ID `ht801`, password = `SIP_PASSWORD`, SIP server = `HOST_IP`, preferred codec PCMU. Turn off silence suppression and any echo suppression. Set **Offhook Auto-Dial** to `100`. These field names are from Grandstream support articles and may differ on the V2 firmware; check the HT80x admin guide.
5. Check `docker exec pots-phone-asterisk asterisk -rx "pjsip show contacts"` shows `ht801` Avail.
6. Lift the handset: dial tone, clicks, the narration, then the modem tones. Try Auto-Dial `101` to `104` to hear one sound at a time (tone, clicks, modem, story).
7. `./ring.sh` makes the phone ring and plays extension 100 when answered (`./ring.sh 103` for the modem).

## Files
- `asterisk/pjsip.conf.template`: one endpoint, filled in from `.env` at start. Unknown callers are rejected.
- `asterisk/extensions.conf`: playback only; anything else goes to congestion.
- `audio/`: 8 kHz mono 16-bit WAV, mounted read-only. Swap content by replacing files; no restart needed.
- `tools/make_audio.py`: synthetic dial tone (350+440 Hz), dial clicks, Bell 103 test sound. Test synthesis only; timing and mark/space polarity not checked against the 103A manual.
- `script/narration.txt`, `script/conclusion.txt`: the words (edit these, then re-render).
- `tools/render_voice.py`: renders both with the ElevenLabs "Nick 2" voice via curl; key from the environment only.
- `tools/make_story.sh`: free macOS `say` stand-in for the narration.
- `tools/make_pickup.py`: joins the narration, the modem tones and the conclusion into `pickup.wav`, the file extension 100 plays after the dial tone and clicks.

## Safety and limits
- Test credentials only. Never forward port 5060 or 10000 to 10100 from your router.
- Phone ring voltage is a shock hazard (about 90 V AC on the network; the HT801 level is unpublished). Do not touch the phone line while it rings. Use the shipped wall supply and do not open the box.
- Do not connect the HT801 phone port to a wall jack.

## If it does not work
- Call connects, no sound one way: Docker NAT. On a Linux host use `network_mode: host`; on Docker Desktop confirm `HOST_IP` is right and ports 5060/udp and 10000-10100/udp are not blocked by a firewall.
- Bell stays silent: the HT801 may not drive an old mechanical ringer; reviewers suggest adjusting the phone's ringer. Pickup still works.
- Unknown: whether the HT801 can reach the server only after registering; this kit assumes it registers.


## Mac bench test without Docker (verified 2026-11-20)

Docker Desktop on a Mac NATs the RTP audio: the HT801 registered and the call
connected, but no audio flowed (Asterisk sent ~50 packets/s, received none). Run
the stdlib-only server instead; it needs no install:

```bash
docker compose down            # free port 5060
python3 native/sipplay.py      # leave running; lift the handset
```

Lifting the handset played dial tone, clicks and the full narration/modem/outro.
It has no authentication and no ringing; use Asterisk on a Linux host (Pi) for those.

## Offline USB install stick (museum PC, no network)

`tools/make_usb_bundle.sh` builds `dist/pots-exhibit/` (and `dist/pots-exhibit.zip`, about 81 MB):
the exhibit, Python 3.8.10 embeddable for 64- and 32-bit Windows (unzipped, no install needed),
`INSTALL.bat`/`UNINSTALL.bat`, the HT801 V2 guides, spare Python 3.12 installers and the full source.
`vendor/` (the downloads) and `dist/` are git-ignored; see the script header for the download URLs.
On the PC, right-click `INSTALL.bat` > Run as administrator; `README.txt` on the stick covers the HT801
settings and testing. Verified 2026-11-21 on a Windows 10 laptop: both Pythons pass `testcall.py` over loopback.

## Project website (`docs/`)

`docs/index.html` is a single-page site about the exhibit, ready for GitHub Pages (Settings › Pages › branch `main`, folder `/docs`). It has the full call with a live oscilloscope, the five clips (`docs/audio/*.mp3`, converted from `audio/*.wav`), a rotary dial you can drag (extensions 100 to 104 work as on the museum server), and a Bell 103 FSK encoder that plays whatever you type at 300 baud. It has no build step and no dependencies apart from Google Fonts. To preview it: `python3 -m http.server --directory docs`, then open http://localhost:8000. Pages is not turned on: the repo is private.
