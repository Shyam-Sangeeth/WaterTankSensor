# Issues

The issues are on GitHub: https://github.com/Shyam-Sangeeth/WaterTankSensor/issues. This file keeps the log from before the repo
existed, with each entry's issue number. New bugs and improvements go straight to GitHub.

## PCB: the ESP-01's CH_PD pin isn't connected (bug)

CH_PD (enable) has no connection in the schematic or on the board. A plain ESP-01 needs it pulled up to 3.3 V to
start; an ESP-01S has that resistor on the module. Confirmed from the netlists of both files.
Found in a check of the V 1.0.1 design on 2026-12-23. Filed as #1 (closed). Fixed in `pcb/` (V 2.0) on 2026-12-23, not made yet.

## PCB: R1 is connected straight between 5 V and GND (bug)

R1 (10k) only wastes 0.5 mA and does nothing else. Confirmed from the netlists of both files.
Found in a check of the V 1.0.1 design on 2026-12-23. Filed as #2 (closed). Fixed in `pcb/` (V 2.0) on 2026-12-23, not made yet.

## PCB: D4 is connected straight to the Nano's RESET pin (bug)

The program holds D4 high, so the reset button and the USB upload's automatic reset work against a 5 V output: pressing
the button shorts that output to GND. Before the program starts, only the Nano's own pull-up holds RESET, and R5 + R6
(3k to GND) bring it down to about 3.75 V with a 1k pull-up; the ATmega328P is specified for 4.5 V or more. Confirmed
from the netlist and the code; the voltages are calculated, not measured.
Found in a check of the V 1.0.1 design and the code on 2026-12-23. Filed as #3 (closed). Fixed in `pcb/` (V 2.0) on 2026-12-23, not made yet.

## PCB: power tracks are as thin as the signal tracks (enhancement)

Every track is 0.254 mm, 5 V and GND included, and there is no ground plane. The ESP-01's current peaks share those
tracks with the pressure sensor, which can disturb its reading. Widen the power tracks and add a ground plane.
Found in a check of the V 1.0.1 design on 2026-12-23. Filed as #4 (closed). Fixed in `pcb/` (V 2.0) on 2026-12-23, not made yet.

## PCB: connector names are in copper, and there are no mounting holes (enhancement)

SENSORS, DHT, FLOW, ESP-01 and the input's + and - are drawn on the copper layer, so they are hard to read under the
solder mask. Move them to the silkscreen and add mounting holes.
Found in a check of the V 1.0.1 design on 2026-12-23. Filed as #5 (closed). Fixed in `pcb/` (V 2.0) on 2026-12-23, not made yet.

## Nano: the level is reported as 0% after every restart (bug)

The first line is sent straight away, before the timer has taken any pressure readings, so the average is 0 V and the
level comes out as 0%. The next lines are right about 10 seconds later. Confirmed by reading the code.
Found in a code review on 2026-12-23. Filed as #6 (closed). Fixed in `firmware/` on 2026-12-23, not uploaded to the boards yet.

## Nano: total water is lost in a power cut (bug)

The total is written to EEPROM only by the RESET and RESETW commands. After a power cut it goes back to the last saved
value. Confirmed by reading the code.
Found in a code review on 2026-12-23. Filed as #7 (closed). Fixed in `firmware/` on 2026-12-23, not uploaded to the boards yet.

## Nano: total water never counts on a new board (bug)

A new EEPROM holds 0xFF in every byte, which reads as "not a number". Adding to it changes nothing, so the total stays
at 0 in Home Assistant until RESETW is sent. Confirmed by reading the code.
Found in a code review on 2026-12-23. Filed as #8 (closed). Fixed in `firmware/` on 2026-12-23, not uploaded to the boards yet.

## A failed DHT22 reading shows as 0 °C and 0% (bug)

The Nano sends `null` when the DHT22 fails, and the ESP-01 turns that into 0 and publishes it. Confirmed in the code and in
ArduinoJson 7.3.0.
Found in a code review on 2026-12-23. Filed as #9 (closed). Fixed in `firmware/` on 2026-12-23, not uploaded to the boards yet.

## Home Assistant: the Mode Control button does nothing (bug)

The button sends Home Assistant's default text, "PRESS". The ESP-01 turns that into mode 0 and the Nano ignores anything
outside 100 to 102. Confirmed by reading the code.
Found in a code review on 2026-12-23. Filed as #10 (closed). Fixed in `firmware/` on 2026-12-23, not uploaded to the boards yet.

## Nano: the flow and total can be read while they are being changed (bug)

The timer interrupt updates `totalWater` and `incomingWaterFlowRate` while the main loop may be reading them, four bytes
at a time. A reading, or the total saved to EEPROM, can very rarely come out wrong. Confirmed by reading the code, not
seen happening.
Found in a code review on 2026-12-23. Filed as #11 (closed). Fixed in `firmware/` on 2026-12-23, not uploaded to the boards yet.

