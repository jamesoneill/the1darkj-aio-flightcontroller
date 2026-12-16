# AT32F435CGU7 offline diagnostic review

Issues #5 and #18, Rev B0.3. No installation, board operation or hardware approval.

## Startup

The pinned [AT32 startup](https://github.com/betaflight/betaflight/blob/f788303e009a5d3b5f151345db622bd756b0b7e0/src/platform/AT32/system_at32f43x.c#L86-L96) erases user system data and changes EOPB0 when the SRAM selection differs. The local patch stops instead, before the rest of systemInit. The [actual linker allocation](https://github.com/betaflight/betaflight/blob/f788303e009a5d3b5f151345db622bd756b0b7e0/src/platform/AT32/link/at32_flash_f43xg.ld) is 192 KiB, despite a 384 KiB header comment. The initial stack value reserves the top 16 bytes. The ELF verifier checks both values and rejects the two option-writing symbols. Check fitted device configuration and reset-time memory availability independently. C startup can use RAM before systemInit. The diagnostics still contain normal Betaflight functionality, including configuration storage. They are unsuitable for hardware.

## Contention and requested ownership

[Timer ordinals](https://github.com/betaflight/betaflight/blob/f788303e009a5d3b5f151345db622bd756b0b7e0/src/platform/AT32/timer_at32f43x.c) select the channel below. [DMAMUX tables](https://github.com/betaflight/betaflight/blob/f788303e009a5d3b5f151345db622bd756b0b7e0/src/platform/AT32/dma_reqmap_mcu.c) give channel identities by zero-based option. These are requested assignments on the resource image.

| Client | Pin or channel | DMA request |
|---|---|---|
| M1, M2 | PB6 TMR4 CH1, PB7 TMR4 CH2 | DMA1 CH1, CH2 |
| M3, M4 | PA3 TMR2 CH4, PB1 TMR3 CH4 | DMA1 CH3, CH4 |
| Gyro SPI1 RX, TX | PA6, PA7 | DMA1 CH5, CH6 |
| OSD and flow SPI2 RX, TX | PB14, PB15 | DMA1 CH7, DMA2 CH1 |
| ELRS USART1 RX, TX | PA10, PA9 | DMA2 CH2, CH3 |
| VBAT and current ADC1 | PA0, PA1 | DMA2 CH5 |
| GNSS USART2, companion USART3, optional VTX UART7 | PB0/PA2, PB11/PB10, TX PB4 | Interrupt driven |

The motor-null build removes all four motor mappings. Only this build binds the raw sensor adapter. Actual PMW reads temporarily take SPI2 in polling mode. A motor-plus-sensor run cannot be inferred by combining the two images. Check runtime ownership, peripheral setup order and interrupt latency before accepting any timing claim.

The [USART table](https://github.com/betaflight/betaflight/blob/f788303e009a5d3b5f151345db622bd756b0b7e0/src/platform/AT32/serial_uart_at32f43x.c) permits PB0 MUX6 for USART2 RX. Both images assert the four UART pin contracts and [CRSF default](https://github.com/betaflight/betaflight/blob/f788303e009a5d3b5f151345db622bd756b0b7e0/src/main/rx/crsf_protocol.h) of 420000 baud at compile time. This matches the [receiver default](https://github.com/ExpressLRS/ExpressLRS/blob/4.1.0/src/lib/OPTIONS/options.cpp). Negotiated baud, inversion, persisted configuration, physical levels and timing still require separate checks.

[Priority definitions](https://github.com/betaflight/betaflight/blob/f788303e009a5d3b5f151345db622bd756b0b7e0/src/main/drivers/nvic.h) place gyro EXTI, I2C and SPI DMA at the same source priority pair. Different channels alone do not prevent latency. The verifier reads the [vector words](https://github.com/betaflight/betaflight/blob/f788303e009a5d3b5f151345db622bd756b0b7e0/src/platform/AT32/startup/startup_at32f435_437.s) in both ELFs and substitutes the default handler at each checked slot in memory. This tests linkage. Runtime masking, DMA completion callbacks, actual service intervals and simultaneous gyro, CRSF, GNSS, SPI2 and DShot deadlines remain unmeasured.

The [reproduction commands](README.md) use a fresh native XML export. Check orientation against final placement, supported JTAG release with SWD retained, USB power detection without PA9, sensor calibration, AI-off UART loading and mixer isolation separately. No added components. Flight energy and processor load remain unknown.
