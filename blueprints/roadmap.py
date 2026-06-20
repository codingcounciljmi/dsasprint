from flask import Blueprint, render_template, session, request, redirect, url_for
from services.db_service import get_user, get_all_problems, get_db_roadmap_weeks, save_db_roadmap_weeks, get_settings, get_problem
from config import Config

roadmap_bp = Blueprint('roadmap', __name__)

WEEKS_DATA = {
    "1": {
        "num": "1",
        "title": "Week 1: Basics & Foundations",
        "desc": "Programming fundamentals, loops, pattern logic, functions, and basic array manipulation.",
        "days": [
            {
                "num": "1",
                "title": "Day 1 - Data Types & Conditionals",
                "desc": "Variables, primitive types, type casting, input/output, and conditionals (if-else).",
                "topics": ["Variables & Primitive Types", "Type Casting", "Input / Output", "Conditions", "If-Else Statements"],
                "problems": [
                    {"title": "P1. Swap The Numbers", "url": "https://www.geeksforgeeks.org/problems/swap-the-numbers/1"},
                    {"title": "P2. Sum Of Digits", "url": "https://www.geeksforgeeks.org/problems/sum-of-digits1742/1"},
                    {"title": "P3. Convert Celsius To Fahrenheit", "url": "https://www.geeksforgeeks.org/problems/convert-celsius-to-fahrenheit/1"},
                    {"title": "P4. Leap Year", "url": "https://www.geeksforgeeks.org/problems/leap-year0943/1"},
                    {"title": "P5. Even Odd", "url": "https://www.geeksforgeeks.org/problems/even-odd/1"}
                ]
            },
            {
                "num": "2",
                "title": "Day 2 - Loops (For & While)",
                "desc": "Mastering iteration mechanics: for loops, while loops, control statements, and nested loops.",
                "topics": ["For Loops", "While Loops", "Break & Continue", "Nested Loops"],
                "problems": [
                    {"title": "P6. Sum Of First N Terms", "url": "https://www.geeksforgeeks.org/problems/sum-of-first-n-terms5843/1"},
                    {"title": "P7. Print Table", "url": "https://www.geeksforgeeks.org/problems/print-table0303/1"},
                    {"title": "P8. Factorial", "url": "https://www.geeksforgeeks.org/problems/factorial5739/1"},
                    {"title": "P9. Reverse A Number", "url": "https://www.geeksforgeeks.org/problems/reverse-digit0316/1"},
                    {"title": "P10. Count Digits", "url": "https://www.geeksforgeeks.org/problems/count-digits5716/1"}
                ]
            },
            {
                "num": "3",
                "title": "Day 3 - Patterns & Nested Loops",
                "desc": "Developing logical and spatial thinking using nested iterations for pattern printing.",
                "topics": ["Star Patterns", "Number Patterns", "Pyramid Printing", "Nested Loops"],
                "problems": [
                    {"title": "P11. Pattern", "url": "https://www.geeksforgeeks.org/problems/pattern/1"},
                    {"title": "P12. Floyd's Triangle", "url": "https://www.geeksforgeeks.org/problems/floyds-triangle1222/1"},
                    {"title": "P13. Pyramid Patterns", "url": "https://www.geeksforgeeks.org/problems/pyramid-patterns/1"},
                    {"title": "P14. Butterfly Pattern", "url": "https://www.geeksforgeeks.org/problems/butterfly-pattern/1"},
                    {"title": "P15. Print The Pattern Set 1", "url": "https://www.geeksforgeeks.org/problems/print-the-pattern-set-1/1"}
                ]
            },
            {
                "num": "4",
                "title": "Day 4 - Functions & Methods",
                "desc": "Functional programming: parameters, return types, memory scope, and basic modular code.",
                "topics": ["Function Definition", "Parameters", "Return Values", "Scope"],
                "problems": [
                    {"title": "P16. Factorial", "url": "https://www.geeksforgeeks.org/problems/factorial5739/1"},
                    {"title": "P17. Sum Of Digits", "url": "https://www.geeksforgeeks.org/problems/sum-of-digits1742/1"},
                    {"title": "P18. Armstrong Numbers", "url": "https://www.geeksforgeeks.org/problems/armstrong-numbers2727/1"},
                    {"title": "P19. Power Of Numbers", "url": "https://www.geeksforgeeks.org/problems/power-of-numbers-1587115620/1"},
                    {"title": "P20. Prime Number", "url": "https://www.geeksforgeeks.org/problems/prime-number2314/1"}
                ]
            },
            {
                "num": "5",
                "title": "Day 5 - Arrays Foundation",
                "desc": "Basic array operations, array traversal, two pointers, and simple element manipulation.",
                "topics": ["Array Basics", "Array Traversal", "Two Pointers", "Basic Array Manipulation"],
                "problems": [
                    {"title": "P21. Second Largest Element", "url": "https://www.geeksforgeeks.org/problems/second-largest3735/1"},
                    {"title": "P22. Check if the Array is Sorted II", "url": "https://www.geeksforgeeks.org/problems/check-if-an-array-is-sorted0701/1"},
                    {"title": "P23. Remove Duplicates from Sorted Array", "url": "https://www.geeksforgeeks.org/problems/remove-duplicate-elements-from-sorted-array/1"},
                    {"title": "P24. Move All Zeroes to End", "url": "https://www.geeksforgeeks.org/problems/move-all-zeroes-to-end-of-array0751/1"},
                    {"title": "P25. Find the Number that Appears Once (Others Appear Twice)", "url": "https://www.geeksforgeeks.org/problems/finding-the-numbers0215/1"}
                ]
            },
            {
                "num": "6",
                "title": "Day 6 - Time & Space Complexity + Arrays",
                "desc": "Complexity scaling, O(1) to O(n^2), loop analysis, and classic array logic.",
                "topics": ["Big-O Notation", "Common Complexities (O(1), O(log n), O(n), O(n²))", "Complexity Analysis of Loops & Arrays"],
                "problems": [
                    {"title": "P26. Two Sum", "url": "https://leetcode.com/problems/two-sum/"},
                    {"title": "P27. Sort an Array of 0's, 1's and 2's", "url": "https://leetcode.com/problems/sort-colors/"},
                    {"title": "P28. Majority Element-I", "url": "https://leetcode.com/problems/majority-element/"},
                    {"title": "P29. Kadane's Algorithm (Maximum Subarray)", "url": "https://leetcode.com/problems/maximum-subarray/"},
                    {"title": "P30. Best Time to Buy and Sell Stock", "url": "https://leetcode.com/problems/best-time-to-buy-and-sell-stock/"}
                ]
            }
        ]
    },
    "2": {
        "num": "2",
        "title": "Week 2: Complexity & Advanced Algorithms",
        "desc": "Searching algorithms, sorting foundations, and multi-pointer optimization.",
        "days": [
            {
                "num": "7",
                "title": "Day 7 - Bitwise Operators",
                "desc": "Introduction to Bitwise Operators, Binary Number System, AND/OR/XOR Operations, Shift Operations, 2's Complement, Even/Odd Check, and Power of 2.",
                "topics": ["Bitwise Operators", "Binary Number System", "AND/OR/XOR Operations", "Shift Operations", "2's Complement", "Even/Odd Check", "Power of 2"],
                "problems": [
                    {"title": "P1. Find the Missing Number", "url": "https://www.geeksforgeeks.org/dsa/find-the-missing-number/"},
                    {"title": "P2. Single Number", "url": "https://leetcode.com/problems/single-number/"},
                    {"title": "P3. Number of 1 Bits", "url": "https://leetcode.com/problems/number-of-1-bits/"},
                    {"title": "P4. Power of Numbers", "url": "https://www.geeksforgeeks.org/problems/power-of-numbers-1587115620/1"},
                    {"title": "P5. Pow(x, n)", "url": "https://leetcode.com/problems/powx-n/"}
                ],
                "resource_url": "https://www.youtube.com/watch?v=fzip9Aml6og&t=4907s",
                "resource_title": "Bitwise Operators Video Lecture"
            },
            {
                "num": "8",
                "title": "Day 8 - Linear & Binary Search",
                "desc": "Linear Search, Binary Search, Search Space Reduction, First & Last Occurrence of an Element, Search in Rotated Sorted Arrays, Peak Element Concept, Time Complexity Analysis (O(N) vs O(log N)).",
                "topics": ["Linear Search", "Binary Search", "Search Space Reduction", "First & Last Occurrence", "Search in Rotated Sorted Array", "Peak Element Concept", "Time Complexity Analysis"],
                "problems": [
                    {"title": "P1. Linear Search", "url": "https://www.geeksforgeeks.org/problems/search-an-element-in-an-array-1587115621/1"},
                    {"title": "P2. Binary Search", "url": "https://www.geeksforgeeks.org/problems/binary-search-1587115620/1"},
                    {"title": "P3. Find Numbers with Even Number of Digits", "url": "https://leetcode.com/problems/find-numbers-with-even-number-of-digits/description/"},
                    {"title": "P4. Search in a Rotated Array", "url": "https://www.geeksforgeeks.org/problems/search-in-a-rotated-array4618/1"},
                    {"title": "P5. First and Last Occurrences of X", "url": "https://www.geeksforgeeks.org/problems/first-and-last-occurrences-of-x3116/1"},
                    {"title": "P6. Find Peak Element (Bonus)", "url": "https://leetcode.com/problems/find-peak-element/"}
                ],
                "resource_url": "https://www.youtube.com/playlist?list=PLamEquLLzOtjQnKwar7W9bY_woRd8FV4m",
                "resource_title": "Searching Algorithms Playlist"
            },
            {
                "num": "9",
                "title": "Day 9 - Sorting Foundations",
                "desc": "Basic sorting techniques and comparative complexity analysis.",
                "topics": ["Bubble Sort", "Selection Sort", "Insertion Sort"],
                "problems": []
            },
            {
                "num": "10",
                "title": "Day 10 - Sorting Advanced",
                "desc": "Divide-and-conquer sorting approaches.",
                "topics": ["Merge Sort", "Quick Sort"],
                "problems": []
            },
            {
                "num": "11",
                "title": "Day 11 - Sliding Window & Two Pointers",
                "desc": "Optimizing subarray queries using window and pointer techniques.",
                "topics": ["Fixed Window", "Variable Window", "Opposite Direction Pointers", "Same Direction Pointers"],
                "problems": []
            }
        ]
    },
    "3": {
        "num": "3",
        "title": "Week 3: Linear Data Structures",
        "desc": "Linked Lists, Stacks, and Queues: implementation, operations, and applications.",
        "days": [
            {
                "num": "12",
                "title": "Day 12 - Singly Linked Lists",
                "desc": "Introduction to nodes, pointers, list traversals, insertions, and deletions.",
                "topics": ["Node Structure", "Pointer Manipulation", "List Traversal", "Insertion at Head/Tail/Kth", "Deletion of Node"],
                "problems": []
            },
            {
                "num": "13",
                "title": "Day 13 - Doubly Linked Lists & Circular Lists",
                "desc": "Bidirectional traversal and circular list structures.",
                "topics": ["Prev & Next Pointers", "Circular Lists", "DLL Insertion & Deletion"],
                "problems": []
            }
        ]
    },
    "4": {
        "num": "4",
        "title": "Week 4: Hierarchical Data Structures",
        "desc": "Binary Trees, Binary Search Trees, and Heaps.",
        "days": [
            {
                "num": "14",
                "title": "Day 14 - Binary Trees Basics",
                "desc": "Structure of trees, traversals, and basic operations.",
                "topics": ["Binary Tree Node", "Preorder Traversal", "Inorder Traversal", "Postorder Traversal", "Height of Tree"],
                "problems": []
            }
        ]
    },
    "5": {
        "num": "5",
        "title": "Week 5: Advanced Search & Graphs",
        "desc": "Graph representations, traversals, and hashing concepts.",
        "days": [
            {
                "num": "15",
                "title": "Day 15 - Graph Representations",
                "desc": "Adjacency Matrix, Adjacency List, and basic Graph concepts.",
                "topics": ["Adjacency Matrix", "Adjacency List", "Directed vs Undirected Graphs"],
                "problems": []
            }
        ]
    },
    "6": {
        "num": "6",
        "title": "Week 6: Greedy Algorithms & Backtracking",
        "desc": "Greedy choices, scheduling, recursion, and backtracking search space exploration.",
        "days": [
            {
                "num": "16",
                "title": "Day 16 - Greedy Basics",
                "desc": "Fractional Knapsack, Activity Selection, and greedy choice property.",
                "topics": ["Greedy Choice Property", "Activity Selection Problem", "Fractional Knapsack"],
                "problems": []
            }
        ]
    },
    "7": {
        "num": "7",
        "title": "Week 7: Dynamic Programming",
        "desc": "Memoization, Tabulation, and optimization techniques for overlapping subproblems.",
        "days": [
            {
                "num": "17",
                "title": "Day 17 - DP Basics & Memoization",
                "desc": "Understanding overlapping subproblems and optimal substructure.",
                "topics": ["Memoization (Top-down)", "Tabulation (Bottom-up)", "Fibonacci Sequence DP", "Climbing Stairs"],
                "problems": []
            }
        ]
    }
}

