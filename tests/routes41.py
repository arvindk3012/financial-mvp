"""Streamlit page checks. No live AI, mail, file uploads or DB writes."""
import os
from unittest.mock import patch
import pandas as pd
from streamlit.testing.v1 import AppTest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ.update(DB_HOST='127.0.0.1', DB_PORT='1', V1_REQUIRE_LOGIN='0',
                  V1_MANAGED_USERS='0', V1_RECIPIENTS='{}', V1_ACCOUNTS='{}')
from database.models import Base
from database.connection import db_connection
from sqlalchemy.pool import StaticPool
engine = create_engine('sqlite://', connect_args={'check_same_thread':False},poolclass=StaticPool)
Base.metadata.create_all(engine)
factory = sessionmaker(bind=engine)


def check(page):
    assert not page.exception and not page.error, (page.exception, page.error)


for index in range(8):
    with patch('streamlit_option_menu.option_menu',side_effect=lambda **kw: kw['options'][index]), \
         patch('services.pilot.identity',return_value=('test','tester','admin')), \
         patch.object(db_connection, 'get_session', factory):
        a=AppTest.from_file(os.path.abspath('app.py'),default_timeout=45).run()
        check(a)
        print('Checked', a.header[0].value)
        if index == 0:
            a.radio[0].set_value('Business settings').run()
            check(a)
        if index == 2:
            a.session_state['uploaded_data']=pd.read_csv('samples/ledger.csv')
            a.run()
            a.multiselect[1].select('Sales')
            a.multiselect[2].select('Cost')
            a.button(key='analyze_pl').click().run()
            check(a)
            assert a.session_state['current_analysis']['summary']['net_profit']==26500
        if index == 5:
            a.session_state['uploaded_data']=pd.read_csv('samples/ledger.csv')
            a.run()
            a.button(key='export_btn').click().run()
            check(a)
            assert a.get('download_button')
        if index == 6:
            a.button(key='view_details').click().run()
            check(a)
        if index == 7:
            for key in ('test_db','db_stats','save_general'):
                a.button(key=key).click().run()
                check(a)

# Reuse the same upload across reruns, generate a report and check it is not
# duplicated in file history. The AI failure path must leave chat usable.
from io import BytesIO
from pathlib import Path
source = BytesIO(Path('samples/ledger.csv').read_bytes())
source.name = 'ledger.csv'
source.file_id = 'synthetic-upload'
source.size = len(source.getvalue())
with patch('streamlit_option_menu.option_menu',side_effect=lambda **kw:kw['options'][1]), \
     patch('services.pilot.identity',return_value=('test','tester','admin')), \
     patch('streamlit.file_uploader',return_value=source), \
     patch.object(db_connection, 'get_session', factory), \
     patch('services.openai_service.OpenAIService.analyze_financial_data',
           return_value={'success':False,'error':'synthetic failure'}), \
     patch('services.openai_service.OpenAIService.__init__',return_value=None):
    a=AppTest.from_file(os.path.abspath('app.py'),default_timeout=45).run()
    check(a)
    a.text_area(key='custom_prompt').input('Summarize costs')
    a.button(key='ai_analyze').click().run()
    check(a)
    assert 'synthetic failure' in a.session_state['chat_messages'][-1]['content']
    next(b for b in a.button if 'Generate Report' in b.label).click().run()
    check(a)
    assert len(a.session_state['uploaded_files_record'])==1
    assert a.get('download_button')
    print('Upload, rerun, AI error and report PASS')
