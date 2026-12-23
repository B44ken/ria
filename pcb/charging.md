# Rev1 charging circuit

**Current revision remains in progress:** The USB-PD input now uses one controlled PMOS; the extra reverse blocker PD-Q1 is removed. Fresh Economic totals are **US$180.81 for two assembled plus three bare PCBs**, or **US$261.57 for five assembled**, before shipping/tax. The board has 182 front assembly parts and 61 supplier identities. ERC/parity are clear; 126 opens and 13 retained dangling tracks remain, including the inherited USB input power-feed open. See the [current implementation and checks](../build/charge-review/cost-down-18/review.md).

**Current cost reduction / 2026-11-08: routing in progress.** The 60 x 65 mm board now has four DRV8323H / WSD4084DN33 external-FET motor stages, eight 0805 / 2 mOhm shunts and 182 front assembly parts. Fresh ERC and schematic parity pass; 126 PCB connections and13 retained dangling power tracks remain. Earlier fully routed, enclosure and paste-check results are historical. See the [current implementation and verification](../build/charge-review/cost-down-18/review.md). Current review-source price calculations are verified; manufacturing release is unfinished.

BQ25792 charging, BQ76922 protection/balancing, HUSB238 PD, TPS54202 logic buck, AP63205 servo buck, MX74700T motor isolation and TPS3700 cutoff remain; the detector now uses the cheaper TPS3700DSER WSON package. The current review-only Economic calculation is US$180.81 for two assembled plus three bare PCBs, or US$261.57 for five assembled, excluding shipping and tax. The earlier modeled FET/USB clash is resolved by correcting the connector model datum; physical fit and powered qualification remain open. It uses current review-only Gerbers/BOM/CPL and matches all 182 assembly parts; unfinished routing prevents fabrication release.

The 1.25 A autonomous PD request, 4S / 750 kHz charger with 2.2 uH inductor, 18.58 V nominal motor-rail detection, 0.439 A startup input ceiling and nominal 1.47-58.06 C TS window remain. Firmware must preserve PWM_FREQ=1 (REG0x13 bit5), follow the actual PD contract and cap input at 3 A. The IMU now uses Tokmas ICM-42688-P(TOKMAS), with MSDA/MCLK to VDDIO and pin7 to GND. Firmware needs the Tokmas register map (CHIP_ID0x1F=0xA1),not TDK initialization. With SDO high, the primary-interface chapter documents seven-bit address 0x37; actual device address/ID and powered driver integration remain unverified.

BMS-C9 remains 10 uF / 6.3 V / X5R / 0402 (C15525) for REG18. BMS-C7's old parallel BAT bypass remains removed, and the original 470 nF CP1 capacitor remains. BMS-C6's BAT reservoir and BMS-C11's motor-bus snubber now use 2.2 uF / 50 V / X5R / 0805 C377773 parts. Their nominal values are unchanged; effective biased capacitance, 85 C temperature class and BAT holdup during a short require powered review. The two BMS protection FETs and motor-isolation FET now use APG024N04G; their static component-envelope fit passes after the USB model correction; switching qualification remains open. Balancing input resistors remain 20 Ohm and now use 1/3 W / 0805 parts; bleed rate was not reduced.

The four VCP-to-VM pump reservoirs now reuse the existing Basic C52923 / CL05A105KA5NQNC 1 uF / 25 V / X5R / 0402 part. TI specifies nominal 1 uF / 25 V / X5R or X7R for this position; the former C28323 SKU was actually 50 V despite the older schematic's 25 V design-minimum label. The smaller parts permit closer VM bypass placement on stages 1/2. Their biased capacitance and powered gate-drive behavior remain unmeasured. Stage 1's six gates and stages 1/2's four source-current links plus four positive sense taps are now connected. Power phases, source feedback and other routing remain incomplete.

MPOWER-U1 now uses pin-compatible Wuxi Maxinmicro MX74700T / C22468156. Its manufacturer V12 pinout matches the existing SOT23-6; the new supplier placement offset is -90 degrees. The catalogue price changed from $2.3486 to $0.5463. Five remaining 100 nF / 50 V bypasses now reuse C307331 / CL05B104KB54PNC 0402 X7R, removing C14663 and reducing the board to64 LCSC identities at that stage. The combined material delta is about $1.83 per board, not an updated PCBA quote. New controller idle draw and reverse-turn-off timing differ and require powered validation.

