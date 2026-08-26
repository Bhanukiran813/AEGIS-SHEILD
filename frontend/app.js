/**
 * ==============================================================================
 * AEGIS-AI • ENTERPRISE BLOCKCHAIN THREAT DEFENSE PLATFORM CORE (Ethers.js + Web3)
 * Real-Time LSTM Pre-Execution Attack Defense System
 * ==============================================================================
 */

const API_BASE = "http://localhost:8000";

let provider = null;
let signer = null;
let userAddress = null;
let contractAddress = null;
let contractAbi = null;
let contractInstance = null;
let serverChainId = 5777;
let serverAccounts = [];
let threatCount = 0;
let totalSavedEth = 0.0;
let explorerTransactions = [];

const ETH_USD_RATE = 2850.0;

// On Page Load Initialization
window.addEventListener('DOMContentLoaded', async () => {
    await fetchServerInfo();
    checkMetaMaskInstalled();
    
    // Auto-connect if already authorized in MetaMask
    if (window.ethereum) {
        window.ethereum.on('accountsChanged', handleAccountsChanged);
        window.ethereum.on('chainChanged', handleChainChanged);
        
        try {
            const accounts = await window.ethereum.request({ method: 'eth_accounts' });
            if (accounts && accounts.length > 0) {
                await setupConnectedAccount(accounts[0]);
            }
        } catch (e) {
            console.warn("Auto-connect check:", e);
        }
    }
});

// 1. Fetch Contract & Network Telemetry from Backend
async function fetchServerInfo() {
    try {
        const res = await fetch(`${API_BASE}/api/info`);
        const data = await res.json();
        
        contractAddress = data.contract_address;
        contractAbi = data.abi;
        if (data.chain_id) serverChainId = data.chain_id;
        if (data.accounts) serverAccounts = data.accounts;
        
        const shortContract = contractAddress 
            ? `${contractAddress.slice(0, 8)}...${contractAddress.slice(-6)}` 
            : "Not Deployed";
            
        document.getElementById('stat-contract-address').innerText = shortContract;
        document.getElementById('sb-chain-id').innerText = `Chain ID: ${serverChainId}`;

        // Pre-fill custom form recipient with an active test destination
        if (data.accounts && data.accounts.length > 2) {
            document.getElementById('input-recipient').value = data.accounts[2];
        } else if (data.oracle_admin) {
            document.getElementById('input-recipient').value = data.oracle_admin;
        }
    } catch (err) {
        console.error("Failed to fetch server info:", err);
        showAlert("AI Oracle Backend connection offline. Make sure start_ganache_and_app.py is running.", "danger");
    }
}

// 2. Check MetaMask Extension
function checkMetaMaskInstalled() {
    if (window.ethereum) {
        provider = new ethers.providers.Web3Provider(window.ethereum, "any");
    } else {
        showAlert("MetaMask not detected! Please open in Brave Browser with MetaMask extension installed.", "danger");
        document.getElementById('wallet-btn-text').innerText = "Install MetaMask";
    }
}

// 3. Connect MetaMask
async function connectMetaMask() {
    if (!window.ethereum) {
        window.open("https://metamask.io/download/", "_blank");
        return;
    }

    try {
        const accounts = await window.ethereum.request({ method: 'eth_requestAccounts' });
        if (accounts && accounts.length > 0) {
            await setupConnectedAccount(accounts[0]);
            showAlert("MetaMask connected successfully! Web3 Identity & Armor Active.", "success");
        }
    } catch (err) {
        console.error("MetaMask connection failed:", err);
        showAlert(`Connection rejected: ${err.message}`, "danger");
    }
}

// Setup Connected Account State
async function setupConnectedAccount(address) {
    userAddress = address;
    provider = new ethers.providers.Web3Provider(window.ethereum, "any");
    signer = provider.getSigner();

    const shortAddr = `${address.slice(0, 6)}...${address.slice(-4)}`;
    document.getElementById('wallet-btn-text').innerText = shortAddr;
    document.getElementById('wallet-address').innerText = shortAddr;

    if (contractAddress && contractAbi) {
        contractInstance = new ethers.Contract(contractAddress, contractAbi, signer);
    }

    await refreshWalletState();
}

