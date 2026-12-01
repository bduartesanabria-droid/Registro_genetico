// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title GeneticRegistry
/// @notice Anchors approved animal-record hashes without putting personal data on-chain.
contract GeneticRegistry {
    struct Record {
        bytes32 recordHash;
        uint64 registeredAt;
        address registrar;
        bool exists;
    }

    address public owner;
    mapping(address => bool) public authorizedRegistrars;
    mapping(bytes32 => Record) private records;

    error Unauthorized();
    error ZeroAddress();
    error InvalidIdentifier();
    error InvalidRecordHash();
    error AlreadyRegistered(bytes32 animalKey);

    event OwnershipTransferred(address indexed previousOwner, address indexed newOwner);
    event RegistrarAuthorizationChanged(address indexed registrar, bool authorized);
    event RecordRegistered(
        bytes32 indexed animalKey,
        bytes32 indexed recordHash,
        uint64 registeredAt,
        address registrar
    );

    modifier onlyOwner() {
        if (msg.sender != owner) revert Unauthorized();
        _;
    }

    modifier onlyRegistrar() {
        if (!authorizedRegistrars[msg.sender]) revert Unauthorized();
        _;
    }

    constructor() {
        owner = msg.sender;
        authorizedRegistrars[msg.sender] = true;
        emit OwnershipTransferred(address(0), msg.sender);
        emit RegistrarAuthorizationChanged(msg.sender, true);
    }

    /// @notice Authorizes or revokes a backend wallet that submits approved records.
    function setRegistrar(address registrar, bool authorized) external onlyOwner {
        if (registrar == address(0)) revert ZeroAddress();
        authorizedRegistrars[registrar] = authorized;
        emit RegistrarAuthorizationChanged(registrar, authorized);
    }

    /// @notice Transfers contract administration. The new owner is not automatically a registrar.
    function transferOwnership(address newOwner) external onlyOwner {
        if (newOwner == address(0)) revert ZeroAddress();
        address previousOwner = owner;
        owner = newOwner;
        authorizedRegistrars[previousOwner] = false;
        authorizedRegistrars[newOwner] = true;
        emit OwnershipTransferred(previousOwner, newOwner);
        emit RegistrarAuthorizationChanged(previousOwner, false);
        emit RegistrarAuthorizationChanged(newOwner, true);
    }

    /// @notice Permanently anchors a record hash. Animal data and documents remain off-chain.
    function registerRecord(bytes32 animalKey, bytes32 recordHash) external onlyRegistrar {
        if (animalKey == bytes32(0)) revert InvalidIdentifier();
        if (recordHash == bytes32(0)) revert InvalidRecordHash();
        if (records[animalKey].exists) {
            if (records[animalKey].recordHash == recordHash) return;
            revert AlreadyRegistered(animalKey);
        }

        uint64 timestamp = uint64(block.timestamp);
        records[animalKey] = Record({
            recordHash: recordHash,
            registeredAt: timestamp,
            registrar: msg.sender,
            exists: true
        });

        emit RecordRegistered(animalKey, recordHash, timestamp, msg.sender);
    }

    /// @notice Reads the public blockchain proof for an animal identifier.
    function verifyRecord(bytes32 animalKey)
        external
        view
        returns (bool exists, bytes32 recordHash, uint64 registeredAt, address registrar)
    {
        Record storage record = records[animalKey];
        return (record.exists, record.recordHash, record.registeredAt, record.registrar);
    }
}
