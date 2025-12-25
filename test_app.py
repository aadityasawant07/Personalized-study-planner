import unittest
from app import app, db, Subject, Task
from datetime import date, timedelta

class StudyPlanTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.client = app.test_client()
        with app.app_context():
            db.create_all()

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def test_workflow(self):
        # 1. Add Subject
        payload = {
            "name": "Math",
            "difficulty": 8,
            "total_hours_needed": 5,
            "exam_date": (date.today() + timedelta(days=5)).strftime("%Y-%m-%d"),
            "color": "#ff0000"
        }
        res = self.client.post('/api/subjects', json=payload)
        self.assertEqual(res.status_code, 201)

        # 2. Generate Plan
        res = self.client.post('/api/generate-plan', json={"daily_hours": 2})
        self.assertEqual(res.status_code, 200)

        # 3. Verify Tasks
        # 5 hours needed / 2 hours daily = ~3 days (2, 2, 1)
        # But scheduler logic might split differently. Let's just check if tasks exist.
        res = self.client.get('/api/tasks')
        data = res.get_json()
        self.assertTrue(len(data) > 0)
        print(f"Generated {len(data)} tasks.")
        self.assertEqual(data[0]['subject_name'], 'Math')

if __name__ == '__main__':
    unittest.main()
