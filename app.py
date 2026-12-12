import csv
import hmac
import io
import os
import re
import secrets
import sqlite3
from pathlib import Path

from flask import (
    Flask, Response, abort, flash, g, redirect, render_template,
    request, session, url_for,
)

DEPARTMENTS = ('Computer Science', 'Software Engineering', 'Information Technology',
               'Business Administration', 'Electrical Engineering')
VERSION = '2.0'


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=os.getenv('STUDENTHUB_DATABASE', str(Path(app.instance_path) / 'students.sqlite3')),
        SECRET_KEY=os.getenv('STUDENTHUB_SECRET_KEY') or secrets.token_hex(32),
        RELEASE=os.getenv('STUDENTHUB_RELEASE', VERSION),
        SESSION_COOKIE_SAMESITE='Lax',
    )
    if config:
        app.config.update(config)

    def db():
        if 'db' not in g:
            g.db = sqlite3.connect(app.config['DATABASE'], timeout=5)
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(_error):
        connection = g.pop('db', None)
        if connection is not None:
            connection.close()

    Path(app.config['DATABASE']).parent.mkdir(parents=True, exist_ok=True)
    with app.app_context(), db() as connection:
        connection.execute('''
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                enrollment TEXT NOT NULL COLLATE NOCASE UNIQUE,
                email TEXT NOT NULL,
                department TEXT NOT NULL,
                semester INTEGER NOT NULL CHECK (semester BETWEEN 1 AND 8)
            )
        ''')

    @app.context_processor
    def context():
        if 'csrf' not in session:
            session['csrf'] = secrets.token_urlsafe(32)
        return {'version': app.config['RELEASE'], 'departments': DEPARTMENTS, 'csrf': session['csrf']}

    @app.before_request
    def validate_csrf():
        if request.method == 'POST' and not app.config.get('TESTING'):
            token = session.get('csrf', '')
            if not token or not hmac.compare_digest(token.encode(), request.form.get('csrf', '').encode()):
                abort(400, description='The form session expired. Reload the page and try again.')

    def filtered_students():
        query = request.args.get('q', '').strip()
        department = request.args.get('department', '').strip()
        semester = request.args.get('semester', '').strip()
        return db().execute('''
            SELECT * FROM students
            WHERE (? = '' OR instr(lower(name), lower(?)) > 0
                OR instr(lower(enrollment), lower(?)) > 0 OR instr(lower(email), lower(?)) > 0)
              AND (? = '' OR department = ?)
              AND (? = '' OR semester = ?)
            ORDER BY name COLLATE NOCASE, id
        ''', (query, query, query, query, department, department, semester, semester)).fetchall()

    @app.get('/')
    def index():
        stats = db().execute('''
            SELECT count(*) AS total, count(DISTINCT department) AS departments,
                   count(DISTINCT semester) AS semesters FROM students
        ''').fetchone()
        return render_template('index.html', students=filtered_students(), stats=stats)

    @app.get('/students/export.csv')
    def export():
        if app.config['RELEASE'] == '1.0':
            abort(404)

        def spreadsheet_cell(value):
            if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
                return "'" + value
            return value

        buffer = io.StringIO(newline='')
        writer = csv.writer(buffer)
        fields = ('name', 'enrollment', 'email', 'department', 'semester')
        writer.writerow(fields)
        for student in filtered_students():
            writer.writerow(spreadsheet_cell(student[field]) for field in fields)
        return Response(buffer.getvalue(), mimetype='text/csv', headers={
            'Content-Disposition': 'attachment; filename=studenthub-students.csv',
            'Cache-Control': 'no-store',
        })

    def get_student(student_id):
        result = db().execute('SELECT * FROM students WHERE id = ?', (student_id,)).fetchone()
        if result is None:
            abort(404)
        return result

    @app.route('/students/new', methods=['GET', 'POST'])
    @app.route('/students/<int:student_id>/edit', methods=['GET', 'POST'])
    def edit(student_id=None):
        student = get_student(student_id) if student_id is not None else {}
        if request.method == 'GET':
            return render_template('form.html', student=student, editing=student_id is not None)

        fields = ('name', 'enrollment', 'email', 'department', 'semester')
        values = {field: request.form.get(field, '').strip() for field in fields}
        errors = {}
        if not 1 <= len(values['name']) <= 100:
            errors['name'] = 'Enter a name of 1 to 100 characters.'
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{1,39}', values['enrollment']):
            errors['enrollment'] = 'Enter 2 to 40 letters, numbers or hyphens.'
        if len(values['email']) > 254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', values['email']):
            errors['email'] = 'Enter a valid email address.'
        if values['department'] not in DEPARTMENTS:
            errors['department'] = 'Choose a department from the list.'
        if values['semester'] not in {str(number) for number in range(1, 9)}:
            errors['semester'] = 'Select a semester from 1 through 8.'
        if errors:
            return render_template('form.html', student=values, errors=errors,
                                   editing=student_id is not None), 422

        parameters = tuple(values[field] for field in fields)
        try:
            with db() as connection:
                if student_id is None:
                    connection.execute('''
                        INSERT INTO students (name, enrollment, email, department, semester)
                        VALUES (?, ?, ?, ?, ?)
                    ''', parameters)
                else:
                    cursor = connection.execute('''
                        UPDATE students SET name=?, enrollment=?, email=?, department=?, semester=?
                        WHERE id=?
                    ''', (*parameters, student_id))
                    if cursor.rowcount == 0:
                        abort(404)
        except sqlite3.IntegrityError as error:
            if error.sqlite_errorname != 'SQLITE_CONSTRAINT_UNIQUE':
                raise
            return render_template('form.html', student=values, editing=student_id is not None,
                                   errors={'enrollment': 'This enrollment number already exists.'}), 409
        flash('Student added.' if student_id is None else 'Student updated.')
        return redirect(url_for('index'), code=303)

    @app.get('/students/<int:student_id>/delete')
    def confirm_delete(student_id):
        return render_template('delete.html', student=get_student(student_id))

    @app.post('/students/<int:student_id>/delete')
    def delete(student_id):
        with db() as connection:
            if connection.execute('DELETE FROM students WHERE id = ?', (student_id,)).rowcount == 0:
                abort(404)
        flash('Student deleted.')
        return redirect(url_for('index'), code=303)

    @app.get('/health')
    def health():
        try:
            db().execute('SELECT id FROM students LIMIT 1').fetchone()
        except sqlite3.Error:
            app.logger.exception('Database health check failed')
            return {'status': 'unavailable', 'version': app.config['RELEASE']}, 503
        return {'status': 'ok', 'version': app.config['RELEASE']}

    @app.errorhandler(404)
    def missing(_error):
        return render_template('error.html', message='The requested page or student could not be found.'), 404

    @app.errorhandler(sqlite3.Error)
    def unavailable(error):
        app.logger.error('Database operation failed: %s', error)
        return render_template('error.html', message='The database is temporarily unavailable.'), 503

    return app
