# Project LAZER, unofficial modification. GPL v3 with the additional terms in NOTICE.
"""Compare B to a game-written manual save. Read-only. No IDs or positions in output."""
import argparse
from collections import Counter
import json
from pathlib import Path

from lazer_trial import g, require


def snapshot(data):
    save = g.fl.Save(data)
    view = g._view(save.text(g.SEC_INV))
    records = g.fl.payload(save.text(g.SEC_VEH), g.SEC_VEH)[g.K_RECORDS]
    tracking = json.loads(save.text(g.SEC_TRACK))[g.SCRIPT][g.fl.key(g.SEC_TRACK)][g.K_TRACK_WRAP]
    rows = view['vehicles']
    serials = Counter(r['cols'][g.V_SERIAL] & g.M32 for r in rows)
    keys = Counter(r['cols'][g.V_KEY] & g.M32 for r in rows)
    result = {}
    for row in rows:
        c = row['cols']
        serial, key = c[g.V_SERIAL] & g.M32, c[g.V_KEY] & g.M32
        if not serial or serials[serial] != 1:
            continue
        hits = [r for r in records if key and r[g.K_REC_ID] & g.M32 == key]
        raw = g._record_raw(hits[0]) if len(hits) == keys[key] == 1 else None
        parent = view['by_guid'][row['parent_guid']]['item']
        info = dict(model=g._record_model(raw), item=row['item'], owner=c[g.V_OWNER] & g.M32,
                    bits=c[g.V_BITS] & g.M32, parent=parent, property=c[g.V_PROP] & g.M32,
                    parking=c[g.V_PARK] & g.M32, personalStorage=parent == g.VEHICLE_STORAGE_PERSONAL)
        for field, col in [('personal', g.K_TRACK_PERSONAL), ('world', g.K_TRACK_WORLD),
                           ('lastDriven', g.K_TRACK_LAST)]:
            info[field] = [i for i, obj in enumerate(tracking[col])
                           if obj[g.K_TRACK_SERIAL] & g.M32 == serial]
        kids = view['kids'].get(row['guid'], ())
        children = Counter((r['item'], r['slot'], r.get('qty'), r.get('eq')) for r in kids)
        result[serial] = info, key, children, raw
    return result


def compare(before, after):
    first, second = snapshot(before), snapshot(after)
    planes = [s for s, v in first.items() if v[0]['model'] == 0xb39b0ae6]
    require(len(planes) == 1, 'need a single unambiguous LAZER in the baseline')
    report = []
    for serial, (old, key, kids, raw) in first.items():
        if serial != planes[0] and not old['personal']:
            continue
        entry = {'before': old}
        report.append(entry)
        if serial not in second:
            entry['match'] = 'missing or ambiguous serial'
            continue
        new, new_key, new_kids, new_raw = second[serial]
        entry.update(after=new, match='same serial', sameKey=key == new_key,
                     childrenChanged=kids != new_kids)
        if raw is not None and new_raw is not None:
            entry.update(recordChanged=raw != new_raw, specChanged=raw[16:20] != new_raw[16:20])
            words, new_words = g.record_words(raw), g.record_words(new_raw)
            if words is not None and new_words is not None:
                entry['orderedPartsChanged'] = words != new_words
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('resave', type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.baseline.read_bytes(), args.resave.read_bytes()), indent=2))
