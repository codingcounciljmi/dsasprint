from flask import Blueprint, request, jsonify, session
import requests
import uuid
import logging
from datetime import datetime
from config import Config
from services.db_service import get_problem, save_submission
from services.user_service import record_problem_solve, is_user_soft_banned

logger = logging.getLogger(__name__)
api_bp = Blueprint('api', __name__)

LANG_MAP = {
    "C++": 54,
    "Java": 62,
    "Python 3": 71
}

def submit_to_judge0(code, lang_id, stdin, expected_output):
    url = f"{Config.JUDGE0_BASE_URL.rstrip('/')}/submissions?base64_encoded=false&wait=true"
    payload = {
        "source_code": code,
        "language_id": lang_id,
        "stdin": stdin,
        "expected_output": expected_output
    }
    try:
        res = requests.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=10)
        if res.status_code == 201 or res.status_code == 200:
            return res.json()
        return {
            "status": {"id": 13, "description": f"Judge0 Error {res.status_code}"},
            "compile_output": f"Judge0 returned status {res.status_code}: {res.text}"
        }
    except Exception as e:
        logger.error(f"Error calling Judge0: {e}")
        return {
            "status": {"id": 13, "description": "Internal Proxy Error"},
            "compile_output": "Failed to connect to local Judge0 backend."
        }

@api_bp.route('/api/judge/run', methods=['POST'])
def run_tests():
    data = request.json or {}
    code = data.get('code')
    lang_name = data.get('language')
    problem_id = data.get('problemId')
    
    if not code or not lang_name or not problem_id:
        return jsonify({"error": "Missing parameters"}), 400
        
    problem = get_problem(problem_id)
    if not problem:
        return jsonify({"error": "Problem not found"}), 404
        
    lang_id = LANG_MAP.get(lang_name, 71)
    
    # Run against sample test cases
    sample_cases = problem.get("sampleTestCases", [])
    results = []
    
    for idx, tc in enumerate(sample_cases):
        res = submit_to_judge0(code, lang_id, tc.get("input", ""), tc.get("expectedOutput", ""))
        
        status_id = res.get("status", {}).get("id", 13)
        status_description = res.get("status", {}).get("description", "Unknown Error")
        
        stdout = res.get("stdout", "")
        stderr = res.get("stderr", "")
        compile_output = res.get("compile_output", "")
        execution_time = res.get("time", "0")
        
        passed = (status_id == 3) # 3 is "Accepted"
        
        results.append({
            "caseNum": idx + 1,
            "passed": passed,
            "input": tc.get("input", ""),
            "expected": tc.get("expectedOutput", ""),
            "actual": stdout.strip() if stdout else "",
            "stderr": (stderr or compile_output or "").strip(),
            "status": status_description,
            "time": f"{float(execution_time)*1000:.0f}ms" if execution_time else "0ms"
        })
        
    return jsonify({"results": results})

@api_bp.route('/api/judge/check-syntax', methods=['POST'])
def check_syntax():
    data = request.json or {}
    code = data.get('code')
    lang_name = data.get('language')
    
    if not code or not lang_name:
        return jsonify({"error": "Missing parameters"}), 400
        
    lang_id = LANG_MAP.get(lang_name, 71)
    
    # Call Judge0 with empty inputs to test compilation
    res = submit_to_judge0(code, lang_id, stdin="", expected_output="")
    
    status_id = res.get("status", {}).get("id", 13)
    status_description = res.get("status", {}).get("description", "Unknown Error")
    compile_output = res.get("compile_output", "")
    stderr = res.get("stderr", "")
    
    if status_id == 6: # Compilation Error
        return jsonify({
            "success": False,
            "error_type": "Compilation Error",
            "message": (compile_output or "Compilation failed.").strip()
        })
    elif status_id in [7, 8, 9, 10, 11, 12]: # Runtime/other errors
        return jsonify({
            "success": False,
            "error_type": status_description,
            "message": (stderr or compile_output or "Syntax/Runtime check failed.").strip()
        })
    elif status_id == 13: # Judge0/Internal Error
        return jsonify({
            "success": False,
            "error_type": "Execution Error",
            "message": "Failed to compile code on the server."
        })
    else:
        # Code compiled successfully (Accepted or Wrong Answer)
        return jsonify({
            "success": True,
            "message": "No syntax or compilation errors found!"
        })

