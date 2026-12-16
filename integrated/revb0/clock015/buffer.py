"""Nuron B0 issue 15. Change one five-terminal switchable clock buffer.

Apply only to the assembled camera child, after the existing RESETB change.
The A-series source and the 48 mm study retain their own part choices.
"""
from sexpr_audit import children, one, parse

SHEET = "05-camera-tap.kicad_sch"
PART = "74AUP1G125GW"
MPN = PART + ",125"
LIB = "The1DarkJ_B0_Clock015"
LAND = LIB + ":Nexperia_SOT353-1_74AUP1G125GW_DRAFT"
DATA = "https://assets.nexperia.com/documents/data-sheet/74AUP1G125.pdf"
OLD = "SN74LVC1G125DCK"
PINS = {"1": ("OE_N", "input"), "2": ("A", "input"), "3": ("GND", "power_in"),
        "4": ("Y", "tri_state"), "5": ("VCC", "power_in")}


def replace_one(raw, before, after):
    if raw.count(before) != 1:
        raise ValueError("Expected unique camera clock source anchor " + before)
    return raw.replace(before, after)


def apply(raw, name):
    if name != SHEET:
        return raw
    tree = parse(raw)
    symbol, = [s for s in children(one(tree, "lib_symbols"), "symbol")
               if s[1] == "WhoopVision:" + OLD]
    pins = [pin for part in children(symbol, "symbol") for pin in children(part, "pin")]
    if len(pins) != 5 or {one(p, "number")[1]: (one(p, "name")[1], p[1]) for p in pins} != PINS:
        raise ValueError("Clock pinout changed")
    instance, = [s for s in children(tree, "symbol") if one(s, "lib_id")[1] == "WhoopVision:" + OLD]
    values = {p[1]: p[2] for p in children(instance, "property")}
    if values["Reference"] != "U304" or "MPN" in values or values.get("Value") != OLD+"R":
        raise ValueError("Verify original U304 and existing MPN")
    if one(instance, "uuid")[1] != "53c60425-9dfa-5e11-a6f0-1d15815e7f17":
        raise ValueError("U304 instance changed")
    for prefix in ("(symbol ", "(lib_id "):
        raw = replace_one(raw, prefix+'"WhoopVision:'+OLD+'"', prefix+'"'+LIB+':'+PART+'"')
    for tail in ('"', '_0_1"', '_1_1"'):
        raw = replace_one(raw, '"'+OLD+tail, '"'+PART+tail)
    raw = replace_one(raw, '"'+OLD+'R"', '"'+PART+'"')
    raw = replace_one(raw, '"Package_TO_SOT_SMD:SOT-353_SC-70-5"', '"'+LAND+'"')
    raw = replace_one(raw, '"https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf"', '"'+DATA+'"')
    anchor = '(property "Footprint" "' + LAND + '"'
    fields = ''.join('(property "'+key+'" "'+value+'" (at 224.79 129.54 0) '
                     '(effects (font (size 1 1)) (hide yes)))\n'
                     for key, value in (("Manufacturer", "Nexperia"), ("MPN", MPN)))
    raw = replace_one(raw, anchor, fields + anchor)
    for old, new in [
        ("All blocks belong on the MAIN AIO. N6 processor pins are in n6-pin-allocation.csv; N6 itself is intentionally absent pending full power/clock design.",
         "See sheet 13 for U1301. Clock control PF5/K3 and PA6/P13 share MAIN. Check the reset strap on cold and warm boot."),
        ("TMUX is powered only by AI auxiliary 3V3. High OE disconnects AI tap. Powered-off I/O protection prevents live pilot-video drive into an unpowered decoder.",
         "U302 uses AUX. High OE requests tap isolation. R307 margin, asymmetric pilot drive and partial supply ramps are unverified."),
        ("PA6 is BOOT1. CAM_CLK_DISABLE must remain HIGH during every N6 boot/reset; R309 straps PA6 low while U304 is disabled. Gate timing needs hardware validation.",
         "U304 74AUP1G125GW candidate. Hold OE high during every N6 reset. R309 biases PA6 low only with Y high-Z. Timing and off-state isolation unverified.")]:
        raw = replace_one(raw, old, new)
    return raw
