"""Rev B0-only overlay for the existing U320 buck; preserve the regenerable A7 base.
Sources: TI SLVSDV6C table 2/4; TDK TFM201610ALM drawing; see docs/AI-AUX-026.md.
No hardware sequence driver is installed by this overlay.
"""
import re

C='Capacitor_SMD:C_0603_1608Metric'
R='Resistor_SMD:R_0402_1005Metric'
PARTS={
 'U320':('TPS62823DLCR','Package_SON:Texas_VSON-HR-8_1.5x2mm_P0.5mm'),
 'L320':('TFM201610ALM-R47MTAA','the1darkj-B0-Power010:TDK_TFM201610ALM_DRAFT'),
 'C320':('JMK107BB7475MA-T',C),
 'C321':('GRM188Z71A106MA73D',C),
 'C322':('GRM188Z71A106MA73D',C),
 'R320':('RT0402BRD07200KL',R),
 'R321':('RT0402BRD07100KL',R),
 'C323':('GRM1885C1H121JA01D',C),
 'R322':('RC0402FR-07100KL',R),
 'R323':('RC0402FR-07470KL',R),
}
# Decoupling and pull-ups for the external NOR on the switched 3.3 V bank.
FLASH_PARTS={
 'U321':('W25Q256JVEIQ','The1DarkJ_B0_Flash016:Winbond_WSON8_8x6mm_E_DRAFT'),
 'C324':('GRM155R71C104KA88D','Capacitor_SMD:C_0402_1005Metric'),
 'C325':('GRM188R71A105KA61D',C),
 'R324':('RC0402FR-0710KL',R),
 'R325':('RC0402FR-0710KL',R),
 'R326':('RC0402FR-0710KL',R),
}

def apply(raw):
    # Exactly two U320 supply connections in this sheet; never change other sheets.
    assert raw.count('(global_label "VBAT_FILTERED"')==2
    raw=raw.replace('(global_label "VBAT_FILTERED"','(global_label "AI_PRIMARY_VIN"')
    for ref,(mpn,fp) in (PARTS | FLASH_PARTS).items():
        pattern=r'(\(property "Reference" "'+ref+r'"[^\n]*\n[^\n]*\n)(\(property "Footprint" ")[^"\n]*("[^\n]*)(\n)'
        def update(m):
            # Use identical location/style as the hidden Footprint property.
            return m[1]+m[2]+fp+m[3]+m[4]+'(property "MPN" "'+mpn+m[3]+m[4]
        raw,n=re.subn(pattern,update,raw)
        assert n==1,(ref,n)
    # Preserve the old 470k pull-down; the control net remains intentionally undriven.
    raw=raw.replace('(text "AI_AUX_ENABLE_FROM_SEQUENCER is NOT a completed sequencer.', '(text "B0: U320 VIN from isolated AI_PRIMARY_VIN. AI_AUX_ENABLE_FROM_SEQUENCER is NOT a completed sequencer.')
    return raw
