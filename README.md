<p align="center">
  <img src="media/hero_banner.png" alt="Smart Glasses v1 banner" width="100%">
</p>

<h1 align="center">Smart Glasses v1</h1>

<p align="center">
  <b>Open-source DIY camera glasses with a private one-eye display, Bluetooth to your phone, and a voice AI.</b><br>
  Parts cost about ₹4,000–7,800. All 3D parts, firmware, the Android app and the AI server are included.
</p>

<p align="center">
  <img src="media/demo.gif" alt="Demo: assembly, display optics, first-person navigation, recording, AI answer" width="720">
  <br><sub>Concept animation (GIF). Full video: <a href="media/demo_silent.mp4">media/demo_silent.mp4</a></sub>
</p>

> ⚠️ **Early draft.** Nothing here has been built or tested on real hardware yet. The animations are concept renders and a simulated view, not footage of working glasses. See [Known limits](#known-limits).

---

## Contents
- [What it does](#what-it-does)
- [The design](#the-design)
- [How the system works](#how-the-system-works)
- [Repository layout](#repository-layout)
- [Quick start](#quick-start)
- [Regenerate the models and media](#regenerate-the-models-and-media)
- [Known limits](#known-limits)
- [Safety and privacy](#safety-and-privacy)
- [License](#license)

## What it does

| Feature | How it works | Status |
| --- | --- | --- |
| Photo capture, sent to your phone | XIAO ESP32S3 camera, sent over Bluetooth LE | Firmware and app written, **untested** |
| Video to microSD (no sound) | MJPEG frames saved to a microSD card | Firmware written, **untested** |
| Route arrows and notifications on the lens | Phone forwards Google Maps notifications to a 64×32 OLED | Written, **untested** |
| Talk to the AI, with the last photo | Phone speech-to-text → your server → AI model → spoken answer | Written, **untested** |
| Audio through the glasses (mic and speaker) | Parts and wiring included; firmware not written | Planned |
| Full-colour AR, hand or eye tracking | Not possible at this budget | Out of scope |

<p align="center">
  <img src="media/views.png" alt="Front, three-quarter, side and top views of the 3D model" width="720">
  <br><sub>3D model views (front, three-quarter, side, top)</sub>
</p>

## The design

**Private display.** A small OLED sits on the temple and faces inward. A lens and a 45° beam splitter in front of one eye reflect the text into your eye, while you still see the real world through the glass. A matte-black cap stops display light from leaking forward.

<p align="center">
  <img src="media/optics_xray.png" alt="Optics: how the OLED reaches the eye through the beam splitter" width="720">
  <br><sub>Optics concept (schematic, not to scale)</sub>
</p>

**Parts.** The frame and temples are printed. Off-the-shelf modules (XIAO ESP32S3 Sense, OLED, amplifier, battery, speaker) sit inside the temple housings.

<p align="center">
  <img src="media/exploded_view.png" alt="Exploded view with labels for every part" width="720">
  <br><sub>Exploded view with parts labelled</sub>
</p>

**Wiring.** Pin numbers follow Seeed's pin map. See [`docs/WIRING.md`](docs/WIRING.md) and [`hardware/netlist.csv`](hardware/netlist.csv).

<p align="center">
  <img src="media/diagram_wiring.png" alt="Wiring block diagram" width="720">
</p>

## How the system works

<p align="center">
  <img src="media/system_flow.png" alt="System flow: glasses to phone to your server to the AI model" width="720">
</p>

The API key lives on your own server (`server/ai_proxy.py`), never in the phone app.

**First-person view** (simulated, to show what the wearer would see during navigation and an AI question):

<p align="center">
  <img src="media/pov_navigation.png" alt="Simulated view: turn-by-turn text on the display" width="49%">
  <img src="media/pov_ai_answer.png" alt="Simulated view: AI answer with spoken caption" width="49%">
</p>

## Repository layout

| Folder | Contents |
| --- | --- |
| `cad/stl/` | 7 printable STL parts: front frame, two temples with lids, optics pod, light-trap cap |
| `cad/generate_models.py` | Parametric source for the STLs. Edit the dimensions at the top and re-run |
| `cad/webgl/` | three.js scene used to render the 3D views and animations |
| `firmware/glasses_v1/` | Arduino sketch for the XIAO ESP32S3 Sense |
| `android/` | Kotlin starter app: Bluetooth link, route forwarding, voice and AI |
| `server/ai_proxy.py` | Small proxy that keeps your AI API key off the phone |
| `hardware/` | `BOM.csv` (parts and costs) and `netlist.csv` (input for KiCad or EasyEDA) |
| `docs/` | Build guide, wiring, optics and safety notes |
| `tools/` | Scripts that build the demo video, GIF and images |
| `media/` | Renders, diagrams, demo video and GIF |

## Quick start

1. Read [`docs/BUILD_GUIDE.md`](docs/BUILD_GUIDE.md) and buy the parts in [`hardware/BOM.csv`](hardware/BOM.csv).
2. Breadboard test first: XIAO, OLED, button and LED (see [`docs/WIRING.md`](docs/WIRING.md)).
3. In Arduino IDE, select board `XIAO_ESP32S3`, PSRAM `OPI PSRAM`, and install the `U8g2` library. Open `firmware/glasses_v1/glasses_v1.ino`.
4. Check the display with the **nRF Connect** app: connect to `MyGlasses` and write `LEFT|200 m` to the write characteristic.
5. Run `server/ai_proxy.py` with `ANTHROPIC_API_KEY` and `PROXY_SECRET` set. Put your server address and secret in `AiClient.kt`, then build `android/` in Android Studio.
6. Print a **test fit piece first**, measure your real parts, edit the numbers in `cad/generate_models.py`, then print the rest.

## Regenerate the models and media

```bash
pip install trimesh numpy manifold3d matplotlib pillow playwright
playwright install chromium
python3 cad/generate_models.py          # STL parts
cd cad/webgl && npm install && cd ../..  # three.js for renders
python3 tools/make_media.py all          # images, demo video and GIF (needs ffmpeg)
python3 docs/make_diagrams.py            # wiring diagram
```

## Known limits

- All dimensions of the XIAO stack, amplifier, OLED, battery and lens are estimates. The optics pod and temples need a real fit check.
- The display shows monochrome text and arrows. It is hard to read in sunlight.
- Others can still see the beam splitter and electronics, and a faint glint may be visible up close. See [`docs/OPTICS.md`](docs/OPTICS.md).
- Video does not include sound, and BLE is too slow for video. Copy files from the SD card.
- The Arduino sketch and Android app have not been compiled or run. Google Maps notification text can change between versions.
- The demo video is a concept animation made from the 3D models, with a simulated first-person view. It is not footage of working glasses.
- There is no PCB layout yet; the netlist is for a small carrier board you would draw yourself.

## Safety and privacy

Read [`docs/SAFETY.md`](docs/SAFETY.md): LiPo handling, recording consent, keeping the recording light visible, and not using the display while driving or riding.

## License

MIT for code and CAD scripts (see [`LICENSE`](LICENSE)). Check the licenses of any libraries you add.
