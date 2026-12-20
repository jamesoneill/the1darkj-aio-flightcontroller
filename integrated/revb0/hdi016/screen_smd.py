"""Inventory the placed SMD land dimensions using KiCad 10's effective outer copper."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path

import pcbnew as k


def inspect(board):
    # The current design has a single identified BGA with a separate supplier
    # diameter/finish rule. Keep all other FPIDs in the general SMD screen.
    bga = 'the1darkj-RevB0-AI:STM32N657Z0H3Q_VFBGA142_DRAFT'
    inventory = Counter()
    small = Counter()
    for footprint in board.GetFootprints():
        reference = footprint.GetReference()
        fpid = footprint.GetFPID()
        bga_footprint = f'{fpid.GetLibNickname()}:{fpid.GetLibItemName()}' == bga
        for pad in footprint.Pads():
            if pad.GetAttribute() != k.PAD_ATTRIB_SMD:
                continue
            for layer in (k.F_Cu, k.B_Cu):
                if not pad.IsOnLayer(layer):
                    continue
                # Include the actual copper primitives of a custom pad. Its
                # anchor size alone need not represent the solder land.
                copy = pad.Duplicate()
                copy.SetOrientationDegrees(0)
                bounds = copy.GetEffectiveShape(layer).BBox()
                width, length = sorted((bounds.GetWidth(), bounds.GetHeight()))
                if bga_footprint:
                    if pad.GetShape(layer) != k.PAD_SHAPE_CIRCLE or width != length:
                        raise ValueError(f'Review BGA geometry at {reference}.{pad.GetNumber()}')
                    inventory[f'U1301 BGA diameter {width / 1e6:.3f} mm'] += 1
                else:
                    inventory['general outer SMD lands'] += 1
                    if width < 250000:
                        small[reference, width, length] += 1
    return inventory, small


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board', type=Path)
    path = parser.parse_args().board.resolve(strict=True)
    print(f'KiCad {k.GetBuildVersion()}, {path.name}, SHA-256 {sha256(path.read_bytes()).hexdigest()}')
    inventory, small = inspect(k.LoadBoard(str(path)))
    for label, count in sorted(inventory.items()):
        print(f'{count} {label}')
    for (reference, width, length), count in sorted(small.items()):
        print(f'{reference}: {count} at {width/1e6:.3f} x {length/1e6:.3f} mm')
    print(f'{sum(small.values())} general SMD lands below 0.250 mm in either dimension.')
    print('Dimensional inventory only. Specific package acceptance requires manufacturer review.')


if __name__ == '__main__':
    main()
