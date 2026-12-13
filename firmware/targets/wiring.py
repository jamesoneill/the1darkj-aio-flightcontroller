"""Check the exact Rev B0 PMW, downward ToF and pilot-video signal groups in KiCad XML."""
from collections import Counter
import argparse
import xml.etree.ElementTree as ET

SIGNALS = {
    "PMW_CS_N": "IF1.6 R505.2 U101.29 U503.19",
    "PMW_MOTION_N": "IF1.8 U101.39 U503.15",
    "PMW_RESET_N": "IF1.7 R504.2 U101.46 U503.7",
    "SPI2_MISO": "IF1.5 R503.2 U101.27 U503.18",
    "SPI2_MOSI": "IF1.4 U101.28 U503.16",
    "SPI2_SCK": "IF1.3 R502.2 U101.26 U503.17",
    "I2C2_SCL": "IF1.9 J501.3 R506.2 U101.35 U504.10",
    "I2C2_SDA": "IF1.10 J501.4 R507.2 U101.23 U504.9",
    "TOF_DOWN_XSHUT": "IF1.11 R508.2 U101.3 U504.5",
    "VIDEO_EN": "Q620.3 R105.1 R622.2 U101.45 U620.2",
}


def key(node):
    return node.attrib["ref"] + "." + node.attrib["pin"]


def check_groups(tree):
    if not (tree.findtext("./design/tool") or "").startswith("Eeschema "):
        raise ValueError("Expected a native KiCad XML export")
    nets = tree.findall("./nets/net")
    all_nodes = Counter(key(node) for net in nets for node in net.findall("node"))
    for net, group in SIGNALS.items():
        named = [n for n in nets if n.get("name") == net]
        if len(named) != 1:
            raise ValueError("Missing or duplicated net " + net)
        expected = group.split()
        if (sorted(key(node) for node in named[0].findall("node")) != sorted(expected)
                or any(all_nodes[k] != 1 for k in expected)):
            raise ValueError("Changed endpoints for " + net)
    return sum(len(group.split()) for group in SIGNALS.values())


def test(path):
    tree = ET.parse(path)
    count = check_groups(tree)
    tested = 0
    for name in SIGNALS:
        for node in tree.findall(f"./nets/net[@name='{name}']/node"):
            original = node.attrib["ref"]
            node.set("ref", "disconnected")
            try:
                check_groups(tree)
            except ValueError as error:
                if name not in str(error):
                    raise
            else:
                raise AssertionError("Disconnection passed for " + name)
            finally:
                node.set("ref", original)
            tested += 1
    if count != tested:
        raise AssertionError("Incomplete test")
    print(f"PASS {count} endpoints across {len(SIGNALS)} groups and {tested} disconnects")
    print("PB8 remains electrically connected to VIDEO_EN. No physical isolation claim.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("netlist")
    test(parser.parse_args().netlist)
