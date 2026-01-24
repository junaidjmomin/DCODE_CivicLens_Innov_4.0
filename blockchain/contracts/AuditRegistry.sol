// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title CivicLens Audit Registry Contract
 * @notice Immutable audit trail for RTI and DPDP Act compliance
 */
contract AuditRegistry {
    
    struct AuditEntry {
        bytes32 entryId;
        bytes32 issueId;
        string action;
        address actor;
        bytes32 dataHash;
        uint256 timestamp;
    }
    
    mapping(bytes32 => AuditEntry) public entries;
    mapping(bytes32 => bytes32[]) public issueAuditTrail;
    
    uint256 public totalEntries;
    address public admin;
    mapping(address => bool) public authorizedWriters;
    
    event AuditEntryCreated(bytes32 indexed entryId, bytes32 indexed issueId, string action, address actor);
    
    modifier onlyAuthorized() {
        require(authorizedWriters[msg.sender] || msg.sender == admin, "Not authorized");
        _;
    }
    
    constructor() {
        admin = msg.sender;
        authorizedWriters[msg.sender] = true;
    }
    
    /**
     * @notice Record an audit entry
     */
    function recordAudit(
        bytes32 _issueId,
        string calldata _action,
        bytes32 _dataHash
    ) external onlyAuthorized returns (bytes32) {
        bytes32 entryId = keccak256(abi.encodePacked(_issueId, _action, msg.sender, block.timestamp));
        
        entries[entryId] = AuditEntry({
            entryId: entryId,
            issueId: _issueId,
            action: _action,
            actor: msg.sender,
            dataHash: _dataHash,
            timestamp: block.timestamp
        });
        
        issueAuditTrail[_issueId].push(entryId);
        totalEntries++;
        
        emit AuditEntryCreated(entryId, _issueId, _action, msg.sender);
        
        return entryId;
    }
    
    /**
     * @notice Get audit trail for an issue
     */
    function getAuditTrail(bytes32 _issueId) external view returns (bytes32[] memory) {
        return issueAuditTrail[_issueId];
    }
    
    /**
     * @notice Get audit entry details
     */
    function getEntry(bytes32 _entryId) external view returns (
        bytes32 issueId,
        string memory action,
        address actor,
        bytes32 dataHash,
        uint256 timestamp
    ) {
        AuditEntry storage entry = entries[_entryId];
        return (entry.issueId, entry.action, entry.actor, entry.dataHash, entry.timestamp);
    }
    
    function setWriter(address _writer, bool _authorized) external {
        require(msg.sender == admin, "Only admin");
        authorizedWriters[_writer] = _authorized;
    }
}
