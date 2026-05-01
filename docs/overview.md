# Project Overview: CloudSecure AI

CloudSecure AI is a state-of-the-art **Cloud Security Monitoring Dashboard** that leverages Artificial Intelligence and Blockchain technology to detect, analyze, and secure cloud migration logs.

## 🌟 Key Features
- **AI Anomaly Detection**: Uses a hybrid approach (Isolation Forest + Rule-based boost) to identify suspicious log entries.
- **Blockchain Audit Trail**: Automatically generates SHA-256 hashes for suspicious logs and stores them on a local Ethereum blockchain (Ganache) for immutable auditing.
- **Real-time Analytics**: Interactive charts (Chart.js) showing log distribution and activity trends.
- **Secure Architecture**: RESTful API built with Django and protected by Token Authentication.
- **Premium UI**: Modern, responsive dashboard with Light/Dark mode support and glassmorphism aesthetics.

## 🏗 System Architecture

The system follows a modular architecture connecting four main layers:

```mermaid
graph TD
    User((User)) <--> Frontend[Frontend: HTML5/CSS3/JS]
    Frontend <--> API[Django REST API]
    
    subgraph "Backend Services"
        API <--> DB[(SQLite/PostgreSQL)]
        API <--> AI[AI Engine: Scikit-Learn]
        API <--> BC[Blockchain: Ganache]
    end
    
    subgraph "Logic Flow"
        Upload[CSV Upload] --> Store[DB Storage]
        Store --> Detect[AI Detection]
        Detect --> Hash[SHA-256 Hashing]
        Hash --> Immutable[Blockchain Storage]
    end
```

## 🛠 Technology Stack
- **Backend**: Django 4.2+, Django REST Framework (DRF)
- **AI/ML**: Python (Pandas, Numpy, Scikit-Learn - Isolation Forest)
- **Blockchain**: Solidity, Truffle, Web3.py, Ganache
- **Frontend**: Vanilla JS (ES6+), CSS3 (Custom Grid/Flexbox), Chart.js
- **Middleware**: WhiteNoise (Static serving)
- **Environment**: Python 3.12+
