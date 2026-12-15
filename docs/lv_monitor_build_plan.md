# Build plan: the cheap Ethernet monitor for the Delta SM 15-100 (DREAM LV), 2026-12-15

This note is the plan for building, at home, a small monitor for the DREAM low-voltage supply. It covers what to order,
how to build the monitor, and how to test it at home without the supply. The final test is with the supply at CEA. The
design and the reasons for it are in `docs/lv_delta_sm15100_monitoring.md` §6. In short, an ESP32 board with Ethernet
(WT32-ETH01) and a 16-bit ADC (ADS1115) read the analog connector CON E on the back of the supply. The board then
serves the voltage, the current and the status bits as a JSON page on the DAQ network.

Check the pin numbers below against the board's silkscreen and the module's datasheet before soldering. The GPIO choice
follows the usual WT32-ETH01 pinout, but board revisions differ.

## 1. Order list

All of these are small parts, so ordering them costs less than using up the stock at home. The prices are rough
AliExpress prices. Amazon or a European shop costs roughly 1.5 to 2 times more, but delivers in days instead of 1 to 3
weeks. CEA's purchasing (RS, Farnell) does not stock the WT32-ETH01, so this is a personal order delivered to CEA.

### 1.1 Needed (about €20)

| # | Part | Qty | Why | ~€ |
|---|---|---|---|---|
| 1 | WT32-ETH01 (ESP32 + LAN8720 Ethernet, with an RJ45 that has magnetics) | 1 | The computer of the monitor | 7-10 |
| 2 | ADS1115 16-bit ADC module (the blue breakout, I²C) | 1 | Reads the voltage and current monitors | 2-3 |
| 3 | USB-serial adapter with a 3.3 V level, CP2102 or CH340 (with a 3.3/5 V jumper) | 1 | The WT32-ETH01 has no USB, so it is flashed through this | 2 |
| 4 | MP1584 buck module (12 V → 5 V, adjustable) | 2 | Powers the board from the supply's +12 V; one is a spare | 1 |
| 5 | D-sub 15 male, solder cups, with a plastic or metal hood | 2 | Plugs into CON E; one is a spare | 2 |
| 6 | Phoenix MC 1,5/2-ST-3,81 plug (or 3,5, after measuring the pitch) | 2 | The CON A interlock link, replacing the shoved-in wire | 2 |
| 7 | Perfboard about 5 × 7 cm + a strip of 2.54 mm female headers (2 × 1×20) | 1 | The board and the ADC plug in, so they can be swapped | 1-2 |
| 8 | Metal-film resistor assortment, 1 % (or only: 10 kΩ × 10, 1 kΩ × 5, 2 kΩ × 5, 470 Ω × 5) | 1 | Input protection, dividers, test signals | 1-2 |

### 1.2 Useful if not already at home (about €5-8)

| # | Part | Why | ~€ |
|---|---|---|---|
| 9 | Dupont jumper wires (F-F and M-F, 20 of each) + a small breadboard | Flashing and the home test bench | 2-3 |
| 10 | 2 × 10 kΩ potentiometers (trimmer or panel) | Simulate the voltage and current monitors at home | 1 |
| 11 | Small ABS project box, about 80 × 50 × 25 mm | Holds the board near the supply | 1-2 |
| 12 | Heat-shrink assortment | Insulation on the D-sub cups and the cable | 1-2 |
| 13 | About 1 m of 10-core ribbon cable or thin multicore | CON E to the box (shielding is not needed over 0.5-1 m) | 1 |

### 1.3 From home or the lab, no need to order

- A soldering iron, solder and a multimeter. The multimeter is needed to set the buck converter to 5 V **before**
  the board is connected, and to check the readings.
- A 12 V DC adapter, 0.5 A or more, such as an old router or hard-disk adapter. It stands in for CON E pin 7 at home.
  If there is none, power the board from 5 V USB, which tests everything except the buck converter.
- An **unshielded** Ethernet cable (UTP). The reason is given in §4.
- A thin twisted pair for the crate voltage. Two wires twisted by hand are enough.

## 2. Wiring

### 2.1 Signals from CON E

The pin numbers come from the SM1500 manual (rev. May 2008), Fig. 3-5:

| CON E pin | Signal | Goes to | Through |
|---|---|---|---|
| 7 | +12 V out (max 0.2 A, fuse F27_3) | Buck converter IN+ | - |
| 8 | Ground: return of +12 V and of the status outputs | Buck IN−, board GND | - |
| 1 | Ground: return of the monitor outputs | ADS1115 AIN3 (measurement reference) | - |
| 10 | Voltage monitor, 0-5 V = 0-15 V | ADS1115 AIN0 | 10 kΩ in series |
| 2 | Current monitor, 0-5 V = 0-100 A | ADS1115 AIN1 | 10 kΩ in series |
| 14 | DC fail (5 V / 500 Ω logic) | GPIO35 | Divider 1 kΩ (top) / 2 kΩ (to GND) |
| 12 | Over-temperature | GPIO36 | Same divider |
| 13 | Limit reached | GPIO39 | Same divider |
| 4 | Constant-current mode | GPIO4 | Same divider |
| crate + / crate − | Voltage at the crate's LV input | ADS1115 AIN2 | Divider 10 kΩ / 10 kΩ, from crate + to crate − |

### 2.2 Why it is wired this way

- **The measurements are differential, against pin 1.** The ADS1115 measures AIN0, AIN1 and AIN2 against AIN3, which
  is connected to pin 1. The board's supply current returns through pin 8, so that current does not flow in the
  reference wire of the monitors and does not shift the readings. The ADS1115 supports these input pairs directly
  (AIN0−AIN3, AIN1−AIN3 and AIN2−AIN3).
- **Every analog input has a series resistor.** The ADS1115 runs at 3.3 V, so its inputs must stay below about 3.6 V.
  In a fault, the monitors can reach 5 V. A 10 kΩ resistor in series limits the current into the chip's clamp diodes to
  well under 1 mA. The ADS1115's input impedance is in the MΩ range, so the 10 kΩ resistor changes the reading by less
  than 0.1 %. This is calibrated away in any case.
- **The status dividers bring 5 V down to about 2.9 V.** A status output is 5 V behind 500 Ω. With the 1 kΩ / 2 kΩ
  divider, a high output gives 5 × 2 / (0.5 + 1 + 2) ≈ 2.9 V. That is a clear logic 1 for the ESP32 and stays below
  3.3 V. GPIO 35, 36 and 39 are input-only pins without pull-ups, which is fine here, because the supply drives these
  lines actively.
- **We avoid the strapping and Ethernet pins.** GPIO 0, 2, 12 and 15 are strapping pins. GPIO 0, 16, 18, 19, 21, 22,
  23, 25, 26 and 27 are used by the Ethernet. We leave all of these free.
- **The crate voltage reads about 2.6 V at the ADC.** The 2:1 divider sits across the crate's input. Its midpoint is
  measured against the supply's negative terminal, so the reading is half the crate voltage, plus the small drop in the
  negative lead (tens of mV). This is accurate enough to watch the drop in the cables.

### 2.3 Board connections

| From | To |
|---|---|
| Buck OUT+ (set to 5.0 V first!) | WT32-ETH01 5V pin |
| Buck OUT− | WT32-ETH01 GND |
| WT32-ETH01 3V3 | ADS1115 VDD |
| WT32-ETH01 GND | ADS1115 GND, and CON E pin 8 |
| WT32-ETH01 IO32 | ADS1115 SCL |
| WT32-ETH01 IO33 | ADS1115 SDA |
| ADS1115 ADDR | GND (I²C address 0x48) |

The ADS1115 module already has pull-up resistors on its I²C lines.

### 2.4 Flashing connections (only during programming, with nothing connected to CON E)

| USB-serial adapter (set to 3.3 V) | WT32-ETH01 |
|---|---|
| TX | RX0 |
| RX | TX0 |
| GND | GND |
| 5V | 5V |
| - | IO0 to GND while it powers up, to enter flash mode. Then remove the link and power-cycle. |

## 3. Firmware

Claude writes the firmware before the parts arrive, so the build can be tested as soon as it is soldered. It uses the
Arduino-ESP32 core, with `ETH.h` configured for the WT32-ETH01 (LAN8720, PHY address 1, power pin 16, MDC 23, MDIO 18,
clock in on GPIO0) and the `Adafruit_ADS1X15` library.

- `GET /status` returns JSON: `{"v_terminal": 5.402, "i_out": 24.87, "v_crate": 5.21, "dcf": 0, "ot": 0, "lim": 0, "cc": 0,
  "uptime_s": ..., "fw": ...}`. A plain page at `/` shows the same numbers for a browser.
- Each reading is the average of a few ADC samples (the ADS1115 at 128 samples/s, about 0.1 s per channel). This is fast
  enough for a check before each sub-run and for a log at 1 Hz.
- The network uses DHCP at home. On the DAQ network it uses a static address, 192.168.10.223, gateway none, netmask
  255.255.255.0. A compile-time flag chooses between the two, so no change in the code is needed.
