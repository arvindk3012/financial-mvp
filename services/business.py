import base64
from io import BytesIO
import os
import re
from datetime import datetime, timedelta

import bcrypt
from PIL import Image
from sqlalchemy.exc import SQLAlchemyError
from database.models import BusinessProfile, Member, Delivery
from services.delivery import schedule, recipients
from services.pilot import versions


def logo_png(raw):
    if len(raw) > 1000000:
        raise ValueError('Choose a logo under 1 MB.')
    with Image.open(BytesIO(raw), formats=['PNG','JPEG']) as image:
        if image.width * image.height > 4000000:
            raise ValueError('Choose a smaller image.')
        image.thumbnail((256,128))
        buf = BytesIO()
        image.convert('RGBA').save(buf, format='PNG')
        return base64.b64encode(buf.getvalue()).decode()


def profile_for(factory, scope):
    with factory() as db:
        row = db.get(BusinessProfile, scope)
        return row.settings if row else {}


def manage(factory, scope, role, username, password, access, active):
    if role != 'admin' or not scope.startswith('business:') or access not in ('operator','reviewer'):
        raise PermissionError
    if not re.fullmatch(r'[a-zA-Z0-9_.-]{1,60}', username):
        raise ValueError('Use letters, numbers, dots, dashes or underscores.')
    with factory() as db, db.begin():
        member = db.get(Member, (scope,username))
        if not member:
            if not password:
                raise ValueError('A new member needs a password.')
            member = Member(scope=scope, username=username)
            db.add(member)
        if password:
            if not 12 <= len(password.encode()) <= 72:
                raise ValueError('Use 12 to 72 password bytes.')
            member.password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt(12)).decode()
        member.role = access
        member.status = 'active' if active else 'disabled'


def administration(st, factory, scope, role, profile):
    if role != 'admin':
        return
    try:
        with st.form('branding'):
            name = st.text_input('Report name (Latin characters)', profile.get('name','Financial Data Analyzer Pro'), max_chars=32)
            image = st.file_uploader('PNG or JPEG logo', type=['png','jpg','jpeg'])
            remove = st.checkbox('Remove existing logo')
            threshold = st.number_input('Outflow warning (% of inflow)', 1, 500, profile.get('cost_limit',90))
            reserve = st.number_input('Cash reserve (INR)', 0, 1000000000, profile.get('reserve',0))
            margin = st.number_input('Minimum P&L margin (%)', 0, 100, profile.get('margin',10))
            if st.form_submit_button('Save business settings'):
                if not name.strip() or not name.isascii() or not name.isprintable():
                    raise ValueError('Use printable ASCII for PDF compatibility.')
                logo = logo_png(image.getvalue()) if image else profile.get('logo')
                settings = dict(name=name, logo=None if remove else logo, cost_limit=threshold, reserve=reserve, margin=margin)
                with factory() as db, db.begin():
                    db.merge(BusinessProfile(scope=scope, settings=settings))
                st.rerun()
        if os.getenv('V1_MANAGED_USERS') == '1' and scope.startswith('business:'):
            st.subheader('Team')
            with factory() as db:
                rows = db.query(Member).filter_by(scope=scope).all()
                st.table([dict(login=scope[9:]+'/'+m.username, role=m.role, status=m.status) for m in rows])
            with st.form('members', clear_on_submit=True):
                username = st.text_input('Member username without business prefix')
                password = st.text_input('New password (blank keeps the existing password)',type='password')
                access = st.selectbox('Role',['operator','reviewer'])
                active = st.checkbox('Active', value=True)
                if st.form_submit_button('Create or update member'):
                    manage(factory,scope,role,username,password,access,active)
                    st.rerun()
        st.subheader('Approved report delivery')
        options = recipients(scope)
        records = versions(factory, scope)
        if options and records:
            with st.form('schedule'):
                version = st.selectbox('Approved ID',[v for v,_,_ in records])
                address = st.selectbox('Approved recipient',options)
                day = st.date_input('Send date (IST)')
                clock = st.time_input('Send time (IST)')
                if st.form_submit_button('Queue one delivery'):
                    schedule(factory,scope,role,version,address,datetime.combine(day,clock)-timedelta(hours=5,minutes=30))
                    st.success('Queued. The separate worker must be enabled to send.')
        else:
            st.caption('Configure V1_RECIPIENTS and approve a report to schedule delivery.')
        with factory() as db:
            jobs = db.query(Delivery).filter_by(scope=scope).order_by(Delivery.id.desc()).limit(50).all()
            for job in jobs:
                st.write(f'#{job.id} • report {job.version} • {job.due} UTC • {job.status}')
                if job.status == 'pending' and st.button('Cancel',key=f'cancel-{job.id}'):
                    db.query(Delivery).filter_by(id=job.id,scope=scope,status='pending').update({'status':'cancelled'})
                    db.commit()
                    st.rerun()
    except (SQLAlchemyError, PermissionError):
        st.error('Cannot save or load these records. Check initialization, permissions and duplicate schedules.')
    except (ValueError, OSError, Image.DecompressionBombError) as error:
        st.error(str(error))
