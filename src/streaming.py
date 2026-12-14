"""Kafka: доставка at-least-once, идемпотентная запись и ручной commit offset."""
import argparse
import hashlib
import json
import logging
import os
import time
import uuid
from confluent_kafka import Consumer, Producer, KafkaException
from src.feature_store import (VERSION, OnlineStore, connect, make_record, migrate,
                               read_records, save_record, latest_record)

TOPIC = os.environ.get('KAFKA_TOPIC', 'forest.features.v1')
LOG = logging.getLogger(__name__)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def event_for(record):
    identity = f"forest:{VERSION}:{record['record_id']}:{record['available_at']}"
    return {'schema_version': 1, 'event_id': str(uuid.uuid5(uuid.NAMESPACE_URL, identity)),
            **record}


def decode(payload, key):
    event = json.loads(payload)
    expected = {'schema_version','event_id','record_id','feature_version','available_at',
                'raw_features','engineered_features','context'}
    if set(event) != expected or event['schema_version'] != 1 or event['feature_version'] != VERSION:
        raise ValueError('Неизвестная схема Kafka-события')
    record = make_record(event['record_id'], event['available_at'], event['raw_features'], event['context'])
    if event != event_for(record) or key != str(record['record_id']).encode():
        raise ValueError('Неверные event_id, partition key или производные признаки')
    return event, record


def process_message(conn, online, message):
    event, record = decode(message.value(), message.key())
    digest = hashlib.sha256(canonical(event).encode()).hexdigest()
    # Контекст transaction гарантирует rollback обоих INSERT при конфликте.
    with conn.transaction():
        existing = conn.execute('SELECT payload_sha256 FROM feature_store.inbox WHERE event_id=%s',
                                (event['event_id'],)).fetchone()
        if existing and existing[0] != digest:
            raise ValueError('Повторный event_id с другим содержимым')
        save_record(conn, record)
        conn.execute('''INSERT INTO feature_store.inbox(event_id,payload_sha256,topic,partition_id,kafka_offset)
          VALUES (%s,%s,%s,%s,%s) ON CONFLICT(event_id) DO NOTHING''',
          (event['event_id'], digest, message.topic(), message.partition(), message.offset()))
    # Если Redis недоступен, offset не подтверждается. Повтор безопасен для БД.
    # После истечения TTL старый replay также восстанавливает последнюю версию.
    online.put(latest_record(conn, record["record_id"]))
    return record


def consume_one(conn, online, consumer, message):
    record = process_message(conn, online, message)
    consumer.commit(message=message, asynchronous=False)
    return record


def produce(limit):
    producer = Producer({'bootstrap.servers': os.environ.get('KAFKA_BOOTSTRAP_SERVERS','127.0.0.1:19092'),
                         'enable.idempotence': True, 'acks': 'all',
                         'delivery.timeout.ms': 60000})
    errors = []
    delivered = 0
    def callback(error, message):
        nonlocal delivered
        if error: errors.append(str(error))
        else: delivered += 1
    with connect() as conn:
        for record in read_records(conn, limit):
            deadline = time.monotonic() + 60
            while True:
                try:
                    producer.produce(TOPIC, key=str(record['record_id']),
                                     value=canonical(event_for(record)), on_delivery=callback)
                    break
                except BufferError:
                    if time.monotonic() > deadline: raise
                    producer.poll(0.1)
            producer.poll(0)
    remaining = producer.flush(65)
    if remaining or errors:
        raise RuntimeError(f'Недоставлено {remaining}, ошибки {errors}')
    print(canonical({'delivered': delivered, 'topic': TOPIC}), flush=True)


def consume(group, max_messages=0, idle_seconds=0):
    consumer = Consumer({'bootstrap.servers': os.environ.get('KAFKA_BOOTSTRAP_SERVERS','127.0.0.1:19092'),
                         'group.id': group, 'auto.offset.reset': 'earliest',
                         'enable.auto.commit': False, 'enable.auto.offset.store': False,
                         'max.poll.interval.ms': 300000})
    online = OnlineStore()
    count = 0; last = time.monotonic()
    try:
        with connect() as conn:
            migrate(conn); conn.commit()
            # Отдельные короткие транзакции на событие, commit БД до Redis и Kafka.
            conn.autocommit = True
            consumer.subscribe([TOPIC])
            while not max_messages or count < max_messages:
                message = consumer.poll(1)
                if message is None:
                    if idle_seconds and time.monotonic() - last >= idle_seconds: break
                    continue
                if message.error(): raise KafkaException(message.error())
                record = consume_one(conn, online, consumer, message)
                count += 1; last = time.monotonic()
                LOG.info('processed record=%s partition=%s offset=%s',
                         record['record_id'], message.partition(), message.offset())
    finally:
        consumer.close()
    print(canonical({'processed':count,'group':group}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['produce','consume'])
    parser.add_argument('--limit', type=int, default=1000)
    parser.add_argument('--group', default=os.environ.get('KAFKA_GROUP','forest-online-v1'))
    parser.add_argument('--idle-seconds', type=int, default=0)
    args = parser.parse_args()
    if args.limit < 1: parser.error('limit должен быть положительным')
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    if args.action == 'produce': produce(args.limit)
    else: consume(args.group, idle_seconds=args.idle_seconds)

if __name__ == '__main__':
    main()
