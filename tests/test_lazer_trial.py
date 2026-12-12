# Project LAZER, unofficial modification. GPL v3 with the additional terms in NOTICE.
import json
from pathlib import Path
import sys
import tempfile
import unittest

import test_garage_aircraft_call as call

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import lazer_trial as lt  # noqa: E402
import lazer_activation as activation  # noqa: E402

g = lt.g
SPOT = '01c675fb:ambient:0'


class ParkingTrial(unittest.TestCase):
    def test_registration_isolated(self):
        data = self.copies['B-catalogue']
        variants, manifest = lt.registration_trials(data, SPOT)
        self.assertEqual(variants['B-shared'], data)
        for name, owner in [('jason', 0x072b3ff4), ('lucia', 0xd058819f)]:
            out = variants['owner-' + name]
            self.assertEqual(manifest['replacements'][name], g._s32(owner))
            self.assertEqual(g.fl.Save(data).text(g.SEC_VEH), g.fl.Save(out).text(g.SEC_VEH))
            self.assertEqual(lt.inventory(g.fl.Save(out))[g.K_VEH][g.V_OWNER]['$data'], [g._s32(owner)])
            with self.assertRaises(ValueError):
                lt.registration_trials(out, SPOT)
        for source in [self.base, self.copies['A-proxy']]:
            with self.assertRaises(ValueError):
                lt.registration_trials(source, SPOT)

    def test_tracking_comparison(self):
        data = self.copies['B-catalogue']
        serial = lt.inventory(g.fl.Save(data))[g.K_VEH][g.V_SERIAL]['$data'][0]

        def fixture(active):
            save = g.fl.Save(data)
            wrap = {k: [{g.K_TRACK_SERIAL: serial}] if active else []
                    for k in (g.K_TRACK_PERSONAL, g.K_TRACK_WORLD, g.K_TRACK_LAST)}
            doc = {g.SCRIPT: {g.fl.key(g.SEC_TRACK): {g.K_TRACK_WRAP: wrap}}}
            return call.synth.container([(e[0], t) for e, t in zip(save.ents, save.secs)
                                         if e[0] != g.SEC_TRACK] + [(g.SEC_TRACK, json.dumps(doc).encode())])

        entry, = activation.compare(fixture(False), fixture(True))
        self.assertEqual(entry['before']['personal'], [])
        self.assertEqual(entry['after']['personal'], [0])
        self.assertEqual(entry['after']['world'], [0])
        self.assertEqual(entry['after']['lastDriven'], [0])
        self.assertFalse(entry['childrenChanged'] or entry['orderedPartsChanged'])
        self.assertNotIn(str(serial), json.dumps(entry))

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
