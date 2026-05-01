// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

/**
 * @title LogStorage
 * @dev Stores SHA-256 hashes of suspicious cloud migration logs on-chain.
 *      Provides tamper-proof, immutable audit trail.
 */
contract LogStorage {

    // ---- State ----
    string[] public logs;           // Array of stored SHA-256 hashes
    address public owner;           // Contract deployer
    uint256 public totalStored;     // Total hashes stored

    // ---- Events ----
    event HashStored(uint256 indexed index, string hash, address indexed by, uint256 timestamp);

    // ---- Constructor ----
    constructor() {
        owner = msg.sender;
        totalStored = 0;
    }

    // ---- Modifiers ----
    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can call this function");
        _;
    }

    /**
     * @dev Store a SHA-256 hash string on-chain.
     * @param hash The hex-encoded SHA-256 hash of a suspicious log entry.
     */
    function storeHash(string memory hash) public {
        require(bytes(hash).length == 64, "Invalid SHA-256 hash length (must be 64 hex chars)");
        logs.push(hash);
        totalStored += 1;
        emit HashStored(logs.length - 1, hash, msg.sender, block.timestamp);
    }

    /**
     * @dev Return all stored hashes.
     * @return Array of SHA-256 hash strings.
     */
    function getLogs() public view returns (string[] memory) {
        return logs;
    }

    /**
     * @dev Return a specific hash by index.
     * @param index The array index.
     */
    function getLog(uint256 index) public view returns (string memory) {
        require(index < logs.length, "Index out of bounds");
        return logs[index];
    }

    /**
     * @dev Return the total number of stored hashes.
     */
    function getCount() public view returns (uint256) {
        return logs.length;
    }

    /**
     * @dev Check if a specific hash exists in the audit trail.
     * @param hash The hash to look for.
     * @return true if found, false otherwise.
     */
    function hashExists(string memory hash) public view returns (bool) {
        for (uint256 i = 0; i < logs.length; i++) {
            if (keccak256(bytes(logs[i])) == keccak256(bytes(hash))) {
                return true;
            }
        }
        return false;
    }
}
