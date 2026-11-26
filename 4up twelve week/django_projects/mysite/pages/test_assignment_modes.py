"""群組作業的三種批改方式：一般、學號後三碼（每個後三碼一份參考檔）、單雙數 A/B 卷。"""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import dill
import nbformat
from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .models import AssignmentSubmission, GroupAssignment
from .views import grade_submission

PASSED = {"passed": True, "steps": 1, "messages": "", "feedback": []}
SNO_REFERENCE = ('import pybryt\nstudent_id = "student_id"\nsno = int(student_id[-3:])\n'
                 'def f(x, y):\n    return x * y + sno\n'
                 'pybryt.Value(f(3, 4), name="f(3, 4)", failure_message=f"f(3, 4) 應回傳 {3 * 4 + sno}")')


def notebook_upload(code, name="reference.ipynb"):
    nb = nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell(code)])
    return SimpleUploadedFile(name, nbformat.writes(nb).encode())


class AssignmentModeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.teacher = User.objects.create_user("mode-teacher", is_staff=True)
        cls.even = User.objects.create_user("CBF114002")
        cls.odd = User.objects.create_user("CBF114007")
        cls.outside = User.objects.create_user("CBF114045")
        cls.group = Group.objects.create(name="Mode class")
        cls.group.user_set.add(cls.even, cls.odd, cls.outside)

    def setUp(self):
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        # 作業檔案的 storage 在 model 載入時就建好了，要改實際的 instance
        for model, fields in [(GroupAssignment, ["prompt_file", "reference_file", "compiled_reference",
                                                 "reference_file_b", "compiled_reference_b"]),
                              (AssignmentSubmission, ["notebook"])]:
            for name in fields:
                storage = model._meta.get_field(name).storage
                location = patch.object(storage, "_location", self.folder.name)
                location.start()
                self.addCleanup(location.stop)
                storage.__dict__.pop("location", None)
                storage.__dict__.pop("base_location", None)
                self.addCleanup(lambda s=storage: (s.__dict__.pop("location", None), s.__dict__.pop("base_location", None)))
        self.client.force_login(self.teacher)
        self.list_url = reverse("group_assignments", args=[self.group.pk])

    def create(self, **data):
        response = self.client.post(self.list_url, {"title": "作業", "description": "題目", **data})
        return response, GroupAssignment.objects.first()

    def submit(self, assignment, student):
        return AssignmentSubmission.objects.create(
            assignment=assignment, student=student, uploaded_by=self.teacher,
            notebook=SimpleUploadedFile("submission.ipynb", nbformat.writes(nbformat.v4.new_notebook()).encode()),
        )

    def compiled(self, label):
        import pybryt
        return dill.dumps(pybryt.ReferenceImplementation(label, [pybryt.Value(label)]))

    # ---- 學號後三碼 ----
    def test_sno_assignment_precompiles_range_and_each_student_uses_own_reference(self):
        response, assignment = self.create(mode="sno", sno_range="1-3", reference_file=notebook_upload(SNO_REFERENCE))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(assignment.mode, "sno")
        folder = assignment.sno_reference_dir()
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["001.pkl", "002.pkl", "003.pkl"])
        self.assertFalse(assignment.compiled_reference)

        with patch("pages.views.evaluate_student_file", return_value=dict(PASSED)) as evaluate:
            submission = self.submit(assignment, self.even)
            grade_submission(submission)
            self.assertEqual(Path(evaluate.call_args.kwargs["reference_path"]), folder / "002.pkl")
            self.assertEqual(evaluate.call_args.kwargs["std_id3n"], 2)
            self.assertIn("學號後三碼 002", submission.result["messages"])

            # 範圍外（045）：第一次批改時才編
            grade_submission(self.submit(assignment, self.outside))
            self.assertEqual(Path(evaluate.call_args.kwargs["reference_path"]), folder / "045.pkl")
        self.assertTrue((folder / "045.pkl").exists())

    def test_sno_reference_must_contain_placeholder(self):
        response, assignment = self.create(mode="sno", reference_file=notebook_upload("import pybryt\npybryt.Value(1)"))
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(assignment)
        self.assertContains(response, "student_id = &quot;student_id&quot;")

    def test_sno_test_py_only_needs_placeholder_or_id3n(self):
        response, assignment = self.create(mode="sno", test_file=SimpleUploadedFile("test.py", b"CQ_RESULTS.append({})"))
        self.assertIsNone(assignment)
        response, assignment = self.create(
            mode="sno", test_file=SimpleUploadedFile("test.py", b"x = CQ_STUDENT_ID3N\nCQ_RESULTS.append({})"))
        self.assertEqual(assignment.mode, "sno")

    def test_sno_test_py_placeholder_is_replaced_per_student(self):
        _, assignment = self.create(mode="sno", test_file=SimpleUploadedFile(
            "test.py", b'student_id = "student_id"\nCQ_RESULTS.append({"name": student_id, "passed": True})'))
        with patch("pages.views.run_test_script", return_value=dict(PASSED)) as run:
            grade_submission(self.submit(assignment, self.odd))
        self.assertIn('student_id = "007"', run.call_args.args[1])

    # ---- 單雙數 A/B 卷 ----
    def test_ab_assignment_uses_b_for_odd_and_a_for_even(self):
        with patch("pages.views.compile_notebook_reference", side_effect=[self.compiled("A"), self.compiled("B")]):
            response, assignment = self.create(mode="ab", reference_file=notebook_upload("A"),
                                               reference_file_b=notebook_upload("B"),
                                               test_file=SimpleUploadedFile("a.py", b"a = 1"),
                                               test_file_b=SimpleUploadedFile("b.py", b"b = 1"))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(assignment.compiled_reference and assignment.compiled_reference_b)

        with patch("pages.views.evaluate_student_file", return_value=dict(PASSED)) as evaluate:
            odd = self.submit(assignment, self.odd)
            grade_submission(odd)
            self.assertEqual(evaluate.call_args.kwargs["reference_path"], assignment.compiled_reference_b.path)
            self.assertEqual(evaluate.call_args.kwargs["test_code"], "b = 1")
            self.assertIn("B 卷", odd.result["messages"])

            grade_submission(self.submit(assignment, self.even))
            self.assertEqual(evaluate.call_args.kwargs["reference_path"], assignment.compiled_reference.path)
            self.assertEqual(evaluate.call_args.kwargs["test_code"], "a = 1")

        results = self.client.get(reverse("assignment_results", args=[assignment.pk])).content.decode("utf-8-sig")
        self.assertIn("批改依據", results)
        self.assertIn("B 卷（學號後三碼單數）", results)
        download = self.client.get(reverse("assignment_download", args=[assignment.pk, "test_b"]))
        self.assertEqual(download.content, b"b = 1")

    def test_ab_test_py_only(self):
        _, assignment = self.create(mode="ab", test_file=SimpleUploadedFile("a.py", b"a = 1"),
                                    test_file_b=SimpleUploadedFile("b.py", b"b = 1"))
        with patch("pages.views.run_test_script", return_value=dict(PASSED)) as run:
            grade_submission(self.submit(assignment, self.odd))
        self.assertEqual(run.call_args.args[1], "b = 1")

    def test_ab_requires_both_papers(self):
        with patch("pages.views.compile_notebook_reference", return_value=self.compiled("A")):
            response, assignment = self.create(mode="ab", reference_file=notebook_upload("A"))
        self.assertIsNone(assignment)
        self.assertContains(response, "A/B 卷要同時上傳 A 卷和 B 卷的參考答案")
        response, assignment = self.create(mode="ab", test_file=SimpleUploadedFile("a.py", b"a = 1"))
        self.assertIsNone(assignment)

    # ---- 一般 ----
    def test_single_mode_ignores_b_files(self):
        with patch("pages.views.compile_notebook_reference", return_value=self.compiled("A")) as compile_reference:
            _, assignment = self.create(reference_file=notebook_upload("A"), reference_file_b=notebook_upload("B"),
                                        test_file_b=SimpleUploadedFile("b.py", b"b = 1"))
        self.assertEqual(assignment.mode, "single")
        self.assertEqual(compile_reference.call_count, 1)
        self.assertFalse(assignment.reference_file_b)
        self.assertEqual(assignment.test_code_b, "")
