# Build plan: an Ethernet monitor for the Delta SM 15-100 (DREAM LV)

Revised 2026-12-15. This version uses parts stocked at Farnell or RS and lists every part that has to be ordered.

This note is the plan for building, at home, a small monitor for the DREAM low-voltage supply. It covers what to order,
how to wire the monitor, and how to test it at home without the supply. The last test is with the supply at CEA. The
reasons for the design are in `docs/lv_delta_sm15100_monitoring.md` §6.

The monitor is a WIZnet **W5500-EVB-Pico**. This is a Raspberry Pi Pico (RP2040) with a wired Ethernet chip (W5500) and
an RJ45 jack with magnetics on the same board. It reads the analog connector CON E on the back of the supply, and it
serves the voltage, the current and the status bits as a JSON page on the DAQ network. The board was chosen for three
reasons:
- Distributors stock it. Farnell's group lists it as SC20039 (CPC), and Mouser and DigiKey also carry it.
- It has its own USB port, so it is flashed by dragging a file onto it. No USB-serial adapter is needed.
- It has no strapping-pin traps, unlike the ESP32.

## 1. Order list

Search the shop's site for the manufacturer part number (MPN) to find each part. The prices are rough catalogue prices
excluding VAT and have not been checked. Check stock at Farnell France or RS France when ordering. If Farnell FR does
not list the board, Mouser (950-W5500-EVB-PICO) or DigiKey (1278-W5500-EVB-PICO-ND) do.

### 1.1 The monitor itself

| # | Part | MPN / description | Qty | ~€ |
|---|---|---|---|---|
| 1 | Pico board with Ethernet | WIZnet W5500-EVB-Pico | 1 | 11-14 |
| 2 | 5 V switching regulator, 7-28 V in, 0.5 A, drop-in for a 7805, no adjustment needed | Recom R-78E5.0-0.5 | 2 (1 spare) | 3-4 each |
| 3 | D-sub 15 male, solder cups | any brand, e.g. TE/AMP or Amphenol "DA-15P" solder | 2 (1 spare) | 1-2 each |
| 4 | D-sub 15 hood (backshell) with screws | for the DA/DE-15 size, plastic or metal | 2 | 2-3 each |
| 5 | Pluggable terminal plug, 2 pins, for the CON A interlock link | Phoenix Contact MC 1,5/2-ST-3,81 (1803578). If the pitch measures 3.5 mm: MC 1,5/2-ST-3,5 (1840366) | 2 | 1-2 each |
| 6 | Metal-film resistors 1 %, 0.25 W | 10 kΩ × 10, 1 kΩ × 10, 2 kΩ (or 2.2 kΩ) × 10, 470 Ω × 10 | - | 2-4 |
| 7 | 10 µF capacitors (for the regulator input and output) | electrolytic or ceramic, ≥ 25 V | 4 | 1 |
| 8 | Male pin headers 2.54 mm, 1 × 20 (to solder onto the Pico, which may come without them) | breakaway, 1 × 40 | 2 | 1 |
| 9 | Female socket headers 2.54 mm, 1 × 20 (so the Pico plugs into the perfboard) | 1 × 20 | 2 | 2 |
| 10 | Perfboard / stripboard, about 10 × 7 cm | 2.54 mm pitch | 1 | 2-4 |
| 11 | Ribbon or thin multicore cable, about 10 cores (CON E to the box) | 1 m | 1 | 2-3 |
| 12 | Hook-up wire, solid 0.25-0.5 mm², 2-3 colours | small reels | - | 3-5 |
| 13 | Project box, about 100 × 60 × 30 mm, with a cut-out made for the RJ45 and the cable | e.g. Hammond 1591 series | 1 | 4-6 |
| 14 | Heat-shrink sleeve assortment | - | 1 | 3-5 |
| 15 | **Unshielded** Ethernet patch cable, Cat5e or Cat6 **U/UTP**, 2-3 m | marked "UTP" | 1 | 2-4 |

### 1.2 Home test bench (the "optional" items, now included)

