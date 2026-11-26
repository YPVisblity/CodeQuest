from datetime import timedelta
from django.db import models
from django.contrib.auth.models import User
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.files.storage import FileSystemStorage


def assignment_storage():
    # Kept outside MEDIA_ROOT: all downloads require membership checks.
    return FileSystemStorage(location=Path(settings.BASE_DIR) / "assignment_uploads")


def assignment_upload_path(instance, filename):
    return f"{uuid4().hex}{Path(filename).suffix.lower()}"


# 作業與繳交資料


class GroupAssignment(models.Model):
    MODE_SINGLE, MODE_SNO, MODE_AB = "single", "sno", "ab"
    MODE_CHOICES = [
        (MODE_SINGLE, "一般：全班同一份參考答案"),
        (MODE_SNO, "學號後三碼：每個學號後三碼各一份參考答案"),
        (MODE_AB, "單雙數 A/B 卷：學號後三碼雙數用 A 卷、單數用 B 卷"),
    ]

    group = models.ForeignKey("auth.Group", on_delete=models.CASCADE, related_name="assignments")
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="created_assignments")
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    prompt_file = models.FileField(storage=assignment_storage, upload_to=assignment_upload_path, blank=True)
    mode = models.CharField(max_length=10, choices=MODE_CHOICES, default=MODE_SINGLE)
    # 學號後三碼模式建立作業時先編好的範圍；範圍外的學生第一次批改時才編
    sno_range = models.CharField(max_length=100, blank=True, default="1-60")
    # 參考答案是 PyBryt 批改用的；只靠 test.py 判分的作業不需要，所以可以留空。A/B 卷時這一組是 A 卷
    reference_file = models.FileField(storage=assignment_storage, upload_to=assignment_upload_path, blank=True)
    compiled_reference = models.FileField(storage=assignment_storage, upload_to=assignment_upload_path, blank=True)
    test_code = models.TextField(blank=True)
    # 單雙數 A/B 卷的 B 卷（學號後三碼單數的學生用）
    reference_file_b = models.FileField(storage=assignment_storage, upload_to=assignment_upload_path, blank=True)
    compiled_reference_b = models.FileField(storage=assignment_storage, upload_to=assignment_upload_path, blank=True)
    test_code_b = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def sno_reference_dir(self):
        """學號後三碼模式的參考檔資料夾：每個後三碼一份 <後三碼>.pkl。"""
        return Path(self._meta.get_field("compiled_reference").storage.location) / "sno" / str(self.pk)


class AssignmentSubmission(models.Model):
    assignment = models.ForeignKey(GroupAssignment, on_delete=models.CASCADE, related_name="submissions")
    student = models.ForeignKey(User, on_delete=models.PROTECT, related_name="assignment_submissions")
    uploaded_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="uploaded_assignment_submissions")
    notebook = models.FileField(storage=assignment_storage, upload_to=assignment_upload_path)
    result = models.JSONField(default=dict)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]

class Submission(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    level = models.CharField(max_length=100)
    filename = models.CharField(max_length=200)
    passed = models.BooleanField(null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.user.username}-{self.level}-{self.submitted_at}"
    

class LevelCompletion(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    level = models.CharField(max_length=100)
    duration = models.DurationField()
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["level", "duration"], name="levelcompletion_level_duration"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(duration__gte=timedelta(0)),
                name="levelcompletion_duration_gte_0",
            ),
        ]


class LevelAttempt(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    level = models.CharField(max_length=100)
    started_at = models.DateTimeField(auto_now_add=True)
    passed_topics = models.JSONField(default=list)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "level"], name="unique_active_level_attempt"),
        ]


DEFAULT_AVATAR_CHOICES = [
    ("default1", "預設頭像 1"),
    ("default2", "預設頭像 2"),
    ("default3", "預設頭像 3"),
    ("default4", "預設頭像 4"),
    ("custom", "自訂頭像"),
]
    
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    points = models.IntegerField(default=0)
    avatar_choice = models.CharField(max_length=20, choices=DEFAULT_AVATAR_CHOICES, default="default1")
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    selected_background = models.ForeignKey("ShopItem",null=True,blank=True,on_delete=models.SET_NULL,)

    def get_avatar_url(self):
        if self.avatar_choice == "custom" and self.avatar:
            from django.urls import reverse
            return reverse("uploaded_avatar", args=[self.user_id])
        return f"/static/pages/images/avatars/{self.avatar_choice}.png"

    def __str__(self):
        return f"{self.user.username} 的個人檔案"
    def __str__(self):
        return f"{self.user.username} - {self.points} points"
        
class ShopItem(models.Model):
    CATEGORY_CHOICES = [
        ("general", "一般"),
        ("avatar", "角色"),
        ("pet", "寵物"),
        ("emoji", "表情"),
        ("background", "背景"),
        ("badge", "徽章"),
        ("powerup", "道具"),
    ]

    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default="general")
    price = models.IntegerField(default=0)
    image = models.CharField(max_length=200,blank=True)
    is_active = models.BooleanField(default=False)
    def __str__(self):
        return f"{self.name} - {self.price} points"
class UserItem(models.Model):
    user = models.ForeignKey(User,on_delete=models.CASCADE)
    item = models.ForeignKey(ShopItem,on_delete=models.CASCADE)
    purchased_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        unique_together=("user","item")
    def __str__(self):
        return f"{self.user.username} 擁有 {self.item.name}"

    
class Post(models.Model):
    level_id = models.CharField(max_length=100)  # e.g. chapter-1-level-1-1
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField(blank=True)
    emoji = models.ForeignKey(
        ShopItem,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="emoji_posts",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    likes = models.ManyToManyField(User, related_name="liked_posts", blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.author.username} - {self.level_id}"

class Reply(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="replies")
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField(blank=True)
    emoji = models.ForeignKey(
        ShopItem,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="emoji_replies",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        
class LevelUnlock(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    level = models.CharField(max_length=100)
    unlocked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "level")

    def __str__(self):
        return f"{self.user.username} 解鎖 {self.level}"

class AiChatUsage(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    date = models.DateField()
    count = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ("user", "date")

    def __str__(self):
        return f"{self.user.username} - {self.date} - {self.count} 次"

class AiTopicCode(models.Model):
    """80%、50% 題目中 AI 給的程式碼，每題固定一段，刪掉後下次有人問會重新產生。"""
    topic_id = models.CharField("題目", max_length=100, unique=True)
    code = models.TextField("程式碼")
    created_at = models.DateTimeField("建立時間", auto_now_add=True)

    class Meta:
        verbose_name = "AI 固定程式碼"
        verbose_name_plural = "AI 固定程式碼"

    def __str__(self):
        return self.topic_id

class Announcement(models.Model):
    title = models.CharField("公告標題", max_length=100)
    content = models.TextField("公告內容")
    is_active = models.BooleanField("顯示公告", default=True)
    created_at = models.DateTimeField("建立時間", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "公告"
        verbose_name_plural = "公告"

    def __str__(self):
        return self.title

class DailyGoal(models.Model):
    user = models.ForeignKey(User,on_delete=models.CASCADE)
    date = models.DateField()
    level = models.CharField(max_length=100)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user","date","level"],
                name = "user-cannot-repeatlevel"
            )
        ]