function handleAccountsChanged(accounts) {
    if (accounts.length === 0) {
        userAddress = null;
        document.getElementById('wallet-btn-text').innerText = "Connect MetaMask";
        document.getElementById('wallet-address').innerText = "0x0000...0000";
        document.getElementById('wallet-balance').innerText = "0.0000 ETH";
        document.getElementById('wallet-balance-usd').innerText = "≈ $0.00 USD";
        document.getElementById('nav-eth-balance').classList.add('hidden');
    } else {
        setupConnectedAccount(accounts[0]);
    }
}

function handleChainChanged() {
    window.location.reload();
}

// 4. Switch or Add Ganache Network to MetaMask
async function switchOrAddGanacheNetwork() {
    if (!window.ethereum) return;
    
    const ganacheChainIdHex = '0x' + Number(serverChainId).toString(16);
    
    try {
        await window.ethereum.request({
            method: 'wallet_switchEthereumChain',
            params: [{ chainId: ganacheChainIdHex }],
        });
        showAlert(`Switched to Ganache Local Network (Chain ID: ${serverChainId})!`, "success");
        await refreshWalletState();
    } catch (switchError) {
        if (switchError.code === 4902 || switchError.message.includes("Unrecognized chain ID") || switchError.code === -32603) {
            try {
                await window.ethereum.request({
                    method: 'wallet_addEthereumChain',
                    params: [{
                        chainId: ganacheChainIdHex,
                        chainName: 'Ganache Localhost',
                        rpcUrls: ['http://127.0.0.1:7545'],
                        nativeCurrency: {
                            name: 'Ganache ETH',
                            symbol: 'ETH',
                            decimals: 18
                        }
                    }],
                });
                showAlert("Added & switched to Ganache Local Network in MetaMask!", "success");
                await refreshWalletState();
            } catch (addError) {
                showAlert("Failed to add Ganache network: " + addError.message, "danger");
            }
        } else {
            showAlert("Network switch failed: " + switchError.message, "danger");
        }
    }
}

// 5. Refresh Wallet Balance and On-Chain Security Armor
async function refreshWalletState() {
    if (!userAddress || !provider) return;

    try {
        const balanceWei = await provider.getBalance(userAddress);
        const balanceEth = parseFloat(ethers.utils.formatEther(balanceWei));
        const formattedEth = balanceEth.toFixed(4);
        const formattedUsd = (balanceEth * ETH_USD_RATE).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

        document.getElementById('wallet-balance').innerText = `${formattedEth} ETH`;
        document.getElementById('wallet-balance-usd').innerText = `≈ $${formattedUsd} USD`;
        
        const navBal = document.getElementById('nav-eth-balance');
        navBal.innerText = `${formattedEth} ETH`;
        navBal.classList.remove('hidden');

        // Fetch on-chain security status
        const res = await fetch(`${API_BASE}/api/account_status?address=${userAddress}`);
        const data = await res.json();
        
        const badge = document.getElementById('account-status-badge');
        const shieldGraphic = document.getElementById('shield-graphic');
        const shieldHeadline = document.getElementById('shield-headline');
        const shieldDesc = document.getElementById('shield-desc');
        const reasonBox = document.getElementById('restriction-reason-box');
        const unblockBtn = document.getElementById('btn-unblock');

        if (data.status === 2) {
            badge.className = "status-pill pill-restricted";
            badge.innerText = "🔴 RESTRICTED";
            shieldGraphic.className = "shield-indicator-circle shield-restricted";
            document.getElementById('shield-icon').innerText = "🛑";
            shieldHeadline.innerText = "Account Locked & Restricted";
            shieldHeadline.style.color = "#fb7185";
            shieldDesc.innerText = "Malicious sequence identified. Smart contract has locked outgoing transfers (0 ETH lost).";
            
            reasonBox.classList.remove('hidden');
            document.getElementById('restriction-reason').innerText = data.reason || "AI LSTM Model Interception";
            unblockBtn.classList.remove('hidden');
        } else if (data.status === 1) {
            badge.className = "status-pill";
            badge.style.background = "rgba(245, 158, 11, 0.2)";
            badge.style.color = "#fbbf24";
            badge.innerText = "🟡 FLAGGED";
            shieldGraphic.className = "shield-indicator-circle";
            document.getElementById('shield-icon').innerText = "⚠️";
            shieldHeadline.innerText = "Account Under Observation";
            shieldHeadline.style.color = "#fbbf24";
            shieldDesc.innerText = "Anomaly detected. Transaction pacing monitored.";
            reasonBox.classList.add('hidden');
            unblockBtn.classList.add('hidden');
        } else {
            badge.className = "status-pill pill-active";
            badge.innerText = "🟢 ACTIVE";
            shieldGraphic.className = "shield-indicator-circle shield-active";
            document.getElementById('shield-icon').innerText = "🛡️";
            shieldHeadline.innerText = "Protective Shield Active";
            shieldHeadline.style.color = "#ffffff";
            shieldDesc.innerText = "Account transactions are continuously monitored by the LSTM Neural Oracle.";
            reasonBox.classList.add('hidden');
            unblockBtn.classList.add('hidden');
        }
    } catch (err) {
        console.error("Error refreshing wallet state:", err);
    }
}

