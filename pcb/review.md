# PCB review / Rev1

**Current revision remains in progress:** The USB-PD input now uses one controlled PMOS; the extra reverse blocker PD-Q1 is removed. Fresh Economic totals are **US$180.81 for two assembled plus three bare PCBs**, or **US$261.57 for five assembled**, before shipping/tax. The board has 182 front assembly parts and 61 supplier identities. ERC/parity are clear; 126 opens and 13 retained dangling tracks remain, including the inherited USB input power-feed open. See the [current implementation and checks](../build/charge-review/cost-down-18/review.md).

## Current cost optimization / BQ25792 charger / routing in progress

The canonical board now contains four **DRV8323H + external dual-MOSFET stages**, smaller 0805 shunts and balance-input resistors, and smaller bypass capacitors. It remains **60 x 65 mm, R1 corners, four 3.1 mm mounts, front-only assembly**. There are **182 assembly parts / 61 LCSC identities / 192 footprints**. The first two drivers now have compact reference/configuration rows and separate positive shunt-sense taps. All six Motor 1 gate connections now connect; seventeen of twenty-four gates are routed overall.

Fresh ERC and schematic parity are zero. All 789 remaining schematic pin/net contracts and 785 native board pad contracts pass with the documented IMU pin2 VDDIO strap; the four off-board thermistor pins account for the difference. All 32 current local motor charge-pump/VM/DVDD/INL-rail checks connect, and218 retained protected power-track segments match the backup; six obsolete BAT spur segments were intentionally retired with all19 BAT terminal groups preserved. **Routing is unfinished: 126 unconnected items and13 retained dangling power tracks remain.** No clearance, short, courtyard or edge findings remain in the current strict DRC. All 549 fresh head/tray checks and the updated USB/three-FET component-envelope checks pass; earlier model-invariance results are historical; current thermal and powered qualification remain open; `fabrication_ready: false`.

See the [current implementation, checks and placement preview](../build/charge-review/cost-down-18/review.md). Current-source Economic price calculations are available; the generated Gerbers are review/pricing inputs, with no manufacturing release. Motor isolation now uses the cheaper pin-compatible MX74700T; TPS3700 now uses the cheaper TPS3700DSER WSON package. The preceding controller/bypass changes saved about$1.83 per board at recorded catalogue prices. Four motor bulk capacitors now reuse Basic10uF50V C13585 parts, saving another$0.9348 per board and removing one Extended identity, with reduced bulk capacitance accepted. Wake/sleep and INL cutoff domains are now separate. The cutoff status and allfour driver fault branches now connect to the ESP. Bidirectional regeneration, fault-latch firmware and powered sequencing remain unqualified.

## Tokmas IMU address correction / 2026-11-09

The exact part's primary-I2C chapter explicitly specifies seven-bit **0x37 with SDO high**, as wired on the current board, not the prior 0x69 intent. Pass 14's claim that the full address was absent is corrected. The PDF's separate default-address register table is inconsistent; require first-article address and CHIP_ID verification before configuration. No design or firmware was changed. See the [source-bound review](../build/charge-review/independent-imu-contract-20261109/README.md).

## Historical ninth-pass quote

Pass nine's source-matched JLC Economic quote was **US$246.28 for five PCBs with two assembled**, or **US$409.26 for five assembled**, before shipping/tax. That 168-part / 59-identity source was fully routed and passed its documented static/connectivity/enclosure checks. It is superseded by the unfinished tenth-pass source; those clean checks do not apply to the current layout. See the [historical pass-nine review](../build/charge-review/cost-down-9/review.md).

## Historical external-FET study forecast

The earlier study calculated **US$210.70 for two assemblies** or **US$319.66 for five**, including five bare PCBs and excluding shipping/tax. It predates several capacitor, shunt and balance-resistor substitutions. The stages are now implemented in native source, but routing and a fresh quote remain outstanding. See the [earlier study](../build/charge-review/motor-stage-cost-study/review.md).

## Baseline before cost reduction / 60 × 65 mm / 2026-11-07

The canonical [board](ria.kicad_pcb) is fully routed at **60 × 65 mm, R1 outer corners, four 3.1 mm M3 mounting holes and 167 front assembly parts**. There are 177 footprints including six bare motor contacts and four mounts. Source SHA-256: `f5ac3d29568f72915fcbc8440559f96f2f324ac05803f4e9d3e00f737b5f94e8`.

