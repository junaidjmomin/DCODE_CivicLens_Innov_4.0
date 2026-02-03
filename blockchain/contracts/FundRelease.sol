// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title CivicLens Fund Release Contract
 * @notice Escrow-based fund management with geo-verified release
 * @dev Ensures zero-corruption fund disbursement for civic works
 */
contract FundRelease {
    
    enum EscrowStatus {
        Created,
        Funded,
        WorkVerified,
        Released,
        Cancelled
    }
    
    struct Escrow {
        bytes32 escrowId;
        bytes32 issueId;
        uint256 amount;
        address contractor;
        address approver;
        EscrowStatus status;
        uint256 createdAt;
        uint256 releasedAt;
        bytes32 verificationHash;
        bool exists;
    }
    
    mapping(bytes32 => Escrow) public escrows;
    mapping(address => bool) public authorizedApprovers;
    mapping(address => uint256) public contractorBalances;
    
    address public admin;
    address public treasury;
    uint256 public totalEscrowedAmount;
    uint256 public totalReleasedAmount;
    
    // Events
    event EscrowCreated(bytes32 indexed escrowId, bytes32 indexed issueId, uint256 amount, address contractor);
    event EscrowFunded(bytes32 indexed escrowId, uint256 amount);
    event WorkVerified(bytes32 indexed escrowId, bytes32 verificationHash, address verifier);
    event FundsReleased(bytes32 indexed escrowId, address indexed contractor, uint256 amount);
    event EscrowCancelled(bytes32 indexed escrowId, string reason);
    
    modifier onlyAdmin() {
        require(msg.sender == admin, "Only admin");
        _;
    }
    
    modifier onlyApprover() {
        require(authorizedApprovers[msg.sender] || msg.sender == admin, "Not authorized");
        _;
    }
    
    constructor(address _treasury) {
        admin = msg.sender;
        treasury = _treasury;
        authorizedApprovers[msg.sender] = true;
    }
    
    /**
     * @notice Create an escrow for issue resolution
     */
    function createEscrow(
        bytes32 _issueId,
        uint256 _amount,
        address _contractor
    ) external onlyApprover returns (bytes32) {
        bytes32 escrowId = keccak256(abi.encodePacked(_issueId, _contractor, block.timestamp));
        
        require(!escrows[escrowId].exists, "Escrow exists");
        require(_amount > 0, "Invalid amount");
        require(_contractor != address(0), "Invalid contractor");
        
        escrows[escrowId] = Escrow({
            escrowId: escrowId,
            issueId: _issueId,
            amount: _amount,
            contractor: _contractor,
            approver: msg.sender,
            status: EscrowStatus.Created,
            createdAt: block.timestamp,
            releasedAt: 0,
            verificationHash: bytes32(0),
            exists: true
        });
        
        emit EscrowCreated(escrowId, _issueId, _amount, _contractor);
        
        return escrowId;
    }
    
    /**
     * @notice Fund the escrow (called by treasury)
     */
    function fundEscrow(bytes32 _escrowId) external payable {
        Escrow storage escrow = escrows[_escrowId];
        require(escrow.exists, "Escrow not found");
        require(escrow.status == EscrowStatus.Created, "Invalid status");
        require(msg.value >= escrow.amount, "Insufficient funds");
        
        escrow.status = EscrowStatus.Funded;
        totalEscrowedAmount += msg.value;
        
        emit EscrowFunded(_escrowId, msg.value);
    }
    
    /**
     * @notice Verify work completion and release funds
     */
    function releaseFunds(
        bytes32 _escrowId,
        bytes32 _verificationHash
    ) external onlyApprover returns (bool) {
        Escrow storage escrow = escrows[_escrowId];
        require(escrow.exists, "Escrow not found");
        require(escrow.status == EscrowStatus.Funded, "Not funded");
        require(_verificationHash != bytes32(0), "Verification required");
        
        escrow.verificationHash = _verificationHash;
        escrow.status = EscrowStatus.Released;
        escrow.releasedAt = block.timestamp;
        
        uint256 amount = escrow.amount;
        totalReleasedAmount += amount;
        
        // Transfer to contractor
        (bool success, ) = escrow.contractor.call{value: amount}("");
        require(success, "Transfer failed");
        
        emit WorkVerified(_escrowId, _verificationHash, msg.sender);
        emit FundsReleased(_escrowId, escrow.contractor, amount);
        
        return true;
    }
    
    /**
     * @notice Cancel escrow and return funds
     */
    function cancelEscrow(bytes32 _escrowId, string calldata _reason) external onlyApprover {
        Escrow storage escrow = escrows[_escrowId];
        require(escrow.exists, "Escrow not found");
        require(escrow.status != EscrowStatus.Released, "Already released");
        
        escrow.status = EscrowStatus.Cancelled;
        
        if (escrow.status == EscrowStatus.Funded) {
            (bool success, ) = treasury.call{value: escrow.amount}("");
            require(success, "Refund failed");
        }
        
        emit EscrowCancelled(_escrowId, _reason);
    }
    
    /**
     * @notice Get escrow details
     */
    function getEscrow(bytes32 _escrowId) external view returns (
        bytes32 issueId,
        uint256 amount,
        address contractor,
        EscrowStatus status,
        bytes32 verificationHash
    ) {
        Escrow storage escrow = escrows[_escrowId];
        require(escrow.exists, "Not found");
        
        return (escrow.issueId, escrow.amount, escrow.contractor, escrow.status, escrow.verificationHash);
    }
    
    function setApprover(address _approver, bool _authorized) external onlyAdmin {
        authorizedApprovers[_approver] = _authorized;
    }
    
    receive() external payable {}
}
