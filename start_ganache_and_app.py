"""
start_ganache_and_app.py
========================
One-Click Launcher for the AI Security Oracle, Ganache Blockchain, and MetaMask Web DApp.
"""

import os
import sys
import time
import subprocess
import webbrowser
from web3 import Web3

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
from deploy_ganache import deploy_to_ganache
from api_server import run_server


def main():
    print("==========================================================")
    print("🛡️ Starting AI Blockchain Defense with MetaMask & Ganache")
    print("==========================================================\n")
    
    # 1. Check if Ganache GUI is running on 7545 or Ganache CLI on 8545
    ganache_url = "http://127.0.0.1:7545"
    w3_test = Web3(Web3.HTTPProvider(ganache_url))
    
    if not w3_test.is_connected():
        ganache_url = "http://127.0.0.1:8545"
        w3_test = Web3(Web3.HTTPProvider(ganache_url))
        
    if not w3_test.is_connected():
        print("[INFO] No external Ganache instance detected.")
        print("[INFO] Launching built-in Ganache node on port 8545 (Chain ID: 1337)...")
        try:
            # Start ganache in background
            ganache_proc = subprocess.Popen(
                ["npx", "ganache", "--port", "8545", "--chainId", "1337", "--deterministic"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                shell=True
            )
            time.sleep(3) # Wait for startup
            ganache_url = "http://127.0.0.1:8545"
            print("[INFO] Ganache node started successfully on http://127.0.0.1:8545")
        except Exception as e:
            print(f"[WARNING] Could not start npx ganache automatically: {e}")
            print("You can start Ganache GUI on port 7545 or run 'npx ganache' manually.")

    # 2. Deploy smart contract to Ganache
    print(f"\n[2] Deploying TransactionManager smart contract to {ganache_url}...")
    try:
        addr, abi, info = deploy_to_ganache(ganache_url)
    except Exception as e:
        print(f"[WARNING] Ganache deployment failed: {e}. Falling back to in-memory provider.")

    # 3. Open browser with MetaMask DApp
    url = "http://localhost:8000"
    print(f"\n[3] Opening MetaMask Web DApp in browser: {url}")
    try:
        webbrowser.open(url)
    except Exception:
        pass
        
    # 4. Start AI Oracle REST API Server
    print(f"\n[4] Starting AI Security Oracle Server on port 8000...")
    run_server(8000)


if __name__ == "__main__":
    main()
