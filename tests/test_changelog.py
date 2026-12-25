import sys, tempfile, json, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from blog.changelog import load_entries,render

class ChangelogTests(unittest.TestCase):
    def test_live_data(self):
        data=load_entries()
        result=render(data)
        self.assertEqual(result['count'],str(len(data)))
        self.assertIn('id="month-',result['entries'])
        self.assertIn('data-change-kind=""',result['filters'])
        self.assertIn('datetime=',result['entries'])
        self.assertIn('#21',result['entries'])
    def test_reject_invalid(self):
        entry=dict(id='abc',date='2026-12-25',kind='fix',title='t',summary='s',links=[{'label':'一个','path':'notes/'}])
        variants=[[],[dict(entry,date='2026-02-30')],[entry,entry],[dict(entry,kind='oops')],[dict(entry,links=[{'label':'x','path':'../external'}])],[entry,dict(entry,id='def',date='2026-12-26')]]
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'c.json'
            for x in variants:
                path.write_text(json.dumps({'entries':x}))
                with self.assertRaises(ValueError):load_entries(path)

if __name__=='__main__':unittest.main()
