# STM32WLE5 RF dongle

![RF Wizard artwork](doc/assets/RF_Wizard.png)

The **STM32WLE5 RF dongle** is a compact USB-controlled laboratory Sub-GHz radio built around the STM32WLE5C8U6 MCU. This repository brings together the hardware and software designs developed using V-model methodology.

| STM32WLE5 RF dongle front | STM32WLE5 RF dongle back |
|:---:|:---:|
| ![STM32WLE5 RF dongle front](doc/assets/stm32wle5-rf-dongle-front.webp) | ![STM32WLE5 RF dongle back](doc/assets/stm32wle5-rf-dongle-back.webp) |

The project is developed using the [Embedded Workbench](https://github.com/FBS93/embedded_workbench) template.

## Highlights

- **150–960 MHz RF range** through one bidirectional, half-duplex RF port.
- **LoRa and FSK/GFSK transmit and receive**, plus **MSK/GMSK and BPSK transmit** configuration.
- Packet TX/RX, LoRa channel-activity detection, continuous wave and preamble TX, radio calibration, and diagnostics.
- **USB Virtual COM Port control** with COBS-framed commands and CRC-16/XMODEM integrity.
- Event-driven target software architecture.

## Usage

The STM32WLE5 RF dongle has two usage methods:

- **Direct USB:** Commands sent directly over the USB connection.
- **CLI:** Command-line interface tool that abstracts the direct USB commands.

## Development setup

Common setup for all development processes, using the [workbench setup](doc/resources/dual_targeting_setup.md) and two STM32WLE5 RF dongles designed in this project. Dongle A (`RF_DONGLE_A`) is connected to the debugger, dongle B (`RF_DONGLE_B`) has no debugger.

```mermaid
flowchart LR
    A["STM32WLE5 RF dongle A"] <--> B["Fixed 30 dB attenuator"] <--> C["RG405 coaxial cable 15 cm"] <--> D["Programmable attenuator"] <--> E["RG405 coaxial cable 15 cm"] <--> F["Fixed 30 dB attenuator"] <--> G["STM32WLE5 RF dongle B"]
```

| Component | Quantity | Characteristics |
|---|---|---|
| Fixed 30 dB attenuator | 2 | DC–6 GHz - 30 dB - 50 Ω - 2 W |
| Programmable attenuator | 1 | 1–3800 MHz - 0–31 dB (0 dB after reset) - manual adjustment in 1 dB steps - maximum input +20 dBm - 50 Ω |
| RG405 coaxial cable 15 cm | 2 | 15 cm - 50 Ω |

The fixed attenuators provide protection across the full transmit power range of the STM32WLE5 RF dongles. The programmable attenuator provides additional attenuation as needed.

## Documentation

- [Embedded Workbench overview](doc/ew.md) - template, environment, and development entry point.
- [Project specifications](pdv/spec/) and [requirements](pdv/req/).
- [System architecture](sys/arch/).
- [Hardware design](hw/).
- [Software architecture](sw/arch/) and [software detailed design and implementation](sw/src/).
