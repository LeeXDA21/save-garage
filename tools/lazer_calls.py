# Project LAZER, unofficial modification. GPL v3 with the additional terms in NOTICE.
"""Index literal native calls and explicit script edges. No game code is exported."""
import argparse
from collections import defaultdict, Counter
import json
from pathlib import Path
import re

TARGETS = {
    '73ECAFC5B85FCEBB': 'capability', '7F0389929C8724FE': 'entries',
    'DE8970004F3DF5DE': 'item', '32C7CD23EFE8A7D4': 'current', '3D3C62558A3AA67C': 'select',
    'B68DFF497791C813': 'air', 'D69AB11FF2A2EE6A': 'wheels', '5F709C16F2C4A451': 'height',
    'E0A329F24C24000F': 'gear', '535078529427C5E3': 'plane', 'B9A1D69F41F0839E': 'class',
    '6CAB093019D8AB2F': 'driverIndex', '8F49AC9944BF22DD': 'seatOccupant',
    'F863094301664992': 'disableControl', 'B9DE77E58B70307F': 'layout',
}
GROUND = {
    '6A8DA5B50C5DE432': 'pressed', 'E224B6D0A7FBE8EF': 'justPressed',
    'ACD84A9C13C36472': 'controlNormal', '0C7788229B711C18': 'released',
    'DDD5FF1AB18934A8': 'occupiedSeat', 'D86446245C11B5F8': 'pedInVehicle',
    'D33613CFE552CF8A': 'engineRunning', '3465D18749B305EB': 'engineSet',
    '8CECADBE873CCEE5': 'stopped', '5ACC207E04945AEF': 'speed',
    '95BE623A0D24F67E': 'speedVector', '27306B56B7FA2D4E': 'velocity',
    '33E332430C7D36D3': 'transportFlagRead', 'D9CCAFF54577E7DE': 'transportFlagWrite',
}
TARGETS.update(GROUND)
CORE = {'capability', 'entries', 'item', 'current', 'select'} | set(GROUND.values())
INPUTS = {'584ccc0e', 'ac4bd4f1', '24e94299', '11688409', 'be5c3737', 'c0d874e5'}
# Exact-case and lowercase JOAAT candidates. A literal alone cannot establish an active binding.
MOTION_INPUTS = {
    'PLANE_THROTTLE_UP': ('65e3ba73', '0a51c67e'), 'PLANE_THROTTLE_DOWN': ('c133ef82', '658c5d4e'),
    'FLY_THROTTLE_UP': ('ce160df3', '7232bab3'), 'FLY_THROTTLE_DOWN': ('07bfd1b1', '084dff95'),
    'ACCELERATE': ('02dc27ec', '5b9fd4e2'), 'BRAKE': ('3217e4bd', '6e1f639b'),
    'HANDBRAKE': ('0c1c2a6c', '65d24c98'),
}
INPUTS.update(key for pair in MOTION_INPUTS.values() for key in pair)
BRANCHES = {'f3f50cf3': 'vehicleweapons', '803e392c': 'weapons'}
HEADER = re.compile(r'^(?:var\d*|void) func_([0-9a-f]+)\(')
CALL = re.compile(r'\b(?:m([0-9a-f]{8})::)?func_([0-9a-f]+)\(')
NATIVE = re.compile(r'\b0x([0-9a-fA-F]{16})\(')
NUMBER = re.compile(r'(?<![\w.])-?(?:0x[\da-fA-F]{8}|\d{8,10})\b')


def index(root):
    sites, parents, children = defaultdict(list), defaultdict(set), defaultdict(set)
    counts, files, branches = Counter(), {}, defaultdict(list)
    for file in sorted(root.glob('prog*_????????.c')):
        module = file.stem.split('_')[-1]
        files[module] = file.name
        owner = None
        with file.open(encoding='utf-8-sig') as src:
            for line_no, line in enumerate(src, 1):
                match = HEADER.match(line)
                if match:
                    owner = module + ':' + match[1]
                    continue
                if not owner:
                    continue
                if 'func_' in line:
                    for mod, func in CALL.findall(line):
                        target = (mod or module) + ':' + func
                        parents[target].add(owner)
                        children[owner].add(target)
                if '0x' in line:
                    for h in NATIVE.findall(line):
                        name = TARGETS.get(h.upper())
                        if name:
                            counts[name] += 1
                            sites[owner].append((line_no, name))
                if len(line) >= 8:
                    for token in NUMBER.findall(line):
                        value = int(token, 16 if 'x' in token else 10) & 0xffffffff
                        key = '%08x' % value
                        if key in INPUTS:
                            sites[owner].append((line_no, 'input:' + key))
                        if key in BRANCHES:
                            branches[owner].append((line_no, BRANCHES[key]))
    if not files:
        raise ValueError('No progN_HASH.c files')
    def related(node, edges):
        seen = {node}
        frontier = {node}
        matches = {}
        for depth in (1, 2):
            frontier = {n for f in frontier for n in edges.get(f, ())} - seen
            seen.update(frontier)
            for f in sorted(frontier):
                if f in sites:
                    matches[f] = [depth, sites[f]]
        return matches
    rows = {}
    for f, hits in sorted(sites.items()):
        if any(name in CORE or name == 'air' or name.startswith('input:') for _, name in hits):
            rows[f] = dict(hits=hits, callers=sorted(parents[f]), upstream=related(f, parents),
                           downstream=related(f, children))
    return dict(files=files, nativeCounts=counts, functions=rows, branchLiterals=branches)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scripts', type=Path)
    print(json.dumps(index(parser.parse_args().scripts), indent=2))
