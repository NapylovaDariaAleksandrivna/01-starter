from app.pricing import discount_rate
from app.main import create_app
from pathlib import Path

def test_mvp_zero_discount(tmp_path):
    assert discount_rate(10_000_000) == 0
    config = {'TESTING': True, 'DATABASE': str(tmp_path/'mvp.sqlite3'),
              'CATALOG': str(Path(__file__).resolve().parents[1]/'data/services.csv')}
    r = create_app(config).test_client().post('/api/calculate', json={'items': [{'service_id':2, 'quantity':2}]})
    assert r.status_code == 200
    assert r.json['discount_minor'] == 0 and r.json['total_minor'] == 10_000_000
