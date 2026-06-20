import unittest
from app import app
from services.db_service import get_all_problems, get_all_contests

class DSASprintTestCase(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True
        
        # Dynamically create sprint-42 for the test environment
        from services.db_service import save_contest
        save_contest("sprint-42", {
            "id": "sprint-42",
            "title": "Sprint #42: Dynamic Programming Mastery",
            "description": "Oct 24, 2024 • 120 Minutes • DP, Recursion, Memoization",
            "date": "Oct 24, 2024",
            "duration_minutes": 120,
            "status": "live",
            "problems": ["leap-year"]
        })

    def tearDown(self):
        from services.db_service import delete_user, delete_problem, delete_contest
        try:
            # Remove test users
            test_users = ['test-non-admin', 'test-admin-status', 'test-competitor-reg', 'test-competitor-upcoming']
            for uid in test_users:
                delete_user(uid)
            
            # Remove test problems
            test_problems = ['test-boilerplate-generation-id']
            for pid in test_problems:
                delete_problem(pid)
                    
            # Remove test contests
            test_contests = ['sprint-upcoming-test', 'test-expired-contest', 'sprint-42', 'test-past-detail-contest']
            for cid in test_contests:
                delete_contest(cid)
        except Exception as e:
            pass

    def test_home_page(self):
        response = self.app.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Coding Council", response.data)

    def test_roadmap_page(self):
        response = self.app.get('/roadmap')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"DSA Syllabus Roadmap", response.data)

    def test_contests_page(self):
        response = self.app.get('/contests')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Competitive Contests", response.data)

    def test_leaderboard_page(self):
        response = self.app.get('/leaderboard')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Global Leaderboard", response.data)



    def test_db_seeding(self):
        problems = get_all_problems()
        self.assertTrue(len(problems) > 0, "Problems database should be populated with seeded questions.")
        contests = get_all_contests()
        self.assertTrue(len(contests) > 0, "Contests database should be seeded.")

    def test_onboarding_redirect_anonymous(self):
        response = self.app.get('/onboarding')
        # Anonymous users should be redirected to contests page requesting authentication
        self.assertEqual(response.status_code, 302)
        self.assertIn('/contests?auth=required', response.location)

    def test_admin_redirect_anonymous(self):
        response = self.app.get('/admin')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/contests?auth=required', response.location)

    def test_admin_redirect_non_admin(self):
        from services.db_service import save_user
        save_user('test-non-admin', {
            "name": "Test User",
            "email": "test@jmi.ac.in",
            "onboarded": True,
            "is_admin": False
        })
        with self.app.session_transaction() as sess:
            sess['uid'] = 'test-non-admin'
        response = self.app.get('/admin')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/contests?admin=unauthorized', response.location)

    def test_problem_boilerplate_generation(self):
        from services.db_service import save_problem, get_problem, _read_local_db, _write_local_db
        # Create a problem without starterCode
        problem_id = "test-boilerplate-generation-id"
        problem_data = {
            "id": problem_id,
            "title": "Test Boilerplate Generation",
            "description": "Checking auto-generation",
            "maxScore": 100
        }
        
        # Save it
        save_problem(problem_id, problem_data)
        
        # Fetch it back
        saved = get_problem(problem_id)
        self.assertIsNotNone(saved)
        self.assertIn("starterCode", saved)
        self.assertIn("cpp", saved["starterCode"])
        self.assertIn("java", saved["starterCode"])
        self.assertIn("python", saved["starterCode"])
        self.assertTrue("#include <iostream>" in saved["starterCode"]["cpp"])
        self.assertTrue("public class Main" in saved["starterCode"]["java"])
        self.assertTrue("def solve():" in saved["starterCode"]["python"])

        # Clean up
        local_data = _read_local_db()
        if "problems" in local_data and problem_id in local_data["problems"]:
            del local_data["problems"][problem_id]
            _write_local_db(local_data)

    def test_admin_change_contest_status(self):
        from services.db_service import save_user, get_contest
        # Save an admin user
        save_user('test-admin-status', {
            "name": "Admin User",
            "email": "admin@jmi.ac.in",
            "onboarded": True,
            "is_admin": True
        })
        
        # Initial status
        orig_contest = get_contest('sprint-42')
        self.assertIsNotNone(orig_contest)
        orig_status = orig_contest.get('status', 'live')
        
        # Log in as admin
        with self.app.session_transaction() as sess:
            sess['uid'] = 'test-admin-status'
            
        # Change status to 'past'
        response = self.app.post('/admin/contest/sprint-42/status', data={'status': 'past'})
        self.assertEqual(response.status_code, 302)
        
        # Verify status is updated
        updated_contest = get_contest('sprint-42')
        self.assertEqual(updated_contest.get('status'), 'past')
        
        # Clean up / Restore original status
        if orig_status != 'past':
            self.app.post('/admin/contest/sprint-42/status', data={'status': orig_status})

    def test_admin_edit_contest(self):
        from services.db_service import save_user, get_contest
        save_user('test-admin-status', {
            "name": "Admin User",
            "email": "admin@jmi.ac.in",
            "onboarded": True,
            "is_admin": True
        })
        
        orig_contest = get_contest('sprint-42')
        self.assertIsNotNone(orig_contest)
        
        with self.app.session_transaction() as sess:
            sess['uid'] = 'test-admin-status'
            
        # Test GET edit page
        response = self.app.get('/admin/contest/sprint-42/edit')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Edit Sprint Contest", response.data)
        
        # Test POST edit page
        edit_data = {
            "title": "Edited Title",
            "description": "Edited Description",
            "date": "2026-06-20T18:00",
            "duration_minutes": "180",
            "status": "upcoming",
            "problems": orig_contest.get("problems", [])
        }
        response = self.app.post('/admin/contest/sprint-42/edit', data=edit_data)
        self.assertEqual(response.status_code, 302)
        
        # Verify changes in DB
        updated = get_contest('sprint-42')
        self.assertEqual(updated.get("title"), "Edited Title")
        self.assertEqual(updated.get("status"), "upcoming")
        self.assertEqual(updated.get("duration_minutes"), 180)
        
        # Restore original contest data
        from services.db_service import save_contest
        save_contest('sprint-42', orig_contest)

    def test_contest_registration(self):
        from services.db_service import save_user, get_user
        # Save a mock competitor
        user_id = 'test-competitor-reg'
        save_user(user_id, {
            "name": "Competitor Reg",
            "email": "competitor@jmi.ac.in",
            "onboarded": True,
            "registered_contests": []
        })
        
        # Log in
        with self.app.session_transaction() as sess:
            sess['uid'] = user_id
            
        # Post to register for a contest
        response = self.app.post('/contests/register/sprint-42')
        # Check that it redirects to live contest page
        self.assertEqual(response.status_code, 302)
        self.assertIn('/contests/live/sprint-42', response.location)
        
        # Verify user is registered
        user = get_user(user_id)
        self.assertIn('sprint-42', user.get('registered_contests', []))

    def test_upcoming_contest_access_denied(self):
        from services.db_service import save_user, save_contest, get_contest
        import time
        # Create a contest with status "upcoming"
        contest_id = "sprint-upcoming-test"
        save_contest(contest_id, {
            "id": contest_id,
            "title": "Upcoming Sprint",
            "description": "Not active yet",
            "status": "upcoming",
            "start_time": int(time.time()) + 3600 * 3,
            "problems": ["leap-year"]
        })
        
        # Log in user
        user_id = 'test-competitor-upcoming'
        save_user(user_id, {
            "name": "Competitor Upcoming",
            "email": "competitor2@jmi.ac.in",
            "onboarded": True,
            "registered_contests": [contest_id]
        })
        with self.app.session_transaction() as sess:
            sess['uid'] = user_id
            
        # Try entering the live dashboard
        response = self.app.get(f'/contests/live/{contest_id}')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/contests?contest=upcoming', response.location)
        
        # Try entering the coding workspace
        response = self.app.get(f'/contests/live/{contest_id}/problem/leap-year')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/contests?contest=upcoming', response.location)
        
        # Clean up
        from services.db_service import _read_local_db, _write_local_db
        local_data = _read_local_db()
        if "contests" in local_data and contest_id in local_data["contests"]:
            del local_data["contests"][contest_id]
            _write_local_db(local_data)

    def test_live_contest_expiration(self):
        from services.db_service import save_user, save_contest, get_contest
        import time
        contest_id = "test-expired-contest"
        
        # Save a contest set to live that started 3 hours ago (duration is 120 mins)
        save_contest(contest_id, {
            "id": contest_id,
            "title": "Expired Contest",
            "description": "Already over",
            "status": "live",
            "start_time": int(time.time()) - (3 * 3600),
            "duration_minutes": 120,
            "problems": ["leap-year"]
        })
        
        user_id = 'test-competitor-upcoming'
        save_user(user_id, {
            "name": "Competitor Upcoming",
            "email": "competitor2@jmi.ac.in",
            "onboarded": True,
            "registered_contests": [contest_id]
        })
        with self.app.session_transaction() as sess:
            sess['uid'] = user_id
            
        # Try entering the live dashboard - it should detect it is expired (past) and redirect to contests index
        response = self.app.get(f'/contests/live/{contest_id}')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/contests?contest=finished', response.location)
        
        # Verify status in database has been dynamically updated to past
        updated = get_contest(contest_id)
        self.assertEqual(updated.get("status"), "past")

    def test_past_contest_detail_page(self):
        from services.db_service import save_contest
        contest_id = "test-past-detail-contest"
        save_contest(contest_id, {
            "id": contest_id,
            "title": "A Great Past Contest",
            "description": "My past contest description",
            "status": "past",
            "problems": ["leap-year"],
            "linked_week": "1"
        })
        
        response = self.app.get(f'/contests/past/{contest_id}')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"A Great Past Contest", response.data)
        self.assertIn(b"DP Handbook", response.data)
        self.assertIn(b"Leaderboard", response.data)

if __name__ == '__main__':
    unittest.main()
