import unittest
import json
import bcrypt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.models import Base
from services.privacy import mask
from services.insights import comparisons
from services.pilot import approve, retrieve, versions, accounts, authenticate


class Review(unittest.TestCase):
    def test_approval(self):
        engine = create_engine('sqlite://')
        Base.metadata.create_all(engine)
        factory = sessionmaker(bind=engine)
        doc = {'report': {'sales': 20}}
        with self.assertRaises(PermissionError):
            approve(factory, 'a', 'user', 'operator', doc)
        key = approve(factory, 'a', 'user', 'reviewer', doc)
        self.assertEqual(approve(factory, 'a', 'user', 'reviewer', doc), key)
        self.assertIsNone(retrieve(factory, 'b', key))
        self.assertEqual(versions(factory, 'b'), [])
        doc['report']['sales'] = 30
        self.assertNotEqual(approve(factory, 'a', 'user', 'admin', doc), key)
        self.assertEqual(retrieve(factory, 'a', key)['report']['sales'], 20)
        self.assertEqual(len(versions(factory,'a')), 2)

    def test_access(self):
        hashed = bcrypt.hashpw(b'test-password', bcrypt.gensalt()).decode()
        users = accounts(json.dumps({'one':dict(business='b',role='operator',hash=hashed)}))
        self.assertTrue(authenticate(users,'one','test-password'))
        self.assertFalse(authenticate(users,'two','test-password'))
        self.assertFalse(authenticate(users,'one','incorrect'))
        with self.assertRaises(ValueError):
            accounts('{}')

    def test_calendar(self):
        rows = comparisons({'Month':{'2025-01':[100,20,80], '2025-12':[150,160,-10],
                                     '2026-01':[180,90,90]}})
        self.assertEqual(rows[-1]['Sales MoM'], '+20.00%')
        self.assertEqual(rows[-1]['Sales YoY'], '+80.00%')
        self.assertEqual(rows[-1]['Profit MoM'], 'N/A')
        self.assertEqual(rows[1]['Sales MoM'], 'N/A')

    def test_privacy(self):
        for value in ['ABCPD1234E', 'someone@example.org', '98765 43210',
                      '1234-5678-9012', 'ABCD0123456', 'name@upi']:
            self.assertEqual(mask(value),'[redacted]')
