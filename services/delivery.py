"""One-shot approved report worker. All database times are naive UTC."""
import json
import os
import re
import ssl
import smtplib
from datetime import datetime
from email.message import EmailMessage
from database.models import Delivery
from services.pilot import retrieve
from services.inr_report import pdf, workbook


def recipients(scope):
    config = json.loads(os.getenv('V1_RECIPIENTS', '{}'))
    return [x for x in config.get(scope, []) if len(x) <= 254 and
            re.fullmatch(r'[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', x)]


def schedule(factory, scope, role, version, address, due):
    if role != 'admin' or address not in recipients(scope) or not retrieve(factory, scope, version):
        raise PermissionError
    if due <= datetime.utcnow():
        raise ValueError('Choose a future time.')
    with factory() as db, db.begin():
        item = Delivery(scope=scope, version=version, recipient=address, due=due, status='pending')
        db.add(item)
        db.flush()
        return item.id


def smtp_send(message):
    message['From'] = os.environ.get('SENDER_EMAIL') or os.environ['SMTP_USERNAME']
    with smtplib.SMTP(os.environ['SMTP_SERVER'], int(os.getenv('SMTP_PORT','587')), timeout=30) as client:
        client.starttls(context=ssl.create_default_context())
        client.login(os.environ['SMTP_USERNAME'], os.environ['SMTP_PASSWORD'])
        client.send_message(message)


def dispatch(factory, send, now):
    with factory() as db:
        ids = db.query(Delivery.id).filter(Delivery.status=='pending', Delivery.due<=now).all()
    for (key,) in ids:
        with factory() as db, db.begin():
            query = db.query(Delivery).filter_by(id=key, status='pending')
            if query.update({'status':'processing'}) != 1:
                continue
            item = db.get(Delivery, key)
            scope, address, version = item.scope, item.recipient, item.version
        status = 'needs_review'
        try:
            saved = retrieve(factory, scope, version)
            if saved and address in recipients(scope):
                message = EmailMessage()
                message['To'] = address
                message['Subject'] = f'Approved INR report #{version}'
                message.set_content('Attached are your approved report summary and workbook.')
                for ext, render, mime in [('pdf',pdf,'pdf'),('xlsx',workbook,'vnd.openxmlformats-officedocument.spreadsheetml.sheet')]:
                    message.add_attachment(render(saved['report'], saved.get('brand')),
                                           maintype='application', subtype=mime, filename=f'report-{version}.{ext}')
                send(message)
                status = 'sent'
        except Exception as error:
            print(f'Delivery {key} requires review: {type(error).__name__}')
        with factory() as db, db.begin():
            db.get(Delivery, key).status = status


if __name__ == '__main__':
    from database.connection import db_connection
    if os.environ.get('V1_ENABLE_DELIVERY') != '1':
        raise SystemExit('Delivery disabled')
    dispatch(db_connection.get_session, smtp_send, datetime.utcnow())
