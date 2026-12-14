"""История PostgreSQL и online-признаки Redis с общей схемой преобразований."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path

import pandas as pd
import psycopg
from psycopg.types.json import Jsonb
import redis
from src.data import FEATURES, engineer, validate

VERSION = 'v1'
# При равном времени содержание обязано совпадать: иначе это конфликт источников.
CACHE_LUA = """
local old = redis.call('GET', KEYS[1])
if old then
 local previous = cjson.decode(old)
 if previous.available_at > ARGV[1] then return 0 end
 if previous.available_at == ARGV[1] then
  if old ~= ARGV[2] then return redis.error_reply('Feature timestamp conflict') end
  redis.call('EXPIRE', KEYS[1], ARGV[3]); return 0
 end
end
redis.call('SET', KEYS[1], ARGV[2], 'EX', ARGV[3]); return 1
"""

def timestamp(value):
    value = datetime.fromisoformat(value.replace('Z', '+00:00')) if isinstance(value, str) else value
    if value.tzinfo is None:
        raise ValueError('Нужен часовой пояс available_at')
    return value.astimezone(timezone.utc).isoformat(timespec='microseconds').replace('+00:00', 'Z')


def make_record(record_id, available_at, raw_features, context=None):
    if type(record_id) is not int or record_id < 0:
        raise ValueError('record_id должен быть неотрицательным целым')
    if set(raw_features) != set(FEATURES):
        raise ValueError('Ожидаются ровно 54 исходных признака')
    frame = pd.DataFrame([raw_features], columns=FEATURES)
    validate(frame, target=False)
    derived = engineer(frame).drop(columns=FEATURES).iloc[0].to_dict()
    return dict(record_id=record_id, feature_version=VERSION,
                available_at=timestamp(available_at), raw_features=raw_features,
                engineered_features=derived, context=context or {})


def connect():
    return psycopg.connect(os.environ['DATABASE_URL'])


def migrate(conn):
    with conn.transaction():
        # Сериализовать DDL при одновременном запуске нескольких consumers.
        conn.execute('SELECT pg_advisory_xact_lock(643512874)')
        conn.execute(Path('sql/feature_store.sql').read_text())


def save_record(conn, record):
    values = (record['record_id'], VERSION, record['available_at'],
              Jsonb(record['raw_features']), Jsonb(record['engineered_features']), Jsonb(record['context']))
    conn.execute('''INSERT INTO feature_store.history
                    (record_id, feature_version, available_at, raw_features, engineered_features, context)
                    VALUES (%s,%s,%s,%s,%s,%s)
                    ON CONFLICT DO NOTHING''', values)
    saved = conn.execute('''SELECT raw_features, engineered_features, context FROM feature_store.history
      WHERE record_id=%s AND feature_version=%s AND available_at=%s''', values[:3]).fetchone()
    if saved != (record['raw_features'], record['engineered_features'], record['context']):
        raise ValueError('Конфликт содержимого признаков с одинаковым временем')


def read_records(conn, limit=1000, as_of=None):
    rows = conn.execute('''SELECT DISTINCT ON (record_id) record_id, available_at,
       raw_features, context FROM feature_store.history WHERE feature_version=%s
       AND available_at <= %s ORDER BY record_id, available_at DESC LIMIT %s''',
       (VERSION, as_of or datetime.now(timezone.utc), limit))
    for record_id, available_at, raw, context in rows:
        yield make_record(record_id, available_at, raw, context)


def latest_record(conn, record_id):
    row = conn.execute("""SELECT available_at, raw_features, context
        FROM feature_store.history WHERE record_id=%s AND feature_version=%s
        ORDER BY available_at DESC LIMIT 1""", (record_id, VERSION)).fetchone()
    return make_record(record_id, row[0], row[1], row[2]) if row else None


class OnlineStore:
    def __init__(self, client=None):
        self.client = client if client is not None else redis.Redis.from_url(
            os.environ.get('REDIS_URL', 'redis://localhost:6379/0'),
            decode_responses=True, socket_connect_timeout=3, socket_timeout=3)

    @staticmethod
    def key(record_id):
        return f'forest:features:{VERSION}:{record_id}'

    def put(self, record):
        return self.client.eval(CACHE_LUA, 1, self.key(record['record_id']),
            record['available_at'], json.dumps(record, sort_keys=True, separators=(',', ':'), allow_nan=False),
            int(os.environ.get('FEATURE_TTL_SECONDS', '86400')))

    def get(self, record_id):
        value = self.client.get(self.key(record_id))
        return json.loads(value) if value else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['migrate', 'backfill', 'materialize'])
    parser.add_argument('--limit', type=int, default=1000)
    parser.add_argument('--start', type=int, default=0)
    parser.add_argument('--available-at', default=datetime.now(timezone.utc).isoformat())
    parser.add_argument('--as-of')
    args = parser.parse_args()
    if args.limit < 1 or args.start < 0:
        parser.error('Нужны положительный limit и неотрицательный start')
    with connect() as conn:
        migrate(conn)
        if args.action == 'backfill':
            count = conn.execute('SELECT feature_store.backfill(%s,%s,%s)',
                (timestamp(args.available_at), args.start, args.limit)).fetchone()[0]
            print(json.dumps({'inserted': count}))
        elif args.action == 'materialize':
            online = OnlineStore()
            count = sum(online.put(row) for row in read_records(conn, args.limit, args.as_of))
            print(json.dumps({'updated': count}))

if __name__ == '__main__':
    main()