- The calibration constants (the scale and offset of each channel) are set at the top of the file. They are fitted
  once against the supply's front panel and the Keithley.

On the DAQ side, `delta_lv_monitor.py` reads `/status`, in the same way `weiner_ps_monitor.py` reads the PL512. In
`daq_control.py`, `check_delta_lv_status()` refuses to start a sub-run if any of DC fail, over-temperature, limit or
constant-current mode is set, or if the voltage or current is outside the window in the run config.

## 4. Isolation: the one rule

The board takes its power from CON E. Its ground is therefore the supply's negative output, which is the FEUs' ground.
The Ethernet port couples through transformers (the magnetics in the RJ45), so the network does not touch that ground.
This is how we avoid a ground loop on the DREAM LV line, which matters since noise was the problem at n_TOF.

Two things would break this isolation:
- **A shielded cable.** On cheap boards the RJ45 shield is often tied to GND. A shielded (STP/FTP) cable would then
  connect the LV ground to the switch's ground. Use an unshielded (UTP) cable.
- **USB.** Do not leave the USB-serial adapter connected while the board is plugged into the supply. USB would connect
  the LV ground to the laptop's ground.

If the supply's +12 V turns out to be a problem (§6, step 4), a phone charger is the fallback. A phone charger is also
isolated.

## 5. Home build and test, without the supply

1. **Set the buck converter, with nothing connected to its output.** Connect the 12 V adapter to IN and turn the trimmer
   until OUT reads 5.0 V on the multimeter. Many MP1584 modules arrive set to a higher voltage, and that would destroy
   the board.
2. **Flash a blink or Ethernet test sketch** through the USB-serial adapter (§2.4). Plug the board into the home router
   and check that it gets a DHCP address. The router's page or the serial log shows the address.
3. **Solder the perfboard.** Use female headers for the WT32-ETH01 and the ADS1115, put the resistors and dividers on
   the board, and use a ribbon cable to the D-sub. Before plugging the modules in, check with the multimeter that 5V,
   3V3 and GND are not shorted to each other.
4. **Build a CON E simulator on the breadboard.** It needs the 12 V adapter and a few parts:
   - Pin 7 → the adapter's +12 V, and pins 1 and 8 → the adapter's ground.
   - Pins 10 and 2: each gets a 10 kΩ potentiometer between a 5 V source and ground, with the wiper on the pin. The
     second buck module set to 5 V makes a good 5 V source. These two pots stand in for the voltage and current monitors.
   - Pins 14, 12, 13 and 4: each gets a jumper that connects the pin either to ground or, through 470 Ω, to 5 V. These
     stand in for the status outputs.
   - The crate voltage: a 5 V point (from the 5 V source) across the 10 kΩ/10 kΩ divider.
5. **Flash the real firmware** and open `http://<address>/status` from the home computer. Then check each part:
   - Turn each pot and compare the JSON with the multimeter on the pin (the 0-5 V signal before the 10 kΩ).
   - Flip each status jumper and check that its bit follows.
   - Turn a pot fully to 5 V and check that the ADS1115 input stays below 3.6 V and the reading saturates cleanly. This
     tests the input protection.
6. **Measure the current from the 12 V adapter** with the multimeter in series. It must stay well under CON E's 0.2 A,
   which means under about 120 mA. Expect roughly 60-100 mA. If it is higher, power the board from a phone charger
   instead of pin 7.
7. **Run a soak test.** Leave it running overnight with a small script that reads `/status` every second, to check that
   it does not hang or drop off the network.

## 6. Test at CEA, with the supply

1. Do this with the supply's output **off** and the crate disconnected. Plug in the D-sub. RSD and the CON A link do
   not change, since the monitor does not use pin 5. Check that the board comes up on a laptop through a switch.
2. Turn the output on with no load at 5.4 V. Compare `v_terminal` with the front panel, and with the Keithley on the
   output terminals. Then adjust the scale constants.
3. Connect a load, the crate or a power resistor. Compare `i_out` with the front panel. Run a quick check of the status
   bits: turning the current limit below the load current puts the supply into CC mode, and `cc` and `dcf` should then
   go to 1.
4. With the crate running, check that the pedestal noise does not change when the monitor is plugged in, compared with
   unplugged. If it does change, try powering the monitor from a phone charger instead of pin 7.
5. Move the board to the static address and plug it into the DAQ switch. Then add `delta_lv_info` to the run config and
   enable the check before each sub-run.

## 7. Time estimate

- Ordering, then waiting 1 to 3 weeks (AliExpress).
- Soldering: about 2 hours.
- Flashing and the home test: about 2 hours.
- The CEA test: about 1 hour, plus the noise check during a pedestal run.
