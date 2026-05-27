from flask import Flask, request, jsonify, render_template
import sqlite3, json, os
from datetime import datetime

app = Flask(__name__)

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'risk.db')
ADMIN_PASS = os.environ.get('ADMIN_PASSWORD', 'admin1234')


def db_conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    with db_conn() as c:
        c.execute('''CREATE TABLE IF NOT EXISTS assessments (
            id TEXT PRIMARY KEY,
            type TEXT,
            department TEXT,
            score INTEGER,
            risk_level TEXT,
            data TEXT NOT NULL,
            created_at TEXT NOT NULL
        )''')
        c.commit()


init_db()


def score_to_level(s):
    if s >= 17: return 'very_high'
    if s >= 10: return 'high'
    if s >= 5:  return 'medium'
    if s >= 2:  return 'low'
    return 'very_low'


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/assessments', methods=['GET'])
def list_all():
    with db_conn() as c:
        rows = c.execute(
            'SELECT data FROM assessments ORDER BY created_at DESC'
        ).fetchall()
    return jsonify([json.loads(r['data']) for r in rows])


@app.route('/api/assessments', methods=['POST'])
def create():
    d = request.get_json()
    if not d:
        return jsonify({'error': 'empty body'}), 400
    aid = datetime.now().strftime('%Y%m%d%H%M%S') + os.urandom(3).hex()
    now = datetime.now().isoformat()
    d['id'] = aid
    d['createdAt'] = now
    score = int(d.get('likelihood', 1)) * int(d.get('consequence', 1))
    level = score_to_level(score)
    d['score'] = score
    d['riskLevelKey'] = level
    with db_conn() as c:
        c.execute(
            'INSERT INTO assessments VALUES(?,?,?,?,?,?,?)',
            (aid, d.get('riskType', ''), d.get('department', ''),
             score, level, json.dumps(d, ensure_ascii=False), now)
        )
        c.commit()
    return jsonify(d), 201


@app.route('/api/assessments/<aid>', methods=['DELETE'])
def delete(aid):
    with db_conn() as c:
        c.execute('DELETE FROM assessments WHERE id=?', (aid,))
        c.commit()
    return jsonify({'ok': True})


@app.route('/api/clear', methods=['POST'])
def clear():
    with db_conn() as c:
        c.execute('DELETE FROM assessments')
        c.commit()
    return jsonify({'ok': True})


@app.route('/api/auth', methods=['POST'])
def auth():
    d = request.get_json()
    ok = bool(d and d.get('password') == ADMIN_PASS)
    return jsonify({'ok': ok}), (200 if ok else 401)


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
