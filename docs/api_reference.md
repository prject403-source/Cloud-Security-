# API Reference

The CloudSecure AI backend provides a secure RESTful API built with **Django REST Framework (DRF)**.

## 🔐 Authentication
All endpoints (except Login) require a valid **DRF Token**.

**Header:**
`Authorization: Token <your_token_here>`

---

## 📡 Endpoints

### 1. Authentication
`POST /api/auth/login/`
- **Body**: `{ "username": "...", "password": "..." }`
- **Response**: `{ "token": "...", "username": "..." }`

### 2. Log Management
`POST /api/upload/`
- **Description**: Upload a CSV file of cloud logs.
- **Form Data**: `file: (csv_file)`
- **Success**: `200 OK` with counts of imported vs skipped logs.

### 3. Anomaly Detection
`GET /api/detect/`
- **Description**: Triggers the AI engine to scan all logs and update the blockchain.
- **Response**: Summary of suspicious vs normal logs found.

### 4. Data Retrieval
`GET /api/results/`
- **Params**: `anomaly=1` (filter), `limit=100`, `offset=0`
- **Response**: List of log objects with `anomaly` flag and `hash_value`.

### 5. Blockchain Audit
`GET /api/blockchain/`
- **Description**: Fetches all hashes stored on-chain.
- **Response**: List of hashes with `tx_hash` and `on_chain` status.

### 6. System Stats
`GET /api/stats/`
- **Description**: Global summary for the dashboard home page.
- **Response**: Counts of total, normal, and suspicious logs.

---

## 🛠 Error Codes
- `401 Unauthorized`: Token missing or invalid.
- `400 Bad Request`: Invalid CSV format or missing fields.
- `404 Not Found`: No logs found for detection.
- `500 Internal Error`: Blockchain connection failure or model loading error.
