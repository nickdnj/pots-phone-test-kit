# POTS Exhibit Phone

**Lift the handset of a vintage telephone and hear a computer talk.** An exhibit at the Vintage Computer Federation museum (InfoAge, Wall NJ), live since 2026-11-22.

A visitor picks up an old phone sitting beside a Wang computer and hears:

1. a real dial tone (350 + 440 Hz),
2. rotary dial clicks,
3. a short story about An Wang and how computers once called each other over phone lines,
4. a Bell 103 modem handshake at 300 baud (the tones really carry data: `WANG VS READY` one way, `LOGIN` the other),
5. a closing line inviting them to hang up and look at the Wang.

There is no phone line and no network. A Grandstream HT801 adapter and a small Python SIP server on an old PC do it all, joined by one Ethernet cable.

## How it works

```
[vintage phone] --phone cord--> [Grandstream HT801] --Ethernet cable--> [old Windows PC]
                                 192.168.10.2                            192.168.10.1
                                 powers the line, detects off-hook,     runs native/sipplay.py
                                 auto-dials 100, speaks SIP              answers, streams audio, hangs up
```

1. **The handset lifts.** The HT801 sees the phone go off-hook.
2. **The HT801 auto-dials 100.** The visitor never dials, so rotary phones work as well as touch-tone ones.
3. **INVITE, 200 OK, ACK.** The PC answers with G.711 μ-law (PCMU) audio at 8 kHz.
4. **RTP audio.** The PC sends one 160-byte packet every 20 ms, about 47 seconds in all.
5. **BYE.** The PC hangs up when the sequence ends, or the HT801 does if the visitor hangs up first.

## What's in the repo

| Path | What it does |
|---|---|
| `native/sipplay.py` | **The exhibit server.** Python standard library only (3.8+). Answers REGISTER and INVITE, encodes WAV to G.711 μ-law, streams RTP, sends BYE. Extension 100 plays the full sequence; 101 to 104 play one sound each (dial tone, clicks, modem, story). `--check` loads the audio and exits. |
| `native/testcall.py` | Loopback self-test: calls extension 101 on 127.0.0.1 and counts the audio packets that come back. PASS at 100 or more. |
| `usb/` | The offline Windows installer (`INSTALL.bat`, `install.ps1`, `UNINSTALL.bat`) and helpers (`start-exhibit.bat`, `show-log.bat`, `test-call.bat`, `README.txt`). |
| `tools/make_usb_bundle.sh` | Builds the USB stick folder `dist/pots-exhibit/`. |
| `tools/make_audio.py` | Generates the dial tone, dial clicks and Bell 103 FSK exchange (8 kHz mono WAV). |
| `script/` | The words of the narration and the closing line. |
| `tools/render_voice.py` | Renders the script with ElevenLabs (needs `ELEVENLABS_API_KEY` and `VOICE_ID` in the environment; spends credits). `tools/make_story.sh` is a free macOS `say` stand-in. |
| `tools/make_pickup.py` | Joins narration, modem tones and closing line into `pickup.wav`. |
| `tools/convert.sh` | Converts a recording (for example an MP3) into the 8 kHz WAV format the server needs. |
| `asterisk/`, `Dockerfile`, `docker-compose.yml`, `ring.sh` | The original bench setup: Asterisk in Docker, with ringing. Replaced by `sipplay.py` (see the build log). |
| `native/MUSEUM-PC.md` | Notes on wiring the PC and HT801 back to back, including Linux and manual Windows setup. |

The audio files (`audio/*.wav`) are generated, not committed.

## Install at the museum (offline, from a USB stick)

The exhibit's spot has no network, so everything travels on one USB stick.

**Build the stick (on a Mac):**

```bash
python3 -I tools/make_audio.py          # plus the voice steps above for the story
tools/make_usb_bundle.sh                 # -> dist/pots-exhibit/ and dist/pots-exhibit.zip (~81 MB)
```

The bundle contains the exhibit, embeddable Python 3.8.10 for 64- and 32-bit Windows (no install needed), the HT801 V2 manuals, spare Python 3.12 installers, the full source and a SHA-256 manifest. `vendor/` (the downloads) and `dist/` are git-ignored; the script header lists the download URLs.

**On the PC (Windows 8.1 to 11):** right-click `INSTALL.bat` › Run as administrator and pick the network port cabled to the HT801. It:

- copies everything to `C:\exhibit` and picks 64- or 32-bit Python,
- runs a self-check that loads every sound file,
- opens the firewall for UDP 5060 and 10000–10100,
- sets that port to 192.168.10.1,
- turns off sleep and hibernate on mains power,
- registers a scheduled task that starts the exhibit at power-on, without a login, and restarts it after a crash.

**On the HT801** (web page):

| Setting | Value |
|---|---|
| Network Settings › Ethernet Settings | Statically configured, IP 192.168.10.2, mask 255.255.255.0, router and DNS 192.168.10.1 |
| Port Settings › FXS PORT › Primary SIP Server | 192.168.10.1 |
| Off-hook Auto-Dial | 100 |
| Codec | PCMU first, silence suppression off |
| Fax mode | Pass-Through, Re-INVITE after fax tone off |

To reset a lost HT801, hold RESET for 7 seconds. A rotary phone can't use the HT801's `***` voice menu, because it has no star key.

**Test:** `C:\exhibit\test-call.bat` should say PASS. `C:\exhibit\show-log.bat` shows the live log: lift the handset and watch INVITE, playing, BYE.

## Bench test on a Mac or Linux

No install needed:

```bash
python3 native/sipplay.py        # leave running, point the HT801's SIP server at this machine, lift the handset
```

## Safety and limits

- No authentication: use it only on a private cable or a trusted LAN. Never forward port 5060 or 10000–10100 from a router.
- Ring voltage is a shock hazard (about 90 V AC on the phone network). Use the HT801's own power supply, don't open it, and never connect its phone port to a wall jack.
- `sipplay.py` does not ring the phone. `ring.sh` in the Asterisk setup does.

## Build log

- **2026-11-17:** sounds generated and the narration recorded.
- **2026-11-20:** Asterisk in Docker registered the HT801 but no audio arrived, because Docker Desktop on a Mac blocked the RTP. Wrote `sipplay.py`; the full sequence played on the handset.
- **2026-11-21:** dress rehearsal on a Windows 10 laptop cabled straight to the HT801. The call worked (2,359 packets sent, 2,374 received). USB stick built and checksummed.
- **2026-11-22:** **live at the museum, first try**, installed from the stick on an old Dell beside the Wang.

Not built yet: ringing from `sipplay.py`, and a phase two where visitors leave a message.
