# Project LAZER, unofficial modification. GPL v3 with the additional terms in NOTICE.
"""Build an offline parking trial in a new local directory. Never publish the output."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import garage as g  # noqa: E402


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def inventory(save):
    return json.loads(save.text(g.SEC_INV))[g.fl.CODE][g.fl.key(g.SEC_INV)][g.K_INVS][0]


def verify(a, b):
    """Prove that undoing the single expected ItemId change restores A exactly."""
    left, right = g.fl.Save(a), g.fl.Save(b)
    before = inventory(left)[g.K_VEH][g.I]['$data']
    after = inventory(right)[g.K_VEH][g.I]['$data']
    require(before.count(0x66a60ae5) == after.count(0x97f01789) == 1, 'ambiguous items')
    index = before.index(0x66a60ae5)
    require(after[index] == 0x97f01789, 'unexpected replacement')
    t = right.text(g.SEC_INV)
    start = t.index(b'"%s":' % g.K_VEH.encode(), g.money._main(t, 0)) + len(g.K_VEH) + 3
    offsets = {name: pos for name, pos, _ in g.fl.members(t, start)}
    restored = g.fl.typed_set(t, offsets[g.I], index, g._tok(after[index]), g._tok(before[index]))
    require(restored == left.text(g.SEC_INV), 'additional inventory change')
    require(left.build() == a and right.build() == b, 'unstable save')
    right.set_text(g.SEC_INV, restored)
    require(right.build() == a, 'unexpected change outside inventory')
    return index


def trial(data, spot):
    state = g.read(data)
    require(not state['problem'], 'unsupported input')
    require(any(s['id'] == spot and s['free'] and s['ambient'] and
                g.PROPERTIES[int(s['property'], 16)]['kind'] == 'safehouse'
                for s in state['spots']), 'choose free safehouse parking')
    require(not any(r['model'] == 'b39b0ae6' for r in state['aircraftReports']), 'existing LAZER')
    require(not any(v['item'] in ('66a60ae5', '97f01789') for v in state['vehicles']), 'item in use')
    results = {'control': data}
    for label, options in [('A-proxy', {'slotModel': 'c1e908d2'}), ('B-catalogue', {})]:
        add = dict(model='b39b0ae6', spot=spot, **options)
        out, _ = g.apply(data, {'experimental': True, 'add': [add]})
        result = g.read(out)
        require(not result['problem'], 'unreadable result')
        report, = [r for r in result['aircraftReports'] if r['model'] == add['model']]
        require(report.get('stockSpec') and report.get('stockWords') and
                report.get('link') == ('different item' if options else 'catalogue') and
                report.get('assignedItem') == ('66a60ae5' if options else '97f01789'),
                'unexpected LAZER build or association')
        require(any(v['spotId'] == spot and v['model'] == add['model'] for v in result['vehicles']),
                'unexpected parking')
        results[label] = out
    row = verify(results['A-proxy'], results['B-catalogue'])
    return results, dict(spot=spot, row=row, column=g.I, section=g.fl.hexid(g.SEC_INV),
                         old='66a60ae5', new='97f01789', recordCRC=report['crc32'],
                         sha256={k: digest(v) for k, v in results.items()})


def registration_trials(data, spot):
    """Start from the tested, shared B copy. Registration never forces active status."""
    state = g.read(data)
    cars = [c for c in state['vehicles'] if c['model'] == 'b39b0ae6']
    require(len(cars) == 1 and cars[0]['spotId'] == spot and cars[0]['ownerEdit']
            and cars[0]['item'] == '97f01789' and not cars[0]['tracked']
            and any(s['ambient'] and s['id'] == spot for s in state['spots']), 'need parked B')
    key = cars[0]['key']
    save = g.fl.Save(data)
    view = g._view(save.text(g.SEC_INV))
    row, = [v for v in view['vehicles'] if g.fl.hexid(v['cols'][g.V_KEY] & g.M32) == key]
    require(row['cols'][g.V_OWNER] == 0 and row['cols'][g.V_BITS] == g.PARKED_BITS, 'need shared B')
    results = {'B-shared': data}
    for name, owner in g.OWNER_MAP.items():
        request = {'experimental': True, 'owners': [{'key': key, 'owner': name}]}
        changed, _ = g.apply(data, request)
        candidate = g.fl.Save(changed)
        expected = json.loads(save.text(g.SEC_INV))
        table = expected[g.fl.CODE][g.fl.key(g.SEC_INV)][g.K_INVS][0][g.K_VEH]
        table[g.V_OWNER]['$data'][row['pos']] = g._s32(owner)
        require(json.loads(candidate.text(g.SEC_INV)) == expected, 'unexpected inventory change')
        check = g.fl.Save(data)
        check.set_text(g.SEC_INV, candidate.text(g.SEC_INV))
        require(check.build() == changed and candidate.build() == changed, 'unexpected container change')
        results['owner-' + name] = changed
    return results, dict(spot=spot, row=row['pos'], column=g.V_OWNER, old=0,
                         replacements={n: g._s32(v) for n, v in g.OWNER_MAP.items()},
                         sha256={k: digest(v) for k, v in results.items()})


def export(source, spot, folder, *, registration=False):
    require(source.name.startswith('SARC') and len(source.name) == 8 and source.name[4:].isdigit()
            and source.name != 'SARC0000', 'use a manual SARC slot')
    require(not folder.exists(), 'output already exists')
    require(source.resolve().parent not in folder.resolve().parents, 'use a separate output directory')
    require(Path(__file__).resolve().parents[1] not in folder.resolve().parents,
            'private saves must stay outside the repository')
    generate = registration_trials if registration else trial
    results, manifest = generate(source.read_bytes(), spot)
    folder.mkdir(parents=True, exist_ok=False)
    for name, data in results.items():
        dest = folder / name / source.name
        dest.parent.mkdir()
        with dest.open('xb') as stream:
            stream.write(data)
        require(dest.read_bytes() == data, 'copy verification failed')
    require(source.read_bytes() == results['B-shared' if registration else 'control'],
            'source changed during export')
    with (folder / 'manifest.json').open('x', encoding='utf-8') as stream:
        json.dump(manifest, stream, indent=2)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registration', action='store_true', help='compare character owners on parked B')
    parser.add_argument('source', type=Path)
    parser.add_argument('spot', help='safehouse parking ID, occupied by B for --registration')
    parser.add_argument('folder', type=Path, help='new private directory outside the source folder')
    args = parser.parse_args()
    export(args.source, args.spot, args.folder, registration=args.registration)
