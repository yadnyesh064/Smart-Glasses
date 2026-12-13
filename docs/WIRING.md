# Wiring

Pin numbers from Seeed's pin map: https://wiki.seeedstudio.com/xiao_esp32s3_pin_multiplexing/
See `hardware/netlist.csv` for the same data as a table.

```
 XIAO ESP32S3 Sense
 ┌───────────────────────────┐
 │ 3V3 ───────────── OLED VCC│
 │ GND ───────────── all GND │
 │ D4 (GPIO5) ────── OLED SDA│
 │ D5 (GPIO6) ────── OLED SCL│
 │ D0 (GPIO1) ────── AMP BCLK│
 │ D1 (GPIO2) ────── AMP LRC │
 │ D3 (GPIO4) ────── AMP DIN │
 │ D6 (GPIO43)─330Ω─ LED ─GND│
 │ D7 (GPIO44)─ button ─ GND │
 │ BAT+ ── switch ── LiPo +  │   amp VIN on the XIAO side of the switch
 │ BAT- ──────────── LiPo -  │
 └───────────────────────────┘
 D8/D9/D10 and GPIO21 are used by the microSD slot: leave unconnected.
 Amp output + / - go to the speaker only (neither to GND).
```

Notes
- Add 100 µF and 0.1 µF across the amp supply.
- The XIAO charges the LiPo over USB-C; keep the switch on while charging.
- Use a LiPo with a protection circuit. Never squeeze, puncture or hard-glue the cell.
- Check your OLED and amp pin labels against their datasheets before wiring or ordering a PCB.