All16 additional bypass/ground and all12 configuration/VREF checks pass. Seventeen of24 motor gates and four of12 high-side source feedback links connect. ENABLE now follows MOTOR_REQUEST, while all twelve INLs follow the separate hardware cutoff MOTOR_ENABLE. TPS3700 OUTA and allfour driver fault branches now connect to the ESP through MOTOR_FAULT; all7/7 fault pads connect physically. See the [current motor-power review](../build/charge-review/cost-down-10/motor-power-review.md).

## Board mounting

The board is 60 × 65 mm, with 1 mm outer corner radii and all assembly parts on the front. The antenna notch is retained. Four 3.1 mm non-plated M3 holes use a 54.2 × 57.45 mm rectangular pattern. Their KiCad centers are (72.9, 76.55), (127.1, 76.55), (72.9, 134), and (127.1, 134) mm. Each reserves a 5.5 mm screw-head diameter with 0.25 mm assembly clearance and clears copper to 6.1 mm diameter.

`models/head.py` reads these mounting positions from the PCB for four printed supports and M3 × 8 pan-head screws. The guide rails have screw-head reliefs. CAD checks show zero board/head-bottom overlap, zero board outside the head cavity, and zero interference between all four screw heads and the head bottom. The support plate remains one connected solid. See [`mounting-fit.json`](../build/charge-review/mounting-fit.json); a printed fit check is still required.

The current placement uses repeated external-FET stages with local support parts. Their four child schematics are referenced from the existing root. Current gain is nominally 0.040 V/A at a VREF/2 zero; firmware current scaling and polarity must be recalibrated. Board outline, mounts and motor-header positions match the preceding backup. Fresh enclosure checks are documented in pass 18; preceding new-via checks are documented in pass 16; powered validation remains unfinished. Older placement/routing artifacts are superseded by the [tenth-pass review](../build/charge-review/cost-down-10/review.md).

## Power connections

`CELL_POS` and `CELL_NEG` are the raw XT60 battery terminals. Two APG024N04G high-side protection MOSFETs share drains; BQ76922 controls charging and discharging separately. Their protected output is `BAT`. A 1 mR, 2 W Kelvin-sensed resistor separates battery negative from system `GND`.

All four DRV8323H / WSD4084DN33 motor stages use `MOTOR_VBAT`, supplied from `BAT` through an MX74700T-controlled APG024N04G ideal diode. This bypasses the charger's internal battery-to-system switch and blocks motor regeneration from reaching its 20 V absolute-maximum battery pins. BQ25792 connects to `BAT` and supplies `SYS`. TPS54202 and AP63205 synchronous converters take `SYS` and supply 3.3 V logic and 5 V servos respectively. The logic buck uses10µH,44µF nominal output and10kΩ/2.2kΩ/470pF feedback; its2A IC rating still requires board load/thermal qualification. The old battery/USB Schottky OR and pack-voltage divider are removed.

A TPS3700 monitors MOTOR_VBAT using100k/2.2k feedback for18.58V nominal detection. OUTB directly pulls MOTOR_ENABLE low, forcing all twelve DRV8323 INLs low while ENABLE remains driven by MOTOR_REQUEST. INA+ monitors MOTOR_ENABLE and OUTA reports low enable through the existing MOTOR_FAULT net. A1.1k/0603/100mW C22764 resistor separates REQUEST from ENABLE; a4.7k C23162 reset pull-down sits on REQUEST. Native continuity proves8/8 REQUEST,15/15 ENABLE and7/7 FAULT pads connected. Firmware and powered cutoff/timing qualification remain unfinished.

The preceding substitution changes allfour MOTORn-C5 bulk capacitors from22uF35V TDK C342620 to10uF50V Samsung C13585 Basic, reusing the charger-bank SKU. This saves$0.9348 per board in recorded catalogue material and removes one Extended identity, bringing the board to63 identities. Typical capacitance at16.8V falls fromabout3–4uF to2.20uF per motor; the ripple/hold-up tradeoff is accepted, with powered qualification pending. Copper, pads and placement are unchanged.

