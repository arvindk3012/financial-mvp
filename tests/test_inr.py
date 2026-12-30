from io import BytesIO
import unittest
import pandas as pd
from openpyxl import load_workbook
from services.inr_report import calculate, paise, money, spikes, narrative, ai_prompt, workbook, pdf


class Ledger(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame([
            ('2026-01-01','₹1,00,000.10','100','=SECRET'),
            ('2026-02-01','0','125',''),
            ('2026-04-01','2.05','300','abc')
        ], columns=list('dscp'))

    def report(self):
        return calculate(self.frame, *'dscp', '%Y-%m-%d')

    def test_reconcile(self):
        report = self.report()
        self.assertEqual(report['Total']['All'][:3], (10000215,52500,9947715))
        self.assertEqual(report['Product']['Unassigned'][3], 'N/A')
        self.assertEqual(spikes(report), ['2026-02'])
        self.assertEqual(money(-123456789), '-₹12,34,567.89')
        self.assertIn('लाभ', narrative(report, True))
        self.assertNotIn('SECRET', ai_prompt(report, False))

    def test_invalid(self):
        for raw in ['12,34','-10','1.999','20%','',None,'$4']:
            with self.assertRaises(ValueError):
                paise(raw)
        self.frame.loc[0,'d'] = 'bad'
        with self.assertRaises(ValueError):
            self.report()

    def test_exports(self):
        report = self.report()
        book = load_workbook(BytesIO(workbook(report)))
        self.assertEqual(book['Product']['A3'].data_type, 's')
        self.assertEqual(book['Total']['D3'].value, 99477.15)
        self.assertTrue(pdf(report).startswith(b'%PDF'))
