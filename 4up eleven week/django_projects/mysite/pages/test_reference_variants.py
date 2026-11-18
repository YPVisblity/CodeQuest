"""一題多組測資：reference.0.py、reference.1.py ...，批改時用「學生 id % 組數」選一組。"""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.contrib.auth.models import User
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings

from pages import views
from pages.level_loader import get_levels_by_id

PILOT_TOPIC = "chapter-1-level-1-1"


class VariantSelectionTests(SimpleTestCase):
    def test_every_topic_has_a_compiled_reference_for_each_test_set(self):
        # 改了 reference.N.py 卻忘了跑 build_references.py，或少編一組時，這裡會先發現
        references = Path(__file__).resolve().parent.parent / "references"
        missing = []
        for level in get_levels_by_id().values():
            for topic in level["topics"]:
                self.assertEqual(len(topic["test_variants"]), 2, topic["id"])
                for index in range(len(topic["test_variants"])):
                    if not (references / f"{topic['id']}.{index}.pkl").exists():
                        missing.append(f"{topic['id']}.{index}.pkl")
        self.assertEqual(missing, [])

    def test_test_code_follows_student_id(self):
        even = views._test_code_for_level(PILOT_TOPIC, 8)
        odd = views._test_code_for_level(PILOT_TOPIC, 7)

        self.assertIn("value(26, 6)", even)
        self.assertNotIn("value(26, 6)", odd)
        self.assertEqual(views._test_code_for_level(PILOT_TOPIC, 10), even)

    def test_reference_file_follows_student_id(self):
        with TemporaryDirectory() as folder:
            references = Path(folder) / "references"
            references.mkdir()
            (references / f"{PILOT_TOPIC}.pkl").write_bytes(b"old single reference")
            (references / f"{PILOT_TOPIC}.0.pkl").write_bytes(b"group 0")

            with override_settings(BASE_DIR=Path(folder)):
                even = views._find_reference_file(PILOT_TOPIC, 8)
                odd = views._find_reference_file(PILOT_TOPIC, 7)

        self.assertEqual(even, (references / f"{PILOT_TOPIC}.0.pkl", f"{PILOT_TOPIC}.0"))
        # 第 1 組的參考檔還沒編出來時回報找不到，不退回舊的單一參考檔
        self.assertEqual(odd, (None, f"{PILOT_TOPIC}.1"))


class SubmitUsesVariantTests(TestCase):
    def test_each_student_is_graded_with_their_own_test_set(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        result = {"passed": False, "steps": 1, "messages": "", "feedback": []}
        seen = {}

        with override_settings(BASE_DIR=Path(folder.name)), \
             patch.object(views, "evaluate_student_file", return_value=result) as evaluate:
            for name in ("first", "second"):
                user = User.objects.create_user(name)
                self.client.force_login(user)
                self.client.post("/submit-solution/", {"level": PILOT_TOPIC, "notebook": "{}"})
                seen[user.pk % 2] = evaluate.call_args.args[2]
                self.assertEqual(evaluate.call_args.kwargs["std_id3n"], user.pk)

        self.assertIn("value(26, 6)", seen[0])
        self.assertNotIn("value(26, 6)", seen[1])

    def test_test_variants_are_not_sent_to_the_browser(self):
        response = self.client.get("/")

        for level in response.context["levels_data"].values():
            for topic in level["topics"]:
                self.assertNotIn("test_variants", topic)
                self.assertNotIn("text_variants", topic)
        self.assertNotContains(response, "value(26, 6)")

    def test_each_student_sees_their_own_groups_question(self):
        seen = {}
        for name in ("first", "second"):     # 連續建立的兩個帳號，編號一個是偶數、一個是奇數
            user = User.objects.create_user(name)
            self.client.force_login(user)
            levels = self.client.get("/").context["levels_data"]
            apple = levels["chapter-1-level-1"]["topics"][0]
            bst = levels["chapter-2-bonus-1"]["topics"][0]
            seen[user.pk % 2] = (apple["description"], bst["example_code"], bst["starter_code"])

        self.assertIn("value(26,6)", seen[0][0])
        self.assertIn("value(26,7)", seen[1][0])
        # 二元搜尋樹兩組的說明相同，範例程式和自我檢查各自不同
        self.assertIn("[8, 3, 10, 1, 6, 14]", seen[0][1])
        self.assertIn("[20, 9, 31, 4, 15, 40]", seen[1][1])
        self.assertIn("search(bst_root, 15)", seen[1][2])

    def test_ai_assistant_sees_the_students_own_question(self):
        user = User.objects.create_user("asker")
        self.client.force_login(user)
        reply = SimpleNamespace(content=[SimpleNamespace(type="text", text="提示")])

        with patch("pages.views.client.messages.create", return_value=reply) as create:
            self.client.post("/ai-chat/", data={"message": "怎麼開始？", "level_id": "chapter-1-level-1",
                                                "topic_id": PILOT_TOPIC}, content_type="application/json")

        prompt = create.call_args.kwargs["system"]
        self.assertIn("value(26,6)" if user.pk % 2 == 0 else "value(26,7)", prompt)
        self.assertNotIn("value(26,7)" if user.pk % 2 == 0 else "value(26,6)", prompt)


class TeacherRegradeUsesOwnerIdTests(SimpleTestCase):
    """教師重新批改時，要用「交這份檔案的學生」的編號選測資，不是教師自己的編號。"""

    def setUp(self):
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / "987" / "chapter-1-level-1-1_answer.ipynb"
        self.path.parent.mkdir()
        self.path.write_text("{}", encoding="utf-8")
        self.teacher = SimpleNamespace(id=123, is_authenticated=True, is_staff=True)

    def test_list_regrade_uses_file_owner_id(self):
        request = RequestFactory().post("/teacher/files/987/answer.ipynb/review/")
        request.user = self.teacher
        with patch.object(views, "_safe_student_file", return_value=self.path), \
             patch.object(views, "_test_code_for_level", return_value="tests"), \
             patch.object(views, "evaluate_student_file", return_value={"passed": True}) as evaluate:
            response = views.teacher_review_one_file(request, "987/answer.ipynb")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(evaluate.call_args.kwargs["std_id3n"], 987)

    def test_edit_page_regrade_uses_file_owner_id(self):
        request = RequestFactory().post("/teacher/files/987/answer.ipynb/")
        request.user = self.teacher
        with patch.object(views, "_safe_student_file", return_value=self.path), \
             patch.object(views, "_test_code_for_level", return_value="tests"), \
             patch.object(views, "render", return_value=HttpResponse()), \
             patch.object(views, "evaluate_student_file", return_value={"passed": True}) as evaluate:
            response = views.teacher_file_edit(request, "987/answer.ipynb")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(evaluate.call_args.kwargs["std_id3n"], 987)

    def test_group_assignment_regrade_uses_student_not_uploader(self):
        submission = SimpleNamespace(
            student_id=987, uploaded_by_id=123, assignment_id=1,
            notebook=SimpleNamespace(path=str(self.path)),
            assignment=SimpleNamespace(test_code="tests", compiled_reference=SimpleNamespace(path="reference.pkl")),
            save=Mock(),
        )
        with patch.object(views, "evaluate_student_file", return_value={"passed": True}) as evaluate:
            views.grade_submission(submission)
        self.assertEqual(evaluate.call_args.kwargs["std_id3n"], 987)
        self.assertTrue(submission.result["passed"])