// 6. Trigger Scenario Attack Vectors
async function triggerScenario(type) {
    if (!userAddress) {
        showAlert("Please connect your MetaMask wallet first!", "danger");
        await connectMetaMask();
        return;
    }

    let target = document.getElementById('input-recipient').value;
    if (!target || (userAddress && target.toLowerCase() === userAddress.toLowerCase())) {
        if (serverAccounts && serverAccounts.length > 2 && serverAccounts[2].toLowerCase() !== userAddress.toLowerCase()) {
            target = serverAccounts[2];
        } else if (serverAccounts && serverAccounts.length > 1 && serverAccounts[1].toLowerCase() !== userAddress.toLowerCase()) {
            target = serverAccounts[1];
        } else {
            target = "0x1a030d0402095a1Ba3a846eC8D627C4DfFCC2E72";
        }
    }

    let amount = 0.25;
    let gasPriceGwei = 25.0;
    let isContract = false;
    let scenarioName = "";
    let isAttack = (type !== 'safe_transfer');

    if (type === 'flash_loan') {
        scenarioName = "⚡ DeFi Flash Loan Exploit";
        amount = 15.0;
        gasPriceGwei = 450.0;
        isContract = true;
    } else if (type === 'rapid_drain') {
        scenarioName = "🚨 Rapid Key Drain / Rugpull";
        amount = 10.0;
        gasPriceGwei = 350.0;
        isContract = false;
    } else if (type === 'mev_sandwich') {
        scenarioName = "🥪 MEV Sandwich Frontrunner";
        amount = 8.0;
        gasPriceGwei = 750.0;
        isContract = true;
    } else {
        scenarioName = "🟢 Normal Safe Transfer";
        amount = 0.25;
        gasPriceGwei = 25.0;
        isContract = false;
    }

    try {
        const balWei = await provider.getBalance(userAddress);
        const balEth = parseFloat(ethers.utils.formatEther(balWei));
        if (balEth < amount) {
            showAlert(`⚠️ Insufficient ETH in connected account (${balEth.toFixed(2)} ETH). You need at least ${amount} ETH. Please switch to your imported 100 ETH Ganache account in MetaMask!`, "danger");
            return;
        }
    } catch (e) {
        console.warn("Could not check balance:", e);
    }

    await executePreInspectedTx({
        scenarioName,
        recipient: target,
        amount,
        gasPriceGwei,
        isContract,
        isAttack
    });
}

// 7. Custom Transaction Submission Form
async function handleCustomTx(event) {
    event.preventDefault();
    if (!userAddress) {
        showAlert("Please connect your MetaMask wallet first!", "danger");
        await connectMetaMask();
        return;
    }

    const recipient = document.getElementById('input-recipient').value;
    const amount = parseFloat(document.getElementById('input-amount').value);
    const gasPriceGwei = parseFloat(document.getElementById('input-gas').value);
    const isContract = document.getElementById('input-contract-call').checked;
    const isAttack = (gasPriceGwei >= 150 || (isContract && amount >= 5.0));

    await executePreInspectedTx({
        scenarioName: "🛠️ Custom Transaction",
        recipient,
        amount,
        gasPriceGwei,
        isContract,
        isAttack
    });
}

