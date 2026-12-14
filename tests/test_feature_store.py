import json
from datetime import datetime
import pytest
from src.feature_store import make_record, timestamp
from src.streaming import event_for, decode, canonical, consume_one
from src.enrich import parse_areas
from tests.test_data import example


def record():
    return make_record(7, '2026-12-14T12:00:00+03:00', example().iloc[0].to_dict())


def test_contract_and_event_validation():
    row = record()
    assert row['available_at'] == '2026-12-14T09:00:00.000000Z'
    assert len(row['raw_features']) == 54 and len(row['engineered_features']) == 4
    assert 'Cover_Type' not in row['raw_features']
    event = event_for(row)
    assert decode(canonical(event), b'7')[1] == row
    assert event_for(row)['event_id'] == event['event_id']
    with pytest.raises(ValueError): decode(canonical(event), b'8')
    event['engineered_features']['Aspect_sin'] = 999
    with pytest.raises(ValueError): decode(canonical(event), b'7')
    with pytest.raises(ValueError): timestamp(datetime(2026,1,1))
    with pytest.raises(ValueError): make_record(-1, row['available_at'], row['raw_features'])
    with pytest.raises(ValueError): make_record(1, row['available_at'], {})


def test_commit_only_after_processing(monkeypatch):
    import src.streaming as streaming
    calls = []
    class Consumer:
        def commit(self, **kwargs):
            assert kwargs == {'message':'message', 'asynchronous':False}
            calls.append('commit')
    def process(*args): calls.append('db_and_redis'); return record()
    monkeypatch.setattr(streaming, 'process_message', process)
    consume_one(None, None, Consumer(), 'message')
    assert calls == ['db_and_redis','commit']
    calls.clear()
    def failure(*args): raise ConnectionError('Redis недоступен')
    monkeypatch.setattr(streaming, 'process_message', failure)
    with pytest.raises(ConnectionError): consume_one(None,None,Consumer(),'message')
    assert calls == []


def test_scraper_fails_when_page_changes():
    html = '<p>Neota (area 2), Rawah (area 1), Comanche Peak (area 3), Cache la Poudre (area 4)</p>'
    assert parse_areas(html)[4] == 'Cache la Poudre'
    with pytest.raises(ValueError): parse_areas('<p>Нет справочника</p>')


def test_online_api_missing_and_outage(monkeypatch):
    from fastapi.testclient import TestClient
    from api.main import app
    from src.feature_store import OnlineStore
    from redis.exceptions import ConnectionError as RedisConnectionError
    with TestClient(app) as client:
        monkeypatch.setattr(OnlineStore, 'get', lambda self, key: None)
        assert client.get('/features/7').status_code == 404
        assert client.get('/features/-1').status_code == 422
        def fail(*args): raise RedisConnectionError('offline')
        monkeypatch.setattr(OnlineStore, 'get', fail)
        assert client.post('/predict/stored/7').status_code == 503
        monkeypatch.setattr(OnlineStore, 'get', lambda self,key: record())
        assert client.get('/features/7').json() == record()
        assert client.post('/predict/stored/7').status_code in (200,503)