## Home Assistant keeps the last values when the sensor is offline (enhancement)

There is no availability topic, so an old water level looks current when the board has lost power or Wi-Fi. Make the sensors
expire after 60 seconds without a reading.
Found in a code review on 2026-12-23. Filed as #12 (closed). Fixed in `firmware/` on 2026-12-23, not uploaded to the boards yet.

## Guide: the pipe's float switch is shown on a branch before the tank (documentation)

The drawing and the text put the FSH01 on a 45 degree branch of the pump's pipe, outside the tank. It sits in the sloping
part of a reducer inside the tank. The pressure sensor is also drawn straight on the tank's wall, but it sits on a pipe
with a T and a drain valve. Confirmed by Shyam.
Found in his check of the page on 2026-12-27. Filed as #13 (closed). Fixed in `page/` on 2026-12-27.

## Nano: total water drifts once it is large (bug)

Every second's water is added to one large float, which rounds each step. In a simulation of 12,000 L at 20 L/min, the
Nano counted 12,094 L when the total started at 100,000 L, 11,250 L at 600,000 L and 13,500 L at 1,100,000 L. The same
simulation with the fixed program counts 11,997 L every time, up to the last line sent.
Found in a code review on 2026-12-27. Filed as #14 (closed). Fixed in `firmware/` on 2026-12-27, not uploaded to the boards yet.

## ESP-01: part of a line can be published as zeros (bug)

A line that arrives without its beginning can still be valid JSON. Its missing readings are then published as 0, the total
too. Confirmed by running the program on a PC with cut-off lines; not seen on the boards.
Found in a code review on 2026-12-27. Filed as #15 (closed). Fixed in `firmware/` on 2026-12-27, not uploaded to the boards yet.

## ESP-01: the first values after a Wi-Fi or MQTT outage are old (bug)

Lines from the Nano wait in the serial buffer during the outage, and the oldest is published first. Confirmed by running the
program on a PC.
Found in a code review on 2026-12-27. Filed as #16 (closed). Fixed in `firmware/` on 2026-12-27, not uploaded to the boards yet.

## Nano: the flow jumps in steps of 2.2 L/min (enhancement)

The flow is taken from the pulses of a single second, and one pulse a second is 2.2 L/min. Average the last ten seconds, so
the steps are 0.2 L/min.
Found in a code review on 2026-12-27. Filed as #17 (closed). Fixed in `firmware/` on 2026-12-27, not uploaded to the boards yet.

## Guide: Dry Run is explained the wrong way round (documentation)

The guide and the README said Dry Run is on when no water is coming in. It is on while water is coming in. Confirmed from a
week of Home Assistant history: it turned on each time the pump brought water in.
Found while adding the Home Assistant code on 2026-12-27. Filed as #18 (closed). Fixed in `page/` and `README.md` on 2026-12-27.

## Home Assistant: the pump isn't stopped if the tank fills during a dropout (bug)

"Water Pump Off - Tank Full" only reacts to a change straight from E to F. If the sensor is unavailable or unknown in
between, as after a Home Assistant restart, it doesn't run, and only the other stops are left. "Low Water Flow" and
"Retry" have the same gap. Confirmed by reading the automations and the history of a restart; not seen with the pump on.
Found while adding the Home Assistant code on 2026-12-27. Filed as #19 (closed). Fixed in `homeassistant/` and in the live Home Assistant on 2026-12-27.

## Home Assistant: a low tank isn't refilled if the pump relay is offline at that moment (bug)

"Water Pump On - Low Water Level" is meant to change to queue mode when the relay is offline, but its condition needs the
relay's switch to be "off", and an offline relay's switch is "unavailable". So nothing happens, and the pump isn't started
when the relay is back either. "Mode Change & Tank Empty" has the same condition. Confirmed from history: on 2026-12-18 the
tank changed to E at 09:24 with the relay offline until 09:33. The mode stayed on auto, and the pump first ran at 04:38 the
next day, with the level down from about 50 % to 21 %.
Found while checking the live automations on 2026-12-27. Filed as #20 (closed). Fixed in `homeassistant/` and in the live Home
Assistant on 2026-12-27.

## Home Assistant: the 1-hour limit and the 2-minute no-water check can be skipped (bug)

"Time Exceeded" and "No Water Flow" only start counting on a change straight from off to on. If the relay's switch changes
from unavailable to on, as after a Home Assistant restart or a relay dropout with the pump on, neither runs. Confirmed from
history: the switch changed from unavailable to on on 2026-12-19 at 13:45. "Low Water Flow" stopped the pump that time.
Found while checking the live automations on 2026-12-27. Filed as #21 (closed). Fixed in `homeassistant/` and in the live Home
Assistant on 2026-12-27.

## Home Assistant: the pump isn't started if the tank runs low during a dropout (bug)