// 8. Core Pre-Inspection & MetaMask Execution Pipeline
async function executePreInspectedTx(txData) {
    showAlert(`🔍 LSTM Oracle evaluating transaction candidate (${txData.scenarioName})...`, "success");

    try {
        const inspectRes = await fetch(`${API_BASE}/api/pre_inspect`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                sender: userAddress,
                recipient: txData.recipient,
                amount: txData.amount,
                gas_price: txData.gasPriceGwei,
                is_contract: txData.isContract,
                is_attack_scenario: txData.isAttack
            })
        });
        const inspectData = await inspectRes.json();

        updateRiskGauge(inspectData.risk_score, txData);

        if (!inspectData.allowed) {
            if (inspectData.status === "BLOCKED_ON_CHAIN") {
                showAlert(`⚠️ Your wallet is currently RESTRICTED on-chain from a previous attack test! Please click '🔓 Request On-Chain Unblock & Reset' to reactivate.`, "danger");
                await refreshWalletState();
                return;
            }

            threatCount++;
            totalSavedEth += txData.amount;
            document.getElementById('stat-threats-count').innerText = `${threatCount} Attacks`;
            document.getElementById('stat-funds-saved').innerText = `${totalSavedEth.toFixed(2)} ETH`;

            showAlert(`🛑 ATTACK INTERCEPTED! AI Risk Score: ${(inspectData.risk_score * 100).toFixed(1)}%. Wallet RESTRICTED on Ganache. Transaction ABORTED (0 ETH transferred)!`, "danger");
            
            await refreshWalletState();
            
            addEventLog({
                type: "danger",
                title: `🛑 Attack Blocked: ${txData.scenarioName}`,
                details: `Amount: ${txData.amount} ETH | Gas: ${txData.gasPriceGwei} Gwei | AI Risk: ${(inspectData.risk_score * 100).toFixed(1)}%`,
                status: "ABORTED & RESTRICTED ON-CHAIN (0 ETH Lost)"
            });

            logToExplorer(userAddress, txData.recipient, txData.amount, txData.gasPriceGwei, inspectData.risk_score, "🛑 REVERTED (0 ETH)");

            if (contractInstance && txData.isAttack) {
                try {
                    showAlert("Testing On-Chain Revert: Prompting MetaMask... Notice that smart contract REVERTS on-chain!", "danger");
                    const tx = await contractInstance.executeTransaction(txData.recipient, {
                        value: ethers.utils.parseEther(txData.amount.toString()),
                        gasLimit: 150000,
                        gasPrice: ethers.utils.parseUnits(txData.gasPriceGwei.toString(), 'gwei')
                    });
                    const rec = await tx.wait();
                    if (rec.status === 0) {
                        showAlert("🛡️ Smart Contract successfully REVERTED malicious transaction on-chain (Receipt Status = 0)!", "danger");
                    }
                } catch (mmErr) {
                    console.log("MetaMask correctly reverted on-chain:", mmErr);
                    showAlert(`🛡️ Transaction REVERTED on-chain by Smart Contract! Reason: Account is restricted due to malicious activity (0 ETH Lost).`, "danger");
                }
            }
            return;
        }

        // Benign Safe Transaction
        showAlert(`🟢 AI Verified Safe (Risk: ${(inspectData.risk_score * 100).toFixed(2)}%). Confirming in MetaMask...`, "success");
        
        if (contractInstance) {
            const tx = await contractInstance.executeTransaction(txData.recipient, {
                value: ethers.utils.parseEther(txData.amount.toString())
            });

            showAlert(`Transaction submitted to Ganache! Tx Hash: ${tx.hash.slice(0, 12)}... Waiting for block confirmation...`, "success");
            const receipt = await tx.wait();

            await fetch(`${API_BASE}/api/log_tx`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    sender: userAddress,
                    recipient: txData.recipient,
                    amount: txData.amount,
                    gas_price: txData.gasPriceGwei,
                    is_contract: txData.isContract
                })
            });

            document.getElementById('sb-block-height').innerText = `Block Height: #${receipt.blockNumber}`;

            showAlert(`🎉 Transaction Mined in Block #${receipt.blockNumber}! Status: SUCCESS`, "success");
            await refreshWalletState();

            addEventLog({
                type: "success",
                title: `🟢 Executed: ${txData.scenarioName}`,
                details: `Amount: ${txData.amount} ETH | Block #${receipt.blockNumber} | Risk: ${(inspectData.risk_score * 100).toFixed(2)}%`,
                status: `Mined (Tx: ${tx.hash.slice(0, 10)}...)`
            });

            logToExplorer(userAddress, txData.recipient, txData.amount, txData.gasPriceGwei, inspectData.risk_score, `🟢 MINED (#${receipt.blockNumber})`);
        }
    } catch (err) {
        console.error("Transaction execution error:", err);
        showAlert("Transaction error: " + (err.reason || err.message), "danger");
    }
}

