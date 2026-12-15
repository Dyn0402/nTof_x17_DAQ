# DREAM LV supply: Delta SM 15-100 monitoring over Ethernet (plan and order list, 2026-12-15)

## 1. What we have and what we want

The DREAM crate (4 FEUs and the TCM, about 25 A) runs on a Delta Elektronika SM 15-100. Dylan found it on
15 Dec 2026, and it works. At n_TOF we used a Delta SM 35-45 rented from the CERN pool, set to 5.4 V.

The SM 15-100 has no network interface. Delta's PSC-ETH card is not fitted, because CON G is a blank plate. However,
the 15-pin analog connector CON E gives the output voltage and current as 0-5 V signals, along with five status bits.
We read these with a small Ethernet I/O module on the DAQ switch, so the DAQ PC can check the supply before each sub-run,
in the same way the Wiener check worked on the cosmic bench. We only monitor. We do not program the voltage from the
computer, because a software fault could then put up to 15 V on the FEUs.

## 2. Sensing: what we do

The manual (SM1500, rev. May 2008, §3.28 and §4.8) says that remote sensing "is not recommended for normal use, because
it can easily give problems". It also warns that remote sensing makes the behaviour worse on a pulsating load. The DREAM
readout draws current in bursts, so its load is likely somewhat pulsating. At n_TOF we used local sensing and set
5.4 V at the terminals, so that the FEUs saw roughly 5 V after the cable drop. That setup gave the noise conditions we
know.

For this reason, we keep local sensing, with the links from + to S+ and from − to S− left on the sense block. We run a
separate thin twisted, shielded pair from the crate's LV input to the I/O module. That pair only measures the voltage at
the crate. It is not connected to S+ and S−, so it cannot change how the supply regulates. We then know the voltage the
FEUs actually get, and its drop under load, without any risk to the regulation.

If we later want true remote sensing, we use the same pair on S+ and S− instead, without the links. Remote sensing can
compensate at most 2 V per lead. The over-voltage limit and the voltage-limit setting read the output terminals, so they
must be raised by the drop in the leads. With remote sensing, the front display and the voltage monitor output on CON E
read the voltage at the load.

## 3. Wiring

The I/O module is an Advantech ADAM-6017. It has 8 differential analog inputs, 2 digital outputs and Modbus TCP over
Ethernet. Its inputs are isolated, which keeps the supply's negative output (the ground of the CON E signals) off the
network and the PC ground.

| ADAM-6017 input | Source | Scale |
|---|---|---|
| AI0 | CON E pin 10 (voltage monitor) vs pin 1 | 0-5 V = 0-15 V, so 5.4 V reads 1.80 V |
| AI1 | CON E pin 2 (current monitor) vs pin 1 | 0-5 V = 0-100 A, so 25 A reads 1.25 V |
| AI2 | Crate LV input, + vs − (separate twisted pair) | about 5 V direct (range ±10 V) |
| AI3 | CON E pin 14, DC fail, vs pin 8 | 5 V = output more than 5 % off its setting |
| AI4 | CON E pin 12, over-temperature, vs pin 8 | 5 V = fault |
| AI5 | CON E pin 13, limit reached, vs pin 8 | 5 V = fault |
| AI6 | CON E pin 4, constant-current mode, vs pin 8 | 5 V = fault, since the crate must never be current limited |
| AI7 | CON E pin 15, AC fail, vs pin 8 | 5 V = fault |

We read the status bits on analog inputs. This uses the 8 inputs exactly, and it needs no second module.

The remote shutdown is optional and left for later. A relay contact between CON E pin 9 (5.1 V reference) and pin 5
(remote shutdown) turns the output off. A small relay driven by the ADAM's DO0 would make this possible from the DAQ.

On the network, the module goes on the DAQ switch with a static address. We suggest 192.168.10.223, next to the
Wiener's 192.168.10.222. Nothing in this repo uses .223, but check the switch before assigning it. The ADAM
runs at 10/100 Mbit, which the 2.5 GbE switch accepts.

## 4. Order list

The prices are rough, typical catalogue prices and have not been checked. Check them at the shop when ordering.

| # | Item | Qty | Note | ~Price |
|---|---|---|---|---|
| 1 | Phoenix Contact plug MC 1,5/2-ST-3,81 (1803578), for the CON A interlock link | 4 | Measure the pin spacing first. If it is 3.5 mm, order MC 1,5/2-ST-3,5 (1840366) instead | €2 each |
| 2 | Advantech ADAM-6017-D (8 AI, 2 DO, Modbus TCP, isolated) | 1 (+1 spare for LNL?) | | €300-400 |
| 3 | 24 V DC supply for the ADAM (10-30 V input, about 2 W), DIN-rail or plug-in, e.g. Mean Well HDR-15-24 | 1 | | €15-25 |
| 4 | DIN rail, about 20 cm, or a small DIN enclosure | 1 | | €10-30 |
| 5 | D-sub 15 male solder connector plus a metal hood with screws, for CON E | 2 | One spare | €5 each |
| 6 | Shielded multicore cable, e.g. LiYCY 10 × 0.25 mm² | 3 m | CON E to the ADAM | €10 |
| 7 | Shielded twisted pair, e.g. LiYCY-TP 2 × 2 × 0.25 mm² | 5 m | For the voltage at the crate (and for remote sensing later) | €10 |
| 8 | Ring lugs or fork terminals for the crate's LV input and the sense block, small (M3/M4) | 10 | | €5 |
| 9 | Cat6 patch cable, 2 m | 1 | To the DAQ switch | €5 |
| 10 | Optional: 24 V relay module for the remote shutdown | 1 | Later | €10 |

