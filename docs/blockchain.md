# Blockchain Integrity & Audit Trail

CloudSecure AI ensures log integrity by storing cryptographic hashes of suspicious activity on a private Ethereum blockchain.

## ⛓️ Blockchain Layer
- **Network**: Private Ethereum network (Ganache).
- **Protocol**: JSON-RPC over HTTP (`http://127.0.0.1:7545`).
- **Interaction**: Handled via `Web3.py` in the Django backend.

## 📜 Smart Contract (`LogStorage.sol`)
The `LogStorage` contract is written in Solidity and provides a simple, high-performance interface for hash storage.

### Core Functions:
1. `storeHash(string hash)`: Takes a 64-character SHA-256 string and stores it in the `logs` array.
2. `getLogs()`: Returns the complete array of all stored hashes.
3. `getCount()`: Returns the total number of hashes recorded.
4. `hashExists(string hash)`: Verifies if a specific hash is present on-chain (used for the "Verify" tool in UI).

## 🛡️ The Integrity Pipeline
For every log flagged as **Suspicious**:

1. **Hashing**: A deterministic SHA-256 hash is generated using the log's core fields:
   `user_id | file_size | location | timestamp | action`
2. **Persistence**: The hash is saved in the local SQL database for fast lookup.
3. **On-Chain Submission**:
    - Django creates a transaction calling `storeHash()`.
    - The transaction is signed and sent to Ganache.
    - The `transaction_hash` and `block_index` are recorded back in Django for traceability.

## 🔍 Verification Tool
The dashboard includes a "Verify Hash" tool. This allows administrators to paste a hash and verify it directly against the blockchain state, ensuring that the log data has not been tampered with since its first detection.

### Flow:
User Input (Hash) → API Call → Smart Contract `hashExists()` → Result (Verified/Invalid)
