# 🛡️ AI-Based Detection of Suspicious Cloud Data Migration Using Blockchain Audit Trails

A full-stack security monitoring dashboard that combines **AI anomaly detection** (Isolation Forest) with **Blockchain audit trails** (Ethereum/Ganache) to detect and log suspicious cloud data migration events.

**[🚀 CLICK HERE FOR FULL DOCUMENTATION](./documentation.md)**

---

## 🏗️ Architecture

```
Frontend (HTML/CSS/JS)
       ↓ HTTP API calls
Django REST Framework (Python 3.10+)
       ↓ AI Analysis
Isolation Forest (scikit-learn)
       ↓ SHA-256 Hash
Web3.py → Ganache Blockchain (Solidity)
       ↓ Fallback
SQLite Database
```

---

## 📁 Project Structure

```
cloud-security-project/
│
├── frontend/               ← Pure HTML/CSS/JS dashboard
│   ├── login.html          ← Login page
│   ├── index.html          ← Main dashboard
│   ├── upload.html         ← CSV upload page
│   ├── results.html        ← Detection results table
│   ├── blockchain.html     ← Blockchain audit trail
│   ├── css/style.css       ← Dark theme stylesheet
│   └── js/
│       ├── api.js          ← API communication layer
│       ├── dashboard.js    ← Dashboard logic
│       ├── upload.js       ← File upload logic
│       ├── results.js      ← Results table logic
│       └── blockchain.js   ← Blockchain display logic
│
├── backend/                ← Django REST API
│   ├── cloud_project/      ← Django project config
│   │   ├── settings.py
│   │   └── urls.py
│   ├── detection/          ← Main Django app
│   │   ├── models.py       ← MigrationLog, BlockchainRecord
│   │   ├── views.py        ← All API endpoints
│   │   ├── serializers.py
│   │   ├── urls.py
│   │   └── utils.py        ← AI + blockchain utilities
│   └── manage.py
│
├── ai/                     ← AI module
│   ├── generate_logs.py    ← Generate 1000 sample logs
│   ├── train_model.py      ← Train & save Isolation Forest
│   └── logs.csv            ← Generated after running generate_logs.py
│
├── blockchain/             ← Ethereum smart contracts
│   ├── contracts/
│   │   └── LogStorage.sol  ← Solidity contract
│   ├── migrations/
│   │   ├── 1_initial_migration.js
│   │   └── 2_deploy_log_storage.js
│   └── truffle-config.js
│
├── setup.py                ← One-shot project initializer
├── requirements.txt
└── README.md
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Node.js 16+ (for Ganache/Truffle — optional for blockchain)
- A modern web browser

---

### Step 1 — Install Python Dependencies

```bash
pip install -r requirements.txt
```

---

### Step 2 — Run Setup Script

This creates the database, admin user, and trains the AI model automatically:

```bash
python setup.py
```

This will:
- Run Django migrations
- Create admin user (`admin` / `admin123`)
- Generate 1000 sample logs (`ai/logs.csv`)
- Train the Isolation Forest model (`ai/model.pkl`)

---

### Step 3 — Start Django Backend

```bash
cd backend
python manage.py runserver
```

Backend runs at: **http://127.0.0.1:8000**

---

### Step 4 — Open Frontend

Open `frontend/login.html` in your browser (double-click or use Live Server).

Login with:
- **Username:** `admin`
- **Password:** `admin123`

---

### Step 5 — Upload & Detect

1. Go to **Upload Logs** → upload `ai/logs.csv`
2. Click **Run AI Detection**
3. View results in **Detection Results**
4. View hashes in **Blockchain Audit**

---

## ⛓️ Blockchain Setup (Optional)

For real Ethereum blockchain:

### Install Ganache & Truffle

```bash
npm install -g ganache truffle
```

### Start Ganache

```bash
ganache --port 7545
```

### Deploy Smart Contract

```bash
cd blockchain
truffle compile
truffle migrate
```

Copy the printed contract address and update `backend/cloud_project/settings.py`:

```python
CONTRACT_ADDRESS = '0xYourContractAddressHere'
```

Restart Django. The system will now store hashes on Ganache instead of just SQLite.

---

## 📡 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/login/` | Login, returns token |
| POST | `/api/upload/` | Upload CSV log file |
| GET | `/api/detect/` | Run AI detection + blockchain |
| GET | `/api/results/` | Get all logs (with filters) |
| GET | `/api/blockchain/` | Get blockchain hashes |
| GET | `/api/stats/` | Dashboard summary stats |

**Authentication:** All endpoints (except login) require `Authorization: Token <token>` header.

---

## 🧠 AI Module

- **Algorithm:** Isolation Forest (scikit-learn)
- **Features:** file_size_mb, action_encoded, location_encoded
- **Contamination:** 12% (expected anomaly rate)
- **Fallback:** Rule-based detection if model.pkl is missing

### Retrain Model

```bash
cd ai
python generate_logs.py   # Regenerate logs
python train_model.py     # Retrain model
```

---

## 📊 CSV Format

Upload files must contain these columns:

```
user_id, file_size, location, timestamp, action
```

Example:
```csv
user_id,file_size,location,timestamp,action
user_001,52428800,us-east-1,2024-01-15 09:30:00,backup
user_002,2147483648,unknown,2024-01-15 02:15:00,export
```

---

## 🔐 Security Notes

- Change `SECRET_KEY` in `settings.py` before production
- Set `DEBUG = False` in production
- Configure proper `ALLOWED_HOSTS`
- Use environment variables for secrets

---

## 🛠️ Admin Panel

Django admin is available at: http://127.0.0.1:8000/admin/
Login with: `admin` / `admin123`

---

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| "No module named django" | Run `pip install -r requirements.txt` |
| CORS error in browser | Make sure Django is on port 8000 |
| "Model not found" | Run `python ai/train_model.py` |
| Blockchain errors | Normal — system falls back to SQLite |
| Login fails | Run `python setup.py` to recreate admin |

---

## 📜 License

MIT License — Free for academic and commercial use.
