"""Check the exact Rev B0 gyro supply, PMW, downward ToF, pilot-video, decoder and prototype NOR signal groups in KiCad XML."""
from copy import deepcopy
import csv
from pathlib import Path
import re
import argparse
import xml.etree.ElementTree as ET

PIN_MAP = Path(__file__).resolve().parents[2] / "integrated/revb0/13-ai-n657-pinmap.csv"

SIGNALS = {
    # Preserve the current unsupervised reset as an explicit open issue.
    # Any new supervisory driver requires a fresh hardware and firmware review.
    "AI_NRST": "U1301.C2",
    "AI_BOOT0": "R1301.1 U1301.B2",
    # Candidate XSPIM port 2. Exact nets do not qualify the boot ROM.
    "FLASH_nCS": "R324.1 U321.1 U1301.D14",
    "FLASH_CLK": "U321.6 U1301.G15",
    "FLASH_IO0": "U321.5 U1301.H15",
    "FLASH_IO1": "U321.2 U1301.K15",
    "FLASH_IO2": "R325.1 U321.3 U1301.E14",
    "FLASH_IO3": "R326.1 U321.7 U1301.F15",
    "PMW_CS_N": "IF1.6 R505.2 U101.29 U503.19",
    "PMW_MOTION_N": "IF1.8 U101.39 U503.15",
    "PMW_RESET_N": "IF1.7 R504.2 U101.46 U503.7",
    "SPI2_MISO": "IF1.5 R503.2 U101.27 U503.18",
    "SPI2_MOSI": "IF1.4 U101.28 U503.16",
    "SPI2_SCK": "IF1.3 R502.2 U101.26 U503.17",
    "I2C2_SCL": "IF1.9 J501.3 R506.2 U101.35 U504.10",
    "I2C2_SDA": "IF1.10 J501.4 R507.2 U101.23 U504.9",
    "TOF_DOWN_XSHUT": "IF1.11 R508.2 U101.3 U504.5",
    "VIDEO_EN": "Q620.3 R622.2 U620.2",
    "FC_VIDEO_DISABLE": "R105.1 R623.1 U101.45",
    "DEC_SCL": "R312.1 U1301.N15 U303.21",
    "DEC_SDA": "R313.1 U1301.N14 U303.22",
    "DEC_RESET_N": "R310.1 U1301.N13 U303.8",
    "DEC_PDN": "R311.1 U1301.A14 U303.28",
    "AI_TAP_DISABLE": "R307.1 U1301.L4 U302.6",
    "CAM_CLK_DISABLE": "R308.1 U1301.K3 U304.1",
    "DEC_SCLK": "U303.9 U304.2",
    "CAM_PCLK": "R309.1 U1301.P13 U304.4",
    "CAM_D7": "R314.1 U1301.E12 U303.11",
    "AI_BUFFER_SOURCE": "R304.2 U302.11",
    "AI_BUFFER_OUT": "R304.1 U301.7",
    "PILOT_BUFFER_OUT": "R302.1 U301.8",
    "CAM_CVBS": "C301.1 C302.1 J901.3 R301.1",
    "TAP_AI_IN": "C302.2 U301.2",
    "TAP_PILOT_IN": "C301.2 U301.1",
    "PILOT_TO_OSD": "R302.2 R303.1 R901.1",
    "VTX_CVBS": "J902.3 R901.2",
    "CAM_PWR_SELECTED": "J901.1 R905.2 R906.2",
    "AI_CVBS_CONNECTED": "R305.1 U302.10",
    "AI_CVBS_DIV": "C303.1 R305.2 R306.1",
    "DEC_AIP1A": "C303.2 U303.1",
    "CAM_HSYNC": "U1301.K1 U303.25",
    "CAM_VSYNC": "U1301.L14 U303.24",
    "VIDEO_GATE": "Q620.1 R623.2 R624.1",
}
RAILS = {"R622.1": "VBAT", "Q620.2": "GND", "R105.2": "GND", "R624.2": "GND"}
# Trace the gyro supply all the way to the battery-enabled FC regulator.
RAILS.update({
    "U610.1": "VBAT", "U610.10": "VBAT", "U610.3": "GND", "U610.8": "GND",
    "U610.6": "+3V3_FC", "R610.1": "+3V3_FC", "R610.2": "FC_FB",
    "U610.4": "FC_FB", "R611.1": "FC_FB", "R611.2": "GND",
    "U102.5": "+3V3_FC", "U102.8": "+3V3_FC", "U102.6": "GND",
    "C201.1": "+3V3_FC", "C202.1": "+3V3_FC", "C203.1": "+3V3_FC",
    "C201.2": "GND", "C202.2": "GND", "C203.2": "GND",
    "R201.1": "+3V3_FC", "R201.2": "GYRO_CS_N",
    "U321.8": "3V3_AI_AUX", "U321.4": "GND",
    "R324.2": "3V3_AI_AUX", "R325.2": "3V3_AI_AUX", "R326.2": "3V3_AI_AUX",
    "C324.1": "3V3_AI_AUX", "C324.2": "GND", "C325.1": "3V3_AI_AUX", "C325.2": "GND",
    "U301.3": "GND", "U301.4": "3V3_VIDEO", "U301.5": "GND",
    "FB630.1": "+3V3_FC", "FB630.2": "3V3_VIDEO", "U302.3": "GND",
    "R301.2": "GND", "R303.2": "GND", "R306.2": "GND",
    "R905.1": "+5V_VIDEO", "R906.1": "3V3_CAM_FILTERED",
    "U303.3": "GND", "U303.7": "GND", "U303.19": "GND", "U303.31": "GND",
    "U303.20": "1V8_AI_AUX", "U303.32": "1V8_DEC_ANA", "U303.4": "1V8_DEC_PLL",
    "R316.1": "1V8_AI_AUX", "R316.2": "1V8_DEC_PLL",
    "R317.1": "1V8_AI_AUX", "R317.2": "1V8_DEC_ANA",
    "U304.3": "GND", "R1301.2": "GND",
    "C313.1": "3V3_AI_MAIN", "C313.2": "GND",
    "R307.2": "3V3_AI_AUX", "R308.2": "3V3_AI_MAIN", "R309.2": "GND",
    "R310.2": "3V3_AI_AUX", "R311.2": "3V3_AI_AUX", "R312.2": "3V3_AI_AUX",
    "R313.2": "3V3_AI_AUX", "R314.2": "GND", "U302.1": "GND", "U302.5": "GND",
    "U302.9": "3V3_AI_AUX", "U303.10": "3V3_AI_AUX", "U304.5": "3V3_AI_MAIN",
})
DECODER = {
    "U321": "W25Q256JVEIQ PROTOTYPE ONLY", "C324": "100nF", "C325": "1uF",
    "R324": "10k", "R325": "10k", "R326": "10k",
    "R1301": "10k 1% / BOOT0 default low",
    "R301": "75R 1%", "R302": "75R 1%", "R303": "75R 1%", "R304": "75R 1%",
    "R305": "37.4R 1%", "R306": "37.4R 1%", "R309": "10k BOOT1",
    "R314": "10k I2C=0x5C", "R316": "0R / filter option", "R317": "0R / filter option",
    "C301": "100nF", "C302": "100nF", "C303": "100nF", "U301": "THS7314D",
    "FB630": "220R at 100MHz; 45mR max DCR", "R901": "0R VIDEO BYPASS",
    "J901": "FPV CAM 3 pads", "J902": "ANALOG VTX 4 pads",
    "R905": "0R 5V CAM DEFAULT / FIT",
    "U1301": "STM32N657Z0H3Q", "U302": "TMUX1072RUTR", "U303": "TVP5150AM1IPBS",
    "C313": "100nF", "U304": "74AUP1G125GW", "R307": "100k", "R308": "10k", "R310": "10k",
    "R311": "10k", "R312": "2.2k", "R313": "2.2k",
}
GYRO_SUPPLY = {"U102": "ICM-42688-P", "U610": "TPS63802DLAR", "R610": "511k 1%",
               "R611": "91k 1%", "C201": "100nF", "C202": "2.2uF X7R",
               "C203": "10nF X7R", "R201": "47k"}