// 9. Request Unblock from Oracle Admin
async function requestUnblock() {
    if (!userAddress) return;
    try {
        const res = await fetch(`${API_BASE}/api/unblock`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ address: userAddress })
        });
        const data = await res.json();
        if (data.success) {
            showAlert("🎉 Account successfully unblocked on-chain! Status restored to Active.", "success");
            updateRiskGauge(0.0, { gasPriceGwei: 25, amount: 0.25, isContract: false });
            await refreshWalletState();
        } else {
            showAlert("Unblock failed: " + data.error, "danger");
        }
    } catch (err) {
        showAlert("Unblock request error: " + err.message, "danger");
    }
}

// ==============================================================================
// NAVIGATION, UI TELEMETRY & ANIMATIONS
// ==============================================================================

// Switch Main Sidebar Tabs
function switchMainTab(tabId) {
    const navLinks = document.querySelectorAll('.nav-link');
    navLinks.forEach(link => link.classList.remove('active'));
    
    // Find clicked button
    const activeLink = Array.from(navLinks).find(el => el.getAttribute('onclick')?.includes(tabId));
    if (activeLink) activeLink.classList.add('active');

    // Hide all view tabs
    const viewTabs = document.querySelectorAll('.view-tab');
    viewTabs.forEach(tab => tab.classList.remove('active'));

    // Show target view tab
    const targetView = document.getElementById(`tab-view-${tabId}`);
    if (targetView) targetView.classList.add('active');

    // Update Breadcrumb Title
    const titles = {
        'defense-hub': 'Threat Defense Hub',
        'attack-studio': 'Custom Attack Simulator',
        'model-benchmarks': 'Neural Model Lab (ICCVBIC)',
        'block-explorer': 'On-Chain Explorer & Mempool',
        'oracle-settings': 'Oracle & Defense Settings'
    };
    document.getElementById('current-page-title').innerText = titles[tabId] || 'Platform';
}

// Update Neural Risk Gauge & 5-Feature Telemetry HUD
function updateRiskGauge(score, txData = {}) {
    const percentage = Math.min(100, Math.max(0, (score * 100))).toFixed(1);
    
    const circle = document.getElementById('risk-gauge-circle');
    const circumference = 427.26;
    const offset = circumference * (1 - (score || 0));
    circle.style.strokeDashoffset = offset;

    const riskText = document.getElementById('risk-score-text');
    const verdict = document.getElementById('verdict-text');
    riskText.innerText = `${percentage}%`;

    if (score >= 0.5) {
        circle.style.stroke = "#f43f5e";
        riskText.style.color = "#f43f5e";
        verdict.className = "verdict-tag tag-threat";
        verdict.innerText = "🛑 EXPLOIT DETECTED";
    } else {
        circle.style.stroke = "#10b981";
        riskText.style.color = "#10b981";
        verdict.className = "verdict-tag tag-safe";
        verdict.innerText = "🟢 VERIFIED BENIGN";
    }

    // 5-Feature Bars
    const gas = txData.gasPriceGwei || 25;
    const amt = txData.amount || 0.25;
    const isContr = txData.isContract || false;
    const isAtt = txData.isAttack || false;

    const timeBar = document.getElementById('f-bar-time');
    const timeVal = document.getElementById('f-val-time');
    if (isAtt) {
        timeBar.style.width = "95%";
        timeBar.className = "fb-fill fill-rose";
        timeVal.innerText = "0.5s - 10s (Burst)";
        timeVal.style.color = "#fb7185";
    } else {
        timeBar.style.width = "10%";
        timeBar.className = "fb-fill fill-emerald";
        timeVal.innerText = "Normal (Paced)";
        timeVal.style.color = "#34d399";
    }

    const amtBar = document.getElementById('f-bar-amount');
    const amtVal = document.getElementById('f-val-amount');
    const amtPct = Math.min(100, Math.max(10, (amt / 20.0) * 100));
    amtBar.style.width = `${amtPct}%`;
    amtVal.innerText = `${amt} ETH`;
    if (amt > 5.0) {
        amtBar.className = "fb-fill fill-rose";
        amtVal.style.color = "#fb7185";
    } else {
        amtBar.className = "fb-fill fill-emerald";
        amtVal.style.color = "#34d399";
    }

    const gasBar = document.getElementById('f-bar-gas');
    const gasVal = document.getElementById('f-val-gas');
    const gasPct = Math.min(100, Math.max(8, (gas / 800.0) * 100));
    gasBar.style.width = `${gasPct}%`;
    gasVal.innerText = `${gas} Gwei`;
    if (gas > 100) {
        gasBar.className = "fb-fill fill-rose";
        gasVal.style.color = "#fb7185";
    } else {
        gasBar.className = "fb-fill fill-emerald";
        gasVal.style.color = "#34d399";
    }

    const contrBar = document.getElementById('f-bar-contract');
    const contrVal = document.getElementById('f-val-contract');
    if (isContr) {
        contrBar.style.width = "100%";
        contrBar.className = "fb-fill fill-amber";
        contrVal.innerText = "Bytecode Call (1.0)";
        contrVal.style.color = "#f59e0b";
    } else {
        contrBar.style.width = "0%";
        contrBar.className = "fb-fill fill-emerald";
        contrVal.innerText = "Standard EOA (0.0)";
        contrVal.style.color = "#34d399";
    }
}

