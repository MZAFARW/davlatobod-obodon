from flask import Flask, jsonify, request, send_from_directory
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent
DB = BASE / 'requests.db'
app = Flask(__name__, static_folder=None)
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024


def get_db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with get_db() as con:
        con.execute('''CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lat REAL NOT NULL,
            lng REAL NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'new',
            photo TEXT,
            created_at TEXT NOT NULL
        )''')


@app.get('/')
def index():
    return send_from_directory(BASE, 'index.html')


@app.get('/api/requests')
def list_requests():
    with get_db() as con:
        rows = con.execute('SELECT * FROM requests ORDER BY id').fetchall()
    return jsonify([dict(r) for r in rows])


@app.post('/api/requests')
def create_request():
    data = request.get_json(silent=True) or {}
    try:
        lat, lng = float(data['lat']), float(data['lng'])
        category = str(data['category']).strip()
        description = str(data['description']).strip()
    except (KeyError, TypeError, ValueError):
        return jsonify(error='invalid data'), 400
    if not category or not description or category not in {'road','lighting','green','sanitation','other'}:
        return jsonify(error='invalid data'), 400
    photo = data.get('photo')
    created = datetime.now(timezone.utc).isoformat()
    with get_db() as con:
        cur = con.execute('INSERT INTO requests(lat,lng,category,description,status,photo,created_at) VALUES(?,?,?,?,?,?,?)',
                          (lat,lng,category,description,'new',photo,created))
        rid = cur.lastrowid
        row = con.execute('SELECT * FROM requests WHERE id=?',(rid,)).fetchone()
    return jsonify(dict(row)), 201


@app.patch('/api/requests/<int:rid>')
def update_request(rid):
    data = request.get_json(silent=True) or {}
    status = data.get('status')
    if status not in {'new','progress','done'}:
        return jsonify(error='invalid status'), 400
    with get_db() as con:
        cur = con.execute('UPDATE requests SET status=? WHERE id=?',(status,rid))
        if cur.rowcount == 0:
            return jsonify(error='not found'), 404
        row = con.execute('SELECT * FROM requests WHERE id=?',(rid,)).fetchone()
    return jsonify(dict(row))


if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