The SMCJ18A specified maximum clamp is29.2V at its rated pulse conditions. The motor FETs are40V, drivers60V and bulk capacitors35V; these ratings do not establish actual braking-energy capability. Motor bulk capacitors now use10uF/50V/X5R C13585, with about2.20uF typical biased capacitance at16.8V. The TVS is not sized as a continuous braking load.

The battery is not a spontaneous overvoltage source. The current ideal diode blocks regeneration into the pack, so motor-rail voltage can rise separately. Removing that isolation is being considered with the comparator, while retaining a defined energy path when the pack is full or BMS opens. No replacement bidirectional architecture is implemented.

HUSB238 autonomously requests up to20 V /1.25 A through the existing USB connector, withISET grounded. Firmware can select a higher-power source PDO overI²C; input current must follow the verified contract and remain capped at3 A. One AONR21357 input PMOS provides controlled turn-on. The second reverse blocker is removed; input-capacitor charge can return toward USB through its body diode on disconnect. Charger OTG must remain disabled. The connector-to-switch power feed remains unrouted. The charger can boost a lower USB voltage to charge the full 4S pack. It does not charge cells individually. Two independent 10 kR / B3435 thermistors connect through BMS-J2 and must both contact the battery.

The charger retains its VBUS/PMID/SYS/BAT bank topology. The latest cost pass changes CHG-C5/C6 and CHG-C12/C13/C14 to2.2 µF50 V X7R C50254 Basic, already used at PD-C3, saving$0.3335 per board without adding parts or identities. VBUS now uses two2.2 µF parts. SYS uses two retained10 µF parts nearest the IC and three2.2 µF parts; PMID and BAT remain10 µF. Current Samsung bias curves with10percent initial tolerance,15percent temperature and5percent aging allowances estimate VBUS>=2.056 µF through24 V and SYS>=6.147 µF through19.4 V, against TI minima2/6 µF. These are engineering estimates; powered ripple, stability and load steps remain unverified. See the [current bank comparison](../build/charge-review/cost-down-10/charger-bank-cost-comparison.json).

The charger retains its VBUS/PMID/SYS/BAT capacitor banks. The third cost pass selected cheaper X5R parts with reduced biased capacitance; higher ripple is accepted, while powered stability/startup validation remains open. The earlier [capacitor review](../build/charge-review/capacitor-review.md) predates those substitutions and does not qualify the current banks. The charger is strapped for 4S, 16.8 V, 1 A and750 kHz with a27 kR PROG resistor and2.2 µH inductor. Its inductor and capacitor banks follow TI's application circuit, with 50 V power ceramics. Input and battery RC snubbers are included. The external USB data-line ESD suppressor is removed. The USB data path and its series resistors remain, with reduced resistance to static discharge.

## Reset and control

| Function | ESP32 pin | Reset behavior |
|---|---|---|
| Charge permission | GPIO1 | Off through CHG-R9 |
| Motor request | GPIO47, existing assignment | 4.7k pull-down on REQUEST;1.1k series resistor to hardware INL cutoff |
| Servo supply enable | GPIO12 | Off through SERVO-R4 |
| Main I2C SDA / SCL | GPIO10 / GPIO11 | Existing pull-ups |
| PD I2C SDA / SCL | GPIO48 / GPIO42 | 5.1 kR pull-ups |

CHG-Q1 pulls the charger's active-low CE input low only when charge permission is high. CHG-Q2 forces that permission node low whenever the ESP32 requests motor operation, including when hardware has suppressed motor enable. CE is pulled up to the charger's REGN rail, so USB insertion cannot start charging before the ESP32 has configured and checked the pack. The servo converter stays off during USB startup.

