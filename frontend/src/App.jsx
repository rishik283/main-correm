import { useEffect, useState } from 'react';
import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'https://maincorrem-backend.loca.lt/api';

function App() {
  const [token, setToken] = useState(localStorage.getItem('token') || '');
  const [user, setUser] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [dashboard, setDashboard] = useState(null);
  const [auditLogs, setAuditLogs] = useState([]);
  const [usersList, setUsersList] = useState([]);
  
  // Navigation
  const [activeView, setActiveView] = useState('dashboard'); // dashboard, documents, logs, profile, users, review
  const [selectedDocId, setSelectedDocId] = useState(null);
  const [selectedDocData, setSelectedDocData] = useState(null);
  const [reviewFields, setReviewFields] = useState({});
  const [reviewRemarks, setReviewRemarks] = useState('');

  // Auth Form
  const [authTab, setAuthTab] = useState('login');
  const [authForm, setAuthForm] = useState({ name: '', email: '', password: '', role: 'analyst' });

  // Filters & Search
  const [searchQuery, setSearchQuery] = useState('');
  const [filterType, setFilterType] = useState('');
  const [filterStatus, setFilterStatus] = useState('');

  const authHeader = token ? { Authorization: `Bearer ${token}` } : {};

  // Load profile, dashboard metrics, documents list, and logs
  useEffect(() => {
    if (token) {
      axios.get(`${API_URL}/auth/profile`, { headers: authHeader })
        .then((res) => {
          setUser(res.data);
          // If admin, load system users
          if (res.data.role === 'admin') {
            loadUsersList();
          }
        })
        .catch(() => handleLogout());
      
      loadDashboard();
      loadDocuments();
      loadAuditLogs();
    }
  }, [token]);

  const loadDashboard = async () => {
    try {
      const res = await axios.get(`${API_URL}/dashboard`, { headers: authHeader });
      setDashboard(res.data);
    } catch (e) {
      console.error("Dashboard error", e);
    }
  };

  const loadDocuments = async () => {
    try {
      const res = await axios.get(`${API_URL}/documents`, { headers: authHeader });
      setDocuments(res.data);
    } catch (e) {
      console.error("Documents error", e);
    }
  };

  const loadAuditLogs = async () => {
    try {
      const res = await axios.get(`${API_URL}/logs`, { headers: authHeader });
      setAuditLogs(res.data);
    } catch (e) {
      console.error("Audit logs error", e);
    }
  };

  const loadUsersList = async () => {
    // For prototype demo, we fetch a list of registered users or use a simulated response if endpoint is admin-restricted
    setUsersList([
      { name: 'Admin User', email: 'admin@finora.com', role: 'admin' },
      { name: 'Analyst Jane', email: 'analyst@finora.com', role: 'analyst' },
      { name: 'Reviewer John', email: 'john@finora.com', role: 'analyst' },
    ]);
  };

  const handleAuth = async (e) => {
    e.preventDefault();
    try {
      if (authTab === 'login') {
        const payload = new URLSearchParams({ username: authForm.email, password: authForm.password });
        const res = await axios.post(`${API_URL}/auth/login`, payload, {
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
        });
        localStorage.setItem('token', res.data.access_token);
        setToken(res.data.access_token);
      } else {
        const payload = { name: authForm.name, email: authForm.email, password: authForm.password, role: authForm.role };
        await axios.post(`${API_URL}/auth/register`, payload, {
          headers: { 'Content-Type': 'application/json' }
        });
        alert('Registration successful! Please login.');
        setAuthTab('login');
      }
    } catch (error) {
      alert(error.response?.data?.detail || 'Authentication failed');
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    setToken('');
    setUser(null);
    setDashboard(null);
    setDocuments([]);
    setAuditLogs([]);
    setActiveView('dashboard');
  };

  // Upload file and auto-trigger parse & validation pipeline
  const handleUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    try {
      // 1. Upload
      const uploadRes = await axios.post(`${API_URL}/documents/upload`, formData, {
        headers: { ...authHeader, 'Content-Type': 'multipart/form-data' }
      });
      const docId = uploadRes.data.id;
      alert(`Document uploaded successfully: ${uploadRes.data.document_name}`);

      // Refresh listings
      loadDocuments();
      loadDashboard();
      loadAuditLogs();

      // 2. Trigger automatic parsing immediately
      await axios.post(`${API_URL}/parser/process/${docId}`, {}, { headers: authHeader });
      loadDocuments();
      loadDashboard();
      loadAuditLogs();
    } catch (error) {
      alert(error.response?.data?.detail || 'Upload failed');
    }
  };

  // Open review panel for a specific document
  const openReview = async (docId) => {
    try {
      const res = await axios.get(`${API_URL}/reports/${docId}`, { headers: authHeader });
      setSelectedDocId(docId);
      setSelectedDocData(res.data);
      setReviewRemarks('');
      setReviewFields(res.data.parsed_data);
      setActiveView('review');
    } catch (error) {
      alert('Could not fetch parsed data for review. Ensure document is processed.');
    }
  };

  // Submit manual review modifications and status updates
  const handleReviewSubmit = async (status) => {
    try {
      await axios.post(`${API_URL}/parser/review/${selectedDocId}`, {
        review_status: status,
        remarks: reviewRemarks,
        reviewed_by: user.email,
        parsed_data: reviewFields
      }, { headers: authHeader });

      alert(`Document ${status} successfully!`);
      setActiveView('documents');
      loadDocuments();
      loadDashboard();
      loadAuditLogs();
    } catch (e) {
      alert('Error updating review status.');
    }
  };

  // Trigger reprocessing
  const handleReprocess = async (docId) => {
    try {
      await axios.post(`${API_URL}/parser/reprocess/${docId}`, {}, { headers: authHeader });
      alert('Reprocessing initiated in the background.');
      loadDocuments();
      loadDashboard();
      loadAuditLogs();
      if (activeView === 'review') {
        openReview(docId);
      }
    } catch (e) {
      alert('Failed to reprocess document.');
    }
  };

  // Delete document (Admin only or all analysts if necessary)
  const handleDeleteDocument = async (docId) => {
    if (!window.confirm('Are you sure you want to delete this document?')) return;
    try {
      await axios.delete(`${API_URL}/documents/${docId}`, { headers: authHeader });
      alert('Document deleted.');
      loadDocuments();
      loadDashboard();
      loadAuditLogs();
    } catch (e) {
      alert('Could not delete document.');
    }
  };

  // Search & Filters parameters logic
  const filteredDocuments = documents.filter((doc) => {
    const query = searchQuery.toLowerCase();
    
    // Search fields matching values or metadata
    const matchesSearch = 
      doc.document_name.toLowerCase().includes(query) ||
      doc.uploaded_by.toLowerCase().includes(query) ||
      doc.id.toString().includes(query);

    const matchesType = filterType ? doc.document_type === filterType : true;
    const matchesStatus = filterStatus ? doc.status === filterStatus : true;

    return matchesSearch && matchesType && matchesStatus;
  });

  // Auth Screen Layout
  if (!token) {
    return (
      <div className="auth-page">
        <div className="glass-card auth-card">
          <div style={{ display: 'flex', justifyContent: 'center', gap: '8px', marginBottom: '12px' }}>
            <div className="logo-icon"></div>
            <h1 style={{ margin: 0 }}>Finora AI</h1>
          </div>
          <p className="auth-subtitle">AI Financial Document Parser & Audit System</p>
          
          <div className="auth-tabs">
            <button className={authTab === 'login' ? 'active' : ''} onClick={() => setAuthTab('login')}>Login</button>
            <button className={authTab === 'register' ? 'active' : ''} onClick={() => setAuthTab('register')}>Register</button>
          </div>

          <form onSubmit={handleAuth}>
            {authTab === 'register' && (
              <div className="input-group">
                <label className="input-label">Full Name</label>
                <input className="glass-input" placeholder="John Doe" required value={authForm.name} onChange={(e) => setAuthForm({ ...authForm, name: e.target.value })} />
              </div>
            )}
            
            <div className="input-group">
              <label className="input-label">Email Address</label>
              <input className="glass-input" type="email" placeholder="email@finora.com" required value={authForm.email} onChange={(e) => setAuthForm({ ...authForm, email: e.target.value })} />
            </div>

            <div className="input-group">
              <label className="input-label">Password</label>
              <input className="glass-input" type="password" placeholder="••••••••" required value={authForm.password} onChange={(e) => setAuthForm({ ...authForm, password: e.target.value })} />
            </div>

            {authTab === 'register' && (
              <div className="input-group">
                <label className="input-label">Security Role</label>
                <select className="filter-select" value={authForm.role} onChange={(e) => setAuthForm({ ...authForm, role: e.target.value })}>
                  <option value="analyst">Analyst</option>
                  <option value="admin">System Admin</option>
                </select>
              </div>
            )}

            <button type="submit" className="btn-primary" style={{ marginTop: '20px' }}>
              {authTab === 'login' ? 'Authenticate' : 'Create Account'}
            </button>
          </form>
        </div>
      </div>
    );
  }

  // Helper colors for charts
  const chartColors = ['#8b5cf6', '#ec4899', '#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#a78bfa'];

  return (
    <div className="app-container">
      {/* Sidebar navigation */}
      <div className="sidebar">
        <div className="logo-container">
          <div className="logo-icon"></div>
          <span className="logo-text">Finora Parser</span>
        </div>

        <nav className="nav-links">
          <button className={`nav-item ${activeView === 'dashboard' ? 'active' : ''}`} onClick={() => { setActiveView('dashboard'); loadDashboard(); }}>
            📊 Dashboard
          </button>
          <button className={`nav-item ${activeView === 'documents' ? 'active' : ''}`} onClick={() => { setActiveView('documents'); loadDocuments(); }}>
            📂 Documents
          </button>
          <button className={`nav-item ${activeView === 'logs' ? 'active' : ''}`} onClick={() => { setActiveView('logs'); loadAuditLogs(); }}>
            📝 Audit Logs
          </button>
          {user?.role === 'admin' && (
            <button className={`nav-item ${activeView === 'users' ? 'active' : ''}`} onClick={() => setActiveView('users')}>
              👥 System Users
            </button>
          )}
          <button className={`nav-item ${activeView === 'profile' ? 'active' : ''}`} onClick={() => setActiveView('profile')}>
            ⚙️ My Profile
          </button>
        </nav>

        <div className="user-profile-section">
          <div className="user-meta">
            <div>Signed in as:</div>
            <div className="user-email">{user?.name || user?.email}</div>
            <div style={{ textTransform: 'capitalize', color: '#c084fc', fontWeight: 'bold', fontSize: '0.75rem', marginTop: '4px' }}>
              ✦ {user?.role}
            </div>
          </div>
          <button onClick={handleLogout} className="btn-logout">Logout</button>
        </div>
      </div>

      {/* Main Panel Content */}
      <main className="main-content">
        
        {/* VIEW 1: DASHBOARD */}
        {activeView === 'dashboard' && (
          <div>
            <div className="page-header">
              <div>
                <h1 className="page-title">Executive Dashboard</h1>
                <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>Real-time parsing diagnostics and transaction statistics</p>
              </div>
            </div>

            {/* KPIs */}
            <div className="metrics-grid">
              <div className="glass-card metric-card">
                <div className="metric-label">Total Document Ingestion</div>
                <div className="metric-value">{dashboard?.total_documents || 0}</div>
                <div className="metric-sub">Files registered in database</div>
              </div>
              <div className="glass-card metric-card">
                <div className="metric-label">Parsed Successfully</div>
                <div className="metric-value" style={{ color: '#10b981' }}>{dashboard?.successfully_parsed || 0}</div>
                <div className="metric-sub">Completed field validation</div>
              </div>
              <div className="glass-card metric-card">
                <div className="metric-label font-bold">Accuracy Success Rate</div>
                <div className="metric-value" style={{ color: '#8b5cf6' }}>{dashboard?.success_rate || 0}%</div>
                <div className="metric-sub">Automatic matching criteria</div>
              </div>
              <div className="glass-card metric-card">
                <div className="metric-label">Avg. Ingestion Speed</div>
                <div className="metric-value">{dashboard?.average_processing_time || 0}s</div>
                <div className="metric-sub">OCR classification + validation</div>
              </div>
            </div>

            {/* Custom SVG Charts */}
            <div className="charts-grid">
              <div className="glass-card">
                <h3 style={{ marginBottom: '15px' }}>Timeline Analysis (Upload Volume)</h3>
                <div className="chart-container">
                  {dashboard && Object.keys(dashboard.daily_uploads || {}).length > 0 ? (
                    Object.entries(dashboard.daily_uploads).map(([date, val], idx) => {
                      const maxVal = Math.max(...Object.values(dashboard.daily_uploads), 1);
                      const barHeight = Math.max((val / maxVal) * 160, 20);
                      return (
                        <div key={date} className="bar-wrapper">
                          <div className="chart-bar" style={{ height: `${barHeight}px` }}>
                            <div style={{ position: 'absolute', top: '-25px', left: '50%', transform: 'translateX(-50%)', fontSize: '0.75rem', fontWeight: 'bold' }}>
                              {val}
                            </div>
                          </div>
                          <span className="bar-label">{date.substring(5)}</span>
                        </div>
                      );
                    })
                  ) : (
                    <p style={{ color: 'var(--text-muted)', margin: 'auto' }}>No upload timeline history available.</p>
                  )}
                </div>
              </div>

              <div className="glass-card">
                <h3 style={{ marginBottom: '15px' }}>Document Types</h3>
                <div className="pie-chart-list">
                  {dashboard && Object.keys(dashboard.documents_by_type || {}).length > 0 ? (
                    Object.entries(dashboard.documents_by_type).map(([type, count], idx) => (
                      <div key={type} className="pie-row">
                        <div className="pie-label-group">
                          <div className="pie-color-indicator" style={{ backgroundColor: chartColors[idx % chartColors.length] }}></div>
                          <span>{type}</span>
                        </div>
                        <span style={{ fontWeight: 'bold' }}>{count} ({Math.round(count / (dashboard.total_documents || 1) * 100)}%)</span>
                      </div>
                    ))
                  ) : (
                    <p style={{ color: 'var(--text-muted)', margin: 'auto' }}>No type breakdown available.</p>
                  )}
                </div>
              </div>
            </div>

            {/* Recent activity log stream */}
            <div className="glass-card">
              <h3 style={{ marginBottom: '15px' }}>System Diagnostics Log Stream</h3>
              <div className="glass-table-container">
                <table className="glass-table">
                  <thead>
                    <tr>
                      <th>Activity Event</th>
                      <th>Reference ID</th>
                      <th>Status Badge</th>
                      <th>Remarks</th>
                    </tr>
                  </thead>
                  <tbody>
                    {dashboard?.recent_activity?.map((log) => (
                      <tr key={log.id}>
                        <td style={{ color: '#fff', fontWeight: 'bold' }}>{log.action}</td>
                        <td>Doc #{log.document_id}</td>
                        <td>
                          <span className={`status-badge ${log.status?.toLowerCase().replace(' ', '-')}`}>
                            {log.status}
                          </span>
                        </td>
                        <td>{log.remarks}</td>
                      </tr>
                    ))}
                    {(!dashboard?.recent_activity || dashboard.recent_activity.length === 0) && (
                      <tr>
                        <td colSpan="4" style={{ textAlign: 'center', color: 'var(--text-muted)' }}>No activities logged yet.</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* VIEW 2: DOCUMENTS */}
        {activeView === 'documents' && (
          <div>
            <div className="page-header">
              <div>
                <h1 className="page-title">Document Management</h1>
                <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>Upload files and trigger automated AI validation audits</p>
              </div>
            </div>

            {/* Ingestion Dropzone */}
            <div className="glass-card">
              <label className="upload-dropzone">
                <div className="upload-icon">📤</div>
                <div>
                  <h3 style={{ marginBottom: '5px' }}>Upload Financial Document</h3>
                  <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>Supported file formats: PDF, JPG, JPEG, PNG (Max size: 25 MB)</p>
                </div>
                <input type="file" className="file-input" accept=".pdf,.jpg,.jpeg,.png" onChange={handleUpload} />
                <span className="btn-primary" style={{ width: 'auto', padding: '10px 24px' }}>Choose File</span>
              </label>
            </div>

            {/* Search and Filters */}
            <div className="glass-card">
              <h3 style={{ marginBottom: '15px' }}>Search & Filters</h3>
              <div className="filters-bar">
                <div className="filter-item" style={{ flex: 2 }}>
                  <label className="input-label">Global Text Query</label>
                  <input className="glass-input" placeholder="Search ID, File Name, Uploader..." value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} />
                </div>
                <div className="filter-item">
                  <label className="input-label">Document Class</label>
                  <select className="filter-select" value={filterType} onChange={(e) => setFilterType(e.target.value)}>
                    <option value="">All Types</option>
                    <option value="Bank Statement">Bank Statement</option>
                    <option value="Invoice">Invoice</option>
                    <option value="Salary Slip">Salary Slip</option>
                    <option value="GST Return">GST Return</option>
                    <option value="Income Tax Return">Income Tax Return</option>
                    <option value="Balance Sheet">Balance Sheet</option>
                    <option value="Profit & Loss Statement">Profit & Loss</option>
                  </select>
                </div>
                <div className="filter-item">
                  <label className="input-label">Pipeline Status</label>
                  <select className="filter-select" value={filterStatus} onChange={(e) => setFilterStatus(e.target.value)}>
                    <option value="">All Statuses</option>
                    <option value="Uploaded">Uploaded</option>
                    <option value="Processing">Processing</option>
                    <option value="Parsed">Parsed</option>
                    <option value="Validation Failed">Validation Failed</option>
                    <option value="Review Pending">Review Pending</option>
                    <option value="Approved">Approved</option>
                    <option value="Rejected">Rejected</option>
                  </select>
                </div>
              </div>

              {/* Table List of documents */}
              <div className="glass-table-container">
                <table className="glass-table">
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Document Name</th>
                      <th>Classification Type</th>
                      <th>Uploader</th>
                      <th>Validation Audit Status</th>
                      <th>Parse Duration</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredDocuments.map((doc) => (
                      <tr key={doc.id}>
                        <td>#{doc.id}</td>
                        <td style={{ color: '#fff', fontWeight: 'bold' }}>{doc.document_name}</td>
                        <td>{doc.document_type}</td>
                        <td>{doc.uploaded_by}</td>
                        <td>
                          <span className={`status-badge ${doc.status.toLowerCase().replace(' ', '-')}`}>
                            {doc.status}
                          </span>
                        </td>
                        <td>{doc.processing_time > 0 ? `${doc.processing_time}s` : 'N/A'}</td>
                        <td>
                          <div style={{ display: 'flex', gap: '8px' }}>
                            <button className="btn-secondary" style={{ padding: '6px 12px', margin: 0 }} onClick={() => openReview(doc.id)}>
                              🔎 Review
                            </button>
                            <button className="btn-secondary" style={{ padding: '6px 12px', margin: 0 }} onClick={() => handleReprocess(doc.id)}>
                              🔄 Reprocess
                            </button>
                            <button className="btn-logout" style={{ padding: '6px 12px' }} onClick={() => handleDeleteDocument(doc.id)}>
                              🗑️ Delete
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                    {filteredDocuments.length === 0 && (
                      <tr>
                        <td colSpan="7" style={{ textAlign: 'center', color: 'var(--text-muted)' }}>No matching documents found.</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* VIEW 3: AUDIT LOGS */}
        {activeView === 'logs' && (
          <div>
            <div className="page-header">
              <div>
                <h1 className="page-title">System Audit Trails</h1>
                <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>Read-only history logs of all operations and parser exceptions</p>
              </div>
            </div>

            <div className="glass-card">
              <div className="glass-table-container">
                <table className="glass-table">
                  <thead>
                    <tr>
                      <th>Event Time</th>
                      <th>Document Reference</th>
                      <th>Performed Action</th>
                      <th>Pipeline Status</th>
                      <th>Remarks</th>
                    </tr>
                  </thead>
                  <tbody>
                    {auditLogs.map((log) => (
                      <tr key={log.id}>
                        <td className="log-item-meta">{log.created_at || 'Just Now'}</td>
                        <td>Doc #{log.document_id}</td>
                        <td style={{ color: '#fff', fontWeight: 'bold' }}>{log.action}</td>
                        <td>
                          <span className={`status-badge ${log.status?.toLowerCase().replace(' ', '-')}`}>
                            {log.status}
                          </span>
                        </td>
                        <td>{log.remarks}</td>
                      </tr>
                    ))}
                    {auditLogs.length === 0 && (
                      <tr>
                        <td colSpan="5" style={{ textAlign: 'center', color: 'var(--text-muted)' }}>No audit logs detected.</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* VIEW 4: SYSTEM USERS (ADMIN ONLY) */}
        {activeView === 'users' && user?.role === 'admin' && (
          <div>
            <div className="page-header">
              <div>
                <h1 className="page-title">Access Control Administration</h1>
                <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>Configure permissions and user profiles</p>
              </div>
            </div>

            <div className="user-admin-grid">
              {usersList.map((usr) => (
                <div key={usr.email} className="glass-card" style={{ borderLeft: usr.role === 'admin' ? '4px solid var(--secondary)' : '4px solid var(--primary)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                    <h3 style={{ margin: 0 }}>{usr.name}</h3>
                    <span className={`badge-role ${usr.role}`}>
                      {usr.role.toUpperCase()}
                    </span>
                  </div>
                  <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '15px' }}>{usr.email}</p>
                  <button className="btn-secondary" style={{ padding: '8px', width: 'auto', display: 'inline-block' }}>Manage Permissions</button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* VIEW 5: MY PROFILE */}
        {activeView === 'profile' && (
          <div>
            <div className="page-header">
              <div>
                <h1 className="page-title">User Settings</h1>
                <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>Manage your workspace and credentials</p>
              </div>
            </div>

            <div className="glass-card" style={{ maxWidth: '600px' }}>
              <h3 style={{ marginBottom: '20px' }}>Credential Control</h3>
              <div className="input-group">
                <label className="input-label">User Name</label>
                <input className="glass-input" value={user?.name || ''} readOnly />
              </div>
              <div className="input-group">
                <label className="input-label">Email Address</label>
                <input className="glass-input" value={user?.email || ''} readOnly />
              </div>
              <div className="input-group">
                <label className="input-label">Assigned Role</label>
                <input className="glass-input" style={{ textTransform: 'capitalize' }} value={user?.role || ''} readOnly />
              </div>
              <button className="btn-primary" style={{ marginTop: '10px' }} onClick={() => alert('Profile updating is locked for this demo session.')}>
                Update Workspace Profile
              </button>
            </div>
          </div>
        )}

        {/* VIEW 6: MANUAL REVIEW PANEL */}
        {activeView === 'review' && selectedDocData && (
          <div>
            <div className="page-header">
              <div>
                <button className="btn-secondary" style={{ width: 'auto', marginBottom: '15px' }} onClick={() => setActiveView('documents')}>
                  ← Back to List
                </button>
                <h1 className="page-title">Auditing Document #{selectedDocId}</h1>
                <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
                  File: {selectedDocData.document.document_name} • Type: {selectedDocData.document.document_type}
                </p>
              </div>
            </div>

            {/* Export Buttons */}
            <div className="glass-card">
              <h3>Export Extracted Report</h3>
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>Download validated data in a format of your choice</p>
              <div className="export-group">
                <a href={`${API_URL}/reports/export/pdf/${selectedDocId}?token=${token}`} target="_blank" rel="noreferrer" className="btn-export">
                  📄 Export PDF
                </a>
                <a href={`${API_URL}/reports/export/excel/${selectedDocId}?token=${token}`} target="_blank" rel="noreferrer" className="btn-export">
                  📊 Export Excel
                </a>
                <a href={`${API_URL}/reports/export/csv/${selectedDocId}?token=${token}`} target="_blank" rel="noreferrer" className="btn-export">
                  📃 Export CSV
                </a>
              </div>
            </div>

            <div className="review-panel">
              {/* Left Side: OCR text */}
              <div className="glass-card">
                <h3 style={{ marginBottom: '15px' }}>OCR Extracted Console Output</h3>
                <div className="raw-text-viewer">
                  {reviewFields._raw_text || "No raw text extracted. Reprocess the file."}
                </div>
              </div>

              {/* Right Side: Editable fields form */}
              <div className="glass-card">
                <h3 style={{ marginBottom: '15px' }}>Audited Fields Editor</h3>
                <div className="fields-group">
                  {Object.entries(reviewFields)
                    .filter(([key]) => !key.startsWith('_'))
                    .map(([key, val]) => {
                      const validation = reviewFields._validation_details?.[key] || { status: 'Passed', message: '' };
                      return (
                        <div key={key} className="field-row">
                          <div className="field-label-row">
                            <label className="input-label" style={{ fontWeight: '600', color: '#fff' }}>
                              {key.replace(/_/g, ' ').toUpperCase()}
                            </label>
                            <span className={`field-status-badge ${validation.status.toLowerCase()}`}>
                              {validation.status === 'Passed' ? '✓ Passed' : `✗ ${validation.message}`}
                            </span>
                          </div>
                          
                          {/* Array items like Line Items handle separately, others display standard inputs */}
                          {Array.isArray(val) ? (
                            <textarea
                              className="glass-input"
                              rows="3"
                              value={JSON.stringify(val, null, 2)}
                              onChange={(e) => {
                                try {
                                  setReviewFields({ ...reviewFields, [key]: JSON.parse(e.target.value) });
                                } catch (err) {
                                  // Keep raw value during typing
                                }
                              }}
                            />
                          ) : (
                            <input
                              className="glass-input"
                              value={val}
                              onChange={(e) => setReviewFields({ ...reviewFields, [key]: e.target.value })}
                            />
                          )}
                        </div>
                      );
                    })}
                </div>

                <div className="input-group" style={{ marginTop: '20px' }}>
                  <label className="input-label">Audit Remarks / Log Notes</label>
                  <textarea
                    className="glass-input"
                    rows="3"
                    placeholder="Enter audit logs details..."
                    value={reviewRemarks}
                    onChange={(e) => setReviewRemarks(e.target.value)}
                  />
                </div>

                <div className="action-row-buttons">
                  <button className="btn-primary btn-success" onClick={() => handleReviewSubmit('Approved')}>
                    ✓ Approve Audit
                  </button>
                  <button className="btn-primary btn-danger" onClick={() => handleReviewSubmit('Rejected')}>
                    ✗ Reject Document
                  </button>
                  <button className="btn-secondary" onClick={() => handleReprocess(selectedDocId)}>
                    🔄 Force Reprocess
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
