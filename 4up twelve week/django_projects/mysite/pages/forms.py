from django import forms
from .models import UserProfile
from django.contrib.auth.models import Group, User
from pathlib import Path
import nbformat
from .models import GroupAssignment
from .py2ipynb import decode_source
from .sno_reference import DEFAULT_ID_RANGE, PLACEHOLDER_TEXT, has_placeholder, notebook_has_placeholder, parse_id_range


def validate_assignment_upload(upload, extensions):
    if upload.size > 10 * 1024 * 1024:
        raise forms.ValidationError("檔案不能超過 10 MB。")
    if Path(upload.name).suffix.lower() not in extensions:
        raise forms.ValidationError("不支援此檔案格式，可使用：" + "、".join(sorted(extensions)))
    if Path(upload.name).suffix.lower() == ".ipynb":
        try:
            notebook = nbformat.reads(upload.read().decode("utf-8-sig"), as_version=4)
            nbformat.validate(notebook)
        except Exception as exc:
            raise forms.ValidationError("Notebook 格式錯誤，請上傳有效的 .ipynb 檔。") from exc
        finally:
            upload.seek(0)
    if Path(upload.name).suffix.lower() == ".py":
        try:
            decode_source(upload.read())
        except UnicodeDecodeError as exc:
            raise forms.ValidationError("無法辨識 .py 檔的編碼，請存成 UTF-8。") from exc
        finally:
            upload.seek(0)
    return upload


def _clean_test_upload(upload, label):
    """回傳 test.py 的文字內容；沒有上傳時回傳空字串。"""
    if not upload:
        return ""
    if upload.size > 1024 * 1024:
        raise forms.ValidationError(f"{label} 不能超過 1 MB。")
    if Path(upload.name).suffix.lower() != ".py":
        raise forms.ValidationError("測試程式必須是 .py 檔。")
    try:
        text = decode_source(upload.read())
    except UnicodeDecodeError as exc:
        raise forms.ValidationError(f"無法辨識 {label} 的編碼，請存成 UTF-8。") from exc
    try:
        compile(text, "test.py", "exec")
    except SyntaxError as exc:
        raise forms.ValidationError(f"{label} 有語法錯誤（第 {exc.lineno} 行）：{exc.msg}") from exc
    return text


def _upload_has_placeholder(upload):
    try:
        return notebook_has_placeholder(nbformat.reads(upload.read().decode("utf-8-sig"), as_version=4))
    finally:
        upload.seek(0)


