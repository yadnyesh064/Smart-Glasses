# Build guide

Order matters: prove each stage on a breadboard before you print or glue anything.

## Stage 0 - Parts
Buy from `hardware/BOM.csv`. Prices there are estimates. Camera sensor on the XIAO Sense varies by batch (OV2640/OV3660/OV5640) per Seeed's wiki; the firmware uses the standard XIAO Sense camera pins.

## Stage 1 - Bare board
- Install Arduino IDE 2, add the Espressif `esp32` board package, pick `XIAO_ESP32S3`, PSRAM `OPI PSRAM`.
- Run Seeed's camera and SD examples to prove the camera and microSD work.

## Stage 2 - Firmware
- Wire OLED (D4/D5), button (D7 to GND), LED with 330 ohm (D6) per `docs/WIRING.md`. Install the `U8g2` library.
- Upload `firmware/glasses_v1/glasses_v1.ino`.
- Use nRF Connect (phone): connect to `MyGlasses`, write text such as `LEFT|200 m` to characteristic `6e400002-...`. `|` starts a new line.
- Press the button: LED on = recording to `/vidNNN.mjpeg`. Press again to stop; open the file in VLC.
- If the OLED image is offset, try the other U8g2 constructor for 64x32 panels.

## Stage 3 - Optics bench test (before printing)
See `docs/OPTICS.md`. Prove you can read the OLED reflected in a beam splitter using a lens before committing to the frame.

## Stage 4 - Print
- `python3 cad/generate_models.py` after editing the PARAMETERS block to your measured parts.
- Print one temple housing first (0.2 mm layers, PETG or PLA, no supports needed if printed flat on the lid side). Print `light_trap_plate.stl` in matte black.
- Test-fit the XIAO stack, amp and battery. Adjust and reprint.

## Stage 5 - Phone app and AI
- `server/ai_proxy.py` on a computer or small server; HTTPS if used outside your home network.
- Build `android/` in Android Studio; grant Bluetooth permissions; enable notification access for route forwarding.

## Stage 6 - Assemble and test
Power on the bench first, measure current and temperature, then close the housings. Expect under about 2 hours of active use from 500 mAh.

## Later
Audio streaming from the glasses mic/speaker, a carrier PCB from `hardware/netlist.csv`, and a hinge design.
