import { useEffect, useState } from 'react';
import { Link, Route, Routes } from 'react-router-dom';
import axios from 'axios';

const API_URL = 'http://localhost:8000/api';

function App() {
  const [token, setToken] = useState(localStorage.getItem('token') || '');
  const [user, setUser] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [dashboard, setDashboard] = useState(null);
  const [form, setForm] = useState({ name: '', email: '', password: '' });
  const [activeTab, setActiveTab] = useState('login');
  const [file, setFile] = useState(null);

  const authHeader = token ? { Authorization: `Bearer ${token}` } : {};

  useEffect(() => {
    if (token) {
      axios.get(`${API_URL}/auth/profile`, { headers: authHeader }).then((res) => setUser(res.data)).catch(() => setToken(''));
      loadDocuments();
      loadDashboard();
    }
  }, [token]);

  const loadDocuments = async () => {
    const res = await axios.get(`${API_URL}/documents`, { headers: authHeader });
    setDocuments(res.data);
  };

  const loadDashboard = async () => {
    const res = await axios.get(`${API_URL}/dashboard`, { headers: authHeader });
    setDashboard(res.data);
  };

  const handleAuth = async (e) => {
    e.preventDefault();
    try {
      const endpoint = activeTab === 'login' ? '/auth/login' : '/auth/register';
      const payload = activeTab === 'login'
        ? new URLSearchParams({ username: form.email, password: form.password })
        : { name: form.name, email: form.email, password: form.password };
      const headers = activeTab === 'login'
        ? { 'Content-Type': 'application/x-www-form-urlencoded' }
        : { 'Content-Type': 'application/json' };
      const res = await axios.post(`${API_URL}${endpoint}`, payload, { headers });
      if (activeTab === 'login') {
        localStorage.setItem('token', res.data.access_token);
        setToken(res.data.access_token);
      } else {
        setActiveTab('login');
      }
    } catch (error) {
      alert(error.response?.data?.detail || 'Authentication failed');
    }
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) return;
    const formData = new FormData();
    formData.append('file', file);
    const res = await axios.post(`${API_URL}/documents/upload`, formData, { headers: { ...authHeader, 'Content-Type': 'multipart/form-data' } });
    alert(`Uploaded ${res.data.document_name}`);
    loadDocuments();
    loadDashboard();
  };

  const handleProcess = async (id) => {
    await axios.post(`${API_URL}/parser/process/${id}`, {}, { headers: authHeader });
    loadDocuments();
    loadDashboard();
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    setToken('');
    setUser(null);
  };

  if (!token) {
    return (
      <div className="page">
        <div className="card auth-card">
          <h1>Financial Document Parser</h1>
          <p>AI-assisted document understanding for financial teams</p>
          <div className="tabs">
            <button onClick={() => setActiveTab('login')} className={activeTab === 'login' ? 'active' : ''}>Login</button>
            <button onClick={() => setActiveTab('register')} className={activeTab === 'register' ? 'active' : ''}>Register</button>
          </div>
          <form onSubmit={handleAuth}>
            {activeTab === 'register' && <input placeholder="Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />}
            <input type="email" placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            <input type="password" placeholder="Password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
            <button type="submit">{activeTab === 'login' ? 'Login' : 'Register'}</button>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div className="page">
      <nav className="navbar">
        <div>
          <h2>Financial Document Parser</h2>
          <p>{user?.email}</p>
        </div>
        <button onClick={handleLogout}>Logout</button>
      </nav>

      <div className="stats-grid">
        <div className="card stat-card">
          <h3>Total Documents</h3>
          <strong>{dashboard?.total_documents || 0}</strong>
        </div>
        <div className="card stat-card">
          <h3>Parsed</h3>
          <strong>{dashboard?.successfully_parsed || 0}</strong>
        </div>
        <div className="card stat-card">
          <h3>Success Rate</h3>
          <strong>{dashboard?.success_rate || 0}%</strong>
        </div>
      </div>

      <div className="card">
        <h3>Upload Document</h3>
        <form onSubmit={handleUpload} className="upload-form">
          <input type="file" onChange={(e) => setFile(e.target.files[0])} />
          <button type="submit">Upload</button>
        </form>
      </div>

      <div className="card">
        <h3>Documents</h3>
        <ul className="document-list">
          {documents.map((doc) => (
            <li key={doc.id}>
              <div>
                <strong>{doc.document_name}</strong>
                <p>{doc.document_type} • {doc.status}</p>
              </div>
              <button onClick={() => handleProcess(doc.id)}>Process</button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

export default App;
