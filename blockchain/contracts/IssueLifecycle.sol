// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title CivicLens Issue Lifecycle Contract
 * @notice Tracks civic issues from creation to resolution with immutable audit trail
 * @dev Records all status transitions on-chain for transparency
 */
contract IssueLifecycle {
    
    // Issue status enumeration
    enum Status {
        Reported,
        AIVerified,
        UnderReview,
        Assigned,
        InProgress,
        WorkCompleted,
        VerifiedResolved,
        Rejected,
        Duplicate
    }
    
    // Issue record structure
    struct Issue {
        bytes32 issueId;
        bytes32 dataHash;        // IPFS hash of issue data
        address reporter;
        Status status;
        uint256 createdAt;
        uint256 updatedAt;
        uint256 resolvedAt;
        address assignee;
        uint256 riskScore;
        bool exists;
    }
    
    // Status change event
    struct StatusChange {
        Status fromStatus;
        Status toStatus;
        address actor;
        uint256 timestamp;
        bytes32 proofHash;
    }
    
    // State variables
    mapping(bytes32 => Issue) public issues;
    mapping(bytes32 => StatusChange[]) public issueHistory;
    mapping(address => bool) public authorizedOfficials;
    
    address public admin;
    uint256 public totalIssues;
    
    // Events
    event IssueCreated(bytes32 indexed issueId, address indexed reporter, bytes32 dataHash, uint256 timestamp);
    event StatusUpdated(bytes32 indexed issueId, Status fromStatus, Status toStatus, address indexed actor);
    event IssueAssigned(bytes32 indexed issueId, address indexed assignee, address indexed assigner);
    event IssueResolved(bytes32 indexed issueId, bytes32 resolutionHash, uint256 timestamp);
    event OfficialAuthorized(address indexed official, bool authorized);
    
    // Modifiers
    modifier onlyAdmin() {
        require(msg.sender == admin, "Only admin can perform this action");
        _;
    }
    
    modifier onlyAuthorized() {
        require(authorizedOfficials[msg.sender] || msg.sender == admin, "Not authorized");
        _;
    }
    
    modifier issueExists(bytes32 _issueId) {
        require(issues[_issueId].exists, "Issue does not exist");
        _;
    }
    
    constructor() {
        admin = msg.sender;
        authorizedOfficials[msg.sender] = true;
    }
    
    /**
     * @notice Record a new civic issue
     * @param _issueId Unique issue identifier
     * @param _dataHash IPFS hash of issue data
     * @param _reporter Address of the reporter
     * @param _riskScore Initial risk score (0-100)
     */
    function recordIssue(
        bytes32 _issueId,
        bytes32 _dataHash,
        address _reporter,
        uint256 _riskScore
    ) external returns (bool) {
        require(!issues[_issueId].exists, "Issue already exists");
        require(_riskScore <= 100, "Invalid risk score");
        
        issues[_issueId] = Issue({
            issueId: _issueId,
            dataHash: _dataHash,
            reporter: _reporter,
            status: Status.Reported,
            createdAt: block.timestamp,
            updatedAt: block.timestamp,
            resolvedAt: 0,
            assignee: address(0),
            riskScore: _riskScore,
            exists: true
        });
        
        totalIssues++;
        
        emit IssueCreated(_issueId, _reporter, _dataHash, block.timestamp);
        
        return true;
    }
    
    /**
     * @notice Update issue status
     * @param _issueId Issue identifier
     * @param _newStatus New status
     * @param _proofHash Optional proof hash (IPFS)
     */
    function updateStatus(
        bytes32 _issueId,
        Status _newStatus,
        bytes32 _proofHash
    ) external onlyAuthorized issueExists(_issueId) returns (bool) {
        Issue storage issue = issues[_issueId];
        Status oldStatus = issue.status;
        
        require(_isValidTransition(oldStatus, _newStatus), "Invalid status transition");
        
        issue.status = _newStatus;
        issue.updatedAt = block.timestamp;
        
        if (_newStatus == Status.VerifiedResolved) {
            issue.resolvedAt = block.timestamp;
        }
        
        issueHistory[_issueId].push(StatusChange({
            fromStatus: oldStatus,
            toStatus: _newStatus,
            actor: msg.sender,
            timestamp: block.timestamp,
            proofHash: _proofHash
        }));
        
        emit StatusUpdated(_issueId, oldStatus, _newStatus, msg.sender);
        
        return true;
    }
    
    /**
     * @notice Assign issue to an official
     */
    function assignIssue(
        bytes32 _issueId,
        address _assignee
    ) external onlyAuthorized issueExists(_issueId) returns (bool) {
        Issue storage issue = issues[_issueId];
        
        issue.assignee = _assignee;
        issue.status = Status.Assigned;
        issue.updatedAt = block.timestamp;
        
        emit IssueAssigned(_issueId, _assignee, msg.sender);
        
        return true;
    }
    
    /**
     * @notice Get issue details
     */
    function getIssue(bytes32 _issueId) external view returns (
        bytes32 dataHash,
        address reporter,
        Status status,
        uint256 createdAt,
        uint256 riskScore,
        address assignee
    ) {
        Issue storage issue = issues[_issueId];
        require(issue.exists, "Issue does not exist");
        
        return (
            issue.dataHash,
            issue.reporter,
            issue.status,
            issue.createdAt,
            issue.riskScore,
            issue.assignee
        );
    }
    
    /**
     * @notice Get issue history length
     */
    function getHistoryLength(bytes32 _issueId) external view returns (uint256) {
        return issueHistory[_issueId].length;
    }
    
    /**
     * @notice Authorize/deauthorize an official
     */
    function setOfficialAuthorization(address _official, bool _authorized) external onlyAdmin {
        authorizedOfficials[_official] = _authorized;
        emit OfficialAuthorized(_official, _authorized);
    }
    
    /**
     * @dev Validate status transitions
     */
    function _isValidTransition(Status _from, Status _to) internal pure returns (bool) {
        if (_from == Status.Reported) {
            return _to == Status.AIVerified || _to == Status.UnderReview || _to == Status.Rejected || _to == Status.Duplicate;
        }
        if (_from == Status.AIVerified) {
            return _to == Status.UnderReview || _to == Status.Assigned || _to == Status.Rejected;
        }
        if (_from == Status.UnderReview) {
            return _to == Status.Assigned || _to == Status.Rejected || _to == Status.Duplicate;
        }
        if (_from == Status.Assigned) {
            return _to == Status.InProgress || _to == Status.Rejected;
        }
        if (_from == Status.InProgress) {
            return _to == Status.WorkCompleted;
        }
        if (_from == Status.WorkCompleted) {
            return _to == Status.VerifiedResolved || _to == Status.InProgress;
        }
        return false;
    }
}
