const API_BASE = 'https://singh-security-web.onrender.com/api';
let token = null;

// Login
document.getElementById('loginBtn')?.addEventListener('click', async () => {
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    const res = await fetch(`${API_BASE}/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password })
    });
    const data = await res.json();
    if (res.ok) {
        token = data.token;
        localStorage.setItem('adminToken', token);
        showDashboard();
    } else {
        document.getElementById('loginError').innerText = data.error || 'Login failed';
    }
});

// Logout
document.getElementById('logoutBtn')?.addEventListener('click', () => {
    localStorage.removeItem('adminToken');
    location.reload();
});

async function showDashboard() {
    document.getElementById('loginContainer').style.display = 'none';
    document.getElementById('dashboard').style.display = 'block';
    await loadStats();
    await loadLeads();
}

async function loadStats() {
    const res = await fetch(`${API_BASE}/stats`, {
        headers: { 'Authorization': `Bearer ${localStorage.getItem('adminToken')}` }
    });
    const data = await res.json();
    if (data.success) {
        document.getElementById('totalCount').innerText = data.stats.total;
        document.getElementById('newCount').innerText = data.stats.new;
        document.getElementById('contactedCount').innerText = data.stats.contacted;
        document.getElementById('completedCount').innerText = data.stats.completed;
    }
}

async function loadLeads() {
    const res = await fetch(`${API_BASE}/leads`, {
        headers: { 'Authorization': `Bearer ${localStorage.getItem('adminToken')}` }
    });
    const data = await res.json();
    if (data.success) {
        const tbody = document.querySelector('#leadsTable tbody');
        tbody.innerHTML = '';
        data.leads.forEach(lead => {
            const row = tbody.insertRow();
            row.insertCell(0).innerText = lead.id;
            row.insertCell(1).innerText = lead.name;
            row.insertCell(2).innerText = lead.email;
            row.insertCell(3).innerText = lead.phone || '-';
            row.insertCell(4).innerText = lead.service;
            row.insertCell(5).innerText = lead.message?.substring(0, 50) || '-';
            const statusCell = row.insertCell(6);
            const select = document.createElement('select');
            select.className = 'status-select';
            ['New', 'Contacted', 'Completed'].forEach(s => {
                const opt = document.createElement('option');
                opt.value = s;
                opt.innerText = s;
                if (s === lead.status) opt.selected = true;
                select.appendChild(opt);
            });
            select.onchange = () => updateStatus(lead.id, select.value);
            statusCell.appendChild(select);
            row.insertCell(7).innerText = new Date(lead.created_at).toLocaleString();
            const actionsCell = row.insertCell(8);
            const delBtn = document.createElement('button');
            delBtn.innerText = 'Delete';
            delBtn.className = 'delete-btn';
            delBtn.onclick = () => deleteLead(lead.id);
            actionsCell.appendChild(delBtn);
        });
    }
}

async function updateStatus(id, status) {
    await fetch(`${API_BASE}/leads/${id}/status`, {
        method: 'PUT',
        headers: { 
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${localStorage.getItem('adminToken')}`
        },
        body: JSON.stringify({ status })
    });
    loadStats();
    loadLeads();
}

async function deleteLead(id) {
    if (confirm('Delete this lead?')) {
        await fetch(`${API_BASE}/leads/${id}`, {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${localStorage.getItem('adminToken')}` }
        });
        loadStats();
        loadLeads();
    }
}

// Auto-login if token exists
window.onload = () => {
    const savedToken = localStorage.getItem('adminToken');
    if (savedToken) {
        token = savedToken;
        showDashboard();
    } else {
        document.getElementById('loginContainer').style.display = 'flex';
    }
};