BQ76922 and HUSB238 both use 7-bit address `0x08`. They are on separate hardware I2C buses. BQ25792 (`0x6B`) and the IMU share the main bus with the battery monitor. **IMU address correction, 2026-11-09:** the exact Tokmas PDF, section 8.2.3 (PDF page 25), explicitly specifies `0b0110111` = **seven-bit `0x37` with SDO high** (`0x36` with SDO low). The previous `0x69` intent is not the address documented for this part. First read CHIP_ID `0x1F` at `0x37` and require `0xA1` before device-specific configuration. The same PDF's `0xFF` default-address table is inconsistent, so first-article address/ID confirmation remains required; do not silently fall back to a TDK driver. See the [source-bound correction and limits](../build/charge-review/independent-imu-contract-20261109/README.md). Start bus bring-up at 100 kHz. There is no address-programming dependency between the two `0x08` devices.

Preset all PWM low before raising MOTOR_REQUEST. Allow at least1ms to wake, then require MOTOR_FAULT to release before applying PWM. FAULT is expected low while asleep/waking: do not wait for release before raising REQUEST. Latch REQUEST low on a running fault; do not automatically restart. Fault-latch firmware and powered sequencing tests remain unfinished.

## Balance and temperature harnesses

| BMS-J1 pin | Battery connection | Monitor channel |
|---|---|---|
| 1 | Unused; negative reference comes through XT60 | VC0 references CELL_NEG through 20 R |
| 2 | Cell 1 positive | VC1 |
| 3 | Cell 2 positive | VC2 |
| 4 | Cell 3 positive | VC3A / VC3B |
| 5 | Cell 4 positive | VC5 |

VC4A/VC4B are shorted to VC3A/VC3B: the unused channel is channel 4, while channels 1, 2, 3 and 5 measure the four cells. The required Vcell Mode mask is `0x0017`. Each used cell input has a 20 R / 1/3 W / 0805 series resistor and differential filtering. Balancing uses the monitor's internal switches; start with one cell at a time.

The balance connector's top tap is **not** tied directly to the main positive power connection. Its bottom pin is unused so that a disconnected XT60 return cannot route motor current through the thin balance ground lead. Both main battery contacts must be connected for operation.

BMS-J2 carries four independent NTC wires: pin 1 CHG_TS, pin 2 system GND, pin 3 BMS_TS, pin 4 CELL_NEG. Do not join the two return wires in the harness; that would bypass the current shunt.

## Configuration still to implement

The schematic does not implement the firmware or program the monitor's nonvolatile configuration. On first bring-up, USB must supply the ESP32 while the factory-default monitor FETs are off. Configure and read back the four-cell mapping, current calibration, independent voltage/current/temperature protections, thermistor settings, autonomous FET control, and balancing before asserting charge permission.

Use 16.8 V / 1 A as the starting charger setting, with termination and safety timers enabled. Confirm the actual pack's charge-current rating. Select input current from the negotiated USB contract and leave the converter's input-voltage/current regulation active. The ILIM divider supplies a low startup limit; firmware must explicitly configure the register limit and external-limit setting before requesting more power. Preserve750 kHz with `PWM_FREQ=1` (REG0x13 bit5), matching the2.2 µH inductor. Disable backup mode (the PMID bank does not meet its70 µF effective requirement), D+/D- charger detection and OTG; the USB data pair belongs to the ESP32.

For balancing, reduce or pause charge current when the highest cell reaches its charge limit; a small passive bleed cannot correct a large imbalance against 1 A. Set temperature protections for the actual pack and calibrate the two thermistors. Motor overcurrent limits must come from measured total load, trace capacity and MOSFET temperatures.

Battery-only cold startup requires a validated configuration stored in the BQ76922. Until that manufacturing step exists, reconnecting a battery requires USB-assisted configuration. OTP programming requires a controlled fixture and the BAT voltage specified by TI; it is not a routine write on a fully charged 4S pack. No OTP programming has been performed.

## Remaining electrical and mechanical work

The motor isolation and cutoff are captured on `ria-motor-power.kicad_sch`. Verify the cutoff delay, residual inductive energy, TVS temperature and both motor/charger rail peaks on the bench, including a full pack and a protection-FET opening event. Firmware must stop the command after an overvoltage cutoff; do not repeatedly restart into a braking fault.