"Low Water Level" only reacts to a change straight from F to E, the same gap as in "Tank Full". Confirmed by reading the
automation; not seen in 10 days of history.
Found while checking the live automations on 2026-12-27. Filed as #22 (closed). Fixed in `homeassistant/` and in the live Home
Assistant on 2026-12-27.

## Home Assistant: stop the pump when the tank's sensors go offline (enhancement)

With the sensors unavailable, neither "Tank Full" nor "Low Water Flow" can stop a running pump. Only the 1-hour limit is
left. An automation should stop the pump when the sensors have been unavailable for a few minutes, and say so.
Found while checking the live automations on 2026-12-27. Filed as #23 (closed). Fixed in `homeassistant/` and in the live Home
Assistant on 2026-12-27.

## Home Assistant: the pump automations miss changes that happen during a restart (bug)

After a restart the sensors have their values before the automations start listening (12:59:03 and 12:59:11 on 2026-12-27),
so a state trigger never sees the change, with or without `from:`. "Tank Full", "Low Water Flow", "Time Exceeded", "Retry" and
"Low Water Level" could each miss their moment. Confirmed from the history of that restart, when the pump was off.
Found while fixing the points above on 2026-12-27. Filed as #24 (closed). Fixed in `homeassistant/` and in the live Home Assistant on
2026-12-27 with a second trigger that checks how long the state has lasted.

## Home Assistant: queue mode can get stuck if the relay drops out while the pump runs (bug)

If the relay's Wi-Fi drops for over 15 seconds with the pump on, "Power Cut" changes auto to queue, but the pump may still be
running. "Water Pump Turned On" only changes queue back to auto after off to on, not after unavailable to on. If the tank then
fills, the mode stays on queue, and "Low Water Level" (auto only) doesn't start the pump the next time the tank is low.
Confirmed by reading the automations; not seen in 10 days of history.
Found while checking the whole Home Assistant setup on 2026-12-27. Filed as #25 (closed). Fixed in `homeassistant/`
and in the live Home Assistant on 2026-12-27.

## Home Assistant: Time For Tank Fill counts to 100 %, but the tank is full at about 77 % (bug)

The float switch turned to F at a level of 74 to 79 % in every fill from 2026-12-19 to 2026-12-27. The helper counts the
litres up to 100 %, so from 50 % it shows almost twice the real time.
Found while checking the whole Home Assistant setup on 2026-12-27. Filed as #26 (closed). Fixed in `homeassistant/`
and in the live Home Assistant on 2026-12-27.

## Home Assistant: the pump button does nothing when the relay is offline (bug)

`script.water_pump_on_off` only handles on and off. With the relay unavailable it ends without a message. Confirmed by reading
the script.
Found while checking the whole Home Assistant setup on 2026-12-27. Filed as #27 (closed). Fixed in `homeassistant/`
and in the live Home Assistant on 2026-12-27.

## Home Assistant: the message blames low water flow when the motor's MCB is off (enhancement)

With the motor's MCB off, the relay stays on and no water comes in, so Low Water Flow stops the pump and its message gives low
water flow as the reason. A power meter can tell the difference: a running pump uses about 1500 W, even without water. The
message should then say that the motor has no power. No Water Flow should do the same.
Found when the MCB was switched off during a fill on 2026-12-28. Filed as #28 (closed). Made in `homeassistant/` and in the live Home
Assistant on 2026-12-28.

## Calibrate the water level from Home Assistant (enhancement)

The empty and full voltages are fixed in the Nano's program, so correcting the level means uploading it again. Buttons in Home
Assistant should store the present level as empty or full, two number fields should set the voltages by hand, and a reset should
bring back the starting values. The Nano keeps them in EEPROM. It doesn't learn the lowest and highest level by itself: a tank
that refills at half never reaches empty, and one wrong reading would stay.
Decided on 2026-12-28. Filed as #29 (closed). Made in `firmware/` on 2026-12-28, not uploaded to the board yet.

## The water level shows 82 % when the tank is full (bug)

The Nano's program takes 0.75 V as full, but the sensor gives about 0.69 V then, so the level never gets above about 82 %.
Confirmed with a tank filled to the top on 2026-12-28.
Found when the tank was filled by hand on 2026-12-28. Filed as #30 (closed). Fixed in `firmware/nano` (0.69 V) on 2026-12-28, not uploaded
to the board yet.

## Home Assistant: a pump started with the tank already full isn't stopped at the top (bug)

Tank Full only runs when the tank changes to full. A pump started by hand on a full tank runs until the water stops or the 1-hour
limit, and the tank can overflow. Confirmed on 2026-12-28: the pump had to be switched off by hand.
Found when the tank was topped up by hand on 2026-12-28. Filed as #31 (closed). Fixed in `homeassistant/` and in the live Home Assistant
on 2026-12-28: it stops after 5 minutes.