Fresh ERC, strict DRC including warnings, unconnected-item and schematic-parity counts are **all zero**. Independent native connectivity covers 127 multi-terminal nets and 607 physical pads. All 715 physical pad IDs/numbers/nets remain intact; 640 schematic-to-board pin/net checks pass. All 12 motor phases and 28 main-power links connect. All 564 vias are tented on both sides and retain at least 0.15 mm annuli. Their holes clear all 667 front paste-land envelopes by at least 0.108722 mm.

USB D+/D− now use 0.255 mm tracks and 0.195 mm nominal pair gap. The actual track/via paths differ by 0.054 mm, with two outer-layer changes per signal. Native filled-copper checks find no missing ground beneath the controlled front/back runs outside the explicitly excluded signal-via launches. Independent ATLC cross-sections model 88.45–93.89 Ω differential over the reviewed stack/ground cases. The quote specifies JLC041611-7628; paid precision impedance testing is not selected.

All 167 modeled components and the exact board substrate clear the generated head top, head bottom and battery tray in 504 intersection checks. Three viewer integration tests pass. Fresh Gerbers, drills, 79 BOM rows and 167 front placements have been exported and visually reviewed. Manufacturing drills include four 3.1 mm mounts and six 3.6 mm bare motor contacts.

The baseline JLC Standard PCBA quote was **US$352.73 for five boards with two front assemblies**, before shipping/tax. All 60 LCSC identities matched exactly with no shortages. See [quote](../build/charge-review/quote.md), [verification](../build/charge-review/verification.json) and [preview](../build/charge-review/layout-60x65.png). Earlier `build/gerber` and `build/pcb-review` files remain historical Rev0 outputs.

The motor-header positions are symmetric. From the component side with USB at the bottom, Motor 1 is A–B–C and Motor 2 is C–B–A; Motors 3/4 are both A–B–C. This retains the existing electrical pin order; the recommendation to standardize Motor 2 has not been applied.

The 12 A shared battery peak remains a design target. Local copper necks, current/thermal behavior, firmware protection/balancing, motor transients and physical fit require qualification. `fabrication_ready` remains false. No order, production-file approval or payment was submitted.

## Historical Rev0 validation

Four MPS MP6540HGU-Z stages provide current sensing for all four motors. SOA and SOB feed eight ESP32 ADC inputs through 1.2 kΩ bias dividers (0603WAF1201T5E). Nominal zero is 1.65 V and calculated sensitivity is 0.065217 V/A. External INA amplifiers and shunts are removed. Each driver has the specified 4.7 µF / 10 V / X7R VG capacitor (Samsung CL21B475KPFNNNE), 1 µF / 16 V VCP capacitor and 100 nF charge-pump capacitor.

The canonical schematic is the single A3 sheet `ria.kicad_sch`. All four motor circuits are wired directly on it. Unreferenced child schematics are retained from earlier work and are not used for these exports. PCB native format 20260901 requires the Backplane KiCad 10.99.0-bp.6 build.

The six bare motor bullet contacts have **6 mm pitch, 3.6 mm finished holes and 5 mm copper lands**. The 50 × 69.45 mm outline and enclosure interfaces are unchanged. Motor 1/2 three-pin connectors retain their original interface. All assembly parts are on top.

Rev0 sourcing changes include Espressif ESP32-S3-WROOM-1-N4, TDK ICM-42688-P, TDK VLS6045EX-6R8M inductors, XKB U262-161N-4BVC11 and ST USBLC6-2SC6. Their source fields, footprints and local models are updated. Final NextPCB inventory matching and pricing are still being checked.

The schematic uses polled I²C for the TDK IMU. INT1 and reserved pins 2/3/10/11 are unconnected; reserved pin 7 and unused FSYNC pin 9 remain grounded, and AD0/AP_CS remain high (I²C address 0x69). ESP32 module pin 18 is GPIO10/SDA0 and pin 19 is GPIO11/SCL0; GPIO12 is now unused. Motor ADC GPIO pairs remain 2/3, 4/5, 6/7 and 8/9.

## Schematic simplification / 2026-11-04

The A3 controller symbol groups current-sense ADC pairs, motor PWM triplets, I²C, USB and shared control signals. Existing GPIO assignments are preserved. Unused GPIOs sit on the bottom edge.

ESP-SW1, ESP-SW2 and ESP-R2 are removed. GPIO0 uses its internal pull-up; EN retains ESP-R1 (10 kΩ) and ESP-C3 (1 µF) for power-on reset. USB Serial/JTAG supports normal flashing without buttons; manual recovery still requires pulling GPIO0 low during reset. The IMU is intended to be polled; this repository has no hardware IMU driver to update.

