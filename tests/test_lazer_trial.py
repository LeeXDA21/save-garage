# Project LAZER, unofficial modification. GPL v3 with the additional terms in NOTICE.
import json
from pathlib import Path
import sys
import tempfile
import unittest

import test_garage_aircraft_call as call

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import lazer_trial as lt  # noqa: E402

g = lt.g
SPOT = '01c675fb:ambient:0'


class ParkingTrial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = call.Synthetic()
        fixture.setUp()
        cls.base = g.apply(fixture.base, {'experimental': True, 'properties': {
            'give': ['01c675fb'], 'ledger': False}})[0]
        cls.copies, cls.manifest = lt.trial(cls.base, SPOT)

    def test_retail_b_recipe(self):
        """Protect the save-side recipe flown on retail PS5. No runtime inference."""
        result = g.read(self.copies['B-catalogue'])
        report, = result['aircraftReports']
        vehicle, = [v for v in result['vehicles'] if v['model'] == 'b39b0ae6']
        self.assertEqual(vehicle['spotId'], '01c675fb:ambient:0')
        self.assertEqual((report['assignedItem'], report['link'], report['spec']),
                         ('97f01789', 'catalogue', 'dd5cc823'))
        self.assertEqual((report['bits'], report['preset']), ('00000020', '00000000'))
        self.assertEqual(report['trackers'], ['military'])
        self.assertTrue(report['stockWords'])
        self.assertEqual(report['wordCount'], 77)
        self.assertEqual(report['savedInventory']['childCount'], 0)

    def test_only_identity_changes(self):
        self.assertEqual(self.copies['control'], self.base)
        a, b = [g.fl.Save(self.copies[k]) for k in ('A-proxy', 'B-catalogue')]
        self.assertEqual(a.text(g.SEC_VEH), b.text(g.SEC_VEH))
        left, right = [json.loads(s.text(g.SEC_INV)) for s in (a, b)]
        items = left[g.fl.CODE][g.fl.key(g.SEC_INV)][g.K_INVS][0][g.K_VEH][g.I]['$data']
        self.assertEqual(items, [0x66a60ae5])
        items[0] = 0x97f01789
        self.assertEqual(left, right)

    def test_extra_changes_rejected(self):
        b = self.copies['B-catalogue']
        save = g.fl.Save(b)
        save.set_text(g.SEC_VEH, save.text(g.SEC_VEH) + b' ')
        with self.assertRaisesRegex(ValueError, 'outside inventory'):
            lt.verify(self.copies['A-proxy'], save.build())
        with self.assertRaises(ValueError):
            lt.verify(b, b)

    def test_wrong_location_and_duplicate(self):
        for source, spot in [(self.base, '72254fb4:0'), (self.base, 'bad'),
                             (self.copies['A-proxy'], SPOT),
                             (self.copies['B-catalogue'], '01c675fb:ambient:1')]:
            with self.assertRaises(ValueError):
                lt.trial(source, spot)

    def test_private_export_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / 'source' / 'SARC0001'
            src.parent.mkdir()
            src.write_bytes(self.base)
            out = Path(d) / 'output'
            lt.export(src, SPOT, out)
            with self.assertRaisesRegex(ValueError, 'already exists'):
                lt.export(src, SPOT, out)
            with self.assertRaisesRegex(ValueError, 'outside the repository'):
                lt.export(src, SPOT, Path(lt.__file__).parent / 'private-test-output')
            with self.assertRaises(ValueError):
                lt.export(src, SPOT, src.parent / 'output')
            self.assertEqual(src.read_bytes(), self.base)
            for name, data in self.copies.items():
                self.assertEqual((out / name / src.name).read_bytes(), data)
            self.assertEqual(json.loads((out / 'manifest.json').read_bytes()), self.manifest)
