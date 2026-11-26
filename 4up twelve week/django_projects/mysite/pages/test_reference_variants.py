"""依學號後三碼區分學生的測資：
- 學號後三碼模式：reference.id.py 裡的 student_id = "student_id" 換成每個學號後三碼，各編一份 references/<題目>/<後三碼>.pkl；
- 單雙數 A/B 卷：reference.0.py、reference.1.py，批改時用「學號後三碼 % 組數」選一份。"""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

import nbformat
from django.contrib.auth.models import User
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings

from pages import views
from pages.assignment_script import student_id3n
from pages.level_loader import get_levels_by_id, split_reference
from pages.sno_reference import (apply_student_id, compile_for_id, compile_ids_in_subprocess, has_placeholder,
                                 id3n_label, parse_id_range)

VARIANT_TOPIC = "chapter-1-level-1-3"    # A/B 卷：第 0 組「45.6 元 3 份 3 人分」，第 1 組「72.4 元 2 份 4 人分」
SNO_TOPICS = ("chapter-1-level-1-1", "chapter-1-level-1-2")   # 學號後三碼模式（有 reference.id.py）
SNO_TOPIC = SNO_TOPICS[0]
REFERENCES = Path(__file__).resolve().parent.parent / "references"


class StudentId3nTests(SimpleTestCase):
    def test_last_three_digits_of_student_id(self):
        self.assertEqual(student_id3n("CBF114023", 99), 23)
        self.assertEqual(student_id3n("CBF114007", 99), 7)
        self.assertEqual(student_id3n("CAA112999", 99), 999)
        self.assertEqual(student_id3n("6789", 99), 789)

    def test_accounts_that_are_not_student_ids_fall_back(self):
        self.assertEqual(student_id3n("kiotime", 51), 51)
        self.assertEqual(student_id3n("", 5), 5)

    def test_user_helper_uses_username_or_account_number_mod_1000(self):
        self.assertEqual(views._student_id3n(SimpleNamespace(username="CBF114061", pk=52)), 61)
        self.assertEqual(views._student_id3n(SimpleNamespace(username="kiotime", pk=51)), 51)
        self.assertEqual(views._student_id3n(SimpleNamespace(username="teacher", pk=1234)), 234)


class PlaceholderTests(SimpleTestCase):
    def test_placeholder_becomes_three_digit_id(self):
        self.assertEqual(apply_student_id('student_id = "student_id"\nsno = int(student_id[-3:])', 23),
                         'student_id = "023"\nsno = int(student_id[-3:])')
        self.assertEqual(apply_student_id("student_id='student_id'", 7), 'student_id = "007"')
        self.assertTrue(has_placeholder('  student_id  =  "student_id"'))
        self.assertFalse(has_placeholder('student_id = "CBF114023"'))
        self.assertEqual(id3n_label(5), "005")

    def test_parse_id_range(self):
        self.assertEqual(len(parse_id_range("1-60")), 60)
        self.assertEqual(parse_id_range("1-3, 7"), [1, 2, 3, 7])
        self.assertEqual(parse_id_range("1～3，5"), [1, 2, 3, 5])
        for bad in ("60-1", "abc", "1000", "1-2-3"):
            with self.assertRaises(ValueError, msg=bad):
                parse_id_range(bad)

    def test_compile_for_id_uses_that_students_number(self):
        nb = nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell(
            'import pybryt\nstudent_id = "student_id"\nsno = int(student_id[-3:])\n'
            'pybryt.Value(3 * 4 + sno, name="f", failure_message=f"應回傳 {3 * 4 + sno}")'
        )])
        reference = compile_for_id(nb, 7, "demo")
        self.assertEqual(reference.annotations[0].failure_message, "應回傳 19")   # 3*4+7

    def test_subprocess_compile_writes_one_file_per_id(self):
        with TemporaryDirectory() as folder:
            source = Path(folder) / "reference.id.py"
            source.write_text('import pybryt\nstudent_id = "student_id"\npybryt.Value(int(student_id), name="id")\n',
                              encoding="utf-8")
            compile_ids_in_subprocess(source, Path(folder) / "out", [1, 2, 45], "demo", cwd=folder)
            self.assertEqual(sorted(p.name for p in (Path(folder) / "out").iterdir()), ["001.pkl", "002.pkl", "045.pkl"])

    def test_split_reference(self):
        solution, tests = split_reference("import pybryt\n# %%\ndef f():\n    pass\n# %% tests\nr = f()\n")
        self.assertIn("def f():", solution)
        self.assertEqual(tests, "r = f()\n")


