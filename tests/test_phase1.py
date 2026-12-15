import unittest
from scoring import compare, evaluate, pairs, savings, select, stable, pair_report
from manifests import choose, digest
from preflight import direct, parse


class Protocol(unittest.TestCase):
    def test_thin(self):
        # Artificial keys exercise the sampling layer, independently of the parser.
        depths = {f'{i:07d}=x':2 for i in range(3)}
        depths.update({f'{i:09d}=x':13 for i in range(40)})
        chosen = choose('0038',9,depths)
        self.assertEqual(len(chosen),32)
        self.assertEqual(list(chosen.values()).count('cross-size'),13)
        self.assertEqual(chosen,choose('0038',9,dict(reversed(list(depths.items())))))
        self.assertEqual(len(choose('0584',7,dict(list(depths.items())[:22]))),22)

    def test_hash(self):
        import hashlib
        self.assertEqual(digest('0218',7,9,'audit-0218','a+b'),
                         hashlib.sha256(b'LC1|0218|7|9|audit-0218|a+b').digest())

    def test_tie(self):
        solo = list('abcdefgh')
        scores = dict(zip(solo, [5,5,4,3,2,1,1,0]))
        scores.update({p:10 for p in pairs(solo)})
        f = select(solo,scores)
        self.assertEqual(f['W'],'a+b')
        self.assertEqual(len(f['R_list']),21)
        self.assertEqual(len(f['G_list']),13)
        self.assertEqual(len(f['ties']),28)

    def test_thresholds(self):
        self.assertFalse(compare(100,15,4,95,95))
        self.assertTrue(compare(100,16,1,95,95))
        self.assertFalse(compare(100,16,0,95,95))
        self.assertFalse(compare(100,16,1,96,95))
        self.assertFalse(compare(0,0,0,0,0))

    def test_dropping_reoptimizes(self):
        f = dict(W='a+b', R='c+d', G='c+e', R_list=['c+d','d+e'], G_list=['c+e'])
        saved = {'a':[0]*5,'b':[0]*5,'c':[0]*5,'d':[0]*5,'e':[0]*5,
                 'a+b':[5,1,1,1,1], 'c+d':[5,0,0,0,0],'d+e':[0,1,1,1,1],'c+e':[0]*5}
        keys = list('vwxyz')
        r = evaluate(keys,saved,f,'T')
        self.assertTrue(r['full']['margins_pass'])
        self.assertEqual(r['reduced']['R'],'d+e')
        self.assertFalse(r['test1'])
        self.assertTrue(r['test2'])
        self.assertFalse(evaluate(keys,saved,f,'H')['test1'])
        cap = evaluate(keys,saved,f,'cap')
        self.assertTrue(cap['test1'])
        self.assertTrue(stable(cap,{11:cap,13:cap}))
        self.assertIsNone(stable(cap,{11:cap}))

    def test_breadth(self):
        f = dict(W='a+b', R='c+d', G='c+d', R_list=['c+d'], G_list=['c+d'])
        for n, positives, stage, expected in [(500,2,'T',False),(500,5,'T',True),
               (501,5,'T',False),(2000,19,'H',False),(2000,20,'H',True)]:
            saved = {k:[0]*n for k in ['a','b','c','d','c+d']}
            saved['a+b']=[1]*positives+[0]*(n-positives)
            r=evaluate(list(range(n)),saved,f,stage)
            self.assertEqual(r['test1'],expected)
            self.assertEqual(r['removed'],0)

    def test_direct(self):
        rule = [(parse('**xyx'),parse('*xy'))]
        self.assertTrue(direct(parse('*z**xyx'),parse('*z*xy'),rule))
        self.assertFalse(direct(parse('*z**xyz'),parse('*z*xy'),rule))

    def test_toy(self):
        s = savings([3],{'a':[3],'b':[3],'a+b':[2]})
        row = pair_report([3],s,'a+b',{k:sum(v) for k,v in s.items()})
        self.assertEqual((row['P'],row['N'],row['hidden']),(1,1,1))
        with self.assertRaises(ValueError):
            savings([3],{'a':[3],'b':[3],'a+b':[1]})
