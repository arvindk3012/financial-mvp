"""Local V1 backup and additive database initialization. No restore or reset."""
from pathlib import Path
from datetime import datetime, timezone
import os
import subprocess
import sys
from uuid import uuid4

from dotenv import load_dotenv
from sqlalchemy import inspect, select, func, text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / '.env')


def backup():
    required = ['DB_HOST', 'DB_PORT', 'DB_NAME', 'DB_USER', 'DB_PASSWORD']
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise SystemExit('Missing settings: ' + ', '.join(missing))
    target = Path(os.getenv('V1_BACKUP_DIR') or Path.home() / 'FinancialMVP-backups').resolve()
    if target == ROOT or ROOT in target.parents:
        raise SystemExit('Use a backup directory outside the repository.')
    target.mkdir(mode=0o700, parents=True, exist_ok=True)
    tag = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:10]
    archive = target / ('financial-' + tag + '.dump')
    temp = archive.with_suffix('.partial')
    env = dict(os.environ, PGHOST=os.environ['DB_HOST'], PGPORT=os.environ['DB_PORT'],
               PGDATABASE=os.environ['DB_NAME'], PGUSER=os.environ['DB_USER'],
               PGPASSWORD=os.environ['DB_PASSWORD'])
    # Avoid a different libpq service/host address silently overriding the target.
    for name in ['PGSERVICE','PGSERVICEFILE','PGHOSTADDR','PGOPTIONS']:
        env.pop(name, None)
    with temp.open('xb') as stream:
        if os.name != 'nt':
            temp.chmod(0o600)
        subprocess.run(['pg_dump','--no-password','--format=custom'], env=env, stdout=stream, check=True)
    subprocess.run(['pg_restore','--list',str(temp)], stdout=subprocess.DEVNULL, check=True)
    subprocess.run(['pg_restore','--file=-',str(temp)], stdout=subprocess.DEVNULL, check=True)
    temp.rename(archive)
    print('Verified readable PostgreSQL archive:', archive, flush=True)
    return archive


def upgrade():
    backup()
    from database.connection import db_connection
    from database.models import Base
    with db_connection.engine.begin() as conn:
        conn.execute(text("SET LOCAL lock_timeout = '10s'"))
        initial = inspect(conn)
        legacy = [t for t in Base.metadata.sorted_tables if initial.has_table(t.name)]
        counts = {t.name: conn.scalar(select(func.count()).select_from(t)) for t in legacy}
        Base.metadata.create_all(conn)
        current = inspect(conn)
        for table in Base.metadata.sorted_tables:
            names = {c['name'] for c in current.get_columns(table.name)}
            if set(table.columns.keys()) - names:
                raise RuntimeError('Missing columns in ' + table.name + '. No automatic alteration.')
            if table.name in counts and conn.scalar(select(func.count()).select_from(table)) != counts[table.name]:
                raise RuntimeError('Existing row count changed. Initialization rolled back.')
    print('Database initialized. Existing row counts unchanged:', counts)


if __name__ == '__main__':
    if sys.argv[1:] == ['backup']:
        backup()
    elif sys.argv[1:] == ['upgrade']:
        upgrade()
    else:
        raise SystemExit('Use backup or upgrade')
