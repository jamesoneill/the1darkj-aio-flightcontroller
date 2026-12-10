#!/usr/bin/env python3
"""Offline regression, not native ERC. Test actual pin-to-wire-to-label endpoints."""
import sys, unittest, csv, collections
from pathlib import Path
import generate_elrs_sheet as gen
R=gen.R; I=gen.I
sys.path.insert(0,str(I))
from sexpr_audit import parse,children,one,pt,audit
from pin_connect_audit import pincoord,audit as pin_audit
SHEET=I/'revb0/10-elrs-rf.kicad_sch'

def actual_graph():
    d=parse(SHEET.read_text())
    syms={x[1]:x for x in children(one(d,'lib_symbols'),'symbol')}
    labs={pt(one(x,'at')):x[1] for x in children(d,'global_label')}
    wires=collections.defaultdict(list)
    for w in children(d,'wire'):
        a,b=map(pt,children(one(w,'pts'),'xy'));wires[a].append(b);wires[b].append(a)
    ncs={pt(one(x,'at')) for x in children(d,'no_connect')};out={}
    for x in children(d,'symbol'):
        ref=next(p[2] for p in children(x,'property') if p[1]=='Reference')
        pos=tuple(map(float,one(x,'at')[1:]));pins=[p for s in children(syms[one(x,'lib_id')[1]],'symbol') for p in children(s,'pin')]
        for p in pins:
            num=one(p,'number')[1];coord=pincoord(p,pos); ends=wires[coord]
            if coord in ncs:
                assert not ends;out[ref,num]=None
            else:
                assert len(ends)==1 and ends[0] in labs,(ref,num,coord,ends)
                out[ref,num]=labs[ends[0]]
    return out

class TestRF(unittest.TestCase):
    @classmethod
    def setUpClass(cls):gen.build();cls.graph=actual_graph()
    def test_source_snapshot(self):
        # FNV-1a32 over lexically sorted rows, independently computed from the two pinned GitHub blobs.
        s='\n'.join(sorted(x for x in (R/'rf/anyleaf-single-radio-padmap.tsv').read_text().splitlines() if x and not x.startswith('#')))+'\n';h=2166136261
        for b in s.encode():h=((h^b)*16777619)&0xffffffff
        self.assertEqual((len(s),h),(4783,0xd32aa518))
    def test_geometry(self):
        a=audit(SHEET);p=pin_audit(SHEET)
        self.assertEqual((a['wires'],a['labels'],p['pin_total'],p['components']),(155,155,169,46));self.assertFalse(a['copper_short_conflicts']);self.assertFalse(a['labels_not_on_wires']);self.assertFalse(p['unconnected_pin_count']);self.assertFalse(p['unknown_symbols'])
    def test_every_pad_matches_source_mapping(self):
        expected={(gen.refmap(ref),n):gen.mapped(ref,net) for ref,val,fp,pins in gen.source() if ref not in gen.SKIP for n,pin,net in pins}
        self.assertEqual(self.graph,expected)
    def test_crossed_uart_direction(self):
        self.assertEqual(self.graph['U1003','25'],'FC_ELRS_TX');self.assertEqual(self.graph['U1003','26'],'FC_ELRS_RX')
        fc=(I/'03-flight-imu.kicad_sch').read_text()
        for n in ('FC_ELRS_TX','FC_ELRS_RX'):self.assertIn(f'(global_label "{n}"',fc)
    def test_rf_and_clock(self):
        g=self.graph
        for a,b in [(('U1002','22'),('U1004','1')),(('U1004','3'),('U1006','6')),(('U1002','4'),('Y1002','1')),(('U1002','6'),('Y1002','3')),(('U1006','15'),('L1002','1')),(('U1006','13'),('L1003','1')),(('L1002','2'),('J1001','1')),(('L1003','2'),('J1008','1'))]:self.assertEqual(g[a],g[b]);self.assertIsNotNone(g[a])
    def test_power_hold(self):
        self.assertNotIn('VBAT',self.graph.values());self.assertNotIn('+3V3_FC',self.graph.values());self.assertFalse(any('AI' in n for n in self.graph.values() if n));self.assertEqual(self.graph['U1002','15'],'+3V3_ELRS');self.assertEqual(self.graph['U1006','22'],'+3V3_ELRS');self.assertNotIn(('U1001','1'),self.graph);self.assertEqual(self.graph['J1004','1'],'+3V3_ELRS')
    def test_root_and_reference_uniqueness(self):
        root=parse((I/(gen.PROJECT+'.kicad_sch')).read_text());self.assertEqual(len(children(root,'sheet')),12)
        paths=[next(p[2] for p in children(x,'property') if p[1]=='Sheetfile') for x in children(root,'sheet')];self.assertIn('revb0/10-elrs-rf.kicad_sch',paths)
        refs=set(r for r,p in self.graph)
        for path in I.glob('[0-9][0-9]-*.kicad_sch'):
            d=parse(path.read_text()); old={next(p[2] for p in children(x,'property') if p[1]=='Reference') for x in children(d,'symbol')};self.assertFalse(refs&old)
    def test_known_unresolved_pads_not_hidden(self):
        self.assertEqual(sum(n is None for n in self.graph.values()),14)
        self.assertIsNone(self.graph['U1003','5']);self.assertEqual(self.graph['U1003','2'],'ELRS_ANT_TRACE')
        self.assertNotIn(('U1004','5'),self.graph)
        for n in ('3','4','5','7','8','17'):self.assertIsNone(self.graph['U1006',n])
if __name__=='__main__':unittest.main(verbosity=2)
