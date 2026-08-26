// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

/**
 * @title TransactionManager
 * @dev Smart Contract Framework for Detecting and Mitigating Malicious Transactions in Ethereum.
 * Integrated with an off-chain LSTM AI Security Oracle.
 */
contract TransactionManager {
    // Enum representing account status states
    enum AccountStatus { Active, Flagged, Restricted }

    // Address of the contract owner / Oracle authority
    address public owner;

    // Mapping from wallet address to its security status
    mapping(address => AccountStatus) public accountStatuses;

    // Mapping from wallet address to reason for restriction
    mapping(address => string) public restrictionReasons;

    // Events for tracking on-chain state changes
    event TransactionExecuted(address indexed sender, address indexed recipient, uint256 amount, uint256 timestamp);
    event AccountFlagged(address indexed account, string reason, uint256 timestamp);
    event AccountRestricted(address indexed account, string reason, uint256 timestamp);
    event AccountActivated(address indexed account, uint256 timestamp);
    event OwnershipTransferred(address indexed previousOwner, address indexed newOwner);

    // Modifier to restrict functions to only the contract owner / Oracle
    modifier onlyOwner() {
        require(msg.sender == owner, "Only the owner/oracle can perform this action");
        _;
    }

    // Modifier to enforce that an account is not restricted
    modifier onlyActive(address _account) {
        require(accountStatuses[_account] != AccountStatus.Restricted, "Account is restricted due to malicious activity");
        _;
    }

    /**
     * @dev Sets the deployer as the initial owner and Oracle operator.
     */
    constructor() {
        owner = msg.sender;
    }

    /**
     * @dev Transfer contract ownership to a new oracle address.
     */
    function transferOwnership(address newOwner) external onlyOwner {
        require(newOwner != address(0), "Invalid new owner address");
        emit OwnershipTransferred(owner, newOwner);
        owner = newOwner;
    }

    /**
     * @dev Flags an address under observation without completely restricting funds.
     */
    function flagAddress(address _account, string calldata _reason) external onlyOwner {
        accountStatuses[_account] = AccountStatus.Flagged;
        restrictionReasons[_account] = _reason;
        emit AccountFlagged(_account, _reason, block.timestamp);
    }

    /**
     * @dev Blocks/restricts an address identified as malicious by the LSTM Oracle.
     */
    function restrictAddress(address _account, string calldata _reason) external onlyOwner {
        accountStatuses[_account] = AccountStatus.Restricted;
        restrictionReasons[_account] = _reason;
        emit AccountRestricted(_account, _reason, block.timestamp);
    }

    /**
     * @dev Reactivates a previously flagged or restricted address (e.g. after manual review).
     */
    function activateAddress(address _account) external onlyOwner {
        accountStatuses[_account] = AccountStatus.Active;
        restrictionReasons[_account] = "";
        emit AccountActivated(_account, block.timestamp);
    }

    /**
     * @dev Returns the current status of a given account.
     */
    function getAccountStatus(address _account) external view returns (AccountStatus) {
        return accountStatuses[_account];
    }

    /**
     * @dev Returns the reason an account was restricted.
     */
    function getRestrictionReason(address _account) external view returns (string memory) {
        return restrictionReasons[_account];
    }

    /**
     * @dev Validates transaction rules and transfers Ether between accounts if active.
     */
    function executeTransaction(address payable _recipient) external payable onlyActive(msg.sender) onlyActive(_recipient) {
        require(msg.value > 0, "Transaction value must be greater than 0");
        require(_recipient != address(0), "Cannot send to zero address");
        
        // Execute the native ETH transfer
        (bool success, ) = _recipient.call{value: msg.value}("");
        require(success, "Transfer failed");

        emit TransactionExecuted(msg.sender, _recipient, msg.value, block.timestamp);
    }

    // Fallback & Receive functions to accept native ETH
    receive() external payable {}
    fallback() external payable {}
}
