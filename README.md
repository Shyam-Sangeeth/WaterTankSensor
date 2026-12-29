# Water tank sensor

Measures the water in a tank and what the pump puts into it, and shows it in Home Assistant.

An Arduino Nano reads the sensors and sends the readings over serial to an ESP-01. The ESP-01 passes them to Home
Assistant over MQTT, and Home Assistant adds the sensors by itself (MQTT discovery).

**Build guide, in English and Malayalam:** https://shyam-sangeeth.github.io/WaterTankSensor/

| Folder | What's in it |
|---|---|
| `firmware/` | the two programs: `nano` and `esp01` |
| `pcb/` | the board, V 2.0: KiCad project, Gerbers, schematic and parts list |
| `box/` | the 3D-printed wall box: OpenSCAD model and print files |
| `homeassistant/` | helpers, scripts, automations, the dashboard view and the pump relay's heartbeat |
| `page/` | the source of the guide, a web page with drawings and step-by-step instructions |
| `web/` | the finished guide, made by `build-page.py` |
| `translate/` | scripts that keep the guide's Malayalam complete, see its README |

**Where it stands:** a V 1.0.1 board is in use. The programs here have been built but not uploaded to it yet. The V 2.0
board and the box haven't been made or tested.

## What it measures

| Reading | Sensor | Nano pin |
|---|---|---|
| Water level, % | Pressure sensor, 0-0.2 MPa, 0.5-4.5 V output | A0 |
| Tank full or not | Float switch in the tank | D3, high = full |
| Is water falling into the tank | FSH01 float switch in the reducer at the end of the pump's pipe | D5, low = water coming in |
| Water flow, L/min, and total, L | Flow meter on the pump's pipe | D2 |
| Temperature and humidity | DHT22 | D6 |

D4 is connected to the Nano's own RESET pin, so the program can restart the board. RESET also restarts the ESP-01.

## How the Nano program works

- **Every second** it reads the pressure sensor and notes how many pulses the flow meter gave.
- **Every 10 seconds** it sends one line of JSON. It also sends one when the float switch in the tank changes, at the
  earliest 2 seconds after the last line.
- **The flow** is the average of the last ten seconds: `pulses per second / 0.45` in L/min.
- **The level** is the average of the last ten readings: 0.40 V is 0% and 0.69 V is 100% to start with. That is
  about 1.5 m of water. Both can be changed from Home Assistant.
- **The mode** (100 to 102, 100 to start with) is kept in EEPROM. It is only stored and reported: nothing else in the
  program uses it.
- **The total** is counted in pulses, 27 to a litre, and kept in EEPROM in litres. It is saved every 50 L while water flows,
  a minute after the flow stops, and by the RESET and RESETW commands, so a power cut loses 50 L at most.

A line looks like this:

```json
{"tankState":"E","waterLevel":82.3,"dryRun":"OFF","incomingWaterFlow":0,"outsideTemp":28.4,"outsideHumidity":71.3,"mode":100,"totalWater":1520.5,"volts":0.6387,"low":0.4,"high":0.69}
```

## How the ESP-01 program works

It connects to Wi-Fi and the MQTT server, announces the sensors to Home Assistant, then publishes each value from the
Nano's line to its own topic. It reconnects by itself when Wi-Fi or MQTT drops.

Home Assistant shows the sensors as unavailable when no reading has arrived for 60 seconds, and the temperature and
humidity as unknown when the DHT22 fails.

| Topic | Value |
|---|---|
| `waterTank/tankState` | `F` full, `E` not full |
| `waterTank/waterLevel` | 0-100 % |
| `waterTank/dryRun` | `ON` while water is coming in, else `OFF`, despite its name |
| `waterTank/incomingWaterFlow` | L/min |
| `waterTank/outsideTemp` | °C |
| `waterTank/outsideHumidity` | % |
| `waterTank/mode` | the stored mode |
| `waterTank/totalWaterUsage` | L |
| `waterTank/levelVolts` | the pressure sensor's voltage |
| `waterTank/levelLow`, `waterTank/levelHigh` | the voltages that count as 0 % and 100 % |

It listens to four topics. Home Assistant shows them as "Mode Control" (a number), "Command Control" (a text box), and the
calibration settings on the Water Tank device's page:

| Topic | Send | What it does |
|---|---|---|
| `waterTank/mode/set` | `100` to `102` | stores the mode |
| `waterTank/command/set` | `RESET` | saves the total, then restarts both boards |
| `waterTank/command/set` | `RESETW` | sets the total to 0 |
| `waterTank/command/set` | `FULL` | stores the level right now as 100 % (button "Tank Is Full Now") |
| `waterTank/command/set` | `EMPTY` | stores the level right now as 0 % (button "Tank Is Empty Now") |
| `waterTank/command/set` | `RESETC` | goes back to 0.40 V and 0.69 V (button "Reset Level Calibration") |
| `waterTank/levelLow/set`, `waterTank/levelHigh/set` | volts | sets the 0 % or 100 % voltage by hand ("Empty Tank Voltage", "Full Tank Voltage") |

The Nano keeps the calibration in EEPROM and ignores one with less than 0.10 V between empty and full.

## The board

![The V 2.0 board](pcb/render-top.png)

`pcb/` holds the KiCad 10 project: the schematic (also as [a PDF](pcb/watertank-schematic.pdf)), the board, its Gerbers and
the parts list, `BOM.csv`. It is 100 x 50 mm, the same as V 1.0.1. `sh pcb/export.sh` rebuilds and checks all of it.

| Connector | Pins, top to bottom |
|---|---|
| SENSORS (JST XH, 5 pins) | D5, D3, 5 V, A0, GND |
| DHT22 (JST XH, 4 pins) | GND, D7 (not used), D6, 5 V |
| FLOW (screw terminal) | GND, D2, 5 V |
| POWER IN (screw terminal) | + and - from the adapter: 12 V, 1 A or more (it needs about 7 V at least) |

- **Pressure sensor:** 5 V, GND and its signal to A0.
- **Float switch in the tank, 3 wires:** one end to 5 V, the other to GND, the common wire to D3.
- **Float switch in the pipe, 2 wires:** one to D5, the other to GND. Never connect it between 5 V and GND: closing it
  would short the supply.
- **Flow meter:** 5 V, GND and its signal to D2.
- **DHT22:** 5 V, GND and its data pin to D6.

Set the LM2596 module to 5.0 V with a multimeter before fitting the Nano and the ESP-01.

What V 2.0 changes from V 1.0.1:

- The ESP-01's CH_PD pin is held at 3.3 V by R6. It was not connected before.
- D4 restarts the Nano through a diode (D1), and the ESP-01 restarts with it through D2. D4 used to drive the RESET pin
  directly.
- R1, which only sat between 5 V and GND, is now the DHT22's pull-up resistor.
- The power tracks are wide, and there is a ground plane underneath.
- The pressure signal has a filter (R9 and C3), and the ESP-01 has a capacitor next to it (C5).
- Every connector pin is labelled, and there are three M3 mounting holes.

V 2.0 passes KiCad's checks.

### Fixing CH_PD on a V 1.0.1 board

A plain ESP-01 with CH_PD unconnected may not start, or may drop out at random. An ESP-01S has the resistor on the module.
With the power off, solder a 10k resistor under the board between the ESP-01's CH_PD and VCC pads. They are in the same row,
with RST between them: don't let the resistor's legs touch it.

## Home Assistant

`homeassistant/` holds what controls the pump: helpers, scripts and automations as three packages, the dashboard view (it
needs button-card from HACS) and the heartbeat for the pump's ESPHome relay. The guide explains the modes, each automation
and how to add them. They are the setup in use, except that `full_level` is already set for the new Nano program.
Starting, running out of water, trying again and stopping at full worked by themselves on 2026-12-28. Not tried with a real
pump yet: a sensor dropout, a relay dropout or a Home Assistant restart while it runs, the 5-minute stop on a full tank, and
the message about the motor's MCB. That message needs a power meter in Home Assistant (`sensor.mains_power_power` here).

## Settings in the programs

For the ESP-01, copy `firmware/esp01/include/secrets.example.h` to `secrets.h` in the same folder and fill in the Wi-Fi
and MQTT details. Git ignores `secrets.h`. The MQTT port (1883) is in `main.cpp`.

