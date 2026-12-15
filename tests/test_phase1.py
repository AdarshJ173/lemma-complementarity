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


class CheckerIO(unittest.TestCase):
    def test_held_domains(self):
        from checker import verify_rows, blinded
        from jobs import jobs_for, request, audit_union
        pool=list('abcdefgh')
        totals={k:8-i for i,k in enumerate(pool)}
        totals.update({p:10 for p in pairs(pool)})
        totals['g+h']=12
        f=select(pool,totals)
        jobs=jobs_for('H',pool,f)
        keys=[f't{i}' for i in range(40)]
        d={j:[3]*40 for j in jobs}
        d['g+h'][0]=2
        s=savings([3]*40,d)
        rows=verify_rows('0038',9,11,'H',keys,d,s,f)
        self.assertIn(('g+h',0),rows)
        self.assertEqual(len({r for r in rows if '+' not in r[0]}),20)
        q=list(blinded('0038',9,11,'H',keys,[3]*40,d,rows))
        self.assertEqual(q[-1][1][-2:],('',''))
        self.assertEqual(len(q[0][0]),6)
        self.assertEqual(len(request(pool, keys, jobs).splitlines()),2+8+40+len(jobs))
        audit=audit_union('0600',f,totals,{p:0 for p in pairs(pool)})
        self.assertTrue({f[k] for k in ('W','R','G','top2')}.issubset(audit))

    def test_comparison(self):
        import tempfile
        from pathlib import Path
        from checker import compare_files
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a', Path(d)/'b'
            a.write_bytes(b'id,value\nrow1,0\n')
            b.write_bytes(b'id,value\r\nrow1,0\r\n')
            self.assertEqual(compare_files(a,b),1)
            b.write_text('id,value\nrow1,1\n')
            with self.assertRaises(ValueError):
                compare_files(a,b)


class CrossImplementation(unittest.TestCase):
    def test_synthetic_frozen_selection(self):
        from phase1 import check_scores
        from jobs import jobs_for
        single=list('abcdefgh')
        keys=[str(i) for i in range(22)]
        base=[5]*len(keys)
        for stage in ('T','H','cap'):
            jobs=jobs_for(stage,single, None if stage=='T' else f, pairs(single))
            ds={job:[4 if 'a' in job else 5]*len(keys) for job in jobs}
            ds['g+h']=[3]*len(keys)
            sv=savings(base,ds)
            scores={k:sum(v) for k,v in sv.items()}
            if stage=='T':
                f=select(single,scores)
            result=evaluate(keys,sv,f,stage)
            reports={k:pair_report(base,sv,k,scores) for k in ds if '+' in k}
            check_scores(keys,base,ds,scores,f,result,reports,stage)