PCB routing is in progress after the motor-stage replacement. The accepted shared-battery peak target is 12 A. All 224 protected inner power segments, including both segments at least 3 mm wide, match the prior source geometrically; that does not prove current connectivity or ampacity. Reconnect the13 retained dangling power tracks and complete the new stages before repeating power, enclosure and paste/via reviews. The balance connector still needs the real thin lead length and exit point checked; the model's 70 mm dimension is for the thick power wires.

Assembly remains on the front side. The authorized outline is now 60 × 65 mm with 1 mm outer corner radii and four 3.1 mm mounting holes.

Bench validation must exercise USB data programming, 5 V and PD input, startup with protection FETs off, charge-enable/motor interlock, every cell/temperature fault, current-sense polarity and calibration, balancing, USB removal, motor peaks/braking, and hot-plug transients. None of these hardware tests has been performed.

The selected new subsystem parts total approximately **US$21.58** at the catalog line prices recorded in the review folder. That includes the replacement USB ESD part, protection/input MOSFETs, balance/NTC sockets, both external NTCs and passives. It excludes the retained regulators and USB connector, PCB, assembly, shipping, tax and USB adapter. This now includes the motor isolation MOSFET/controller, hardware cutoff and TVS. This historical catalog subtotal is not the full-board assembly cost. Current progress and the limits of the historical pricing are recorded in the [current cost review](../build/charge-review/cost-down-10/review.md).

## References

