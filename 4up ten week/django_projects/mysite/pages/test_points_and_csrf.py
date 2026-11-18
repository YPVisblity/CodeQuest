import json
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.utils import timezone

from pages import views
from pages.models import AiChatUsage, LevelUnlock, ShopItem, UserItem, UserProfile


def make_student(points):
    user = User.objects.create_user(username="student", password="test-pass")
    UserProfile.objects.create(user=user, points=points)
    return user


def points_of(user):
    return UserProfile.objects.get(user=user).points


class ShopPurchaseTests(TestCase):
    def setUp(self):
        self.item = ShopItem.objects.create(name="貓", category="pet", price=30, is_active=True)
        self.url = f"/shop/items/{self.item.pk}/buy/"

    def test_purchase_deducts_points_once(self):
        user = make_student(50)
        self.client.force_login(user)

        first = self.client.post(self.url)
        second = self.client.post(self.url)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["points"], 20)
        self.assertEqual(second.status_code, 400)
        self.assertEqual(points_of(user), 20)
        self.assertEqual(UserItem.objects.filter(user=user, item=self.item).count(), 1)

    def test_purchase_without_enough_points_changes_nothing(self):
        user = make_student(29)
        self.client.force_login(user)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(points_of(user), 29)
        self.assertFalse(UserItem.objects.filter(user=user).exists())


class UnlockLevelTests(TestCase):
    levels = {"chapter-2-level-3": {"id": "chapter-2-level-3", "unlock_rule": {"cost": 5}}}
    url = "/levels/chapter-2-level-3/unlock/"

    def test_unlock_deducts_points_once(self):
        user = make_student(8)
        self.client.force_login(user)

        with patch.object(views, "get_levels_by_id", return_value=self.levels):
            first = self.client.post(self.url)
            second = self.client.post(self.url)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["points"], 3)
        self.assertEqual(second.status_code, 400)
        self.assertEqual(points_of(user), 3)
        self.assertEqual(LevelUnlock.objects.filter(user=user).count(), 1)

class AiChatChargingTests(TestCase):
    def ask(self, reply="答案"):
        response = SimpleNamespace(content=[SimpleNamespace(type="text", text=reply)])
        with patch("pages.views.client.messages.create", return_value=response):
            return self.client.post(
                "/ai-chat/", data=json.dumps({"message": "for 迴圈怎麼寫"}), content_type="application/json",
            )

    def usage_count(self, user):
        return AiChatUsage.objects.get(user=user, date=timezone.localdate()).count

    def test_free_uses_then_points_then_refused(self):
        user = make_student(views.AI_CHAT_POINT_COST)
        self.client.force_login(user)

        for remaining in (2, 1, 0):
            self.assertEqual(self.ask().json()["remaining_free_uses"], remaining)
        self.assertEqual(points_of(user), views.AI_CHAT_POINT_COST)

        paid = self.ask()
        self.assertEqual(paid.status_code, 200)
        self.assertEqual(paid.json()["points"], 0)

        refused = self.ask()
        self.assertEqual(refused.status_code, 402)
        self.assertEqual(points_of(user), 0)
        self.assertEqual(self.usage_count(user), views.AI_CHAT_FREE_DAILY_LIMIT + 1)

    def test_empty_reply_gives_back_the_points(self):
        user = make_student(views.AI_CHAT_POINT_COST)
        AiChatUsage.objects.create(user=user, date=timezone.localdate(), count=views.AI_CHAT_FREE_DAILY_LIMIT)
        self.client.force_login(user)

        response = self.ask(reply="")

        self.assertEqual(response.status_code, 502)
        self.assertEqual(points_of(user), views.AI_CHAT_POINT_COST)
        self.assertEqual(self.usage_count(user), views.AI_CHAT_FREE_DAILY_LIMIT)


class CsrfTests(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.client.force_login(make_student(0))

    def test_submit_solution_requires_csrf_token(self):
        response = self.client.post("/submit-solution/", {"level": "chapter-1-level-1-1", "notebook": "{}"})
        self.assertEqual(response.status_code, 403)

    def test_create_post_requires_csrf_token(self):
        response = self.client.post(
            "/api/posts/create/", data=json.dumps({"level_id": "x", "content": "hi"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

class HomeLevelDataTests(TestCase):
    def test_test_code_is_not_sent_to_the_browser(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        levels = response.context["levels_data"]
        self.assertTrue(any(level["topics"] for level in levels.values()))
        for level in levels.values():
            self.assertNotIn("test_code", level)
            for topic in level["topics"]:
                self.assertNotIn("test_code", topic)
        self.assertNotContains(response, "_id_observations")
        self.assertContains(response, 'id="levels-data"')


class SubmitSolutionTests(TestCase):
    level = "chapter-1-level-1-1"

    def setUp(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from django.test import override_settings

        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base_dir = Path(folder.name)
        override = override_settings(BASE_DIR=self.base_dir)
        override.enable()
        self.addCleanup(override.disable)
        self.user = make_student(0)
        self.client.force_login(self.user)

    def submit(self, evaluate, **extra):
        with patch.object(views, "evaluate_student_file", **evaluate):
            return self.client.post("/submit-solution/", {"level": self.level, "notebook": "{}", **extra})

    def submission(self):
        from pages.models import Submission
        return Submission.objects.get(user=self.user)

    def test_filename_uses_login_name_not_posted_player(self):
        result = {"passed": True, "steps": 1, "messages": "", "feedback": []}
        response = self.submit({"return_value": result}, player="someone-else")

        self.assertEqual(response.status_code, 200)
        filename = response.json()["filename"]
        self.assertIn("_student_", filename)
        self.assertNotIn("someone-else", filename)
        self.assertTrue((self.base_dir / "submissions_dir" / str(self.user.pk) / filename).exists())

    def test_grading_error_is_recorded_without_leaking_details(self):
        with self.assertLogs("pages.views", level="ERROR"):
            response = self.submit({"side_effect": RuntimeError(r"C:\secret\path broke")})

        self.assertEqual(response.status_code, 500)
        self.assertNotIn("secret", response.json()["message"])
        self.assertIsNone(self.submission().passed)
        self.assertEqual(self.submission().filename, f"{self.user.pk}/{response.json()['filename']}")

class TeacherReviewTests(TestCase):
    def setUp(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from django.test import override_settings

        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        override = override_settings(BASE_DIR=Path(folder.name))
        override.enable()
        self.addCleanup(override.disable)
        self.legacy = Path(folder.name) / "submissions_dir" / "chapter-1-level-1-1_old.ipynb"
        self.legacy.parent.mkdir()
        self.legacy.write_text("{}", encoding="utf-8")
        self.client.force_login(User.objects.create_user("teacher", is_staff=True))
        self.url = "/teacher/files/chapter-1-level-1-1_old.ipynb/review/"

    def test_get_does_not_run_the_review(self):
        with patch.object(views, "evaluate_student_file") as evaluate:
            response = self.client.get(self.url)

        self.assertEqual(response.status_code, 405)
        evaluate.assert_not_called()