The total, without the optional relay and the spare ADAM, is roughly €400-500.

## 5. Software (to write when the module arrives)

- `delta_lv_monitor.py` reads the 8 inputs with `pymodbus` and converts them to V, A and status bits. It follows the
  same structure as `weiner_ps_monitor.py`.
- In `daq_control.py`, a `check_delta_lv_status()` function is called before each sub-run. It compares the voltage and
  current with a `delta_lv_info` block in the run config and refuses to start on DC fail, over-temperature, limit or
  constant-current mode.
- Optionally, the same reading goes on a watcher and the Flask overview page, so that the current is logged over time.

## 6. Cheap version, under €20 (Dylan, 15 Dec 2026: the ADAM is too expensive)

Dylan set a limit of €20, so the ADAM-6017 is out. The cheap version uses an ESP32 board with Ethernet, the WT32-ETH01,
together with an ADS1115 16-bit ADC module. The board serves a small JSON web page, and the DAQ reads it over HTTP in
the same way `weiner_ps_monitor.py` read the PL512's web page.

- The board is powered from CON E pin 7. Pin 7 gives +12 V and can supply at most 0.2 A. A small buck converter brings
  it down to 5 V, and the board then draws roughly 50-60 mA at 12 V. Because the board takes its power from the supply
  itself, its ground is the supply's negative output, and nothing else. The Ethernet port is transformer-isolated, so
  the board does not connect the LV line to the PC or network ground. For the same reason, we do not power the board
  from USB while the supply is running.
- The ADS1115 reads the voltage monitor (pin 10) and the current monitor (pin 2), both against pin 1. A third ADS1115
  input reads the voltage at the crate through a 2:1 divider, against the supply's negative output. This reading
  therefore includes the drop in the negative lead.
- The status bits go to the ESP32 GPIOs through dividers: DC fail (pin 14), over-temperature (pin 12), limit (pin 13)
  and constant-current mode (pin 4). The dividers are 1 kΩ and 2 kΩ, which bring the 5 V logic to the 3.3 V of the
  GPIOs.
- It uses the network address 192.168.10.223 on the DAQ switch.

| Item | Qty | ~€ |
|---|---|---|
| Phoenix MC 1,5/2-ST-3,81 plug (CON A link) | 1-2 | 2-4 |
| WT32-ETH01 (ESP32 + LAN8720 Ethernet) | 1 | 6-10 |
| ADS1115 module | 1 | 2-4 |
| MP1584 (or similar) 12 → 5 V buck module | 1 | 1 |
| D-sub 15 male + hood | 1 | 2-3 |
| Resistors, wire, Cat6 cable: from the lab | - | 0 |

The total is about €13-20, roughly half of it from AliExpress, or a bit more from a European shop. A USB-serial adapter
is needed once, to flash the board, and the lab probably has one.

### 6.1 What the cheap version measures

| Quantity | Source | At our operating point | ADS1115 resolution (±4.096 V range) |
|---|---|---|---|
| Voltage at the supply terminals | CON E pin 10, 0-5 V = 0-15 V | 5.4 V reads 1.80 V | about 0.4 mV of output voltage |
| Total current drawn by the crate | CON E pin 2, 0-5 V = 0-100 A | 25 A reads 1.25 V | about 2.5 mA |
| Voltage at the crate | Crate LV input through a 2:1 divider | about 5.2 V reads about 2.6 V | about 0.25 mV |
| Status bits: DC fail, over-temperature, limit, constant-current mode | CON E pins 14, 12, 13, 4 | all 0 | on/off |

The resolution is much finer than the accuracy. The accuracy is set by the calibration of the supply's own monitor
outputs and by the resistors in the dividers. We expect it to be roughly 0.1-0.5 % of full scale (to check in the
manual). This is enough to see a drift or a jump. To know the absolute value, we calibrate once against the Keithley.
The terminal voltage minus the crate voltage gives the drop in the cables, so we can follow the cable drop as the
current changes.

The monitor reads only the total current. It cannot tell which FEU draws what.

Input protection: the ADS1115 runs at 3.3 V, so an input must stay below about 3.6 V. In a fault the monitors can reach
5 V. For this reason, each ADS1115 input gets a series resistor of about 10 kΩ, which limits the current into the
chip's clamp diodes.
