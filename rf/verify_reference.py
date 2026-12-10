#!/usr/bin/env python3
"""Verify ELRS upstream reference provenance and interface contract.

Does not count as the native RF schematic, a functioning receiver, or a
manufacturer qualification. `git submodule update --init` fetches source.
"""
from __future__ import annotations
import configparser
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
CONTRACT=ROOT/'rf/elrs_reference_contract.json'
SUB='third_party/anyleaf-elrs'

def check():
    data=json.loads(CONTRACT.read_text())
    cfg=configparser.ConfigParser()
    assert cfg.read(ROOT/'.gitmodules')
    section=f'submodule "{SUB}"'
    assert cfg[section]['path']==SUB
    assert cfg[section]['url']==data['upstream']['repository']+'.git'
    tree=subprocess.check_output(['git','ls-tree','HEAD',SUB],cwd=ROOT,text=True)
    assert re.search(r'\b160000\s+commit\s+'+data['upstream']['revision']+r'\s+'+SUB+r'$',tree.strip()),tree
    fc=(ROOT/'rev-a5-source/flight/pin-resource-allocation.csv').read_text()
    assert 'FC_ELRS_RX' in fc and 'FC_ELRS_TX' in fc
    assert data['fc_interface']['net_elrs_tx_to_flight_rx']=='FC_ELRS_RX'
    assert data['fc_interface']['net_flight_tx_to_elrs_rx']=='FC_ELRS_TX'
    assert data['fc_interface']['must_be_independent_of_ai_power']
    assert data['power']['do_not_feed_reference_buck_from_3v3_without_regulator_validation']
    refroot=ROOT/SUB
    populated=(refroot/'kicad files/single radio schematic.kicad_sch').is_file()
    if populated:
        text=(refroot/'kicad files/single radio schematic.kicad_sch').read_text()
        assert all(part in text for part in ('SX1280','ESP8285','SE2431'))
        assert (refroot/'LICENSE').read_text().startswith('Copyright 2023 AnyLeaf LLC')
    # Never claim a source submodule constitutes a connected RF section.
    assert not data['validation']['reference_netlist_imported_to_aio']
    assert not data['validation']['integrated_rf_schematic_native_erc']
    print('PASS: source pinned, license cited, CRSF interface/failsafe contract defined')
    print(f'UPSTREAM SOURCE PRESENT: {populated} (fetch with git submodule update --init)')
    print('RF INTEGRATION: BLOCKED — submodule is design reference only')

if __name__=='__main__':
    try: check()
    except (AssertionError,ValueError,OSError,subprocess.CalledProcessError) as exc:
        print('FAIL:',exc,file=sys.stderr);sys.exit(2)
