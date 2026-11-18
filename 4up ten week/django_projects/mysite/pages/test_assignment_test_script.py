"""群組作業：只上傳 test.py（由 test.py 判分）、整批上傳、全部批改、下載結果。"""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import nbformat
from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import AssignmentSubmission, GroupAssignment
from .assignment_script import SOURCE_NAME_KEY

HELLO_TEST = """import subprocess, sys

# %% 執行學生程式
run = subprocess.run([sys.executable, CQ_STUDENT_PY], capture_output=True, text=True, timeout=60)
print("學生輸出：", run.stdout.strip())

# %% 評分
ok = "Hello" in run.stdout
CQ_RESULTS.append({"name": "印出 Hello", "passed": ok, "score": 10 if ok else 0, "full": 10,
                   "message": f"學號 {CQ_STUDENT_ID}"})
"""


class TestScriptAssignmentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.teacher = User.objects.create_user("script-teacher", is_staff=True)
        cls.alice = User.objects.create_user("CBF114001")
        cls.bob = User.objects.create_user("cbf114002")
        cls.outsider = User.objects.create_user("CBF114099")
        cls.group = Group.objects.create(name="Script class")
        cls.group.user_set.add(cls.alice, cls.bob)

    def setUp(self):
        self.folder = TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.folder.cleanup)
        # 共用快取資料夾依 BASE_DIR 決定；欄位的儲存位置在載入 models 時就固定了，要另外改
        settings_override = override_settings(BASE_DIR=Path(self.folder.name))
        settings_override.enable()
        self.addCleanup(settings_override.disable)
        for model, fields in [(GroupAssignment, ["prompt_file", "reference_file", "compiled_reference"]),
                              (AssignmentSubmission, ["notebook"])]:
            for name in fields:
                storage = model._meta.get_field(name).storage
                location = patch.object(storage, "_location", str(Path(self.folder.name) / "assignment_uploads"))
                location.start()
                self.addCleanup(location.stop)
                storage.__dict__.pop("location", None)
                storage.__dict__.pop("base_location", None)
                self.addCleanup(lambda s=storage: (s.__dict__.pop("location", None), s.__dict__.pop("base_location", None)))
        self.client.force_login(self.teacher)
        self.list_url = reverse("group_assignments", args=[self.group.pk])

    def create_assignment(self, test_code=HELLO_TEST):
        response = self.client.post(self.list_url, {
            "title": "Hello 作業", "description": "印出 Hello",
            "test_file": SimpleUploadedFile("test.py", test_code.encode("utf-8")),
        })
        self.assertEqual(response.status_code, 302, getattr(response, "context", None) and response.context["form"].errors)
        return GroupAssignment.objects.get()

    def detail_url(self, assignment):
        return reverse("group_assignment_detail", args=[assignment.pk])

    def batch_upload(self, assignment, files):
        return self.client.post(self.detail_url(assignment), {
            "action": "batch_upload",
            "files": [SimpleUploadedFile(name, content.encode("utf-8")) for name, content in files.items()],
        }, follow=True)

    def test_assignment_can_be_created_with_only_a_test_script(self):
        assignment = self.create_assignment()

        self.assertEqual(assignment.test_code, HELLO_TEST)
        self.assertFalse(assignment.reference_file)
        self.assertFalse(assignment.compiled_reference)
        response = self.client.get(reverse("assignment_download", args=[assignment.pk, "test"]))
        self.assertEqual(response.content.decode("utf-8"), HELLO_TEST)

    def test_batch_upload_matches_files_to_members_without_grading(self):
        assignment = self.create_assignment()

        with patch("pages.views.run_test_script") as run:
            response = self.batch_upload(assignment, {
                "CBF114001.py": "print('Hello')\n",
                "CBF114002_final.py": "print('Bye')\n",     # 帳號是小寫的 cbf114002，檔名後面還有別的字
                "CBF114099.py": "print('Hello')\n",         # 不是這個群組的成員
                "notes.txt": "x",
            })

        run.assert_not_called()
        submissions = {s.student.username: s for s in AssignmentSubmission.objects.select_related("student")}
        self.assertEqual(set(submissions), {"CBF114001", "cbf114002"})
        self.assertTrue(all(s.result["pending"] for s in submissions.values()))
        stored = nbformat.read(submissions["CBF114001"].notebook.path, as_version=4)
        self.assertEqual(stored.cells[0].source, "print('Hello')")
        self.assertEqual(stored.metadata[SOURCE_NAME_KEY], "CBF114001.py")
        self.assertContains(response, "已儲存 2 份作業")
        self.assertContains(response, "CBF114099.py")
        self.assertContains(response, "notes.txt")
        self.assertContains(response, "尚未批改")

    def test_test_script_grades_each_student_and_results_can_be_downloaded(self):
        assignment = self.create_assignment()
        self.batch_upload(assignment, {"CBF114001.py": "print('Hello')\n", "CBF114002.py": "print('Bye')\n"})
        by_name = {s.student.username: s for s in AssignmentSubmission.objects.select_related("student")}

        good = self.client.post(reverse("assignment_submission_grade", args=[by_name["CBF114001"].pk])).json()
        bad = self.client.post(reverse("assignment_submission_grade", args=[by_name["cbf114002"].pk])).json()

        self.assertEqual((good["passed"], good["score"], good["full"]), (True, 10, 10))
        self.assertEqual((bad["passed"], bad["score"], bad["full"]), (False, 0, 10))
        graded = AssignmentSubmission.objects.get(pk=by_name["cbf114002"].pk).result
        self.assertEqual(graded["feedback"][0]["message"], "學號 CBF114002")   # 學號取自上傳的檔名
        self.assertIn("學生輸出： Bye", graded["log"])
        self.assertNotIn("pending", graded)

        page = self.client.get(self.detail_url(assignment))
        self.assertContains(page, 'data-grade-url="', count=2)
        self.assertContains(page, "10 / 10")

        report = self.client.get(reverse("assignment_results", args=[assignment.pk]))
        text = report.content.decode("utf-8-sig")
        self.assertIn("已繳交 2 / 2 人", text)
        self.assertIn("CBF114001\t通過\t10 / 10", text)
        self.assertIn("cbf114002\t未通過\t0 / 10", text)
        self.assertIn("[✘] 印出 Hello（0 / 10）", text)
        self.assertNotIn("學生輸出", text)
        detailed = self.client.get(reverse("assignment_results", args=[assignment.pk]) + "?detail=1")
        self.assertIn("學生輸出： Bye", detailed.content.decode("utf-8-sig"))

    def test_students_cannot_grade_or_download_results(self):
        assignment = self.create_assignment()
        self.batch_upload(assignment, {"CBF114001.py": "print('Hello')\n"})
        submission = AssignmentSubmission.objects.get()
        self.client.force_login(self.alice)

        with patch("pages.views.run_test_script") as run:
            self.assertEqual(self.client.post(reverse("assignment_submission_grade", args=[submission.pk])).status_code, 403)
            self.assertEqual(self.client.get(reverse("assignment_results", args=[assignment.pk])).status_code, 403)
            self.assertEqual(self.client.get(reverse("assignment_download", args=[assignment.pk, "test"])).status_code, 403)
            response = self.client.post(self.detail_url(assignment), {
                "action": "batch_upload", "files": [SimpleUploadedFile("CBF114001.py", b"print(1)")]})
            self.assertEqual(response.status_code, 403)
        run.assert_not_called()
        self.assertNotContains(self.client.get(self.detail_url(assignment)), 'id="gradeAllButton"')