This pass changes the schematic only, as requested. **PCB synchronization is pending**: the board still contains the two switches, boot pull-up and IMU interrupt trace. The schematic has 100 physical components; the existing board and manufacturing outputs describe the earlier 103-component design. ERC passes with unchanged rules. Every remaining signal-to-GPIO assignment and component field matches the pre-cleanup schematic. See `build/pcb-review/schematic-layout-verification.json` for the exact allowed changes.

References: [TDK pin requirements](https://invensense.tdk.com/wp-content/uploads/2022/12/DS-000347-ICM-42688-P-v1.7.pdf), [GPIO0 internal pull-up](https://docs.espressif.com/projects/esptool/en/latest/esp32s3/advanced-topics/boot-mode-selection.html), [EN reset RC](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html), [USB flashing and recovery](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-guides/usb-serial-jtag-console.html).

## Verification and exports

- Native ERC: **zero errors or warnings**.
- Board DRC with zone refill and schematic parity passed on 2026-11-03, before the schematic simplification above. PCB synchronization and a fresh parity check are pending. Design rules, severities and exclusions are unchanged.
- Pin-by-pin exported netlist matches the intended conversion and retains all unaffected named connections.
- Eight mechanical integration tests pass. Gerber drill data independently confirms the six 3.6 mm holes at the specified pitch.
- 103 physical footprints; **97 BOM/CPL placements and 30 unique MPNs**. The six bare motor holes are excluded from assembly.
- No via-in-pad: all 271 vias pass the SMD-pad clearance audit.
- Board render, four copper layers and the one-page schematic have been visually reviewed.

Current Gerbers, BOM and placement files are in `build/gerber`. Reports, source hashes and export commands are in `build/pcb-review/verification.json`; independent netlist, drill and via checks accompany the native ERC/DRC reports. These files replace the older SS6343M/INA exports.

NextPCB parsed the uploaded geometry as 50 × 69.5 mm, four layers, and reported no DFM errors. The quote uses five boards, 1.6 mm thickness, 1 oz inner copper, lead-free HASL and NextPCB-supplied 5 mm left/right assembly rails. Final all-parts matching, assembly review and discounted price remain pending. No order or payment has been submitted.

## Hardware validation still required

Firmware must sample during valid PWM low-side conduction windows and calibrate each channel’s offset and gain. For a three-wire motor, phase C can be reconstructed as `-(A + B)`; this does not independently detect neutral/leakage current. Current sensing hardware does not by itself establish sensorless startup or zero-speed holding.

Static design checks do not establish assembled current accuracy, motor operation, thermal behavior or bus-transient immunity. The servo supply still needs a 2 A load/transient/thermal test. The unchanged input SS34 diode is rated 3 A average; four 5 A driver ratings do not establish a 20 A board rating. Physical bullet fit remains an assembly test.

Five charger-bank capacitors now reuse Basic2.2 µF50 V X7R C50254, saving another$0.3335 per board in catalogue material. Part count,63 identities and physical geometry are unchanged. The current review includes biased-bank estimates and the capacitor-pass137-open/13-power-end status; that stage later reached129 opens. The latest status and current-source Economic prices are given above.

The latest routing pass connects Motor2 A/B and Motor4 B gates and two high-side source returns. Motor2 B/C packages exchange existing positions and the B shunt flips, shortening its current path44.1percent without reducing trace widths. Part count and material cost are unchanged. Current native/CPL/via audits are in the linked review.

Motor2 low-side C is now routed on the front layer without vias or moved parts. Current native audit proves all2931 preceding track/via records and194 complete footprint records unchanged. The updated regeneration cost screen finds at most$0.5250/board before buying the required replacement inductor and remaining passives for a candidate adding20parts; that architecture has not been adopted. See the linked current review.

All eight motor shunts now use TA-I 2 mOhm / 0.75 W parts at the same 0805 positions, saving another $0.4856 per board in catalogue material. Firmware conversion changes from 100 to 40 mV/A at the retained gain. Native routing/pads/poses and source pin bindings are unchanged; the updated shared body envelope passes all 555 current static enclosure checks. See the current shunt review for exact BOM, contact-envelope and verification evidence.

Motor4 B source feedback now connects, bringing the current total to4/12. Its updated placement, filled BAT-width comparison and new-via paste checks are in the linked current review. No new material saving is counted for this routing continuation.

MPOWER-U2 now uses TPS3700DSER/C2876175, saving$0.4137/board at recorded catalog prices with unchanged part count. Its local routes and the existing divider open connect. Current DRC is126 opens/13 retained dangling tracks/no other findings; all555 current enclosure checks pass.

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