BALLS = {"N13": "PB12", "N15": "PB10", "N14": "PB11", "A14": "PE0", "K3": "PF5", "L4": "PF3"}
BALLS.update({"P13": "PA6", "E12": "PB7", "K1": "PF4", "L14": "PB4(NJTRST)"})
BALLS.update({"D14": "PN1", "H15": "PN2", "K15": "PN3", "E14": "PN4", "F15": "PN5", "G15": "PN6"})
ROLES = [
    ("U610","6","VOUT_6","power_out"), ("U102","5","VDDIO_5","power_in"),
    ("U102","8","VDD_8","power_in"), ("U102","6","GND_6","power_in"),
    ("U321", "1", "CS_N_1", "input"), ("U321", "6", "CLK_6", "input"),
    ("U321", "5", "IO0_5", "bidirectional"), ("U321", "2", "IO1_2", "bidirectional"),
    ("U321", "3", "IO2_3", "bidirectional"), ("U321", "7", "IO3_7", "bidirectional"),
    ("U321", "8", "VCC_8", "power_in"), ("U321", "4", "GND_4", "power_in"),
    ("U304", "3", "GND_3", "power_in"), ("U304", "5", "VCC_5", "power_in"),
    ("U1301", "B2", "BOOT0_B2", "input"), ("U1301", "C2", "NRST_C2", "bidirectional"),
    ("R1301", "1", "A_1", "passive"), ("R1301", "2", "B_2", "passive"),
    ("U302", "6", "OE_N_6", "input"), ("U304", "1", "OE_N_1", "input"),
    ("U304", "2", "A_2", "input"), ("U304", "4", "Y_4", "tri_state"),
    ("U303", "8", "RESETB_8", "input"), ("U303", "28", "PDN_28", "input"),
    ("U303", "21", "SCL_21", "bidirectional"), ("U303", "22", "SDA_22", "bidirectional"),
    ("U303", "9", "SCLK_9", "output"), ("U303", "11", "YOUT7/I2CSEL_11", "bidirectional"),
    ("U303", "24", "VSYNC_24", "output"), ("U303", "25", "HSYNC_25", "output"),
]
# DS14791 Fig. 7 and the supply bank assignments in the issue 15 clock study.
# Matching the project CSV alone would allow a correlated source error.
for function, balls, supply, kind in (
    ("VDD", "F12 G12 H12", "3V3_AI_MAIN", "power_in"),
    ("VDDIO4", "D8", "3V3_AI_MAIN", "power_in"),
    ("VDDIO3", "K12 L12", "3V3_AI_AUX", "power_in"),
    ("VSS", "A15 D9 J12 M4 M10 M12 R1 R15", "GND", "passive"),
):
    for ball in balls.split():
        RAILS["U1301." + ball] = supply
        ROLES.append(("U1301", ball, function + "_" + ball, kind))