class GroupAssignmentForm(forms.ModelForm):
    test_file = forms.FileField(
        required=False, label="測試程式 test.py（選填；A/B 卷時是 A 卷的 test.py）",
        widget=forms.FileInput(attrs={"accept": ".py"}),
        help_text="有上傳參考答案時，test.py 會接在學生 Notebook 後面一起執行；"
                  "只上傳 test.py 時，由 test.py 自己執行學生程式並判分（不需要參考答案）。",
    )
    test_file_b = forms.FileField(
        required=False, label="B 卷 test.py（單雙數 A/B 卷才需要，選填）",
        widget=forms.FileInput(attrs={"accept": ".py"}),
    )

    field_order = ["title", "description", "prompt_file", "mode", "sno_range",
                   "reference_file", "test_file", "reference_file_b", "test_file_b"]

    class Meta:
        model = GroupAssignment
        fields = ["title", "description", "prompt_file", "mode", "sno_range", "reference_file", "reference_file_b"]
        labels = {"title": "作業名稱", "description": "題目說明", "prompt_file": "題目附件（選填）",
                  "mode": "批改方式",
                  "sno_range": "預先產生的學號後三碼（學號後三碼模式才需要）",
                  "reference_file": "教師參考答案（.ipynb，PyBryt 批改用，選填；A/B 卷時是 A 卷）",
                  "reference_file_b": "B 卷參考答案（.ipynb，單雙數 A/B 卷才需要）"}
        help_texts = {
            "mode": f"學號後三碼模式：在參考答案（和 test.py）裡寫 {PLACEHOLDER_TEXT}，"
                    "系統會換成每位學生的學號後三碼（例如 \"023\"）各編一份參考答案。",
            "sno_range": "建立作業時先編好這些學號後三碼，例如 1-60；其他學生第一次批改時才編。",
            "reference_file": "上傳含 pybryt.Value 等檢查點的 Notebook；後台會執行參考程式並自動產生此作業的 .pkl。",
        }
        widgets = {"description": forms.Textarea(attrs={"rows": 5}),
                   "mode": forms.RadioSelect,
                   "reference_file": forms.FileInput(attrs={"accept": ".ipynb"}),
                   "reference_file_b": forms.FileInput(attrs={"accept": ".ipynb"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 沒選就是「一般」，舊的表單送出（沒有這兩個欄位）也照原本的方式建立
        self.fields["mode"].required = False
        self.fields["sno_range"].required = False

    def clean_mode(self):
        return self.cleaned_data.get("mode") or GroupAssignment.MODE_SINGLE

    def clean_sno_range(self):
        text = (self.cleaned_data.get("sno_range") or "").strip() or DEFAULT_ID_RANGE
        try:
            parse_id_range(text)
        except ValueError as exc:
            raise forms.ValidationError(str(exc)) from exc
        return text

    def clean_prompt_file(self):
        upload = self.cleaned_data.get("prompt_file")
        return validate_assignment_upload(upload, {".md", ".txt", ".pdf", ".ipynb"}) if upload else upload

    def clean_reference_file(self):
        upload = self.cleaned_data.get("reference_file")
        return validate_assignment_upload(upload, {".ipynb"}) if upload else upload

    def clean_reference_file_b(self):
        upload = self.cleaned_data.get("reference_file_b")
        return validate_assignment_upload(upload, {".ipynb"}) if upload else upload

    def clean_test_file(self):
        return _clean_test_upload(self.cleaned_data.get("test_file"), "test.py")

    def clean_test_file_b(self):
        return _clean_test_upload(self.cleaned_data.get("test_file_b"), "B 卷 test.py")

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("description") and not cleaned.get("prompt_file"):
            self.add_error("description", "請填寫題目說明或上傳題目附件。")
        mode = cleaned.get("mode") or GroupAssignment.MODE_SINGLE
        reference, test = cleaned.get("reference_file"), cleaned.get("test_file")
        file_errors = {"reference_file", "test_file", "reference_file_b", "test_file_b"} & set(self.errors)

        if mode == GroupAssignment.MODE_AB:
            reference_b, test_b = cleaned.get("reference_file_b"), cleaned.get("test_file_b")
            if file_errors:
                pass
            elif bool(reference) != bool(reference_b):
                self.add_error("reference_file_b" if reference else "reference_file",
                               "A/B 卷要同時上傳 A 卷和 B 卷的參考答案。")
            elif not reference and not (test and test_b):
                self.add_error("reference_file", "A/B 卷請上傳 A、B 兩份參考答案，或 A、B 兩份 test.py。")
            return cleaned

        # 不是 A/B 卷就用不到 B 卷的檔案，不要存
        cleaned["reference_file_b"], cleaned["test_file_b"] = None, ""
        if not reference and not test:
            if not file_errors:
                self.add_error("reference_file", "請上傳教師參考答案（PyBryt 批改）或 test.py（由 test.py 判分），至少要有一項。")
        elif mode == GroupAssignment.MODE_SNO and not file_errors:
            if reference and not _upload_has_placeholder(reference):
                self.add_error("reference_file", f"學號後三碼模式的參考答案裡要有一行 {PLACEHOLDER_TEXT}，"
                                                 "系統才知道要換成哪位學生的學號後三碼。")
            elif not reference and not (has_placeholder(test) or "CQ_STUDENT_ID3N" in test):
                self.add_error("test_file", f"學號後三碼模式的 test.py 裡要有 {PLACEHOLDER_TEXT} 或使用 CQ_STUDENT_ID3N，"
                                            "否則每位學生的批改都一樣。")
        return cleaned


class AssignmentSubmissionForm(forms.Form):
    student = forms.ModelChoiceField(queryset=User.objects.none(), label="學生")
    notebook = forms.FileField(label="學生作業（.ipynb 或 .py）")

    def __init__(self, *args, group, teacher, **kwargs):
        super().__init__(*args, **kwargs)
        if teacher:
            self.fields["student"].queryset = group.user_set.order_by("username")
        else:
            del self.fields["student"]

    def clean_notebook(self):
        return validate_assignment_upload(self.cleaned_data["notebook"], {".ipynb", ".py"})


class TeacherGroupForm(forms.ModelForm):
    class Meta:
        model = Group
        fields = ["name"]
        labels = {"name": "群組名稱"}

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if name.casefold() == "teachers":
            raise forms.ValidationError("此名稱保留給教師權限群組，請使用其他名稱。")
        if Group.objects.filter(name__iexact=name).exists():
            raise forms.ValidationError("此群組名稱已存在。")
        return name


class TeacherGroupMembersForm(forms.Form):
    users = forms.ModelMultipleChoiceField(
        queryset=User.objects.none(), label="使用者",
        widget=forms.CheckboxSelectMultiple,
        error_messages={"required": "請至少選擇一位使用者。"},
    )

    def __init__(self, *args, group, removing=False, **kwargs):
        super().__init__(*args, **kwargs)
        users = User.objects.order_by("username")
        self.fields["users"].queryset = (
            users.filter(groups=group) if removing
            else users.exclude(groups=group)
        )

class AvatarUploadForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ["avatar"]
