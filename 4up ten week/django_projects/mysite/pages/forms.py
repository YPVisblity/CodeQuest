from django import forms
from .models import UserProfile
from django.contrib.auth.models import Group, User
from pathlib import Path
import nbformat
from .models import GroupAssignment
from .py2ipynb import decode_source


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


class GroupAssignmentForm(forms.ModelForm):
    test_file = forms.FileField(
        required=False, label="測試程式 test.py（選填）",
        widget=forms.FileInput(attrs={"accept": ".py"}),
        help_text="有上傳參考答案時，test.py 會接在學生 Notebook 後面一起執行；"
                  "只上傳 test.py 時，由 test.py 自己執行學生程式並判分（不需要參考答案）。",
    )

    class Meta:
        model = GroupAssignment
        fields = ["title", "description", "prompt_file", "reference_file"]
        labels = {"title": "作業名稱", "description": "題目說明", "prompt_file": "題目附件（選填）",
                  "reference_file": "教師參考答案（.ipynb，PyBryt 批改用，選填）"}
        help_texts = {"reference_file": "上傳含 pybryt.Value 等檢查點的 Notebook；後台會執行參考程式並自動產生此作業的 .pkl。"}
        widgets = {"description": forms.Textarea(attrs={"rows": 5}),
                   "reference_file": forms.FileInput(attrs={"accept": ".ipynb"})}

    def clean_prompt_file(self):
        upload = self.cleaned_data.get("prompt_file")
        return validate_assignment_upload(upload, {".md", ".txt", ".pdf", ".ipynb"}) if upload else upload

    def clean_reference_file(self):
        upload = self.cleaned_data.get("reference_file")
        return validate_assignment_upload(upload, {".ipynb"}) if upload else upload

    def clean_test_file(self):
        """回傳 test.py 的文字內容；沒有上傳時回傳空字串。"""
        upload = self.cleaned_data.get("test_file")
        if not upload:
            return ""
        if upload.size > 1024 * 1024:
            raise forms.ValidationError("test.py 不能超過 1 MB。")
        if Path(upload.name).suffix.lower() != ".py":
            raise forms.ValidationError("測試程式必須是 .py 檔。")
        try:
            text = decode_source(upload.read())
        except UnicodeDecodeError as exc:
            raise forms.ValidationError("無法辨識 test.py 的編碼，請存成 UTF-8。") from exc
        try:
            compile(text, "test.py", "exec")
        except SyntaxError as exc:
            raise forms.ValidationError(f"test.py 有語法錯誤（第 {exc.lineno} 行）：{exc.msg}") from exc
        return text

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("description") and not cleaned.get("prompt_file"):
            self.add_error("description", "請填寫題目說明或上傳題目附件。")
        nothing_to_grade_with = not cleaned.get("reference_file") and not cleaned.get("test_file")
        if nothing_to_grade_with and not {"reference_file", "test_file"} & set(self.errors):
            self.add_error("reference_file", "請上傳教師參考答案（PyBryt 批改）或 test.py（由 test.py 判分），至少要有一項。")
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