for ref in ("R308", "R309", "C313"):
    for pin in ("1", "2"):
        ROLES.append((ref, pin, pin + "_" + pin, "passive"))
for bit, (ball, pad) in enumerate((("P11", "PA9"), ("R11", "PA10"), ("A8", "PC8"),
                                   ("B8", "PC9"), ("C14", "PB0"), ("G14", "PN9"), ("D15", "PB6"))):
    BALLS[ball] = pad
    SIGNALS[f"CAM_D{bit}"] = f"U1301.{ball} U303.{18-bit}"
    ROLES.append(("U303", str(18-bit), f"YOUT{bit}_{18-bit}", "output"))
DNP = ("Q620", "R623", "R624", "R906")


def key(node):
    ref, pin = node.get("ref", ""), node.get("pin", "")
    if (not re.fullmatch(r"[A-Za-z0-9_]+", ref)
            or not re.fullmatch(r"[A-Za-z0-9_]+", pin)
            or not node.get("pintype", "").strip()):
        raise ValueError("Malformed endpoint")
    return ref + "." + pin


def check_pin_map(tree, endpoints, groups):
    """Bind every N657 ball in native XML to the same supplied physical pin map."""
    with PIN_MAP.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    nodes = {node.get("pin"): node for node in tree.findall("./nets/net/node[@ref='U1301']")}
    if len(rows) != 142 or len(nodes) != 142 or set(nodes) != {r.get("ball") for r in rows}:
        raise ValueError("Wrong N657 ball set")
    for row in rows:
        ball = row["ball"]
        pin = nodes[ball]
        name = endpoints["U1301." + ball]
        if not row.get("physical_pin_name") or pin.get("pinfunction") != row["physical_pin_name"] + "_" + ball:
            raise ValueError("N657 ball name mismatch at " + ball)
        nc = "no_connect" in pin.get("pintype", "").split("+")
        if row.get("schematic_net"):
            if nc or name != row["schematic_net"]:
                raise ValueError("N657 signal mismatch at " + ball)
        elif (row.get("note") != "EXPLICIT_NC" or not nc or not name.startswith("unconnected-")
              or len(groups[name]) != 1):
            raise ValueError("N657 no-connect mismatch at " + ball)


