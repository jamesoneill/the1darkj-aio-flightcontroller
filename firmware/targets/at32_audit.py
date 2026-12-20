"""Offline AT32F435CGU7 resource and startup checks against pinned Betaflight."""
from pathlib import Path
import re
import struct


def require(value, why):
    if not value:
        raise ValueError(why)


def source_contract(bf):
    mcu = bf / 'src/platform/AT32'
    timer = (mcu / 'timer_at32f43x.c').read_text()
    request = (mcu / 'dma_reqmap_mcu.c').read_text()
    uart = (mcu / 'serial_uart_at32f43x.c').read_text()
    i2c = (mcu / 'bus_i2c_atbsp_init.c').read_text()
    startup = (mcu / 'system_at32f43x.c').read_text()
    priorities = (bf / 'src/main/drivers/nvic.h').read_text()
    header = (Path(__file__).resolve().parents[1] / 'pilot015/betaflight-resources.h').read_text()
    # The board contract applies to the resource-comparison image. The null
    # image deliberately removes all motor mappings before preprocessing.
    rows = re.findall(r'^\s*DEF_TIM\((TMR\d+),\s*(CH\d+N?),\s*(P\w\d+),', timer, re.M)
    choices = re.findall(r'TIMER_PIN_MAP\((\d+),\s*(P\w\d+),\s*(\d+),\s*(\d+)\)', header)
    expected = [('PB6', 'TMR4', 'CH1'), ('PB7', 'TMR4', 'CH2'),
                ('PA3', 'TMR2', 'CH4'), ('PB1', 'TMR3', 'CH4')]
    channels = re.findall(r'^\s*DMA\((\d+),\s*(\d+)\),', request, re.M)
    require(len(choices) == 4 and len(channels) == 14, 'timer or DMAMUX row count')
    options = {}
    for index, (order, pin, occurrence, option) in enumerate(choices):
        candidates = [(tim, ch) for tim, ch, p in rows if pin == p]
        require(int(order) == index and 1 <= int(occurrence) <= len(candidates), 'timer ordinal')
        tim, ch = candidates[int(occurrence)-1]
        require((pin, tim, ch) == expected[index] and int(option) == index and
                f'REQMAP_TIM({tim}, {ch})' in request, 'timer request mismatch')
        options[f'{pin} {tim} {ch}'] = int(option)
    configured = dict(re.findall(r'^#define (\w+)_DMA_OPT\s+(-?\d+)', header, re.M))
    for dev, request_name, option in [('SPI1_RX', 'SPI, 1, SDI', 4), ('SPI1_TX', 'SPI, 1, SDO', 5),
                                     ('SPI2_RX', 'SPI, 2, SDI', 6), ('SPI2_TX', 'SPI, 2, SDO', 7),
                                     ('UART1_RX', 'UART, 1, RX', 8), ('UART1_TX', 'UART, 1, TX', 9),
                                     ('ADC1', 'ADC, 1', 11)]:
        macro = 'REQMAP' if dev == 'ADC1' else 'REQMAP_DIR'
        require(configured.get(dev) == str(option) and f'{macro}({request_name})' in request,
                f'{dev} request mismatch')
        options[dev] = option
    for port in (2, 3, 7):
        for direction in ('TX', 'RX'):
            require(configured.get(f'UART{port}_{direction}') == '-1', 'unexpected UART DMA')
    allocation = {dev: 'DMA%s_CH%s' % channels[opt] for dev, opt in options.items()}
    require(len(set(allocation.values())) == 11, 'DMA channel collision')
    for pin, mux in [('PA9', 7), ('PA10', 7), ('PA2', 7), ('PB0', 6),
                     ('PB10', 7), ('PB11', 7), ('PB4', 8)]:
        require(re.search(rf'DEFIO_TAG_E\({pin}\),\s*GPIO_MUX_{mux}\b', uart), 'UART mux ' + pin)
    for pin in ('PH2', 'PH3'):
        require(re.search(rf'I2CPINDEF\({pin},\s*GPIO_MUX_4\)', i2c), 'I2C mux ' + pin)
    require('flash_user_system_data_erase(' not in startup and 'flash_eopb0_config(' not in startup,
            'unexpected SRAM option rewrite')
    nvic = dict(re.findall(r'^#define NVIC_PRIO_(\w+)\s+NVIC_BUILD_PRIORITY\((\d+, \d+)\)',
                           priorities, re.M))
    names = ('MPU_INT_EXTI', 'I2C_EV', 'I2C_ER', 'SPI_DMA', 'SERIALUART1', 'SERIALUART2',
             'SERIALUART3', 'SERIALUART7', 'DSHOT_DMA', 'TIMER')
    return {'resource_image_requested_dma': allocation, 'nvic_source_pairs': {k: nvic[k] for k in names},
            'runtime_ownership_proven': False, 'deadlines_proven': False}


# Vector indices include the 16 architecture slots. These are the specific
# words in src/platform/AT32/startup/startup_at32f435_437.s at the pinned tag.
VECTORS = {
    1: 'Reset_Handler', 44: 'TMR2_GLOBAL_IRQHandler', 45: 'TMR3_GLOBAL_IRQHandler',
    46: 'TMR4_GLOBAL_IRQHandler', 49: 'I2C2_EVT_IRQHandler', 50: 'I2C2_ERR_IRQHandler',
    53: 'USART1_IRQHandler', 54: 'USART2_IRQHandler', 55: 'USART3_IRQHandler',
    56: 'EXINT15_10_IRQHandler', 98: 'UART7_IRQHandler',
}
for pos, channel in zip((72, 73, 74, 75, 76, 84, 85), range(1, 8)):
    VECTORS[pos] = f'DMA1_Channel{channel}_IRQHandler'
for channel in (1, 2, 3, 5):
    VECTORS[123 + channel] = f'DMA2_Channel{channel}_IRQHandler'


def linked_boot(raw, regions, nm):
    symbols = {k: int(address, 16) for address, k in
               re.findall(r'^([a-f0-9]+) [a-zA-Z] (\S+)$', nm, re.M)}
    require(not {'flash_user_system_data_erase', 'flash_eopb0_config'}.intersection(symbols),
            'prohibited SRAM configuration writer')
    require(symbols.get('_SRAM_SIZE') == 192, 'AT32 SRAM linker drift')
    locations = [off for lo, _, flags, off, n in regions
                 if lo == 0x08000000 and flags == 4 and n >= 4*(max(VECTORS)+1)]
    require(len(locations) == 1, 'AT32 vector placement')
    base = locations[0]
    sp, = struct.unpack_from('<I', raw, base)
    require(sp == symbols.get('_estack') == 0x20000000 + 192*1024 - 16, 'wrong stack')
    default = symbols.get('Default_Handler')
    require(default is not None, 'no trap handler')
    def inspect(buf):
        for index, name in VECTORS.items():
            pointer, = struct.unpack_from('<I', buf, base+index*4)
            addr = pointer & ~1
            require(pointer & 1 and addr == symbols.get(name) and addr != default and
                    any(lo <= addr < lo+n and flags == 5 for lo, _, flags, _, n in regions),
                    f'vector {index} missing or unbound: {name}')
    inspect(raw)
    for index in VECTORS:
        corrupt = bytearray(raw)
        struct.pack_into('<I', corrupt, base+index*4, default | 1)
        try:
            inspect(corrupt)
        except ValueError:
            continue
        raise ValueError(f'default handler accepted at vector {index}')
    return {'stack': hex(sp), 'sram_KiB': 192, 'vectors': VECTORS,
            'default_handler_mutations_rejected': len(VECTORS)}