// Update Gas Display in Custom Studio
function updateGasDisplay(val) {
    const badge = document.getElementById('display-gas');
    badge.innerText = `${val} Gwei`;
    if (val > 200) {
        badge.className = "badge-val highlight-rose";
        badge.style.color = "#f43f5e";
    } else if (val > 60) {
        badge.className = "badge-val highlight-amber";
        badge.style.color = "#f59e0b";
    } else {
        badge.className = "badge-val highlight-cyan";
        badge.style.color = "#06b6d4";
    }
}

// Copy Address with Feedback
function copyAddressToClipboard() {
    if (!userAddress) return;
    navigator.clipboard.writeText(userAddress);
    const copyIcon = document.getElementById('copy-icon');
    copyIcon.innerText = "✅ Copied!";
    setTimeout(() => {
        copyIcon.innerText = "📋";
    }, 2000);
}

// Alerts
function showAlert(message, type = "success") {
    const alertBox = document.getElementById('alert-box');
    alertBox.className = `alert-banner alert-${type}`;
    document.getElementById('alert-icon').innerText = type === "danger" ? "🛑" : "🟢";
    document.getElementById('alert-title').innerText = type === "danger" ? "Shield Alert / Interception" : "System Notification";
    document.getElementById('alert-message').innerText = message;
    alertBox.classList.remove('hidden');
}

function closeAlert() {
    document.getElementById('alert-box').classList.add('hidden');
}

// Event Feed Logging
function addEventLog(event) {
    const feed = document.getElementById('event-feed');
    const emptyMsg = feed.querySelector('.empty-feed-placeholder');
    if (emptyMsg) emptyMsg.remove();

    const now = new Date();
    const timeStr = now.toTimeString().split(' ')[0];

    const card = document.createElement('div');
    card.className = `event-card event-${event.type}`;
    card.innerHTML = `
        <div class="event-top">
            <span class="event-title">${event.title}</span>
            <span class="event-time">${timeStr}</span>
        </div>
        <p class="event-desc">${event.details}</p>
        <span class="event-status-tag ${event.type === 'danger' ? 'status-danger-tag' : 'status-success-tag'}">
            ${event.status}
        </span>
    `;
    feed.prepend(card);
}

function clearEventFeed() {
    const feed = document.getElementById('event-feed');
    feed.innerHTML = `
        <div class="empty-feed-placeholder">
            <span class="ef-icon">🛡️</span>
            <p>Feed cleared. AI Security Oracle active and monitoring...</p>
        </div>
    `;
}

// Log Transaction to Explorer Table
function logToExplorer(sender, recipient, amount, gas, risk, status) {
    const tbody = document.getElementById('explorer-tbody');
    const emptyRow = tbody.querySelector('.text-center-muted');
    if (emptyRow) emptyRow.parentElement.remove();

    const now = new Date();
    const timeStr = now.toLocaleTimeString();

    const shortSender = `${sender.slice(0, 6)}...${sender.slice(-4)}`;
    const shortRec = `${recipient.slice(0, 6)}...${recipient.slice(-4)}`;
    const riskPct = (risk * 100).toFixed(1);

    const tr = document.createElement('tr');
    tr.innerHTML = `
        <td class="mono">${timeStr}</td>
        <td class="mono">${shortSender}</td>
        <td class="mono">${shortRec}</td>
        <td><strong>${amount} ETH</strong></td>
        <td>${gas} Gwei</td>
        <td><span class="badge-score ${risk >= 0.5 ? 'rose-badge' : 'green-badge'}">${riskPct}%</span></td>
        <td><strong>${status}</strong></td>
    `;
    tbody.prepend(tr);
}
