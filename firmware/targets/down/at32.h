/* SPDX-License-Identifier: GPL-3.0-or-later
 * Betaflight 2026.12.1 AT32F435CGU7, WHOOPB0DEV null motor variant only.
 * Capture raw observations. No registration as a navigation sensor. */
#pragma once
#if !defined(WHOOP_B0_BENCH) || defined(USE_I2C_PULLUP)
#error "Motor-null bench and external 2V8 pull-ups required"
#endif
#include "build/atomic.h"
#include "drivers/bus_i2c_impl.h"
#include "platform/bus_i2c_hal.h"
#include "drivers/bus_spi.h"
#include "drivers/bus_spi_impl.h"
#include "drivers/nvic.h"
#include "drivers/time.h"
#include "board.h"

_Static_assert(I2C2_CLOCKSPEED==400 && WHOOP_CUSTOM_TOF_I2C_INSTANCE==I2CDEV_2,"ToF bus");
_Static_assert(IO_TAG(WHOOP_CUSTOM_PMW_CS_PIN)==IO_TAG(PA8) &&
               IO_TAG(WHOOP_CUSTOM_PMW_RESET_PIN)==IO_TAG(PB9) &&
               IO_TAG(WHOOP_CUSTOM_TOF_DOWN_XSHUT_PIN)==IO_TAG(PC14),"sensor IO");

static IO_t nuronCs, nuronReset, nuronShut;
static extDevice_t nuronDevice;
static uint32_t savedControl, savedControl2;
static busSegment_t nuronTail;

static uint32_t nuronMicros(void *p)
{
    UNUSED(p);
    return (uint32_t)micros();
}

static bool nuronPins(bool hold)
{
    if (!hold) {
        IOHi(nuronReset);
        IOHi(nuronShut); // Open drain release only
        return true;
    }
    i2cDevice_t *i=&i2cDevice[I2CDEV_2];
    spiDevice_t *s=&spiDevice[SPIDEV_2];
    nuronCs=IOGetByTag(IO_TAG(WHOOP_CUSTOM_PMW_CS_PIN));
    nuronReset=IOGetByTag(IO_TAG(WHOOP_CUSTOM_PMW_RESET_PIN));
    nuronShut=IOGetByTag(IO_TAG(WHOOP_CUSTOM_TOF_DOWN_XSHUT_PIN));
    if (!nuronCs || !nuronReset || !nuronShut || IOGetOwner(nuronCs) ||
        IOGetOwner(nuronReset) || IOGetOwner(nuronShut) ||
        !i->halHandle || i->halHandle->hal.i2cx!=I2C2 || i->pullUp ||
        i->clockSpeed!=400 || i->scl!=IOGetByTag(IO_TAG(PH2)) ||
        i->sda!=IOGetByTag(IO_TAG(PH3)) ||
        s->dev!=(spiResource_t *)SPI2 || s->sck!=IO_TAG(PB13) ||
        s->miso!=IO_TAG(PB14) || s->mosi!=IO_TAG(PB15) ||
        !spiSetBusInstance(&nuronDevice,2) ||
        nuronDevice.bus->busType_u.spi.instance!=(spiResource_t *)SPI2) return false;
    IOInit(nuronCs,OWNER_SPI_CS,0);
    IOHi(nuronCs);
    IOConfigGPIO(nuronCs,IOCFG_OUT_PP);
    IOInit(nuronReset,OWNER_SYSTEM,0);
    IOLo(nuronReset);
    IOConfigGPIO(nuronReset,IOCFG_OUT_OD);
    IOInit(nuronShut,OWNER_RANGEFINDER,0);
    IOLo(nuronShut);
    IOConfigGPIO(nuronShut,IOCFG_OUT_OD);
    return true;
}

