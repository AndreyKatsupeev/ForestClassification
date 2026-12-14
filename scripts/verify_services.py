"""Проверка выделенного стенда: PostgreSQL + Redis + Kafka + HTTP.

Запускать только в отдельной БД проекта: создаёт историю признаков и тестовый топик.
Никакие схемы не удаляет; создаваемый топик удаляет после проверки.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import threading
import time
import uuid

from confluent_kafka import Consumer, Producer, TopicPartition
from confluent_kafka.admin import AdminClient, NewTopic
import httpx
import redis
from src.feature_store import OnlineStore, connect, make_record, migrate, read_records
from src.streaming import canonical, consume_one, event_for


def main():
    report = {'checked_at': datetime.now(timezone.utc).isoformat()}
    online = OnlineStore()
    with connect() as conn:
        migrate(conn)
        records = list(read_records(conn, 100))
        assert len(records) == 100, 'Сначала выполните SQL backfill минимум 100 строк'
        report['history_rows_before'] = conn.execute('SELECT count(*) FROM feature_store.history').fetchone()[0]
        typed = conn.execute("""SELECT elevation_m,slope_deg,aspect_deg,water_distance_m,road_distance_m
          FROM feature_store.history WHERE record_id=%s AND available_at=%s AND feature_version='v1'""",
          (records[0]['record_id'],records[0]['available_at'])).fetchone()
        assert typed == tuple(records[0]['raw_features'][name] for name in
          ['Elevation','Slope','Aspect','Horizontal_Distance_To_Hydrology','Horizontal_Distance_To_Roadways'])
        report['typed_sql_features'] = len(typed)
        for row in records: online.put(row)
        sample = records[0]
        older = make_record(sample['record_id'],
            datetime.fromisoformat(sample['available_at'].replace('Z','+00:00')) - timedelta(seconds=1),
            sample['raw_features'], sample['context'])
        assert online.put(older) == 0
        assert online.get(sample['record_id']) == sample
        report['redis_rejects_stale'] = True
        assert all(row['available_at'] <= older['available_at']
                   for row in read_records(conn, 100, older['available_at']))
        report['point_in_time_filter'] = True
        report['scraped_areas'] = conn.execute('SELECT count(*) FROM enrichment.wilderness_areas').fetchone()[0]
        assert report['scraped_areas'] == 4
    bootstrap = os.environ.get('KAFKA_BOOTSTRAP_SERVERS','127.0.0.1:19092')
    topic = 'forest.verify.' + uuid.uuid4().hex
    group = topic + '.group'
    admin = AdminClient({'bootstrap.servers':bootstrap})
    for result in admin.create_topics([NewTopic(topic, num_partitions=3, replication_factor=1)]).values():
        result.result(30)
    config = {'bootstrap.servers':bootstrap, 'group.id':group,
              'auto.offset.reset':'earliest', 'enable.auto.commit':False,
              'enable.auto.offset.store':False, 'session.timeout.ms':6000,
              'partition.assignment.strategy':'roundrobin'}
    try:
        producer = Producer({'bootstrap.servers':bootstrap, 'enable.idempotence':True})
        errors=[]
        def delivered(error, message):
            if error: errors.append(str(error))
        # Повторные 100 сообщений должны дать ровно 100 записей inbox.
        for _ in range(2):
            for row in records:
                producer.produce(topic, key=str(row['record_id']), value=canonical(event_for(row)),
                                 on_delivery=delivered)
                producer.poll(0)
        assert producer.flush(30) == 0 and not errors
        consumer = Consumer(config); consumer.subscribe([topic])
        deadline=time.monotonic()+30; message=None
        while time.monotonic()<deadline:
            message=consumer.poll(1)
            if message and not message.error(): break
        assert message is not None and not message.error()
        partition=TopicPartition(topic,message.partition())
        before=consumer.committed([partition], timeout=10)[0].offset
        with connect() as conn:
            conn.autocommit=True
            broken=OnlineStore(redis.Redis(host='127.0.0.1',port=1,socket_connect_timeout=.2))
            try:
                consume_one(conn,broken,consumer,message)
                raise AssertionError('Ожидался отказ Redis')
            except redis.exceptions.ConnectionError:
                pass
        after=consumer.committed([partition],timeout=10)[0].offset
        assert before == after
        consumer.close()
        report['redis_failure_does_not_commit_offset']=True
        # Два участника одной группы обрабатывают разные partitions после rebalance.
        barrier=threading.Barrier(2); lock=threading.Lock(); total=[0]
        def worker():
            client=Consumer(config); counts={}; handled=0
            try:
                client.subscribe([topic]); barrier.wait(timeout=10)
                with connect() as conn:
                    conn.autocommit=True
                    deadline=time.monotonic()+70
                    while time.monotonic()<deadline:
                        message=client.poll(.3)
                        if message is not None:
                            if message.error(): raise RuntimeError(message.error())
                            consume_one(conn,online,client,message)
                            handled+=1
                            counts[message.partition()]=counts.get(message.partition(),0)+1
                            with lock: total[0]+=1
                        with lock:
                            if total[0] >= 200: break
                    return {'messages':handled,'partitions':counts}
            finally: client.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(worker) for _ in range(2)]
            workers=[future.result() for future in futures]
        assert sum(w['messages'] for w in workers) == 200, workers
        assert all(w['messages'] > 0 for w in workers), workers
        report['consumers']=workers
        with connect() as conn:
            inbox=conn.execute('SELECT count(*) FROM feature_store.inbox WHERE event_id = ANY(%s::uuid[])',
                ([event_for(row)['event_id'] for row in records],)).fetchone()[0]
            history=conn.execute('SELECT count(*) FROM feature_store.history').fetchone()[0]
        assert inbox == 100
        assert history == report['history_rows_before']
        report['unique_events']=inbox
        report['duplicates_are_idempotent']=True
        url=os.environ.get('API_URL','http://localhost:8000')
        response=httpx.get(f'{url}/health',timeout=30); response.raise_for_status()
        assert response.json()['model_loaded']
        response=httpx.get(f'{url}/features/{sample["record_id"]}',timeout=30); response.raise_for_status()
        assert response.json() == sample
        stored=httpx.post(f'{url}/predict/stored/{sample["record_id"]}',timeout=30)
        direct=httpx.post(f'{url}/predict',json={'features':sample['raw_features']},timeout=30)
        stored.raise_for_status(); direct.raise_for_status()
        for field in ('cover_type','cover_name','probabilities'):
            assert stored.json()[field] == direct.json()[field]
        report['stored_prediction_matches_direct']=True
        report['prediction']=stored.json()
        report['status']='passed'
        Path('artifacts/services_validation.json').write_text(json.dumps(report,indent=2))
        print(json.dumps(report,indent=2))
    finally:
        for result in admin.delete_topics([topic]).values(): result.result(30)

if __name__ == '__main__':
    main()