class VariantSelectionTests(SimpleTestCase):
    def test_every_topic_has_its_compiled_references(self):
        # 改了 reference.N.py / reference.id.py 卻忘了跑 build_references.py 時，這裡會先發現
        missing = []
        for level in get_levels_by_id().values():
            for topic in level["topics"]:
                self.assertEqual(len(topic["test_variants"]), 2, topic["id"])
                for index in range(len(topic["test_variants"])):
                    if not (REFERENCES / f"{topic['id']}.{index}.pkl").exists():
                        missing.append(f"{topic['id']}.{index}.pkl")
                if topic["sno_reference"]:
                    missing += [f"{topic['id']}/{id3n_label(i)}.pkl" for i in parse_id_range("1-60")
                                if not (REFERENCES / topic["id"] / f"{id3n_label(i)}.pkl").exists()]
        self.assertEqual(missing, [])
        self.assertEqual(sorted(t["id"] for l in get_levels_by_id().values() for t in l["topics"] if t["sno_reference"]),
                         sorted(SNO_TOPICS))

    def test_test_code_follows_last_three_digits(self):
        even = views._test_code_for_level(VARIANT_TOPIC, 8)
        odd = views._test_code_for_level(VARIANT_TOPIC, 7)

        self.assertIn("45.6 元 3 份 3 人分", even)
        self.assertIn("72.4 元 2 份 4 人分", odd)
        self.assertEqual(views._test_code_for_level(VARIANT_TOPIC, 10), even)

    def test_reference_file_follows_last_three_digits(self):
        with TemporaryDirectory() as folder:
            references = Path(folder) / "references"
            references.mkdir()
            (references / f"{VARIANT_TOPIC}.pkl").write_bytes(b"old single reference")
            (references / f"{VARIANT_TOPIC}.0.pkl").write_bytes(b"group 0")

            with override_settings(BASE_DIR=Path(folder)):
                even = views._find_reference_file(VARIANT_TOPIC, 8)
                odd = views._find_reference_file(VARIANT_TOPIC, 7)

        self.assertEqual(even, (references / f"{VARIANT_TOPIC}.0.pkl", f"{VARIANT_TOPIC}.0"))
        # 第 1 組的參考檔還沒編出來時回報找不到，不退回舊的單一參考檔
        self.assertEqual(odd, (None, f"{VARIANT_TOPIC}.1"))


