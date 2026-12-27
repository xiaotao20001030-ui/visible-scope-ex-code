"""Build an isolated, synthetic demo. Refuse to overwrite an existing directory."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys

SQL = """
CREATE TABLE item (id INTEGER PRIMARY KEY, label TEXT, weight INTEGER);
CREATE TABLE shipment (id INTEGER PRIMARY KEY, item_id INTEGER, units INTEGER);
INSERT INTO item VALUES(1,'A',4),(2,'B',1);
INSERT INTO shipment VALUES(7,1,3),(8,2,1);
"""
CASES = [
    dict(id="explicit_join", visible_columns=["item.id","item.label","shipment.item_id","shipment.units"],
         predicted_sql="SELECT i.label FROM item i JOIN shipment s ON i.id=s.item_id WHERE s.units>2",
         reference_sql="SELECT label FROM item WHERE id IN (SELECT item_id FROM shipment WHERE units>2)"),
    dict(id="hidden_filter", visible_columns=["item.label"],
         predicted_sql="SELECT label FROM item WHERE weight>2",
         reference_sql="SELECT label FROM item WHERE weight>2"),
    dict(id="wrong_answer", visible_columns=["item.label"],
         predicted_sql="SELECT label FROM item",
         reference_sql="SELECT label FROM item WHERE weight>2"),
]


def create(folder):
    folder.mkdir()
    with closing(sqlite3.connect(folder/'toy.sqlite')) as conn:
        conn.executescript(SQL)
    with (folder/'cases.jsonl').open('w',encoding='utf8') as stream:
        for case in CASES:
            print(json.dumps(case), file=stream)


if __name__ == '__main__':
    create(Path(sys.argv[1]))
