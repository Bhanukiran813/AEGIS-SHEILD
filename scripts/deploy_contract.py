import os
import json
from web3 import Web3
from eth_tester import EthereumTester

def load_contract_artifact():
    artifact_path = os.path.join("contracts", "compiled_contracts.json")
    
    # Try to load existing artifact
    if os.path.exists(artifact_path):
        try:
            with open(artifact_path, "r") as f:
                artifact = json.load(f)
                if "abi" in artifact and "bytecode" in artifact:
                    return artifact["abi"], artifact["bytecode"]
        except Exception as e:
            print(f"Error loading {artifact_path}: {e}")
            
    # If not found, try to compile on-the-fly
    print("Pre-compiled artifact not found. Trying to compile TransactionManager.sol...")
    try:
        from compile import compile_contract
        abi, bytecode = compile_contract()
        if abi and bytecode:
            return abi, bytecode
    except ImportError:
        print("Compile script import failed. Please ensure py-solc-x is installed.")
        
    raise FileNotFoundError("Could not obtain contract ABI and Bytecode. Please run compile.py first.")

def deploy_contract(w3, deployer_address, private_key=None):
    """
    Deploys the TransactionManager smart contract.
    w3: Web3 instance
    deployer_address: Address deploying the contract
    private_key: Private key of deployer (not needed if using local accounts with auto-signing like in eth-tester)
    """
    abi, bytecode = load_contract_artifact()
    
    # Initialize contract factory
    TransactionManager = w3.eth.contract(abi=abi, bytecode=bytecode)
    
    print(f"Deploying TransactionManager contract from {deployer_address}...")
    
    if private_key:
        # Build transaction
        tx = TransactionManager.constructor().build_transaction({
            'from': deployer_address,
            'nonce': w3.eth.get_transaction_count(deployer_address),
            'gas': 3000000,
            'gasPrice': w3.to_wei('20', 'gwei')
        })
        
        # Sign transaction
        signed_tx = w3.eth.account.sign_transaction(tx, private_key=private_key)
        
        # Send raw transaction
        tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction)
    else:
        # Auto-signed transaction (used in eth-tester provider)
        tx_hash = TransactionManager.constructor().transact({'from': deployer_address, 'gas': 3000000})
        
    # Wait for transaction receipt
    tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    contract_address = tx_receipt.contractAddress
    
    print(f"TransactionManager contract successfully deployed to: {contract_address}")
    return contract_address, abi

if __name__ == "__main__":
    # Test deployment using EthTesterProvider
    from web3.providers.eth_tester import EthereumTesterProvider
    print("Testing contract deployment using EthereumTesterProvider...")
    w3 = Web3(EthereumTesterProvider())
    deployer = w3.eth.accounts[0]
    
    try:
        address, abi = deploy_contract(w3, deployer)
        print("Deployment test passed!")
    except Exception as e:
        print(f"Deployment test failed: {e}")
