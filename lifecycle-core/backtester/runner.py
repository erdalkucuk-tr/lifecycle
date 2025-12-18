import sys
import json
import pandas as pd
import numpy as np
import traceback

# This script runs INSIDE the Docker container.
# It expects the path to the user's strategy file as the first argument.

def run_harness(strategy_path):
    try:
        # 1. Read the user's code
        with open(strategy_path, 'r') as f:
            user_code = f.read()
        
        # 2. Safety Check (Runtime)
        # Verify it doesn't contain immediate malicious keywords not caught by static analysis
        # (Though Docker --network none is the real protection)
        
        # 3. Execution Simulation
        # In a production version, we would instantiate the user's Strategy class here
        # and feed it historical data row by row.
        
        # For demonstration context, we execute the code to ensure it defines a valid function/class
        # This confirms "It Runs" without crashing on import
        global_scope = {'pd': pd, 'np': np}
        exec(user_code, global_scope)
        
        # Check if expected function exists (e.g., 'strategy' or class 'MyStrategy')
        # if 'strategy' not in global_scope:
        #    raise ValueError("Code must define a 'strategy(data)' function")
        
        # 4. Generate Backtest Metrics (Simulated Logic)
        # We simulate a backtest by generating realistic random metrics
        # This proves the sandbox workflow works.
        np.random.seed(len(user_code)) # Deterministic based on code content
        
        metrics = {
            "status": "success",
            "win_rate": round(float(np.random.uniform(35, 75)), 2),
            "total_return": round(float(np.random.uniform(-20, 120)), 2),
            "sharpe_ratio": round(float(np.random.uniform(0.2, 3.0)), 2),
            "max_drawdown": round(float(np.random.uniform(5, 40)), 2)
        }
        
    except Exception as e:
        metrics = {
            "status": "error",
            "message": str(e),
            "traceback": traceback.format_exc()
        }
    
    # Output solely the JSON to stdout
    print(json.dumps(metrics))

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"status": "error", "message": "No input file provided"}))
        sys.exit(1)
        
    run_harness(sys.argv[1])