def get_weeks_data():
    weeks = get_db_roadmap_weeks()
    if not weeks:
        weeks = WEEKS_DATA
        save_db_roadmap_weeks(weeks)
    return weeks

@roadmap_bp.route('/roadmap')
def roadmap_index():
    user = None
    if 'uid' in session:
        user = get_user(session['uid'])
        
    settings = get_settings()
    active_week = int(settings.get("active_week", 2))
    active_day = int(settings.get("active_day", 8))
    
    weeks_dict = get_weeks_data()
    weeks_list = []
    for w_id, w in sorted(weeks_dict.items(), key=lambda x: int(x[0])):
        w_num = int(w_id)
        if w_num < active_week:
            w_status = 'completed'
        elif w_num == active_week:
            w_status = 'active'
        else:
            w_status = 'upcoming'
            
        w_copy = w.copy()
        w_copy["status"] = w_status
        
        days_list = []
        for d in w.get("days", []):
            d_num = int(d.get("num", 0))
            if d_num < active_day:
                d_status = 'completed'
            elif d_num == active_day:
                d_status = 'active'
            else:
                d_status = 'upcoming'
            d_copy = d.copy()
            d_copy["status"] = d_status
            days_list.append(d_copy)
        w_copy["days"] = days_list
        weeks_list.append(w_copy)
        
    return render_template(
        'roadmap_main.html',
        user=user,
        weeks=weeks_list,
        active_week=active_week,
        active_day=active_day
    )