In the Nano's `main.cpp`: `FLOW_SENSOR_CALIBRATION_FACTOR` (pulses per second for 1 L/min), and `WATER_LEVEL_SENSOR_LOW` and
`WATER_LEVEL_SENSOR_HIGH`, the empty and full voltages it starts with. Those two are set from Home Assistant afterwards.

## Building and uploading the programs

Both are PlatformIO projects: `nanoatmega328new` for the Nano, `esp01_1m` for the ESP-01.

- **Nano:** take the ESP-01 out of its socket first. It shares D0 and D1 with the USB port.
- **ESP-01:** use a USB adapter with a programming switch, outside the board.
- **ESP-01 over Wi-Fi, after the first time:** set an `UPDATE_PASSWORD` of at least 12 characters in `secrets.h`. The ESP-01 then
  has a page at `http://<its address>/update` (user name `admin`) that takes a new `firmware.bin`. The Water Tank device in Home
  Assistant links to it as "Visit". The page also works while MQTT is down. Without the password there is no page.

The versions below are the ones it was last built with:

| Library | Version | Used by |
|---|---|---|
| ArduinoJson | 7.4.3 | both |
| DHT sensor library | 1.4.7 | Nano |
| PubSubClient | 2.8 | ESP-01 |

## The box

![The box on the wall](web/box-wall.webp)

A wall box, 79 x 149 x 47 mm (101 mm wide with the ears), for either version of the board. Clips hold the board, the
cables leave through one hole at the bottom, and foam seals the lid and the cables when the lid snaps on. It's meant to
keep out rain, dust and insects, not to go under water.

| Print | File | Size on the printer's bed |
|---|---|---|
| Box, 1 | `box/box.stl` | 101 x 147 mm, 43 mm high |
| Lid, 1 | `box/lid.stl` | 79 x 149 mm, 21 mm high |

- **Material:** ASA in white or light grey, because the box hangs in the sun. PETG is fine under a roof or indoors. Not
  PLA: it softens in the heat.
- **Settings:** 0.2 mm layers, 4 walls, 5 top and bottom layers, 30% infill, no supports. Print both parts the way they
  lie in the files.
- **Foam, soft and closed-cell:** a self-adhesive strip for the lid, 5 mm wide, 3 mm thick and about 45 cm long, and two
  pieces of 40 x 14 mm for the cables, cut from a 10 mm thick sheet.
- **Also:** a cable tie up to 3.5 mm wide, and four 4 mm screws with wall plugs.

Putting it together:

1. Load the software first: the Nano's USB socket can't be reached in the box. To change it later, lift the Nano out.
2. Stick the foam strip in the groove inside the lid, with the joint at the cable end.
3. Put both foam pieces in the pocket behind the cable hole, close the empty box and splash it with water. If the inside
   stays dry, take the lid and the top piece off again.
4. Screw the box to the wall with the cable hole at the bottom.
5. Push the board in, sensor connectors down, until the four clips click.
6. Bring the cables in through the hole, one plug at a time, connect them and tie them to the bar.
7. Lay the second foam piece over the cables and snap the lid on. To open it, twist a flat screwdriver at one of the two
   ledges on the bottom.

After changing `box/watertank-box.scad`, export both files again (`part="box"` and `part="lid_print"`) and run
`python page/box-pictures.py`.

## What it costs

About Rs 5,500 with robu.in's prices of 27 December 2026, including five circuit boards (the least you can order) and the
printed box. The guide's parts list has the price of each part. Pipe fittings, foam and screws aren't included. The prices
are in `page/prices.csv`.

## The guide

It's online at https://shyam-sangeeth.github.io/WaterTankSensor/. `sh publish-pages.sh` puts the committed `web/` folder there.

`python build-page.py` makes `web/index.html` from `page/`, `pcb/`, `firmware/` and `homeassistant/`. To see it, run
`python -m http.server --directory web` and open http://localhost:8000: the 3D board doesn't load when the file is opened
directly. After changing the board, run `sh pcb/export.sh` and `sh page/board-3d.sh` first.

It's in English and Malayalam: the switch at the top changes all of it, and `?lang=ml` opens it in Malayalam. The
Malayalam is in `page/ml.json`. After changing any English text, follow `translate/README.md`: text without a
translation shows in English.

## Licence

MIT, see [LICENSE](LICENSE). It covers everything here: the programs, the board, the box, the Home Assistant code and the guide.
