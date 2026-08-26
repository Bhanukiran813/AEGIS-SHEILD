import os
import json
import solcx

def compile_contract():
    print("Checking Solidity compiler...")
    try:
        # Try to use already installed version, or install 0.8.20
        installed_versions = solcx.get_installed_solc_versions()
        solc_version = "0.8.20"
        
        if not installed_versions or solc_version not in [str(v) for v in installed_versions]:
            print(f"Installing solc version {solc_version}...")
            solcx.install_solc(solc_version)
            
        solcx.set_solc_version(solc_version)
        print(f"Using solc version: {solc_version}")

        # Path to contract
        contract_path = os.path.join("contracts", "TransactionManager.sol")
        if not os.path.exists(contract_path):
            raise FileNotFoundError(f"Solidity contract not found at {contract_path}")

        print("Compiling contract with Paris EVM target (compatible with Ganache GUI & CLI)...")
        compiled_sol = solcx.compile_files(
            [contract_path],
            output_values=["abi", "bin"],
            evm_version="paris"
        )
        
        # Extract contract key
        contract_key = f"{contract_path}:TransactionManager"
        if contract_key not in compiled_sol:
            # Fallback if path prefix differs
            keys = [k for k in compiled_sol.keys() if k.endswith("TransactionManager")]
            if keys:
                contract_key = keys[0]
            else:
                raise KeyError("TransactionManager contract not found in compilation output.")

        contract_interface = compiled_sol[contract_key]
        
        # Save compilation artifacts
        os.makedirs("contracts", exist_ok=True)
        artifact_path = os.path.join("contracts", "compiled_contracts.json")
        with open(artifact_path, "w") as f:
            json.dump({
                "abi": contract_interface["abi"],
                "bytecode": contract_interface["bin"]
            }, f, indent=4)
            
        print(f"Compilation successful! Pre-compiled artifact saved to {artifact_path}")
        return contract_interface["abi"], contract_interface["bin"]
        
    except Exception as e:
        print(f"\n[WARNING] Solidity compilation failed: {e}")
        print("We will attempt to fall back to the pre-compiled contract artifacts if available.\n")
        return None, None

if __name__ == "__main__":
    compile_contract()