- [BQ25798 datasheet and application circuit](https://www.ti.com/lit/gpn/BQ25798)
- [BQ76922 datasheet, including cell-input and unused-pin connections](https://www.ti.com/lit/ds/symlink/bq76922.pdf)
- [BQ76922 technical reference manual](https://www.ti.com/lit/pdf/SLUUCG7)
- [TI cell balancing application note](https://www.ti.com/lit/pdf/SLUAA81)
- [TI calibration and OTP programming guide](https://www.ti.com/lit/pdf/SLUAA32)
- [HUSB238 datasheet](https://www.hynetek.com/uploadfiles/site/219/news/c16af076-8c40-4e8d-b126-b4f9b83e86ea.pdf)
- [MX74700T manufacturer V12](https://www.maxinmicro.com/web/uploads/file/20261020/U3Go4tIQWqrfc088h2h79h471AV0517O.pdf)
- [TPS3700 voltage detector](https://www.ti.com/lit/ds/symlink/tps3700.pdf)
- [DRV8323 gate driver ratings and layout requirements](https://www.ti.com/lit/ds/symlink/drv8323.pdf)
- [WSD4084DN33 dual MOSFET](https://www.winsok.net/upload/202411/WSD4084DN33.pdf)

The new symbols were checked against the device pin tables. Local footprints use KiCad library patterns where available. The BQ25798 CAD model's four extra corner-leg numbers were corrected to TI's 29-pin definition; BQ76922 uses TI's 2.8 mm exposed-pad pattern. The upstream KLC checker cannot parse this project's Backplane 10.99 symbol format; it did not provide a KLC pass.

Latest motor routing: Motor2-Q2/Q3 swap existing positions, RSB1 flips180degrees, and Motor2 A/B plus Motor4 B gate paths connect. Two dedicated Motor2 high-side source returns are connected. The B shunt force route is44.1percent shorter with its0.5/0.8mm widths preserved. No assembly parts or current-capacity claims were added; phase-power and ground-return implementation remain unfinished.

The latest Motor2 low-side C gate route brought continuity to17/24 gates; the subsequent Motor4 B source-feedback route brings the current board to127 opens; part count and placements are unchanged. The [updated regeneration cost screen](../build/charge-review/cost-down-10/regeneration-system-cost-screen.md) finds only a small potential material saving for the studied BQ25690 NVDC change, with20–23 added parts and a required startup-inductor correction. The existing charging/isolation/cutoff architecture remains implemented.

The latest motor-shunt substitution uses TA-I RLT10FTIR002 / C7463367 (2 mOhm / 0.75 W), saving $0.4856 per board across eight unchanged 0805 positions. At the retained gain of 20 V/V, firmware sensitivity must be 0.040 V/A, with measured zero calibration. Nominal heating at 12 A through a shunt is 0.288 W. No firmware or powered current/thermal qualification is claimed. All 555 current modeled-body/enclosure checks pass after the shared body envelope was enlarged. See the [current shunt review](../build/charge-review/cost-down-10/shunt-cost-review.md).

The same-device TPS3700DSER/C2876175 package change saves$0.4137/board at the recorded tier. Its six pin numbers, local routes, BOM/CPL and supplier rotation were updated. The existing divider open now connects; current strict DRC is126 opens plus13 retained dangling power tracks, with no other findings. All555 current static enclosure checks pass. See the current review for exact cost/geometry scope.

## Shared buck inductor / eleventh cost pass

SERVO-L1 now uses10uH TDK VLS6045EX-100M/C360734,the same part as POWER-L1. The footprint and all fabrication geometry are unchanged;62 Economic identities remain. The manufacturer-range and729-corner analytical screen passes its stated bounds; powered servo load-step/stall/thermal checks remain open. See the [full price and electrical evidence](../build/charge-review/cost-down-11/review.md). Motor isolation and comparator remain while the [charger-branch alternative screen](../build/charge-review/cost-down-11/power-path-screen.md) has no stocked replacement.

## Historical power FET fit finding / pass 12

BMS-Q1, BMS-Q2 and MPOWER-Q1 now use APG024N04G/C5443669. That stage enlarged the shared FET envelope and reported a USB-model clash. Pass 13 corrects the USB model datum against the manufacturer drawing and resolves the clash without applying the repack. Powered thermal and switching-time qualification remain open. [Details and current status](../build/charge-review/cost-down-12/review.md).

## Tokmas IMU cost reduction / current

IMU-U1 now uses Tokmas ICM-42688-P(TOKMAS)/C54308212. The manufacturer-authored pinout,reference circuit and package are reviewed; one short MCLK/VDDIO strap is added,with existing pad geometry and component placement retained. All555freshenclosure checks pass. Catalogue material falls$7.2712/board; live Economic order totals fall$17.84/$44.60 for two/five assembled boards. Tokmas-specific firmware and powered sensor/address/axis checks remain open. [Current review](../build/charge-review/cost-down-14/review.md).

## Historical BQ25792 substitution / pass 15

Pass 15 replaced the charger with BQ25792RQMR/C2862876 using the existing 29-pin RQM geometry. It saved $0.7605 per board in recorded catalogue parts. BQ25798 remains a pin-compatible alternative; current BQ25792 lifecycle is unverified. That review found the missing SDRV load, which pass 16 corrects below. See the [historical substitution review](../build/charge-review/cost-down-15/review.md).


## SDRV correction / pass 16

CHG-C4 now connects SDRV to BAT using its existing 1 nF / 50 V / 0402 part; CHG-R6 remains 100 Ω. This supersedes pass 15's open SDRV omission. Part count stays 184 and identities stay 62. Native connectivity, 800 source contracts, 796 native contracts, 218 retained power segments and fresh static checks pass within the [current review scope](../build/charge-review/cost-down-16/review.md). Routing and powered qualification remain unfinished.


## Historical USB static-discharge suppressor removal / pass17

USB-U2 is removed with its unused stubs and two branch vias. The main data path and22Ω series resistors remain, with greater exposure to static discharge. Assembly is183 parts/61 identities. Four fresh Economic quotes verify$3.71/$3.96 savings for two/five assemblies. All797 remaining source pin bindings,793 native contracts,218 protected power segments and552 fresh static enclosure checks pass within the [current review scope](../build/charge-review/cost-down-17/review.md). Routing and powered qualification remain unfinished.


## Single USB-PD input PMOS / pass18

PD-Q1 is removed, with PD-Q2 source on USB_VBUS and drain on USB_IN. Gate RC and the 12 V clamp remain. Charger VAC1/VAC2 were already on USB_IN and are unchanged; OTG must remain disabled. Input-capacitor charge may return toward USB through the single PMOS body diode on unplug. Hotplug/backfeed and powered qualification remain open. Assembly is 182 parts / 61 identities. The inherited connector-to-switch power-feed routing open is explicit in the [current review](../build/charge-review/cost-down-18/review.md).