@api_bp.route('/api/judge/submit', methods=['POST'])
def submit_code():
    if 'uid' not in session:
        return jsonify({"error": "Unauthorized. Please sign in to submit code."}), 401
        
    uid = session['uid']
    if is_user_soft_banned(uid):
        return jsonify({"error": "You are temporarily soft-banned from participating in contests."}), 403
    data = request.json or {}
    code = data.get('code')
    lang_name = data.get('language')
    problem_id = data.get('problemId')
    
    if not code or not lang_name or not problem_id:
        return jsonify({"error": "Missing parameters"}), 400
        
    problem = get_problem(problem_id)
    if not problem:
        return jsonify({"error": "Problem not found"}), 404
        
    lang_id = LANG_MAP.get(lang_name, 71)
    
    # Gather all test cases: samples + hidden
    sample_cases = problem.get("sampleTestCases", [])
    hidden_cases = problem.get("hiddenTestCases", [])
    all_cases = sample_cases + hidden_cases
    
    passed_count = 0
    total_count = len(all_cases)
    results = []
    
    max_time_ms = 0
    max_memory_kb = 0

    for idx, tc in enumerate(all_cases):
        res = submit_to_judge0(code, lang_id, tc.get("input", ""), tc.get("expectedOutput", ""))
        status_id = res.get("status", {}).get("id", 13)
        status_description = res.get("status", {}).get("description", "Unknown Error")
        
        # Parse runtime and space complexity metrics
        time_seconds = float(res.get("time") or 0.0)
        time_ms = int(time_seconds * 1000)
        memory_kb = int(res.get("memory") or 0)
        
        if time_ms > max_time_ms:
            max_time_ms = time_ms
        if memory_kb > max_memory_kb:
            max_memory_kb = memory_kb

        passed = (status_id == 3)
        if passed:
            passed_count += 1
            
        results.append({
            "caseNum": idx + 1,
            "passed": passed,
            "status": status_description,
            "actual": res.get("stdout", "").strip() if res.get("stdout") else "",
            "stderr": (res.get("stderr", "") or res.get("compile_output", "") or "").strip(),
            "time": f"{time_ms}ms",
            "memory": f"{memory_kb} KB"
        })
        
    # Calculate base score based on test cases passed (out of the problem's maxScore)
    max_score = problem.get("maxScore", 100)
    base_score = int((passed_count / total_count) * max_score) if total_count > 0 else 0
    
    # Apply time-efficiency penalty factor:
    # If the maximum test execution time is low (< 100ms), no penalty.
    # Otherwise, apply a linear penalty scaling up to a max deduction of 30% of the score at 1000ms.
    penalty = 0
    if passed_count > 0 and max_time_ms > 100:
        # Scale deduction linearly from 0% at 100ms to 30% at 1000ms
        deduction_ratio = min(0.30, ((max_time_ms - 100) / 900) * 0.30)
        penalty = int(base_score * deduction_ratio)
        
    min_score = max(1, int(max_score * 0.1))
    score = max(min_score, base_score - penalty) if passed_count > 0 else 0
    
    # Scale score to 50% max if it belongs to a past contest (and not any live/upcoming one)
    from services.db_service import get_all_contests
    contests = get_all_contests()
    in_live_or_upcoming_contest = False
    in_past_contest = False
    for c in contests:
        if problem_id in c.get("problems", []):
            if c.get("status") in ["live", "upcoming"]:
                in_live_or_upcoming_contest = True
            elif c.get("status") == "past":
                in_past_contest = True
                
    if in_past_contest and not in_live_or_upcoming_contest:
        score = int(score * 0.5)
    
    # Determine final status
    final_status = "Accepted"
    if passed_count < total_count:
        first_fail = next((r for r in results if not r["passed"]), None)
        if first_fail:
            final_status = first_fail["status"]
            
    # Record solve in database (updates score & streak)
    record_problem_solve(uid, problem_id, score, final_status)
    
    # Save submission in submission logs
    sub_id = f"sub_{uuid.uuid4().hex}"
    submission_data = {
        "id": sub_id,
        "uid": uid,
        "username": session.get('name', 'Developer'),
        "problemId": problem_id,
        "problemTitle": problem.get("title", ""),
        "language": lang_name,
        "code": code,
        "score": score,
        "maxScore": problem.get("maxScore", 100),
        "passedCases": passed_count,
        "totalCases": total_count,
        "status": final_status,
        "timestamp": datetime.utcnow().isoformat() + 'Z',
        "max_time_ms": max_time_ms,
        "max_memory_kb": max_memory_kb
    }
    save_submission(sub_id, submission_data)
    
    return jsonify({
        "success": True,
        "score": score,
        "passed": passed_count,
        "total": total_count,
        "status": final_status,
        "max_time_ms": max_time_ms,
        "max_memory_kb": max_memory_kb,
        "runtime_penalty": penalty,
        "results": results[:3] # Send first 3 results to show client details
    })
