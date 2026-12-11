# Project LAZER, unofficial modification. GPL v3 with the additional terms in NOTICE.
"""Synthetic aircraft diagnostics; no local save fixtures required."""
import copy
import json
import unittest
import zlib

import test_garage_aircraft_call as call
import garage as g


class AircraftReports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = call.Synthetic()
        fixture.setUp()
        cls.save, _ = g.apply(fixture.base, fixture.call())
        s = g.fl.Save(cls.save)
        cls.records = g.fl.payload(s.text(g.SEC_VEH), g.SEC_VEH)[g.K_RECORDS]
        cls.rows = g._view(s.text(g.SEC_INV))['vehicles']
        cls.rec = next(r for r in cls.records if g._record_model(g._record_raw(r)) == call.LAZER)

    def test_read_only_call(self):
        before = bytes(bytearray(self.save))
        report, = g.read(self.save)['aircraftReports']
        self.assertEqual((report['model'], report['spec'], report['catalogueItem']),
                         ('b39b0ae6', 'dd5cc823', '97f01789'))
        self.assertEqual((report['assignedItem'], report['link']), ('66a60ae5', 'different item'))
        self.assertEqual(report['location'], 'garage')
        self.assertTrue(report['stockWords'] and report['stockSpec'])
        self.assertEqual(report['trackers'], ['military'])
        self.assertFalse({'guid', 'plate', 'serial', 'raw', 'key'} & report.keys())
        self.assertEqual(self.save, before)
        self.assertEqual(g.fl.Save(self.save).build(), before)

    def test_bike_slot_differs_from_supported_call(self):
        rows = copy.deepcopy(self.rows)
        row, = [r for r in rows if r['cols'][g.V_KEY] & g.M32 == self.rec[g.K_REC_ID] & g.M32]
        self.assertTrue(g.aircraft_reports([self.rec], rows)[0]['allowedCallSlot'])
        row['item'] = row['cols'][g.I] = 0xa0abd19c
        self.assertFalse(g.aircraft_reports([self.rec], rows)[0]['allowedCallSlot'])
        row['item'] = row['cols'][g.I] = 0x97f01789
        report, = g.aircraft_reports([self.rec], rows)
        self.assertEqual(report['link'], 'catalogue')
        self.assertNotIn('allowedCallSlot', report)

    def test_inventory_evidence_keeps_slot_and_item_distinct(self):
        report, = g.read(self.save)['aircraftReports']
        self.assertEqual(report['savedInventory'], {'childCount': 0, 'entries': []})
        row, = self.rows
        shared = dict(item=42, slot=0xd7e2d44a, eq=False, qty=2, guid=99)
        hit = dict(item=0x750a50d2, slot=3, eq=True, qty=1)
        view = dict(invs=[{}], kids={row['guid']: [shared, hit, dict(item=1, slot=2)], 0: [hit]})
        report, = g.aircraft_reports([self.rec], self.rows, view)
        self.assertEqual(report['savedInventory'], dict(childCount=3, entries=[
            dict(item='0000002a', slot='d7e2d44a', quantity=2, equipped=False),
            dict(item='750a50d2', slot='00000003', quantity=1, equipped=True)]))
        self.assertEqual(report['wheel']['childHits'], ['750a50d2'])
        self.assertEqual(report['wheel']['runtimeAvailability'], 'not observable in save')
        for rows, source in [(self.rows, None), ([], view), (self.rows * 2, view)]:
            report, = g.aircraft_reports([self.rec], rows, source)
            self.assertNotIn('savedInventory', report)

    def test_lazer_call_only_substitutes_vehicle_item(self):
        fixture = call.Synthetic()
        fixture.setUp()
        request = fixture.call()
        del request['add'][0]['slotModel']
        own = g.fl.Save(g.apply(fixture.base, request)[0])
        inventory = json.loads(own.text(g.SEC_INV))
        items = inventory[g.fl.CODE][g.fl.key(g.SEC_INV)][g.K_INVS][0][g.K_VEH][g.I]['$data']
        self.assertEqual(items, [0x97f01789])
        for model in sorted(g.SLOT_CARS):
            with self.subTest(slot=g.model_label(model)):
                req = fixture.call(slotModel=g.fl.hexid(model))
                called = g.fl.Save(g.apply(fixture.base, req)[0])
                self.assertEqual([e[0] for e in called.ents], [e[0] for e in own.ents])
                self.assertEqual(len(own.secs), len(called.secs))
                for ent, before, after in zip(own.ents, own.secs, called.secs):
                    if ent[0] != g.SEC_INV:
                        self.assertEqual(before, after)
                items[0] = g.MODELS[model]['item']
                self.assertEqual(json.loads(called.text(g.SEC_INV)), inventory)

    def test_no_false_join(self):
        for records, rows, link in [([self.rec], [], 'unlinked'), ([self.rec], self.rows * 2, 'ambiguous'),
                                    ([self.rec] * 2, self.rows, 'ambiguous')]:
            reports = g.aircraft_reports(records, rows)
            self.assertEqual(len(reports), len(records))
            for report in reports:
                self.assertEqual(report['link'], link)
                self.assertNotIn('assignedItem', report)

    def test_bad_crc_and_unknown_spec(self):
        r = copy.deepcopy(self.rec)
        data = r[g.K_REC_BYTES]['$data']
        data[16] ^= 1
        self.assertEqual(g.aircraft_reports([r], self.rows), [])
        r[g.K_REC_CRC] = zlib.crc32(bytes(data))
        report, = g.aircraft_reports([r], self.rows)
        self.assertFalse(report['stockSpec'])
        self.assertTrue(report['stockWords'])

    def test_unrecognized_layout(self):
        r = copy.deepcopy(self.rec)
        data = r[g.K_REC_BYTES]['$data']
        data[26] = 99
        r[g.K_REC_CRC] = zlib.crc32(bytes(data))
        report, = g.aircraft_reports([r], self.rows)
        self.assertEqual(report['layout'], 'unknown')
        self.assertNotIn('stockWords', report)

    def test_wheel_ids_are_not_equipment(self):
        report, = g.read(self.save)['aircraftReports']
        self.assertEqual(report['wheel'], dict(wordHits=[], childHits=[], runtimeAvailability='not observable in save'))
        hits = g._wheel_evidence((0x750a50d2, 42), [{'item': 0x5aae9333}, {'item': 0xd7e2d44a}])
        self.assertEqual(hits['wordHits'], ['750a50d2'])
        self.assertEqual(hits['childHits'], ['5aae9333'])
        self.assertIsNone(g._wheel_evidence(None, None)['childHits'])

    def test_tracker_isolation(self):
        key = g.fl.hexid(self.rec[g.K_REC_ID] & g.M32)
        req = {'experimental': True, 'untrack': [key]}
        changed, _ = g.apply(self.save, req)
        self.assertEqual(g.apply(changed, req)[0], changed)
        before, after = map(g.fl.Save, (self.save, changed))
        self.assertEqual([a[0] for a in before.ents], [a[0] for a in after.ents])
        for ent, x, y in zip(before.ents, before.secs, after.secs):
            if ent[0] != g.SEC_VEH:
                self.assertEqual(x, y)
        recs = g.fl.payload(after.text(g.SEC_VEH), g.SEC_VEH)[g.K_RECORDS]
        self.assertEqual(len(recs), len(self.records))
        for a, b in zip(self.records, recs):
            if a == self.rec:
                self.assertEqual(g.record_words(g._record_raw(b)),
                                 tuple(w for w in g.record_words(g._record_raw(a)) if w != 0x6cfddd3e))
                self.assertEqual(g._record_raw(a)[16:26], g._record_raw(b)[16:26])
            else:
                self.assertEqual(a, b)
        report, = g.read(changed)['aircraftReports']
        self.assertEqual(report['trackers'], [])
        self.assertFalse(report['stockWords'])