| # | Part | MPN / description | Qty | ~€ |
|---|---|---|---|---|
| 16 | Solderless breadboard, half or full size | e.g. Adafruit 64 or any brand | 1 | 4-6 |
| 17 | Jumper wires, male-male and male-female, about 20 of each | - | 1 set | 3-5 |
| 18 | 10 kΩ potentiometers or trimmers (simulate the voltage and current monitors) | e.g. Bourns 3386P-1-103 or a panel pot | 3 | 1 each |
| 19 | 12 V DC plug-in adapter, ≥ 0.5 A (stands in for CON E's +12 V) | any 12 V wall adapter with a 2.1 mm plug | 1 | 8-12 |
| 20 | 2.1 mm DC jack to screw terminal adapter (connects the adapter to the breadboard) | - | 1 | 1-2 |
| 21 | Micro-USB cable, data capable (to flash the Pico); skip it if you have one | - | 1 | 2-3 |

### 1.3 Optional upgrade, not needed to start

| # | Part | MPN | ~€ | Why |
|---|---|---|---|---|
| 22 | 16-bit ADC breakout, ADS1115 | Adafruit 1085 | 13-16 | Finer readings than the Pico's own 12-bit ADC. See §2.3 |

### 1.4 Totals and what is not on the list

The monitor (§1.1) costs roughly €45-60, and the home bench (§1.2) costs roughly €20-30. At Farnell and RS, the
small items cost more than at AliExpress. Most of the money goes on the box, the hoods, the heat shrink and the 12 V
adapter, not on the board.

Not on the list: a soldering iron and solder (you have them), and a **multimeter**. The multimeter is needed to check
the 5 V rail and to compare the readings. If you don't have one, add a basic one, for example RS PRO, at about €15-25.

## 2. Wiring

### 2.1 Signals from CON E

The pin numbers come from the SM1500 manual (rev. May 2008), Fig. 3-5. The W5500 Ethernet chip uses GP16-GP21 on the
Pico, so we do not use those pins.

| CON E pin | Signal | Goes to | Through |
|---|---|---|---|
| 7 | +12 V out (max 0.2 A) | Regulator IN (R-78E pin 1) | 10 µF to ground |
| 8 | Ground: return of +12 V and of the status outputs | Regulator GND (pin 2), Pico GND | - |
| 1 | Ground: return of the monitor outputs | Pico AGND (pin 33) | - |
| 10 | Voltage monitor, 0-5 V = 0-15 V | Pico GP26 / ADC0 | 10 kΩ in series (no divider: 5.4 V out reads 1.8 V) |
| 2 | Current monitor, 0-5 V = 0-100 A | Pico GP27 / ADC1 | 10 kΩ in series |
| crate + / crate − | Voltage at the crate's LV input | Pico GP28 / ADC2 | Divider 10 kΩ / 10 kΩ from crate + to crate − |
| 14 | DC fail (5 V / 500 Ω logic) | Pico GP2 | Divider 1 kΩ (top) / 2 kΩ (to GND) |
| 12 | Over-temperature | Pico GP3 | Same divider |
| 13 | Limit reached | Pico GP4 | Same divider |
| 4 | Constant-current mode | Pico GP5 | Same divider |

The regulator's OUT (R-78E pin 3) goes to the Pico's **VSYS** (pin 39), with 10 µF to ground. The Pico has a diode
between its USB 5 V and VSYS, so the board can be powered from the regulator and plugged into USB at the same time
while testing at home.

### 2.2 Why it is wired this way

- **Every analog input has a series resistor.** The Pico's ADC inputs must stay below 3.3 V. In a fault the monitors
  can reach 5 V. The 10 kΩ resistor limits the current into the clamp diodes to about 0.2 mA, which is safe. In normal
  operation the readings are 1.8 V and 1.25 V, well inside the range.
- **The analog ground is pin 1, and the power ground is pin 8.** The board's supply current returns through pin 8, so
  it does not flow in the reference of the monitors. Pin 1 goes to the Pico's AGND. The two grounds join inside the
  supply.
- **The status dividers bring 5 V down to about 2.9 V.** A status output is 5 V behind 500 Ω. The 1 kΩ / 2 kΩ divider
  then gives 5 × 2 / 3.5 ≈ 2.9 V, a clear logic 1 that stays below 3.3 V.
- **The crate voltage reads about 2.6 V at the ADC.** The 2:1 divider sits across the crate's input, and its midpoint
  is measured against the supply's negative terminal. The reading is therefore half the crate voltage, plus the small
  drop in the negative lead (tens of mV). This is enough to watch the drop in the cables.

### 2.3 How fine the readings are with the Pico's ADC

The Pico's ADC has 12 bits, and in practice about 9 useful bits. Its reference is the 3.3 V rail, so we calibrate it
once against the Keithley. With averaging over about 100 samples per reading, we expect:

| Quantity | At our point | Resolution, roughly |
|---|---|---|
| Voltage at the terminals | 5.4 V | about 10 mV |
| Current | 25 A | about 0.05-0.1 A |
| Voltage at the crate | ~5.2 V | about 5 mV |

This is enough to see an FEU drop out (a step of about 5 A), a drift of the voltage, and the cable drop. If we ever want
mV-level readings, the ADS1115 (§1.3) plugs onto I²C0 (GP0 = SDA, GP1 = SCL, 3V3, GND) with no other change.

## 3. Firmware

Claude writes the firmware before the parts arrive. It is written for the Arduino-Pico core (earlephilhower), with its
W5500 Ethernet support. MicroPython would also work, but the Arduino build is more robust for a box that has to run
for months.

- `GET /status` returns JSON: `{"v_terminal": 5.40, "i_out": 24.9, "v_crate": 5.21, "dcf": 0, "ot": 0, "lim": 0, "cc": 0,
  "uptime_s": ..., "fw": ...}`. A plain page at `/` shows the same numbers for a browser.
- The network uses DHCP at home. On the DAQ network it uses a static address, 192.168.10.223, netmask 255.255.255.0
  and no gateway. A flag at compile time chooses between the two.
- The calibration constants (the scale and offset of each channel) are set at the top of the file.
- A watchdog restarts the board if the network stack hangs.
- Flashing: hold BOOTSEL, plug in USB, and copy the `.uf2` file onto the drive that appears.

On the DAQ side, `delta_lv_monitor.py` reads `/status`, in the same way `weiner_ps_monitor.py` reads the PL512. In
`daq_control.py`, `check_delta_lv_status()` refuses to start a sub-run if DC fail, over-temperature, limit or
constant-current mode is set, or if the voltage or current is outside the window in the run config.

## 4. Isolation and the Ethernet cable

The board takes its power from CON E, so its ground is the supply's negative output, which is the FEUs' ground. The
Ethernet jack couples through transformers, so the network does not touch that ground. This keeps the DREAM LV line
free of a ground loop. Noise was the problem at n_TOF, so this matters.

Two things would break this isolation:
- **A shielded Ethernet cable.** The jack's metal shell may be tied to the board's ground. A shielded cable would then
  connect the LV ground to the switch's ground.
- **USB to a computer**, while the board is plugged into the supply.

**How to tell whether an Ethernet cable is unshielded:**
1. **Read the printing on the jacket.** "UTP" or "U/UTP" means unshielded. "FTP", "STP", "F/UTP", "U/FTP", "S/FTP" or
   "SFTP" mean shielded.
2. **Look at the plug.** An unshielded plug is clear plastic all the way round. A shielded plug has a metal shell around
   the plug body, and the shell contacts the metal of the jack.
3. **Use the category as a hint.** Cat5e and Cat6 patch cables are usually UTP. Cat6A and Cat7 are almost always
   shielded.
4. **Measure, if in doubt.** With a multimeter on continuity, touch the metal shells of the two plugs. A beep means the
   cable is shielded.

The order list includes a UTP cable (item 15), so this question does not come up.

## 5. Home build and test, without the supply

1. **Flash a test.** Solder the male headers onto the Pico board, if it came without them. Plug it into the laptop,
   flash the Ethernet test firmware and plug the board into the home router. The serial monitor shows the DHCP address.
2. **Build the power stage on the breadboard.** Wire the 12 V adapter → R-78E → VSYS, with the capacitors. Measure 5 V at
   VSYS before connecting the Pico. Then measure the current from the 12 V adapter with the Pico running. It must stay
   well under CON E's 0.2 A, so under about 120 mA, and we expect roughly 50-80 mA.
3. **Build a CON E simulator on the breadboard:**
   - The 12 V adapter stands in for pin 7. Its ground stands in for pins 1 and 8.
   - Two pots between 5 V (the second R-78E) and ground stand in for pins 10 and 2.
   - A third pot, or the 5 V through the 10 kΩ/10 kΩ divider, stands in for the crate voltage.
   - Four jumpers, each going either to ground or through 470 Ω to 5 V, stand in for the status pins 14, 12, 13 and 4.
4. **Flash the real firmware** and open `http://<address>/status`. Turn each pot and compare the JSON with the multimeter
   on the 0-5 V signal. Flip each jumper and check that its bit follows. Turn a pot to 5 V and check that the ADC pin
   stays at or below 3.3 V and the reading saturates cleanly.
5. **Solder the perfboard version.** Use the female headers for the Pico, put the regulator, resistors and dividers on the
   perfboard, and add the ribbon cable to the D-sub. Check with the multimeter that VSYS, 3V3 and GND are not shorted
   to each other before plugging the Pico in. Repeat step 4 through the D-sub.
6. **Run a soak test.** Leave it running overnight, with a small script reading `/status` every second.

## 6. Test at CEA, with the supply

1. With the output **off** and the crate disconnected, plug in the D-sub, then connect the UTP cable to a laptop
   through a switch, with no USB. Check that the board comes up.
2. Turn the output on at 5.4 V with no load. Compare `v_terminal` with the front panel and with the Keithley on the
   terminals, then adjust the scale constants.
3. Connect a load and compare `i_out` with the front panel. Lower the current limit below the load current to force
   CC mode. The `cc` and `dcf` bits should go to 1. Then restore the limit.
4. Take a pedestal run with the monitor plugged in and another with it unplugged. If the noise changes, try powering
   the monitor from a phone charger (also isolated) instead of pin 7.
5. Switch the firmware to the static address, plug the board into the DAQ switch, add `delta_lv_info` to the run
   config and enable the check before each sub-run.

## 7. Time estimate

- Ordering, then waiting a few days (Farnell or RS).
- Breadboard tests: about 2 hours.
- Soldering the perfboard: about 2 hours.
- The CEA test: about 1 hour, plus the noise check during a pedestal run.
