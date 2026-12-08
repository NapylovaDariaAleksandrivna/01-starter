from io import BytesIO
from pathlib import Path
import pytest
from pypdf import PdfReader
from app.main import create_app

@pytest.fixture
def settings(tmp_path):
    return {"TESTING": True, "DATABASE": str(tmp_path / "test.sqlite3"),
            "CATALOG": str(Path(__file__).resolve().parents[1] / "data/services.csv")}

@pytest.fixture
def client(settings):
    return create_app(settings).test_client()

ITEMS = [{"service_id": 1, "quantity": 1}, {"service_id": 2, "quantity": 1},
         {"service_id": 3, "quantity": 2}]

def test_catalog_and_home(client):
    assert client.get('/').status_code == 200
    r = client.get('/api/services')
    assert r.status_code == 200
    assert len(r.json) == 6
    assert r.json[0]['unit_price_minor'] == 3_000_000

def test_server_prices(client):
    r = client.post('/api/calculate', json={'items': ITEMS})
    assert r.status_code == 200
    assert r.json['subtotal_minor'] == 10_000_000
    assert r.json['total_minor'] == r.json['subtotal_minor'] - r.json['discount_minor']
    tampered = client.post('/api/calculate', json={'items': [{**ITEMS[0], 'unit_price_minor': 1}], 'total_minor': 1})
    assert tampered.status_code in (200, 400)
    if tampered.status_code == 200:
        assert tampered.json['subtotal_minor'] == 3_000_000

@pytest.mark.parametrize('items', [[], [{'service_id': 999, 'quantity': 1}],
    [{'service_id': 1, 'quantity': 0}], [{'service_id': 1, 'quantity': -1}],
    [{'service_id': 1, 'quantity': 1.5}], [{'service_id': 1, 'quantity': True}],
    [{'service_id': 1, 'quantity': 101}], [ITEMS[0], ITEMS[0]]])
def test_invalid_items(client, items):
    r = client.post('/api/calculate', json={'items': items})
    assert r.status_code == 400
    assert isinstance(r.json['error'], str)

def test_blank_client(client):
    assert client.post('/api/proposals', json={'client_name': '  ', 'items': ITEMS}).status_code == 400

def test_persistence_and_pdf(settings):
    first = create_app(settings).test_client()
    r = first.post('/api/proposals', json={'client_name': 'Vector Group', 'items': ITEMS})
    assert r.status_code == 201
    saved = r.json
    second = create_app(settings).test_client()
    assert saved in second.get('/api/proposals').json
    pdf = second.get(f"/api/proposals/{saved['id']}/pdf")
    assert pdf.status_code == 200
    assert pdf.mimetype == 'application/pdf'
    assert pdf.data.startswith(b'%PDF-')
    text = '\n'.join(page.extract_text() or '' for page in PdfReader(BytesIO(pdf.data)).pages)
    assert 'Vector Group' in text and 'Market Research' in text and 'Business Strategy' in text
    assert 'Subtotal' in text and 'Discount' in text and 'Total' in text
    compact = text.replace(',', '').replace(' ', '')
    assert f"{saved['total_minor']/100:.2f}RUB" in compact
    assert second.get('/api/proposals/999999/pdf').status_code == 404


def test_saved_snapshot_survives_catalog_change(settings, tmp_path):
    catalog = tmp_path / 'catalog.csv'
    catalog.write_text(Path(settings['CATALOG']).read_text(encoding='utf-8'), encoding='utf-8')
    config = {**settings, 'CATALOG': str(catalog)}
    first = create_app(config).test_client()
    r = first.post('/api/proposals', json={'client_name':'Vector Group','items':ITEMS})
    assert r.status_code == 201
    saved = r.json
    catalog.write_text(catalog.read_text(encoding='utf-8').replace('Analytics,30000', 'Analytics,40000'), encoding='utf-8')
    second = create_app(config).test_client()
    assert saved in second.get('/api/proposals').json
    assert second.post('/api/calculate', json={'items': ITEMS}).json['subtotal_minor'] == 11_000_000
    pdf = second.get(f"/api/proposals/{saved['id']}/pdf")
    assert pdf.status_code == 200
    text = ''.join(page.extract_text() or '' for page in PdfReader(BytesIO(pdf.data)).pages)
    assert f"{saved['total_minor']/100:.2f}RUB" in text.replace(',', '').replace(' ', '')
