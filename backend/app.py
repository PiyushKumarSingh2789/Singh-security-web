from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity, JWTManager
import bcrypt
from database import init_db, get_db_connection
from datetime import timedelta
import re

app = Flask(__name__)
CORS(app)
import os

app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)
jwt = JWTManager(app)

init_db()

# ---------- PUBLIC ROUTE: Submit Lead ----------
@app.route('/api/submit', methods=['POST'])
def submit_lead():
    data = request.get_json()
    name = data.get('name', '').strip()
    email = data.get('email', '').strip()
    phone = data.get('phone', '').strip()
    service = data.get('service', '').strip()
    message = data.get('message', '').strip()

    if not name or not email or not service:
        return jsonify({'error': 'Name, email, and service are required'}), 400
    if not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
        return jsonify({'error': 'Invalid email format'}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO leads (name, email, phone, service, message, status)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (name, email, phone, service, message, 'New'))
    conn.commit()
    lead_id = cursor.lastrowid
    conn.close()
    return jsonify({'success': True, 'message': 'Lead submitted successfully', 'id': lead_id}), 201

# ---------- ADMIN AUTH ----------
@app.route('/api/login', methods=['POST'])
def admin_login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    conn.close()
    
    if user and bcrypt.checkpw(password.encode('utf-8'), user['password']):
        access_token = create_access_token(identity=user['id'])
        return jsonify({'success': True, 'token': access_token, 'username': username}), 200
    return jsonify({'error': 'Invalid credentials'}), 401

# ---------- PROTECTED ADMIN ROUTES ----------
@app.route('/api/leads', methods=['GET'])
@jwt_required()
def get_all_leads():
    conn = get_db_connection()
    leads = conn.execute('SELECT * FROM leads ORDER BY created_at DESC').fetchall()
    conn.close()
    return jsonify({'success': True, 'leads': [dict(lead) for lead in leads]})

@app.route('/api/stats', methods=['GET'])
@jwt_required()
def get_stats():
    conn = get_db_connection()
    total = conn.execute('SELECT COUNT(*) as count FROM leads').fetchone()['count']
    new = conn.execute('SELECT COUNT(*) as count FROM leads WHERE status = "New"').fetchone()['count']
    contacted = conn.execute('SELECT COUNT(*) as count FROM leads WHERE status = "Contacted"').fetchone()['count']
    completed = conn.execute('SELECT COUNT(*) as count FROM leads WHERE status = "Completed"').fetchone()['count']
    conn.close()
    return jsonify({'success': True, 'stats': {'total': total, 'new': new, 'contacted': contacted, 'completed': completed}})

@app.route('/api/leads/<int:lead_id>/status', methods=['PUT'])
@jwt_required()
def update_status(lead_id):
    data = request.get_json()
    new_status = data.get('status')
    if new_status not in ['New', 'Contacted', 'Completed']:
        return jsonify({'error': 'Invalid status'}), 400
    
    conn = get_db_connection()
    conn.execute('UPDATE leads SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?', 
                 (new_status, lead_id))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': 'Status updated'})

@app.route('/api/leads/<int:lead_id>', methods=['DELETE'])
@jwt_required()
def delete_lead(lead_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM leads WHERE id = ?', (lead_id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': 'Lead deleted'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)