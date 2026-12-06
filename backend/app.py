
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    JWTManager
)
import bcrypt
from database import init_db, get_db_connection
from datetime import timedelta
import re
import os

app = Flask(__name__)

CORS(app)

# JWT Configuration
app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY')

if not app.config['JWT_SECRET_KEY']:
    raise RuntimeError("JWT_SECRET_KEY environment variable is missing")

app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)

jwt = JWTManager(app)

# Initialize PostgreSQL
init_db()


# ---------- PUBLIC ROUTE: Submit Lead ----------

@app.route('/api/submit', methods=['POST'])
def submit_lead():

    data = request.get_json(silent=True) or {}

    name = data.get('name', '').strip()
    email = data.get('email', '').strip()
    phone = data.get('phone', '').strip()
    service = data.get('service', '').strip()
    message = data.get('message', '').strip()

    if not name or not email or not service:
        return jsonify({
            'error': 'Name, email, and service are required'
        }), 400

    if not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
        return jsonify({'error': 'Invalid email format'}), 400

    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO leads
            (name, email, phone, service, message, status)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (name, email, phone, service, message, 'New'))

        lead_id = cursor.fetchone()['id']

        conn.commit()

        return jsonify({
            'success': True,
            'message': 'Lead submitted successfully',
            'id': lead_id
        }), 201

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ---------- ADMIN AUTH ----------

@app.route('/api/login', methods=['POST'])
def admin_login():

    data = request.get_json(silent=True) or {}

    username = data.get('username', '')
    password = data.get('password', '')

    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400

    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            'SELECT * FROM users WHERE username = %s',
            (username,)
        )

        user = cursor.fetchone()

    finally:
        conn.close()

    if user and bcrypt.checkpw(
        password.encode('utf-8'),
        bytes(user['password'])
    ):

        access_token = create_access_token(
            identity=str(user['id'])
        )

        return jsonify({
            'success': True,
            'token': access_token,
            'username': username
        }), 200

    return jsonify({'error': 'Invalid credentials'}), 401


# ---------- PROTECTED ADMIN ROUTES ----------

@app.route('/api/leads', methods=['GET'])
@jwt_required()
def get_all_leads():

    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            'SELECT * FROM leads ORDER BY created_at DESC'
        )

        leads = cursor.fetchall()

        return jsonify({
            'success': True,
            'leads': [dict(lead) for lead in leads]
        })

    finally:
        conn.close()


# ---------- DASHBOARD STATS ----------

@app.route('/api/stats', methods=['GET'])
@jwt_required()
def get_stats():

    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            'SELECT COUNT(*) AS count FROM leads'
        )
        total = cursor.fetchone()['count']

        cursor.execute(
            "SELECT COUNT(*) AS count FROM leads WHERE status = %s",
            ('New',)
        )
        new = cursor.fetchone()['count']

        cursor.execute(
            "SELECT COUNT(*) AS count FROM leads WHERE status = %s",
            ('Contacted',)
        )
        contacted = cursor.fetchone()['count']

        cursor.execute(
            "SELECT COUNT(*) AS count FROM leads WHERE status = %s",
            ('Completed',)
        )
        completed = cursor.fetchone()['count']

        return jsonify({
            'success': True,
            'stats': {
                'total': total,
                'new': new,
                'contacted': contacted,
                'completed': completed
            }
        })

    finally:
        conn.close()


# ---------- UPDATE LEAD STATUS ----------

@app.route('/api/leads/<int:lead_id>/status', methods=['PUT'])
@jwt_required()
def update_status(lead_id):

    data = request.get_json(silent=True) or {}

    new_status = data.get('status')

    if new_status not in ['New', 'Contacted', 'Completed']:
        return jsonify({'error': 'Invalid status'}), 400

    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE leads
            SET status = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
            RETURNING id
        """, (new_status, lead_id))

        updated = cursor.fetchone()

        conn.commit()

        if not updated:
            return jsonify({'error': 'Lead not found'}), 404

        return jsonify({
            'success': True,
            'message': 'Status updated'
        })

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ---------- DELETE LEAD ----------

@app.route('/api/leads/<int:lead_id>', methods=['DELETE'])
@jwt_required()
def delete_lead(lead_id):

    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            'DELETE FROM leads WHERE id = %s RETURNING id',
            (lead_id,)
        )

        deleted = cursor.fetchone()

        conn.commit()

        if not deleted:
            return jsonify({'error': 'Lead not found'}), 404

        return jsonify({
            'success': True,
            'message': 'Lead deleted'
        })

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# ---------- HEALTH CHECK ----------

@app.route('/', methods=['GET'])
def home():
    return jsonify({
        'success': True,
        'message': 'Singh Security API is running!'
    })


# ---------- RUN APPLICATION ----------

if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5000)),
        debug=False
    )
