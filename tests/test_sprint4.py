from datetime import datetime, timedelta
from io import BytesIO
import os
import unittest
from unittest.mock import patch
import pandas as pd
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.models import Base, Delivery
from services.business import manage, logo_png
from services.pilot import managed, approve, authenticate
from services.delivery import dispatch, schedule
from services.bank import statement, forecast
from services.inr_report import calculate


class Bank(unittest.TestCase):
    def test_statement(self):
        df = pd.DataFrame([['01/01/2026','Rent','₹1,00,000.50',''],
                           ['01/01/2026','Salary','','150000']],columns=list('abcd'))
        result = statement(df,list('abcd'),'%d/%m/%Y')
        self.assertEqual(result.Category.tolist(),['Housing','Inflow'])
        self.assertEqual(sum(result.Credit)-sum(result.Debit),4999950)
        df.iloc[0,3]=100
        with self.assertRaises(ValueError):
            statement(df,list('abcd'),'%d/%m/%Y')

    def test_year_boundary(self):
        series = {'2026-11':100,'2026-12':-200,'2027-01':400}
        self.assertEqual(forecast(series,500)['2027-04'],800)
        del series['2026-12']
        with self.assertRaises(ValueError):
            forecast(series,500)


class Workflow(unittest.TestCase):
    def setUp(self):
        # Never use the application's DB URL. A PostgreSQL run uses a rolled-back schema.
        url = os.getenv('V1_TEST_POSTGRES') or 'sqlite://'
        engine = create_engine(url)
        self.addCleanup(engine.dispose)
        conn = engine.connect()
        self.addCleanup(conn.close)
        txn = conn.begin()
        self.addCleanup(txn.rollback)
        if engine.dialect.name == 'postgresql':
            import uuid
            schema = 'pilot_test_' + uuid.uuid4().hex
            conn.exec_driver_sql('CREATE SCHEMA '+schema)
            conn.exec_driver_sql('SET LOCAL search_path TO '+schema)
        Base.metadata.create_all(conn)
        self.factory = sessionmaker(bind=conn, join_transaction_mode='create_savepoint')

    def test_membership(self):
        users = {'owner':dict(business='one',role='admin')}
        args = self.factory,'business:one','admin','alex'
        manage(*args,'test-member-password','operator',True)
        managed(users,self.factory,'one/alex')
        self.assertTrue(authenticate(users,'one/alex','test-member-password'))
        manage(*args,'','reviewer',False)
        del users['one/alex']
        managed(users,self.factory,'one/alex')
        self.assertNotIn('one/alex', users)
        with self.assertRaises(PermissionError):
            manage(self.factory,'business:one','operator','alex','','operator',True)

    @patch.dict(os.environ, V1_RECIPIENTS='{"a":["test@example.invalid"],"b":["test@example.invalid"]}')
    def test_delivery(self):
        image = BytesIO()
        Image.new('RGB',(60,60),'green').save(image,format='PNG')
        brand = dict(name='Sample',logo=logo_png(image.getvalue()))
        frame = pd.DataFrame([['2026-01-01',100,20,'A']],columns=list('abcd'))
        report = calculate(frame,*'abcd','%Y-%m-%d')
        key = approve(self.factory,'a','reviewer','reviewer',dict(report=report,brand=brand))
        due = datetime.utcnow()+timedelta(hours=1)
        dest = 'test@example.invalid'
        with self.assertRaises(PermissionError):
            schedule(self.factory,'b','admin',key,dest,due)
        job = schedule(self.factory,'a','admin',key,dest,due)
        out = []
        dispatch(self.factory,out.append,datetime.utcnow())
        self.assertEqual(out,[])
        for _ in range(2):
            dispatch(self.factory,out.append,due)
        self.assertEqual(len(out),1)
        self.assertEqual(len(list(out[0].iter_attachments())),2)
        with self.factory() as db:
            self.assertEqual(db.get(Delivery,job).status,'sent')
