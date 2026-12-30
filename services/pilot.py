"""Private pilot identity and immutable report history."""
import hashlib
import json
import os
import re
import time

import bcrypt
from sqlalchemy.exc import IntegrityError
from database.models import ReportVersion


def accounts(raw):
    users = json.loads(raw)
    if not isinstance(users, dict) or not users:
        raise ValueError('Missing accounts')
    for name, record in users.items():
        for field in (name, record['business']):
            if not re.fullmatch(r'[A-Za-z0-9_.-]{1,80}', field):
                raise ValueError('Invalid account')
        if record['role'] not in ('operator', 'reviewer', 'admin'):
            raise ValueError('Invalid role')
        if not re.fullmatch(r'\$2b\$12\$[./A-Za-z0-9]{53}', record['hash']):
            raise ValueError('Invalid password hash')
    return users


def authenticate(users, username, password):
    record = users.get(username, next(iter(users.values())))
    raw = password.encode()
    valid = bcrypt.checkpw(raw[:72], record['hash'].encode())
    return valid and 0 < len(raw) <= 72 and username in users


def managed(users, factory, login):
    from database.models import Member
    for business in {u['business'] for u in users.values() if u['role'] == 'admin'}:
        if login.startswith(business + '/'):
            with factory() as db:
                row = db.get(Member, ('business:' + business, login.split('/', 1)[1]))
                if row and row.status == 'active':
                    users[login] = dict(business=business, role=row.role, hash=row.password_hash)
            break


def identity(st):
    raw = os.getenv('V1_ACCOUNTS')
    state = st.session_state
    if raw is None and os.getenv('V1_REQUIRE_LOGIN', '0') == '0':
        return os.getenv('V1_OPERATOR_SCOPE') or state.session_id, 'local', 'admin'
    try:
        users = accounts(raw)
    except (ValueError, KeyError, TypeError):
        st.error('Account configuration unavailable. Contact the operator.')
        st.stop()
    def config_id(login):
        if os.getenv("V1_MANAGED_USERS") == "1" and "/" in login:
            from database.connection import db_connection
            from sqlalchemy.exc import SQLAlchemyError
            try:
                managed(users, db_connection.get_session, login)
            except SQLAlchemyError:
                st.error("Membership unavailable.")
                st.stop()
        return hashlib.sha256((raw + json.dumps(users.get(login))).encode()).hexdigest()

    name, config, last = state.get('_login', (None, None, 0))
    now = time.monotonic()
    if name and (config != config_id(name) or now - last > 1800):
        state.clear()
        st.rerun()
    if not name:
        with st.form('login', clear_on_submit=True):
            username = st.text_input('Username')
            password = st.text_input('Password', type='password')
            if st.form_submit_button('Sign in'):
                version = config_id(username)
                if now >= state.get('_retry', 0) and authenticate(users, username, password):
                    state.clear()
                    state['_login'] = username, version, now
                    st.rerun()
                state['_retry'] = now + 3
                st.error('Unable to sign in. Wait three seconds before retrying.')
        st.stop()
    state['_login'] = name, config, now
    if st.sidebar.button('Sign out'):
        state.clear()
        st.rerun()
    return 'business:' + users[name]['business'], name, users[name]['role']


def fingerprint(snapshot):
    return hashlib.sha256(json.dumps(snapshot, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def approve(factory, scope, reviewer, role, snapshot):
    if not scope or not reviewer or role not in ('admin', 'reviewer'):
        raise PermissionError('Reviewer required')
    digest = fingerprint(snapshot)
    try:
        with factory() as db, db.begin():
            row = ReportVersion(scope=scope, digest=digest, reviewer=reviewer, snapshot=snapshot)
            db.add(row)
            db.flush()
            return row.id
    except IntegrityError:
        with factory() as db:
            return db.query(ReportVersion.id).filter_by(scope=scope, digest=digest).one()[0]


def versions(factory, scope):
    with factory() as db:
        return db.query(ReportVersion.id, ReportVersion.reviewer, ReportVersion.approved_at
                        ).filter_by(scope=scope).order_by(ReportVersion.id.desc()).limit(100).all()


def retrieve(factory, scope, version):
    with factory() as db:
        return db.query(ReportVersion.snapshot).filter_by(scope=scope, id=version).scalar()
