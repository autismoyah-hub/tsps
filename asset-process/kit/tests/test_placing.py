"""osrs.py scenery placing: a strewn place and a heaped one are told apart, and a real one is not marked."""
import unittest
from osrskit import placing as P
name, foot = (lambda l: f'thing{chr(97 + l)}x'), (lambda l: (1, 1))
class Placing(unittest.TestCase):
    def test_heaps_and_turns(s):
        strewn = [(i % 3, 2 + 5 * (i % 4), 2 + 5 * (i // 4), 10, 0) for i in range(16)]; heaped = [(i % 3, 1 + 9 * (i // 8) + i % 2, 1 + i % 8 // 2, 10, i) for i in range(16)]
        a, b = (P.measure((24, 24), {}, q, name, foot) for q in (strewn, heaped))
        s.assertEqual((a['touch'], a['heap'], a['turn']), (0, 0, 100)); s.assertEqual((b['touch'], b['heap'], b['turn']), (100, 100, 25)); s.assertLess(b['even'], a['even'])
        s.assertIn('touch', P.show(a)); loose = P.measure((24, 24), {}, heaped + [(1, 20, 3, 10, 1), (2, 18, 9, 10, 2)], name, foot); s.assertNotIn('touch', P.show(loose))          # all touching is rare too
    def test_few(s): s.assertIsNone(P.measure((9, 9), {}, [(1, 1, 1, 10, 0)], name, foot))
    def test_walls(s):
        m = P.measure((30, 9), {}, [(5, x, 0, 0, 3) for x in range(20)] + [(1, x, 0, 10, x) for x in range(5)], name, foot); s.assertEqual((m['run'], m['wall0']), (20, 100))
    def test_real(s):
        m = P.measure(*P.real(3232, 6080, 0, 24, 24), lambda l: l, P._foot); s.assertGreater(m['n100'], 6); s.assertLess(m['turn'], 60)
if __name__ == '__main__': unittest.main()