def check_groups(tree):
    if (tree.getroot().tag != "export" or not (tree.findtext("./design/tool") or "").startswith("Eeschema ")
            or len(tree.findall("./nets")) != 1 or len(tree.findall("./components")) != 1):
        raise ValueError("Expected a native KiCad XML export")
    parts = {}
    for part in tree.findall("./components/comp"):
        ref = part.get("ref")
        if not ref or ref in parts:
            raise ValueError("Missing or duplicated component")
        parts[ref] = part
    for ref in (*DNP, "R622", "R105", "U101", "U620", *DECODER, *GYRO_SUPPLY):
        part = parts.get(ref)
        if part is None or part.find("property[@name='exclude_from_board']") is not None:
            raise ValueError("Missing fitted or option component " + ref)
        for flag in ("dnp", "exclude_from_bom"):
            tags = part.findall(f"property[@name='{flag}']")
            if len(tags) != int(ref in DNP) or any(t.get("value") is not None for t in tags):
                raise ValueError("Assembly state changed for " + ref)
    for ref, value in (*GYRO_SUPPLY.items(), *DECODER.items(), ("R906", "0R 3V3 CAM OPTION / DNP"),
                       ("R622", "100k EN pullup; VIDEO ON default"), ("R105", "100k"),
                       ("U620", "TPS61023DRLR"), ("U101", "AT32F435CGU7")):
        if [v.text for v in parts[ref].findall("value")] != [value]:
            raise ValueError("Changed component value " + ref)

    # A matching five-pin logical interface cannot establish the package or supplier.
    gate = parts["U304"]
    footprint = "The1DarkJ_B0_Clock015:Nexperia_SOT353-1_74AUP1G125GW_DRAFT"
    for tag, expected in (("footprint", footprint),
                          ("datasheet", "https://assets.nexperia.com/documents/data-sheet/74AUP1G125.pdf")):
        if [e.text for e in gate.findall(tag)] != [expected]:
            raise ValueError("Wrong U304 " + tag)
    for key_name, expected in (("Manufacturer", "Nexperia"), ("MPN", "74AUP1G125GW,125"),
                               ("Footprint", footprint), ("Datasheet", gate.findtext("datasheet"))):
        if [e.text for e in gate.findall(f"./fields/field[@name='{key_name}']")] != [expected]:
            raise ValueError("Wrong U304 field " + key_name)
        if key_name in ("Manufacturer", "MPN"):
            if [e.get("value") for e in gate.findall(f"property[@name='{key_name}']")] != [expected]:
                raise ValueError("Wrong U304 property " + key_name)
    if [(e.get("lib"), e.get("part")) for e in gate.findall("libsource")] != [
            ("The1DarkJ_B0_Clock015", "74AUP1G125GW")]:
        raise ValueError("Wrong U304 symbol")
    groups, endpoints = {}, {}
    for net in tree.findall("./nets/net"):
        name = net.get("name")
        if not name or name in groups:
            raise ValueError("Missing or duplicated net name")
        groups[name] = set()
        for node in net.findall("node"):
            endpoint = key(node)
            if endpoint in endpoints or node.get("ref") not in parts:
                raise ValueError("Duplicated or unregistered endpoint " + endpoint)
            endpoints[endpoint] = name
            groups[name].add(endpoint)
    if len(endpoints) != len(tree.findall(".//node")):
        raise ValueError("Misplaced endpoint")
    check_pin_map(tree, endpoints, groups)
    for name, group in SIGNALS.items():
        if groups.get(name) != set(group.split()):
            raise ValueError("Changed endpoints for " + name)
    for endpoint, name in RAILS.items():
        if endpoints.get(endpoint) != name:
            raise ValueError("Changed return or feed " + endpoint)
    for ref, pin, function, kind in (("U101", "45", "PB8_45", "bidirectional"),
                                     ("U620", "2", "EN_2", "input"), *ROLES,
                                     *(("U1301", b, gpio+"_"+b, "bidirectional")
                                       for b, gpio in BALLS.items())):
        node = tree.find(f"./nets/net/node[@ref='{ref}'][@pin='{pin}']")
        if node.get("pinfunction") != function or node.get("pintype") != kind:
            raise ValueError(f"Changed function at {ref}.{pin}: {node.get('pinfunction')}, {node.get('pintype')}")
    return sum(len(group.split()) for group in SIGNALS.values()) + len(RAILS)


