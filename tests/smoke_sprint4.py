"""Run with python tests/smoke_sprint4.py with the repository on PYTHONPATH in an isolated test environment."""
import os,json,bcrypt
from unittest.mock import patch
# Do not reload real pilot accounts from .env in this isolated test process.
patch("dotenv.load_dotenv", return_value=False).start()
from streamlit.testing.v1 import AppTest
os.environ.update(V1_REQUIRE_LOGIN="0", V1_MANAGED_USERS="0", DB_HOST="127.0.0.1", DB_PORT="1")
os.environ.pop("V1_ACCOUNTS", None)
a=AppTest.from_file(os.path.abspath('app.py')).run(timeout=45)
assert not a.exception and not a.error, a.exception
os.environ['V1_REQUIRE_LOGIN']='1'
os.environ['V1_ACCOUNTS']=json.dumps({'test':dict(business='demo', role='reviewer',hash=bcrypt.hashpw(b'pass',bcrypt.gensalt()).decode())})
a=AppTest.from_file(os.path.abspath('app.py')).run(timeout=45)
assert not a.exception and not a.header
a.text_input[0].input('test')
a.text_input[1].input('pass')
a.button[0].click().run(timeout=45)
assert not a.exception and a.header,a.exception
a.sidebar.button[0].click().run(timeout=45)
assert not a.header and not a.exception
print('LOGIN PASS')
a=AppTest.from_string("""
import streamlit as st
from services.inr_report import dashboard
from unittest.mock import patch
from types import SimpleNamespace
source=SimpleNamespace(file_id='sample',size=50,name='example.csv',getvalue=lambda:b'Date,Sales,Cost,Product\\n2026-01-01,100,60,ABC\\n2026-01-01,100,60,ABC\\n')
with patch.object(st,'file_uploader',return_value=source):
    dashboard(st,'test','test','operator',None)
""").run(timeout=45)
for f in a.selectbox[:4]: f.select(f.label)
a.run()
assert not a.get('download_button')
a.checkbox[-1].check().run()
a.checkbox[-1].check().run(timeout=45)
assert not a.exception and len(a.get('download_button'))==2 and len(a.get('plotly_chart'))==1,a.exception
print('DASHBOARD PASS')
a=AppTest.from_string("""
import streamlit as st
from services.bank import bank_view
from unittest.mock import patch
from types import SimpleNamespace
source=SimpleNamespace(file_id='sample',size=100,name='example.csv',getvalue=lambda:b'Date,Description,Debit,Credit\\n01/01/2026,Rent,100,\\n01/02/2026,Salary,,800\\n01/03/2026,Uber,100,\\n')
with patch.object(st,'file_uploader',return_value=source):
    bank_view(st,{})
""").run(timeout=45)
for f in a.selectbox[:4]: f.select(f.label)
a.run()
a.text_input[0].input('1000').run()
assert not a.exception and len(a.metric)==3 and a.dataframe[-1].value.iloc[-1,1]=='₹1,600.00',a.exception
print('BANK PASS')
