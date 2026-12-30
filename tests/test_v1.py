import unittest
from io import BytesIO
from unittest.mock import patch

import pandas as pd
from services.integrated_financial_processor import IntegratedFinancialProcessor
from services.profit_loss_analyzer import ProfitLossAnalyzer


class Reports(unittest.TestCase):
    def run_pl(self, frame, *cols):
        return ProfitLossAnalyzer().analyze_by_factors(frame, [], None, *cols)['summary']

    def test_mapping(self):
        df = pd.DataFrame({'Sales':[100], 'Total Sales':[100], 'Cost':[60]})
        with self.assertRaises(ValueError):
            self.run_pl(df)
        with self.assertRaises(ValueError):
            self.run_pl(df, ['Sales'], ['Sales'])
        self.assertEqual(self.run_pl(df, ['Sales'], ['Cost'])['net_profit'], 40)

    def test_no_sales(self):
        result = self.run_pl(pd.DataFrame({'Sales':[0], 'Cost':[60]}))
        self.assertIsNone(result['profit_margin'])
        self.assertEqual(result['net_profit'], -60)

    def test_invalid(self):
        for x in (None, float("inf")):
            with self.assertRaises(ValueError):
                self.run_pl(pd.DataFrame({'Sales':[1, x], 'Cost':[1, 1]}))

    def test_full_file(self):
        raw = 'Product,Sales,Cost\n' + ''.join(f'item{i},{i+1},1\n' for i in range(51))
        data = IntegratedFinancialProcessor().process_file(BytesIO(raw.encode()), 'sales.csv')
        self.assertEqual(len(data['data_preview']), 20)
        self.assertEqual(self.run_pl(data['full_data'])['net_profit'], 1275)

    def test_exports(self):
        from services.export_service import ExportService
        from PyPDF2 import PdfReader
        frame = pd.DataFrame({'Sales':range(51), 'Cost':[1]*51})
        export = ExportService()
        workbook = export.export_data(frame, 'excel', 'sample')
        self.assertEqual(len(pd.read_excel(BytesIO(workbook))), 51)
        pdf = export.export_data(frame, 'pdf', 'sample')
        self.assertIn("50 of 51", PdfReader(BytesIO(pdf)).pages[0].extract_text())

    def test_explicit_components(self):
        df = pd.DataFrame({'Sales':[100], 'Fees':[50], 'Cost':[60]})
        result = ProfitLossAnalyzer().analyze_by_factors(
            df, [], None, ['Sales', 'Fees'], ['Cost'], confirmed_components=True)
        self.assertEqual(result['summary']['net_profit'], 90)

    def test_groups(self):
        df = pd.DataFrame({'Sales':[100,300], 'Cost':[60,270], 'Product':['A',None]})
        result = ProfitLossAnalyzer().analyze_by_factors(df, ['Product'])
        self.assertEqual(result['summary']['profit_margin'], 17.5)
        self.assertEqual(result['by_factors']['Product']['profit'].sum(), 70)


class History(unittest.TestCase):
    def test_scopes(self):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from database.models import Base, FileUpload, AnalysisResult
        from services.analysis_service import AnalysisService, db_connection
        engine = create_engine('sqlite://')
        Base.metadata.create_all(engine)
        factory = sessionmaker(bind=engine)
        with factory.begin() as db:
            db.add(FileUpload(id=1, filename='legacy', file_type='csv'))
            db.add(AnalysisResult(file_upload_id=1, analysis_type='old'))
        with patch.object(db_connection, 'get_session', factory):
            service = AnalysisService()
            for owner in ('a','b'):
                rid = service.save_result(owner, owner+'.csv', 'profit_loss',
                                          {'analysis':'profit 40'}, {'profit':40})
            self.assertEqual(len(service.get_analysis_history('a')), 1)
            self.assertEqual(service.get_analysis_history(), [])
            self.assertIsNone(service.get_analysis_details(rid, 'a'))
            self.assertEqual(service.get_analysis_details(rid, 'b')['data']['summary_stats'], {'profit':40})
            with factory() as db:
                self.assertEqual(db.query(FileUpload).count(), 3)