def test(path):
    tree = ET.parse(path)
    count = check_groups(tree)
    tested = 0

    def reject(case):
        nonlocal tested
        try:
            check_groups(tree)
        except ValueError:
            tested += 1
        else:
            raise AssertionError("Accepted " + case)

    def net(name):
        return tree.find(f"./nets/net[@name='{name}']")

    def disconnect(name, endpoint):
        ref, pin = endpoint.split(".")
        group = net(name)
        node = group.find(f"node[@ref='{ref}'][@pin='{pin}']")
        group.remove(node)
        reject("disconnected " + endpoint)
        group.append(node)

    for name, group in SIGNALS.items():
        for endpoint in group.split():
            disconnect(name, endpoint)
    for endpoint, name in RAILS.items():
        disconnect(name, endpoint)
    if count != tested:
        raise AssertionError("Incomplete disconnect coverage")
    for ref in DNP:
        part = tree.find(f"./components/comp[@ref='{ref}']")
        flag = part.find("property[@name='dnp']")
        part.remove(flag)
        reject("population of " + ref)
        part.append(flag)
    value = tree.find("./components/comp[@ref='R622']/value")
    saved, value.text = value.text, "10k 1% pilot video default ON"
    reject("old trial pullup substitution")
    value.text = saved
    disable, enable = net("FC_VIDEO_DISABLE"), net("VIDEO_EN")
    pb8 = disable.find("node[@ref='U101']")
    for group in (disable, enable):
        extra = deepcopy(pb8)
        group.append(extra)
        reject("duplicate PB8 endpoint")
        group.remove(extra)
    for attr in ("ref", "pin", "pintype", "pinfunction"):
        original = pb8.attrib.pop(attr)
        reject("PB8 missing " + attr)
        pb8.set(attr, original)
    for parent, elem in ((tree.find("./nets"), enable),
                         (tree.find("./components"), tree.find("./components/comp[@ref='R622']"))):
        extra = deepcopy(elem)
        parent.append(extra)
        reject("duplicate " + elem.tag)
        parent.remove(extra)
    r105 = disable.find("node[@ref='R105']")
    for node in (pb8, r105):
        disable.remove(node)
        enable.append(node)
    reject("former direct PB8 connection")
    for node in (pb8, r105):
        enable.remove(node)
        disable.append(node)
    pilot_count = tested - count
    switch = tree.find("./components/comp[@ref='U304']")
    for query, attr in (("footprint", None), ("datasheet", None),
                        ("fields/field[@name='MPN']", None), ("fields/field[@name='Manufacturer']", None),
                        ("fields/field[@name='Footprint']", None), ("fields/field[@name='Datasheet']", None),
                        ("property[@name='MPN']", "value"), ("property[@name='Manufacturer']", "value"),
                        ("libsource", "lib"), ("libsource", "part")):
        item = switch.find(query)
        if attr:
            prev = item.get(attr)
            item.set(attr, "unexpected")
            reject("altered gate " + query)
            item.set(attr, prev)
        else:
            prev, item.text = item.text, "unexpected"
            reject("altered gate " + query)
            item.text = prev
    for ref, ball in ([("U1301", b) for b in BALLS] + [(r, p) for r, p, _, _ in ROLES]):
        node = tree.find(f"./nets/net/node[@ref='{ref}'][@pin='{ball}']")
        for attr in ("pinfunction", "pintype"):
            original = node.attrib[attr]
            node.set(attr, "unexpected")
            reject("wrong " + attr + " at " + ref + "." + ball)
            node.set(attr, original)
    for ref in DECODER:
        part = tree.find(f"./components/comp[@ref='{ref}']")
        flag = ET.SubElement(part, "property", name="dnp")
        reject("removed decoder part " + ref)
        part.remove(flag)
        value = part.find("value")
        saved, value.text = value.text, "changed"
        reject("decoder substitution " + ref)
        value.text = saved
    check_groups(tree)
    print(f"PASS {count} endpoints across {len(SIGNALS)} signal groups and {len(RAILS)} rail pins")
    print(f"PASS {count} disconnects and {pilot_count} pilot and {tested-count-pilot_count} decoder and memory fault cases")
    print("PB8 reserved on FC_VIDEO_DISABLE. No physical isolation claim.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("netlist")
    test(parser.parse_args().netlist)