static bool nuronClaim(void *p, uint32_t limit)
{
    UNUSED(p);
    /* Pinned AT32 backend uses APB1 for SPI2. Divider 128, mode 3. */
    crm_clocks_freq_type clock;
    crm_clocks_freq_get(&clock);
    if (!clock.apb1_freq || clock.apb1_freq>128u*limit) return false;
    ATOMIC_BLOCK(NVIC_PRIO_MAX) {
        if (spiIsBusy(&nuronDevice) || !SPI2->ctrl1_bit.spien ||
            !SPI2->ctrl1_bit.msten || SPI2->ctrl1_bit.fbn || SPI2->ctrl1_bit.ltf ||
            spi_i2s_flag_get(SPI2,SPI_I2S_BF_FLAG|SPI_I2S_RDBF_FLAG|SPI_I2S_ROERR_FLAG))
            return false;
        /* Same end-of-list contract as spiSequence. Leave interrupts
           available while the transfer is active. */
        nuronDevice.bus->curSegment=&nuronTail;
    }
    savedControl=SPI2->ctrl1;
    savedControl2=SPI2->ctrl2;
    spi_enable(SPI2,FALSE);
    SPI2->ctrl2_bit.dmaren=SPI2->ctrl2_bit.dmaten=0;
    SPI2->ctrl2_bit.mdiv_h=SPI2->ctrl2_bit.mdiv3en=0;
    SPI2->ctrl1_bit.mdiv_l=SPI_MCLK_DIV_128;
    SPI2->ctrl1_bit.clkpol=SPI_CLOCK_POLARITY_HIGH;
    SPI2->ctrl1_bit.clkpha=SPI_CLOCK_PHASE_2EDGE;
    spi_enable(SPI2,TRUE);
    IOLo(nuronCs);
    return true;
}

static bool nuronWait(void *p,unsigned us)
{
    const uint32_t start=nuronMicros(p);
    for (unsigned loops=0; loops<50000; ++loops)
        if (nuronMicros(p)-start>=us+1) return true;
    return false;
}

static bool nuronReady(uint32_t flag, flag_status expected)
{
    const uint32_t start=nuronMicros(NULL);
    for (unsigned n=0; n<10000; ++n) {
        if (spi_i2s_flag_get(SPI2,flag)==expected) return true;
        if (nuronMicros(NULL)-start>32) break;
    }
    return false;
}

static size_t nuronExchange(void *p,const uint8_t *tx,uint8_t *rx,size_t count)
{
    UNUSED(p);
    if (count>12) return 0;
    for (size_t i=0;i<count;i++) {
        if (!nuronReady(SPI_I2S_TDBE_FLAG,SET)) return 0;
        spi_i2s_data_transmit(SPI2,tx[i]);
        if (!nuronReady(SPI_I2S_RDBF_FLAG,SET)) return 0;
        rx[i]=(uint8_t)spi_i2s_data_receive(SPI2);
    }
    return nuronReady(SPI_I2S_BF_FLAG,RESET) ? count : 0;
}

static void nuronRelease(void *p)
{
    IOHi(nuronCs);
    (void)nuronWait(p,1);
    spi_enable(SPI2,FALSE);
    SPI2->ctrl2=savedControl2;
    SPI2->ctrl1=savedControl;
    const extDevice_t *queued=NULL;
    ATOMIC_BLOCK(NVIC_PRIO_MAX) {
        queued=nuronTail.u.link.dev;
        nuronDevice.bus->curSegment=nuronTail.u.link.segments;
        nuronTail.u.link.dev=NULL;
        nuronTail.u.link.segments=NULL;
    }
    if (queued) spiSequenceStart(queued);
}

static bool nuronMemory(uint16_t reg, uint8_t *bytes, uint8_t count, bool reading)
{
    i2c_handle_type *h=&i2cDevice[I2CDEV_2].halHandle->hal;
    if (i2cBusy(I2CDEV_2,NULL) || !bytes || !count ||
        (count>2 && !(reading && reg==0x89 && count==NURON_RANGE_BYTES))) return false;
    /* Use the vendor 16-bit memory operation. Betaflight's i2cRead takes
       only an 8-bit index, which would silently alias the model register. */
    /* Per-flag iteration guard, not an elapsed-time guarantee. */
    const uint32_t timeout=10000;
    i2c_status_type rc=reading ?
        i2c_memory_read(h,I2C_MEM_ADDR_WIDIH_16,0x52,reg,bytes,count,timeout) :
        i2c_memory_write(h,I2C_MEM_ADDR_WIDIH_16,0x52,reg,bytes,count,timeout);
    return rc==I2C_OK;
}

static bool nuronRead(uint16_t reg,uint8_t *bytes,uint8_t count)
{
    return nuronMemory(reg,bytes,count,true);
}

static bool nuronWrite(uint16_t reg,uint8_t byte)
{
    return nuronMemory(reg,&byte,1,false);
}

static const nuron_transport nuronAdapter={
    .spi={NULL,nuronClaim,nuronExchange,nuronWait,nuronRelease,nuronMicros},
    .reset=nuronPins,.read=nuronRead,.write=nuronWrite
};
