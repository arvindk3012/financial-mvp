from io import BytesIO
import json
import os
import unittest
from unittest.mock import patch

import httpx
import pandas as pd
from openpyxl import load_workbook
from pptx import Presentation
from reportlab.pdfgen.canvas import Canvas

from services.export_service import ExportService
from services.openai_service import OpenAIService
from services.pdf_processor import PDFProcessor
from services.profit_loss_analyzer import ProfitLossAnalyzer
from services.email_service import EmailService


class Release(unittest.TestCase):
    def setUp(self):
        self.frame = pd.read_csv('samples/ledger.csv')
        self.pl = ProfitLossAnalyzer().analyze_by_factors(
            self.frame, ['Product','Region'], 'Date', ['Sales'], ['Cost'])

    def test_ledger(self):
        self.assertEqual(self.pl['summary']['net_profit'], 26500)
        self.assertEqual(self.pl['trends']['monthly'].profit.sum(),26500)
        self.assertEqual(self.pl['multi_factor']['detailed'].profit.sum(),26500)
        growth = self.pl['trends']['growth_rates']
        self.assertAlmostEqual(growth['avg_revenue_growth_%'], (20+100*4/18)/2)
        self.assertAlmostEqual(growth['revenue_cagr_%'], ((22/8)**(12/14)-1)*100)

    def test_combined(self):
        data = dict(self.pl, raw_data=self.frame)
        service = ExportService()
        for fmt in ('pdf','excel','csv','html','json'):
            with self.subTest(fmt=fmt):
                raw = service.export_data(data,fmt,'test')
                if fmt == 'excel':
                    book = load_workbook(BytesIO(raw))
                    self.assertEqual(book['Raw_Data'].max_row,8)
                    self.assertIn('Summary',book.sheetnames)
                elif fmt == 'pdf':
                    from PyPDF2 import PdfReader
                    text = ''.join(p.extract_text() for p in PdfReader(BytesIO(raw)).pages)
                    self.assertIn('Source rows',text)
                    self.assertIn('26,500',text)
                elif fmt == 'json':
                    self.assertEqual(len(json.loads(raw)['raw_data']),7)
                else:
                    self.assertIn(b'2026-03-20', raw)
                    self.assertIn(b'Installation', raw)

    def test_presentation(self):
        raw = ExportService().export_data(dict(self.pl,dataframe=self.frame),'pptx','report')
        slides = Presentation(BytesIO(raw)).slides
        self.assertGreater(len(slides),1)
        self.assertIn('26500',slides[0].placeholders[1].text)

    def test_literal_cells(self):
        data = pd.DataFrame({'Product':['=1+2','@name','ordinary']})
        service = ExportService()
        book = load_workbook(BytesIO(service.export_data(data,'excel','test')))
        self.assertEqual(book.active['A2'].data_type,'s')
        self.assertIn(b"'=1+2",service.export_data(data,'csv','test'))

    def test_pdf_text(self):
        out = BytesIO()
        doc = Canvas(out)
        doc.drawString(40,400,'Revenue: 1200.00')
        doc.save()
        processor = PDFProcessor()
        processor.table_extraction_methods = ['pdfplumber','regex']
        parsed = processor.process_pdf(out,'statement.pdf')
        self.assertTrue(parsed['success'])
        self.assertEqual(parsed['financial_data'].Amount.iloc[0],1200)

    @patch.dict(os.environ,OPENAI_API_KEY='synthetic',OPENAI_BASE_URL='https://example.invalid/v1')
    def test_ai_transport(self):
        def handler(request):
            body = json.loads(request.content)
            self.assertNotIn('someone@example.org',str(body))
            return httpx.Response(200,json={'id':'test','created':1,'model':'test','object':'chat.completion',
                'choices':[{'index':0,'finish_reason':'stop','message':{'role':'assistant','content':'Synthetic response'}}],
                'usage':{'total_tokens':19,'prompt_tokens':14,'completion_tokens':5}})
        with httpx.Client(transport=httpx.MockTransport(handler)) as transport:
            client = OpenAIService(http_client=transport)
            self.assertTrue(client.test_connection())
            result = client.analyze_financial_data({},'custom','Contact someone@example.org')
            self.assertEqual(result['tokens_used'],19)
            self.assertIn('[redacted]',result['prompt_used'])
        client.client.close()

    def test_manual_email(self):
        with patch('services.email_service.smtplib.SMTP') as smtp:
            server = smtp.return_value.__enter__.return_value
            server.send_message.return_value = {}
            service = EmailService()
            service.sender_email = 'sender@example.invalid'
            self.assertTrue(service.send_analysis_report(['team@example.invalid'],self.pl))
            server.starttls.assert_called_once()
            self.assertIn('Installation',server.send_message.call_args.args[0].get_payload()[0].get_payload(decode=True).decode())

    def test_period_selection(self):
        from services.report_selection import selected_report
        src = self.frame.copy()
        item = {'data':src,'analysis_results':{'time_periods':src['Date'].tolist(),
                                               'structure':{'time_orientation':'rows'}}}
        selected, report = selected_report(item,['2026-01-09'])
        self.assertEqual(selected.Sales.tolist(),[10000])
        self.assertEqual(len(src),7)
        with self.assertRaises(ValueError):
            selected_report(item,[])