class SubmitUsesVariantTests(TestCase):
    def test_each_student_is_graded_with_their_own_test_set(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        result = {"passed": False, "steps": 1, "messages": "", "feedback": []}
        seen = {}

        with override_settings(BASE_DIR=Path(folder.name)), \
             patch.object(views, "evaluate_student_file", return_value=result) as evaluate:
            for username, id3n in (("CBF114008", 8), ("CBF114007", 7)):
                self.client.force_login(User.objects.create_user(username))
                self.client.post("/submit-solution/", {"level": VARIANT_TOPIC, "notebook": "{}"})
                seen[id3n % 2] = evaluate.call_args.args[2]
                self.assertEqual(evaluate.call_args.kwargs["std_id3n"], id3n)

        self.assertIn("45.6 元 3 份 3 人分", seen[0])
        self.assertIn("72.4 元 2 份 4 人分", seen[1])

    def test_test_code_is_not_sent_to_the_browser(self):
        response = self.client.get("/")

        for level in response.context["levels_data"].values():
            for topic in level["topics"]:
                for hidden in ("test_variants", "text_variants", "sno_tests", "sno_reference"):
                    self.assertNotIn(hidden, topic)
        self.assertNotContains(response, "value(26, 6)")
        self.assertNotContains(response, "sno_check")

    def test_each_student_sees_their_own_groups_question(self):
        seen = {}
        for username, id3n in (("CBF114008", 8), ("CBF114007", 7)):
            self.client.force_login(User.objects.create_user(username))
            levels = self.client.get("/").context["levels_data"]
            cake = levels["chapter-1-level-1"]["topics"][2]
            bst = levels["chapter-2-bonus-1"]["topics"][0]
            seen[id3n % 2] = (cake["description"], bst["example_code"], bst["starter_code"])

        self.assertIn("小美買了3個蛋糕", seen[0][0])
        self.assertIn("小美買了2個蛋糕", seen[1][0])
        # 二元搜尋樹兩組的說明相同，範例程式和自我檢查各自不同
        self.assertIn("[8, 3, 10, 1, 6, 14]", seen[0][1])
        self.assertIn("[20, 9, 31, 4, 15, 40]", seen[1][1])
        self.assertIn("search(bst_root, 15)", seen[1][2])

    def test_ai_assistant_sees_the_students_own_question(self):
        self.client.force_login(User.objects.create_user("CBF114007"))
        reply = SimpleNamespace(content=[SimpleNamespace(type="text", text="提示")])

        with patch("pages.views.client.messages.create", return_value=reply) as create:
            self.client.post("/ai-chat/", data={"message": "怎麼開始？", "level_id": "chapter-1-level-1",
                                                "topic_id": VARIANT_TOPIC}, content_type="application/json")

        prompt = create.call_args.kwargs["system"]
        self.assertIn("小美買了2個蛋糕", prompt)
        self.assertNotIn("小美買了3個蛋糕", prompt)


class SnoTopicTests(TestCase):
    def test_sno_topic_uses_that_students_own_reference(self):
        self.assertIn("sno_check", views._test_code_for_level(SNO_TOPIC, 23))
        self.assertNotIn("value(26, 7)", views._test_code_for_level(SNO_TOPIC, 23))   # 不再用 A/B 卷
        self.assertEqual(views._find_reference_file(SNO_TOPIC, 23),
                         (REFERENCES / SNO_TOPIC / "023.pkl", f"{SNO_TOPIC}.023"))

    def test_tests_cell_placeholder_is_replaced(self):
        topic = {"id": "demo", "sno_reference": "x", "sno_tests": 'student_id = "student_id"\nr = f()\n'}
        with patch.object(views, "_find_topic", return_value=topic):
            self.assertTrue(views._test_code_for_level("demo", 45, levels_by_id={}).startswith('student_id = "045"'))

    def test_missing_reference_is_compiled_on_first_submission(self):
        with TemporaryDirectory() as folder, override_settings(BASE_DIR=Path(folder)), \
             patch.object(views, "compile_ids_in_subprocess") as compile_now:
            path, label = views._find_reference_file(SNO_TOPIC, 777)

        out_dir = Path(folder) / "references" / SNO_TOPIC
        self.assertEqual((path, label), (out_dir / "777.pkl", f"{SNO_TOPIC}.777"))
        source, target, ids, name = compile_now.call_args.args
        self.assertEqual((Path(source).name, target, ids, name), ("reference.id.py", out_dir, [777], SNO_TOPIC))
        self.assertTrue(Path(source).is_absolute())

    def test_student_sees_their_own_last_three_digits(self):
        self.client.force_login(User.objects.create_user("CBF114023"))
        topics = self.client.get("/").context["levels_data"]["chapter-1-level-1"]["topics"]

        for topic in topics[:2]:
            self.assertIn(topic["id"], SNO_TOPICS)
            self.assertIn("學號後三碼（023）", topic["description"])
            self.assertNotIn("{{std_id3n}}", topic["description"])
            self.assertIn('sno = int("000")', topic["starter_code"])   # 學生要自己改成自己的後三碼

    def test_submit_passes_last_three_digits(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        result = {"passed": True, "steps": 1, "messages": "", "feedback": []}
        self.client.force_login(User.objects.create_user("CBF114023"))

        with override_settings(BASE_DIR=Path(folder.name)), \
             patch.object(views, "evaluate_student_file", return_value=result) as evaluate:
            self.client.post("/submit-solution/", {"level": SNO_TOPIC, "notebook": "{}"})

        self.assertEqual(evaluate.call_args.kwargs["std_id3n"], 23)
        self.assertIn("sno_check", evaluate.call_args.args[2])

    def test_sno_topic_is_not_graded_without_a_student(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / f"{SNO_TOPIC}_answer.ipynb"
            path.write_text("{}", encoding="utf-8")
            result = views.evaluate_student_file(path, SNO_TOPIC, "tests", std_id3n=None)

        self.assertIsNone(result["passed"])
        self.assertIn("學號", result["messages"])


class TeacherRegradeUsesOwnerIdTests(TestCase):
    """教師重新批改時，要用「交這份檔案的學生」的學號後三碼選參考檔，不是教師自己的。"""

    def setUp(self):
        self.student = User.objects.create_user("CBF114023")
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.filename = f"{self.student.pk}/chapter-1-level-1-1_answer.ipynb"
        self.path = Path(self.folder.name) / self.filename
        self.path.parent.mkdir()
        self.path.write_text("{}", encoding="utf-8")
        self.teacher = SimpleNamespace(id=123, username="teacher", is_authenticated=True, is_staff=True)

    def test_list_regrade_uses_file_owner_id3n(self):
        request = RequestFactory().post(f"/teacher/files/{self.filename}/review/")
        request.user = self.teacher
        with patch.object(views, "_safe_student_file", return_value=self.path), \
             patch.object(views, "_test_code_for_level", return_value="tests"), \
             patch.object(views, "evaluate_student_file", return_value={"passed": True}) as evaluate:
            response = views.teacher_review_one_file(request, self.filename)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(evaluate.call_args.kwargs["std_id3n"], 23)

    def test_edit_page_regrade_uses_file_owner_id3n(self):
        request = RequestFactory().post(f"/teacher/files/{self.filename}/")
        request.user = self.teacher
        with patch.object(views, "_safe_student_file", return_value=self.path), \
             patch.object(views, "_test_code_for_level", return_value="tests"), \
             patch.object(views, "render", return_value=HttpResponse()), \
             patch.object(views, "evaluate_student_file", return_value={"passed": True}) as evaluate:
            response = views.teacher_file_edit(request, self.filename)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(evaluate.call_args.kwargs["std_id3n"], 23)

    def test_regrade_of_unknown_owner_is_not_run(self):
        orphan = Path(self.folder.name) / "99999" / "chapter-1-level-1-1_answer.ipynb"
        orphan.parent.mkdir()
        orphan.write_text("{}", encoding="utf-8")
        with patch.object(views, "evaluate_student_file") as evaluate:
            result, completed = views._review_student_file(orphan)
        evaluate.assert_not_called()
        self.assertFalse(completed)

    def test_group_assignment_regrade_uses_student_not_uploader(self):
        submission = SimpleNamespace(
            student_id=987, student=SimpleNamespace(username="CBF114023", pk=987),
            uploaded_by_id=123, assignment_id=1,
            notebook=SimpleNamespace(path=str(self.path)),
            assignment=SimpleNamespace(mode="single", test_code="tests",
                                       compiled_reference=SimpleNamespace(path="reference.pkl")),
            save=Mock(),
        )
        with patch.object(views, "evaluate_student_file", return_value={"passed": True}) as evaluate:
            views.grade_submission(submission)
        self.assertEqual(evaluate.call_args.kwargs["std_id3n"], 23)
        self.assertTrue(submission.result["passed"])
