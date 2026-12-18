from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from toy import create
from visible_scope import Audit, open_snapshot


class TestAudit(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)/"demo"
        create(self.folder)
        self.path=self.folder/'toy.sqlite'
        with closing(sqlite3.connect(self.path)) as db:
            db.executescript("""
                CREATE TABLE bare(x INTEGER);
                INSERT INTO bare VALUES(1);
                CREATE TABLE shadow(rowid);
                INSERT INTO shadow VALUES(9);
                CREATE TABLE "a.b" (c);
                CREATE TABLE a ("b.c");
                CREATE VIEW hidden AS SELECT * FROM item;
            """)
        db=open_snapshot(self.path)
        self.addCleanup(db.close)
        self.auditor=Audit(db)

    def score(self,pred,cols,gold=None,tables=None,expected=(1,1)):
        result=self.auditor.score(dict(predicted_sql=pred,reference_sql=gold or pred,
                                       visible_columns=cols,visible_tables=tables or []))
        self.assertEqual((result['ordinary_ex'],result['visible_scope_ex']),expected, result)
        self.assertIs(result['agreement'],True if expected[0] else None)
        return result

    def test_cli(self):
        output=subprocess.check_output([sys.executable,'-B',str(Path(__file__).with_name('visible_scope.py')),
                                        str(self.path),str(self.folder/'cases.jsonl')],text=True)
        rows=list(map(json.loads,output.splitlines()))
        self.assertEqual([(r['ordinary_ex'],r['visible_scope_ex'],r['replay']['status']) for r in rows],
                         [(1,1,'ok'),(1,0,'denied'),(0,0,'skipped')])

    def test_hidden_join_and_duplicate_names(self):
        query="SELECT i.label FROM item i JOIN shipment s ON i.id=s.item_id WHERE s.units>2"
        r=self.score(query,["item.label","shipment.id","shipment.item_id","shipment.units"],expected=(1,0))
        self.assertEqual(r['hidden_columns'],[('item','id')])
        self.score('SELECT id FROM item JOIN shipment ON item.id=shipment.item_id',[],
                   'SELECT 1',expected=(0,0))

    def test_count_star_marker(self):
        query='SELECT count(*) FROM item'
        r=self.score(query,[],expected=(1,0))
        self.assertEqual(r['hidden_tables'],['item'])
        self.score(query,[],tables=['item'])
        self.score(query,['item.label'])
        self.score('SELECT count(id) FROM item',[],tables=['item'],expected=(1,0))

    def test_rowid(self):
        self.score('SELECT rowid FROM item',['ITEM.ID'])
        self.score('SELECT rowid FROM item',['item.label'],expected=(1,0))
        for table,shown in [('bare','x'),('shadow','rowid')]:
            result=self.score('SELECT _rowid_ FROM '+table,[table+'.'+shown],'SELECT 1',expected=(1,0))
            self.assertTrue(result['audit']['unresolved'])

    def test_qualified_dots(self):
        with self.assertRaises(ValueError):
            self.score('SELECT c FROM "a.b"',['a.b.c'])
        self.score('SELECT c FROM "a.b"',[['a.b','c']])
        self.score('SELECT c FROM "a.b"',[['a','b.c']],expected=(1,0))

    def test_star_and_cte(self):
        self.score('SELECT * FROM item',['item.label'],expected=(1,0))
        self.score('WITH t AS (SELECT label AS name FROM item) SELECT name FROM t',['item.label'])
        self.score('SELECT label FROM item WHERE weight>2',['item.label'],expected=(1,0))

    def test_equivalent_different_columns(self):
        self.score("SELECT label FROM item WHERE id=1",['item.id','item.label'],
                   "SELECT label FROM item WHERE weight>2")

    def test_implicit_join_is_unsupported(self):
        for query in ('SELECT label FROM item JOIN shipment USING(id)',
                      'SELECT label FROM item NATURAL JOIN shipment'):
            r=self.score(query,['item.label'],expected=(1,0))
            self.assertEqual(r['audit']['status'],'unsupported')
        self.score("SELECT 'using' /* natural */ AS [natural] FROM item",['item.label'])

    def test_denials(self):
        before=self.path.read_bytes()
        for stmt in ("SELECT load_extension('never')","ATTACH 'x' AS db",'PRAGMA writable_schema=ON',
                     "SELECT * FROM hidden","SELECT * FROM sqlite_schema",
                     "SELECT 1; DELETE FROM item","WITH t AS (SELECT 1) DELETE FROM item"):
            r=self.score(stmt,[],'SELECT 1',expected=(0,0))
            self.assertNotEqual(r['ordinary']['status'],'ok')
        self.assertEqual(before,self.path.read_bytes())

    def test_invalid_reference_and_limit(self):
        with self.assertRaises(ValueError):
            self.score('SELECT 1',[],'SELECT bad_column FROM item')
        self.auditor.max_rows=1
        r=self.score('SELECT label FROM item',['item.label'],'SELECT 1',expected=(0,0))
        self.assertEqual(r['ordinary']['status'],'resource_limit')


if __name__=='__main__':
    unittest.main()