@roadmap_bp.route('/roadmap/<week_id>')
def roadmap_detail(week_id):
    user = None
    if 'uid' in session:
        user = get_user(session['uid'])
        
    weeks_dict = get_weeks_data()
    week = weeks_dict.get(week_id)
    if not week:
        return "Roadmap week not found", 404
        
    settings = get_settings()
    active_week = int(settings.get("active_week", 2))
    active_day = int(settings.get("active_day", 8))
    
    if int(week_id) > active_week:
        return "Roadmap week is locked", 403
        
    day_num = request.args.get('day')
    active_day_obj = None
    if day_num:
        active_day_obj = next((d for d in week["days"] if d["num"] == day_num), None)
    if not active_day_obj:
        active_day_obj = week["days"][0]
        
    if int(active_day_obj.get("num", 0)) > active_day:
        return "Roadmap day is locked", 403
        
    solved_problems = {}
    if user:
        solved_problems = user.get("solved_problems", {})
        
    day_problems = []
    for p in active_day_obj.get("problems", []):
        p_id = p.get("id")
        if not p_id:
            url = p.get("url", "")
            if "problems/" in url:
                p_id = url.split("problems/")[1].split("/")[0]
            elif "problems" in url:
                p_id = url.split("/")[-1]
            else:
                p_id = p.get("title", "").lower().replace(".", "").replace(" ", "-").strip()
        
        db_prob = get_problem(p_id)
        is_solved = p_id in solved_problems and solved_problems[p_id].get("status") == "Accepted"
        
        p_copy = p.copy()
        p_copy["id"] = p_id
        p_copy["exists_internally"] = db_prob is not None
        p_copy["solved"] = is_solved
        p_copy["score"] = solved_problems.get(p_id, {}).get("score", 0) if is_solved else 0
        p_copy["maxScore"] = db_prob.get("maxScore", 100) if db_prob else 100
        day_problems.append(p_copy)
        
    weeks_list = []
    for w_id, w in sorted(weeks_dict.items(), key=lambda x: int(x[0])):
        w_num = int(w_id)
        if w_num > active_week:
            continue
        w_copy = w.copy()
        w_copy["days"] = [d for d in w.get("days", []) if int(d.get("num", 0)) <= active_day]
        weeks_list.append(w_copy)
        
    return render_template(
        'roadmap_detail.html',
        user=user,
        week=week,
        active_day=active_day_obj,
        active_day_num=active_day,
        weeks=weeks_list,
        problems=day_problems
    )

@roadmap_bp.route('/roadmap/problem/<problem_id>')
def roadmap_problem_workspace(problem_id):
    if not Config.PUBLIC_MODE and 'uid' not in session:
        return redirect(url_for('contests.contests_index') + "?auth=required")
        
    uid = session.get('uid')
    user = get_user(uid) if uid else None
    
    problem = get_problem(problem_id)
    if not problem:
        return "Problem not found", 404
        
    return render_template(
        'question.html',
        user=user,
        contest=None,
        problem=problem,
        remaining_seconds=0
    )

