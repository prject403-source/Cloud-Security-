# Setup & Installation Guide

Follow these steps to get the CloudSecure AI system running locally.

## 📋 Prerequisites
- **Python**: 3.12 or higher
- **Node.js**: v18 or higher (for Truffle)
- **Ganache**: GUI or `ganache-cli`
- **Git**

---

## 🛠 Step 1: Clone & Install Dependencies

```bash
# Clone the repository
git clone <repository_url>
cd cloud-security-project

# Install Python packages
pip install -r requirements.txt

# Install Truffle (if not present)
npm install -g truffle
```

## ⛓️ Step 2: Blockchain Setup

1. Start **Ganache** on port `7545`.
2. Deploy the smart contract:
```bash
cd blockchain
truffle migrate --network development
```
3. Copy the **Contract Address** from the output.

## ⚙️ Step 3: Backend Configuration

1. Create a `.env` file in the `backend/` directory:
```env
DEBUG=False
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=127.0.0.1,localhost
DATABASE_URL=sqlite:///db.sqlite3
GANACHE_URL=http://127.0.0.1:7545
CONTRACT_ADDRESS=0x... (paste your contract address here)
```

## 🤖 Step 4: AI Model Training

If `model.pkl` is missing, regenerate the dataset and train the model:
```bash
cd ai
python generate_logs.py
python train_model.py
```

## 🚀 Step 5: Start the Server

```bash
cd backend
python manage.py makemigrations
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py runserver
```

Open `http://127.0.0.1:8000` in your browser.
**Default Credentials**: `admin` / `admin123`

---

## ✅ System Validation Checklist
- [ ] Ganache is running on port 7545.
- [ ] `.env` has the correct `CONTRACT_ADDRESS`.
- [ ] AI model files exist in `ai/` folder.
- [ ] Static files are collected (`python manage.py collectstatic`).
