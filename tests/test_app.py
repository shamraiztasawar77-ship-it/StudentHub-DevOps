import csv
import io
import re

import pytest

from app import VERSION, create_app


@pytest.fixture
def app(tmp_path):
    return create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'test.sqlite3'),
                       'SECRET_KEY': 'test-only-key'})


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def record():
    return dict(name='Avery Example', enrollment='DEMO-001', email='avery@example.test',
                department='Software Engineering', semester='3')


def test_empty_directory(client):
    response = client.get('/')
    assert response.status_code == 200
    assert b'No students yet' in response.data


def test_health_reports_version(client):
    assert client.get('/health').json == {'status': 'ok', 'version': VERSION}


def test_form_renders(client):
    response = client.get('/students/new')
    assert response.status_code == 200
    assert b'Enrollment number' in response.data


def test_create_and_view(client, record):
    response = client.post('/students/new', data=record)
    assert response.status_code == 303
    page = client.get(response.location)
    assert b'Avery Example' in page.data and b'DEMO-001' in page.data


def test_edit(client, record):
    client.post('/students/new', data=record)
    assert b'Avery Example' in client.get('/students/1/edit').data
    response = client.post('/students/1/edit', data={**record, 'name': 'Avery Updated'})
    assert response.status_code == 303
    page = client.get('/').data
    assert b'Avery Updated' in page and b'Avery Example' not in page


def test_delete_requires_confirmation_post(client, record):
    client.post('/students/new', data=record)
    assert b'Delete student?' in client.get('/students/1/delete').data
    assert b'Avery Example' in client.get('/').data
    assert client.post('/students/1/delete').status_code == 303
    assert b'Avery Example' not in client.get('/').data


def test_case_insensitive_duplicate(client, record):
    client.post('/students/new', data=record)
    response = client.post('/students/new', data={**record, 'enrollment': 'demo-001'})
    assert response.status_code == 409
    assert b'already exists' in response.data


def test_update_cannot_use_another_student_enrollment(client, record):
    client.post('/students/new', data=record)
    client.post('/students/new', data={**record, 'enrollment': 'DEMO-002'})
    response = client.post('/students/2/edit', data=record)
    assert response.status_code == 409
    assert b'DEMO-002' in client.get('/').data


@pytest.mark.parametrize(('field', 'invalid'), [
    ('name', ''), ('enrollment', 'bad number'), ('email', 'invalid'),
    ('department', 'Unknown'), ('semester', '9'),
])
def test_validation(client, record, field, invalid):
    assert client.post('/students/new', data={**record, field: invalid}).status_code == 422
    assert b'No students yet' in client.get('/').data


@pytest.mark.parametrize('term', ['avery', 'demo-001', 'AVERY@EXAMPLE'])
def test_search(client, record, term):
    client.post('/students/new', data=record)
    client.post('/students/new', data={**record, 'enrollment': 'DEMO-002',
                                     'name': 'Morgan Example', 'email': 'morgan@example.test'})
    data = client.get('/', query_string={'q': term}).data
    assert b'Avery Example' in data
    assert b'Morgan Example' not in data


def test_department_filter(client, record):
    client.post('/students/new', data=record)
    client.post('/students/new', data={**record, 'enrollment': 'DEMO-002',
                                     'name': 'Morgan Example', 'department': 'Computer Science'})
    data = client.get('/', query_string={'department': 'Computer Science'}).data
    assert b'Morgan Example' in data and b'Avery Example' not in data


def test_semester_filter_applies_to_directory_and_csv(client, record):
    client.post('/students/new', data=record)
    client.post('/students/new', data={**record, 'enrollment': 'DEMO-002', 'semester': '5'})
    filters = {'semester': '5', 'department': record['department']}
    directory = client.get('/', query_string=filters).data
    assert b'DEMO-002' in directory and b'DEMO-001' not in directory
    export = client.get('/students/export.csv', query_string=filters).data
    assert b'DEMO-002' in export and b'DEMO-001' not in export
    assert b'No matching students' in client.get('/', query_string={'semester': '8'}).data


def test_missing_student(client):
    assert client.get('/students/999/edit').status_code == 404
    assert client.post('/students/999/delete').status_code == 404


def test_database_survives_restart(app, client, record):
    client.post('/students/new', data=record)
    restarted = create_app({'TESTING': True, 'DATABASE': app.config['DATABASE']})
    assert b'DEMO-001' in restarted.test_client().get('/').data


def test_csrf(app, record):
    app.config['TESTING'] = False
    client = app.test_client()
    assert client.post('/students/new', data=record).status_code == 400
    form = client.get('/students/new').data
    token = re.search(rb'name="csrf" value="([^"]+)"', form)[1].decode()
    assert client.post('/students/new', data={**record, 'csrf': token}).status_code == 303


def test_csv_respects_filters(client, record):
    client.post('/students/new', data=record)
    client.post('/students/new', data={**record, 'name': '=1+1', 'enrollment': 'DEMO-002'})
    response = client.get('/students/export.csv', query_string={'q': 'DEMO-002'})
    assert response.mimetype == 'text/csv'
    assert 'attachment' in response.headers['Content-Disposition']
    rows = list(csv.DictReader(io.StringIO(response.get_data(as_text=True))))
    assert [row['name'] for row in rows] == ["'=1+1"]


def test_release_upgrade_preserves_data(app, record):
    app.config['RELEASE'] = '1.0'
    client = app.test_client()
    assert client.post('/students/new', data=record).status_code == 303
    assert client.get('/health').json['version'] == '1.0'
    assert b'Export CSV' not in client.get('/').data
    assert client.get('/students/export.csv').status_code == 404
    upgraded = create_app({'TESTING': True, 'DATABASE': app.config['DATABASE'], 'RELEASE': '2.0'})
    client = upgraded.test_client()
    assert client.get('/health').json['version'] == '2.0'
    assert b'DEMO-001' in client.get('/').data
    assert b'DEMO-001' in client.get('/students/export.csv').data
