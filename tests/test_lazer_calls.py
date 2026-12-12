# Project LAZER, unofficial modification. GPL v3 with the additional terms in NOTICE.
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import lazer_calls as trace


class FlightTrace(unittest.TestCase):
    def test_motion_literals(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
        import garage
        for suffix, pair in trace.MOTION_INPUTS.items():
            name = 'INPUT_VEH_' + suffix
            self.assertEqual(pair, tuple(garage.fl.hexid(garage.J(s)) for s in (name, name.lower())))
            self.assertTrue(set(pair) <= trace.INPUTS)

    def test_engine_and_motion_are_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'prog8_aaaaaaaa.c').write_text(
                'void func_a()\n0x3465D18749B305EB(v, 0xD33613CFE552CF8A(v) == 0, 1, 0);\n'
                'var func_b()\n0x5ACC207E04945AEF(v);\nfunc_c();\n'
                'var func_c()\n0x73ECAFC5B85FCEBB(v);\n')
            rows = trace.index(root)['functions']
        self.assertEqual(rows['aaaaaaaa:a']['hits'], [(2, 'engineSet'), (2, 'engineRunning')])
        self.assertEqual(rows['aaaaaaaa:c']['upstream'], {'aaaaaaaa:b': [1, [(4, 'speed')]]})

    def test_menu_identifiers(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
        import garage
        self.assertEqual({garage.fl.hexid(garage.J(name)): name for name in trace.BRANCHES.values()},
                         trace.BRANCHES)

    def test_program_scope_and_depth(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'prog1_aaaaaaaa.c').write_text(
                'void func_0()\nfunc_1();\n0xB68DFF497791C813(x);\n'
                'var2 func_1()\nmcccccccc::func_2();\n'
                'void func_2()\n0xDE8970004F3DF5DE(x);\n')
            (root / 'prog2_cccccccc.c').write_text(
                'var func_2()\n0x7F0389929C8724FE(a,b,c);\nvcall_0();\n')
            data = trace.index(root)
        f = data['functions']['cccccccc:2']
        self.assertEqual(f['callers'], ['aaaaaaaa:1'])
        self.assertEqual(f['upstream'], {'aaaaaaaa:0': [2, [(3, 'air')]]})
        self.assertEqual(f['downstream'], {})
        self.assertEqual(data['functions']['aaaaaaaa:2']['callers'], [])

    def test_control_literal_forms(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            h = 0xac4bd4f1
            (root / 'prog0_aaaaaaaa.c').write_text(
                f'var func_0()\nfoo({h}, {h-2**32}, 0xAC4BD4F1, 0x11111111AC4BD4F1);\n')
            self.assertEqual(trace.index(root)['functions']['aaaaaaaa:0']['hits'],
                             [(2, 'input:ac4bd4f1')] * 3)
