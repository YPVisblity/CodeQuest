import logging
import nbformat
import shutil
import subprocess
import tempfile
from django.core.files.base import ContentFile
from .models import GroupAssignment, AssignmentSubmission, LevelAttempt, LevelCompletion, assignment_storage
import sys
import asyncio
import json
import base64
from io import BytesIO
from zoneinfo import ZoneInfo
from django.db.models.functions import TruncDate
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.ticker import MaxNLocator
from datetime import datetime, timedelta
from django.utils import timezone
from pathlib import Path
import anthropic
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.http import JsonResponse, FileResponse, Http404, HttpResponse
from django.shortcuts import render,redirect
from django.core.exceptions import PermissionDenied
from .models import Submission,Post,Reply,UserProfile,ShopItem,UserItem,LevelUnlock,AiChatUsage,AiTopicCode,Announcement,DailyGoal
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth import login
from django.contrib.auth.views import LoginView,PasswordResetView
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import SetPasswordForm
from django.utils.http import url_has_allowed_host_and_scheme, content_disposition_header
from django.views.generic.edit import FormView
from django.utils.crypto import get_random_string
from django import forms
from django.contrib.auth.models import User, Group
from django.contrib import messages
from django.templatetags.static import static
from .level_loader import load_levels, get_levels_by_id, topic_for_variant
from .ai_rules import (
    FIXED_CODE_PLACEHOLDER,
    build_ai_code_prompt,
    build_ai_system_prompt,
    clean_ai_reply,
    needs_fixed_code,
)
from pathlib import Path
from django.urls import reverse,reverse_lazy
from django.db import transaction, IntegrityError
from django.db.models import F, Count, Min, Q
from .unlocking import get_unlock_status,get_chapter_number
from .forms import (AvatarUploadForm, TeacherGroupForm, TeacherGroupMembersForm,
                    GroupAssignmentForm, AssignmentSubmissionForm, validate_assignment_upload)
from .assignment_script import run_test_script, detect_student_id, student_id3n, SOURCE_NAME_KEY
from .sno_reference import (apply_student_id, compile_ids_in_subprocess, id3n_label, parse_id_range,
                            reference_path as sno_reference_path)
from django.shortcuts import get_object_or_404

import pybryt
from .pybryt_patch import patch_pybryt_execute_notebook
import zipfile
from django.views.decorators.http import require_http_methods, require_POST
from .py2ipynb import build_notebook, decode_source, natural_key

patch_pybryt_execute_notebook()
logger = logging.getLogger(__name__)
client = anthropic.Anthropic(api_key=settings.CLAUDE_API_KEY)

SUPPORTED_SHOP_CATEGORIES = ("pet", "emoji", "background")

DEFAULT_AVATAR_IDS = ["default1", "default2", "default3", "default4"] #預設圖片
AI_CHAT_FREE_DAILY_LIMIT = 3
AI_CHAT_POINT_COST = 5
Day_Goal_Point = {1:5,2:10,3:15}
EDITABLE_STUDENT_FILE_TYPES = {".ipynb", ".py", ".txt", ".json", ".md"}
EVALUATABLE_STUDENT_FILE_TYPES = {".ipynb"}
PYBRYT_EXECUTION_TIMEOUT_SECONDS = 120


def _apply_unlock_status(level_dict, unlock_status):
    info = unlock_status.get(level_dict.get("id"), {"unlocked": False, "reason": "login_required", "cost": None})
    level_dict["unlocked"] = info["unlocked"]
    level_dict["unlock_reason"] = info["reason"]
    level_dict["unlock_cost"] = info.get("cost")
    level_dict["unlock_test_level"] = info.get("test_level")
    level_dict["unlock_prev_chapter_gate"] = info.get("prev_chapter_gate", False)

ID3N_PLACEHOLDER = "{{std_id3n}}"
ID3N_TEXT_FIELDS = ("description", "starter_code", "example_code")


def _student_id3n(user):
    """這位學生的學號後三碼（CBF114023 → 23）：學號後三碼模式和單雙數 A/B 卷都用它；
    帳號不是學號格式（例如 teacher）時用帳號編號除以 1000 的餘數，讓老師也能交題測試。"""
    return student_id3n(user.username, user.pk % 1000)


def _topic_for_user(topic, user):
    """這位學生看到的題目：
    - 學號後三碼模式（有 reference.id.py）：說明和起始程式裡的 {{std_id3n}} 換成這位學生的學號後三碼（例如 023）；
    - 單雙數 A/B 卷：依「學號後三碼 % 組數」換成那一組的說明和起始程式。
    沒登入的人學號後三碼當成 0，也就是看第 0 組。"""
    if not topic:
        return topic
    id3n = _student_id3n(user) if getattr(user, "is_authenticated", False) else 0
    if topic.get("sno_reference"):
        return {**topic, **{
            field: topic[field].replace(ID3N_PLACEHOLDER, id3n_label(id3n))
            for field in ID3N_TEXT_FIELDS if topic.get(field)
        }}
    variants = topic.get("test_variants") or []
    index = _variant_index(variants, id3n) if variants else 0
    return topic_for_variant(topic, index)


def _levels_for_client(levels_by_id, user=None):
    """給前端用的關卡資料：每題換成這位學生那一組的題目，並拿掉測試碼（測試碼只留在後端批改用）。"""
    hidden = {"test_code", "test_variants", "text_variants", "sno_tests", "sno_reference"}
    client_levels = {}
    for level_id, level in levels_by_id.items():
        level = {key: value for key, value in level.items() if key not in hidden}
        level["topics"] = [
            {key: value for key, value in _topic_for_user(topic, user).items() if key not in hidden}
            for topic in level.get("topics", [])
        ]
        client_levels[level_id] = level
    return client_levels


def home(request):

    profile=None
    user_avatar_url = None
    levels = load_levels()
    levels_by_id = get_levels_by_id()
    unlock_status = get_unlock_status(request.user, levels_by_id)

    for level in levels:
        _apply_unlock_status(level, unlock_status)
    for level in levels_by_id.values():
        _apply_unlock_status(level, unlock_status)

    if request.user.is_authenticated:
        profile, created = UserProfile.objects.get_or_create(user=request.user)
        user_avatar_url = profile.get_avatar_url()   
    

    user_points = 0 
    shop_enabled = getattr(settings, "SHOP_ENABLED", False)
    background_music_enabled = getattr(settings, "BACKGROUND_MUSIC_ENABLED", False)
    shop_items = (
        ShopItem.objects.filter(is_active=True, category__in=SUPPORTED_SHOP_CATEGORIES).order_by("category", "price", "name")
        if shop_enabled
        else ShopItem.objects.none()
    )
    owned_item_ids = set()
    owned_items = []
    profile=None
    if request.user.is_authenticated:
        user_points = (
            UserProfile.objects.filter(user=request.user)
            .values_list("points", flat=True)
            .first()
            or 0
        )
        profile,created=UserProfile.objects.get_or_create(user=request.user)
        owned_item_ids=set(
            UserItem.objects.filter(user=request.user)
            .values_list("item_id",flat=True)
        )
        owned_items = UserItem.objects.filter(user=request.user, item__category__in=SUPPORTED_SHOP_CATEGORIES).select_related("item").order_by("-purchased_at")
    background_url = None
    if profile and profile.selected_background_id:
        item = profile.selected_background
        if (item.category == "background"and item.image and UserItem.objects.filter(user=request.user, item=item).exists()):
            background_url = static(item.image)

    ai_chat_remaining_free = AI_CHAT_FREE_DAILY_LIMIT
    if request.user.is_authenticated:
        today = timezone.localdate()
        ai_chat_usage_count = (
            AiChatUsage.objects.filter(user=request.user, date=today)
            .values_list("count", flat=True)
            .first()
            or 0
        )
        ai_chat_remaining_free = max(AI_CHAT_FREE_DAILY_LIMIT - ai_chat_usage_count, 0)
    announcements = Announcement.objects.filter(is_active=True)[:5]

    day_complete = 0
    if request.user.is_authenticated:
        day_complete =min(DailyGoal.objects.filter(
            user = request.user,
            date = timezone.localdate(),
        ).count(),3)

    ai_pet = (
        ShopItem.objects
        .filter(category="pet", is_active=True)
        .exclude(image="")
        .order_by("id")
        .first()
    )

    # 沒有寵物時，使用預設圖片
    ai_avatar_url = static(
        ai_pet.image if ai_pet
        else "pages/images/avatars/default1.png"
    )

    return render(request,"pages/home.html",{
            "levels": levels,
            "levels_data": _levels_for_client(levels_by_id, request.user),
            "user_name": request.user.username if request.user.is_authenticated else "Guest",
            "user_points": user_points,
            "is_teacher": _teacher_required(request.user),
            "shop_items":shop_items,
            "shop_categories": [(key, label) for key, label in ShopItem.CATEGORY_CHOICES if key in SUPPORTED_SHOP_CATEGORIES],
            "shop_enabled": shop_enabled,
            "background_music_enabled": background_music_enabled,
            "owned_item_ids":owned_item_ids,
            "owned_items":owned_items,
            "profile":profile,
            "show_onboarding":request.session.pop("show_onboarding",False),
            "user_avatar_url": user_avatar_url,
            "background_url": background_url,
            "ai_chat_free_daily_limit": AI_CHAT_FREE_DAILY_LIMIT, #免費次數上限及剩餘次數
            "ai_chat_remaining_free": ai_chat_remaining_free,
            "announcements": announcements,
            "session_age": settings.SESSION_COOKIE_AGE, #登入逾時倒數用
            "day_complete" : day_complete,
            "day_goal_point" : Day_Goal_Point,
            "ai_avatar_url": ai_avatar_url,
        },)

def session_keepalive(request):
    #前端「重新計時」與執行程式時呼叫；SESSION_SAVE_EVERY_REQUEST 會在這次請求重設過期時間
    if request.method != "POST":
        return JsonResponse({"message": "Only POST requests are accepted."}, status=405)
    if not request.user.is_authenticated:
        return JsonResponse({"message": "登入已逾時，請重新登入。"}, status=401)
    return JsonResponse({"remaining": settings.SESSION_COOKIE_AGE})

class UsernameResetForm(forms.Form):
    username = forms.CharField(max_length=150)

class ResetForAllUsersForm(PasswordResetForm):
    # Django 預設會略過「沒有密碼」的帳號（Google 註冊／連結過的），這裡改成都寄
    def get_users(self, email):
        return User.objects.filter(email__iexact=email, is_active=True)
    
class EmailCheck(PasswordResetView):
    form_class = ResetForAllUsersForm
    template_name ="registration/password_reset.html"
    success_url = reverse_lazy("password_reset_done")

    def form_valid(self, form):
        email = form.cleaned_data["email"]
        if not User.objects.filter(email__iexact=email, is_active=True).exists():
            return redirect("password_reset_not_email")

        return super().form_valid(form)

def password_reset_not_email(request):
    return render(request, "registration/password_reset_not_email.html")


@login_required
def owned_emojis(request):
    items = (
        ShopItem.objects.filter(
            category="emoji",
            is_active=True,
            useritem__user=request.user,
        )
        .distinct()
        .order_by("name")
    )
    return JsonResponse({"emojis": [emoji_data(item) for item in items]})


def get_owned_emoji(user, emoji_id):
    if emoji_id in (None, ""):
        return None
    return (
        ShopItem.objects.filter(
            id=emoji_id,
            category="emoji",
            is_active=True,
            useritem__user=user,
        )
        .first()
    )


def emoji_data(item):
    if item is None:
        return None
    return {
        "id": item.id,
        "name": item.name,
        "image_url": static(item.image),
    }


def _format_local_time(value):
    # created_at 存的是 UTC，顯示前先轉成 TIME_ZONE（台灣時間）
    return timezone.localtime(value).strftime("%Y/%m/%d %H:%M")


def get_posts(request):
    level_id = request.GET.get("level_id", "")
    posts = (
        Post.objects.filter(level_id=level_id)
        .select_related("author", "emoji")
        .prefetch_related("likes", "replies__author", "replies__emoji")
    )
    data = []
    for post in posts:
        author_profile, _ = UserProfile.objects.get_or_create(user=post.author)
        data.append({
            "id": post.id,
            "author": post.author.username,
            "avatar_url":author_profile.get_avatar_url(),
            "content": post.content,
            "emoji": emoji_data(post.emoji),
            "created_at": _format_local_time(post.created_at),
            "likes": post.likes.count(),
            "liked": request.user in post.likes.all() if request.user.is_authenticated else False,
            "replies": [
                {
                    "id": r.id,
                    "author": r.author.username,
                    "avatar_url": UserProfile.objects.get_or_create(user=r.author)[0].get_avatar_url(),
                    "content": r.content,
                    "emoji": emoji_data(r.emoji),
                    "created_at": _format_local_time(r.created_at),
                }
                for r in post.replies.all()
            ]
        })
    return JsonResponse({"posts": data})

@login_required
def create_post(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    data = json.loads(request.body)
    level_id = data.get("level_id", "")
    content = data.get("content", "").strip()
    emoji_id = data.get("emoji_id")
    emoji = get_owned_emoji(request.user, emoji_id)
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if emoji_id not in (None, "") and emoji is None:
        return JsonResponse({"error": "你尚未擁有這個表情"}, status=403)
    if not content and emoji is None:
        return JsonResponse({"error": "請輸入內容或選擇表情"}, status=400)
    post = Post.objects.create(
        author=request.user,
        level_id=level_id,
        content=content,
        emoji=emoji,
    )
    return JsonResponse({
        "id": post.id,
        "author": post.author.username,
        "avatar_url": profile.get_avatar_url(),
        "content": post.content,
        "emoji": emoji_data(post.emoji),
        "created_at": _format_local_time(post.created_at),
        "likes": 0,
        "liked": False,
        "replies": []
    })

@login_required
def create_reply(request, post_id):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    try:
        post = Post.objects.get(id=post_id)
    except Post.DoesNotExist:
        return JsonResponse({"error": "找不到文章"}, status=404)
    data = json.loads(request.body)
    content = data.get("content", "").strip()
    emoji_id = data.get("emoji_id")
    emoji = get_owned_emoji(request.user, emoji_id)
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if emoji_id not in (None, "") and emoji is None:
        return JsonResponse({"error": "你尚未擁有這個表情"}, status=403)
    if not content and emoji is None:
        return JsonResponse({"error": "請輸入回覆或選擇表情"}, status=400)
    reply = Reply.objects.create(
        post=post,
        author=request.user,
        content=content,
        emoji=emoji,
    )
    return JsonResponse({
        "id": reply.id,
        "author": reply.author.username,
        "avatar_url": profile.get_avatar_url(),
        "content": reply.content,
        "emoji": emoji_data(reply.emoji),
        "created_at": _format_local_time(reply.created_at),
    })

@login_required
def unlock_level(request, level_id):
    if request.method != "POST":
        return JsonResponse({"error":"不允許"}, status=405)

    levels_by_id = get_levels_by_id()
    level_data = levels_by_id.get(level_id)
    if not level_data:
        return JsonResponse({"error":"找不到關卡"}, status=404)

    rule = level_data.get("unlock_rule")
    if not (isinstance(rule, dict) and rule.get("cost") is not None):
        return JsonResponse({"error":"此關卡不可用點數解鎖"}, status=400)

    if LevelUnlock.objects.filter(user=request.user, level=level_id).exists():
        return JsonResponse({"error":"已經解鎖過了"}, status=400)

    cost = rule.get("cost", 0)
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    try:
        # 扣點與建立解鎖紀錄要一起成功或一起失敗；「點數夠才扣」交給資料庫一次判斷，連點也不會重複扣
        with transaction.atomic():
            paid = UserProfile.objects.filter(pk=profile.pk, points__gte=cost).update(points=F("points") - cost)
            if not paid:
                return JsonResponse({"error":"點數不足"}, status=400)
            LevelUnlock.objects.create(user=request.user, level=level_id)
    except IntegrityError:
        return JsonResponse({"error":"已經解鎖過了"}, status=400)
    profile.refresh_from_db(fields=["points"])

    return JsonResponse({"message":"解鎖成功", "points": profile.points, "level": level_id})

@login_required
def levels_unlock_status(request):
    levels_by_id = get_levels_by_id()
    return JsonResponse(get_unlock_status(request.user, levels_by_id))

def _is_timed_challenge(challenge_id, parent_level_id, levels_by_id):
    level = levels_by_id.get(parent_level_id)
    return bool(
        level and not level.get("story_only")
        and (challenge_id != parent_level_id or not level.get("topics"))
    )


@login_required
@require_http_methods(["GET", "POST"])
def level_challenge(request, level_id):
    levels_by_id = get_levels_by_id()
    parent_level_id = level_id if level_id in levels_by_id else _parent_level_for_topic(level_id, levels_by_id)
    if not _is_timed_challenge(level_id, parent_level_id, levels_by_id):
        return JsonResponse({"error": "此關卡沒有計時挑戰。"}, status=404)
    if not get_unlock_status(request.user, levels_by_id)[parent_level_id]["unlocked"]:
        return JsonResponse({"error": "此關卡尚未解鎖。"}, status=403)

    if request.method == "POST":
        attempt, _ = LevelAttempt.objects.get_or_create(user=request.user, level=level_id)
    else:
        attempt = LevelAttempt.objects.filter(user=request.user, level=level_id).first()

    scores = (
        LevelCompletion.objects.filter(level=level_id)
        .values("user_id", "user__username")
        .annotate(duration=Min("duration"))
        .order_by("duration", "user_id")[:10]
    )
    return JsonResponse({
        "active": attempt is not None,
        "elapsed_seconds": max(0, (timezone.now() - attempt.started_at).total_seconds()) if attempt else None,
        "entries": [
            {"username": score["user__username"], "seconds": score["duration"].total_seconds()}
            for score in scores
        ],
    })


@login_required
def toggle_like(request, post_id):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    try:
        post = Post.objects.get(id=post_id)
    except Post.DoesNotExist:
        return JsonResponse({"error": "找不到文章"}, status=404)
    if request.user in post.likes.all():
        post.likes.remove(request.user)
        liked = False
    else:
        post.likes.add(request.user)
        liked = True
    return JsonResponse({"likes": post.likes.count(), "liked": liked})


@login_required
def my_submissions(request):
    submissions = Submission.objects.filter(user=request.user)
    day_options = (7, 14, 30, 90)
    requested_days = request.GET.get("days", "30")
    days = int(requested_days) if requested_days in {str(value) for value in day_options} else 30
    chart_type = request.GET.get("chart", "submissions")
    if chart_type not in ("submissions", "ai"):
        chart_type = "submissions"
    taipei = ZoneInfo("Asia/Taipei")
    today = timezone.localdate()
    start_date = today - timedelta(days=days - 1)
    start_at = datetime.combine(start_date, datetime.min.time(), tzinfo=taipei)
    end_at = datetime.combine(
        today + timedelta(days=1), datetime.min.time(), tzinfo=taipei
    )

    counts_by_day = {}
    ai_by_day = {}
    if chart_type == "ai":
        ai_by_day = dict(AiChatUsage.objects.filter(
            user=request.user, date__gte=start_date, date__lte=today
        ).values_list("date", "count"))
    else:
        daily_counts = (
            submissions.filter(submitted_at__gte=start_at, submitted_at__lt=end_at)
            .order_by()
            .annotate(day=TruncDate("submitted_at", tzinfo=taipei))
            .values("day")
            .annotate(
                attempts=Count("id"),
                solved=Count("level", filter=Q(passed=True), distinct=True),
            )
        )
        counts_by_day = {row["day"]: row for row in daily_counts}
    trend = []
    for index in range(days):
        day = start_date + timedelta(days=index)
        counts = counts_by_day.get(day, {})
        trend.append({
            "date": day.strftime("%Y/%m/%d"),
            "label": day.strftime("%m/%d"),
            "attempts": counts.get("attempts", 0),
            "solved": counts.get("solved", 0),
            "ai_count": ai_by_day.get(day, 0),
        })

    attempts = [row["attempts"] for row in trend]
    solved = [row["solved"] for row in trend]
    if chart_type == "ai":
        values = [row["ai_count"] for row in trend]
    else: 
        values = attempts
    total_count = sum(values)
    active_days = sum(count > 0 for count in values)
    #圖表的描述
    if chart_type == "ai":
        chart_details = {
            "title": f"近 {days} 天 AI 使用次數折線圖",
            "note": f"近日 AI 使用紀錄統計（{timezone.get_current_timezone_name()})",
            "summary": f"AI 使用次數：{total_count} 次　使用天數：{active_days} 天",
            "empty_message": f"近 {days} 天無 AI 使用紀錄。",
            "legend_label": "━ AI 使用次數",
            "legend_color": "#c4b5fd",
        }
    else:
        chart_details = {
            "title": f"近 {days} 天做題折線圖",
            "note": "一天內同一題目通過只算一次",
            "summary": f"提交數：{total_count}　使用天數：{active_days} 天",
            "empty_message": f"近 {days} 天無提交紀錄。",
            "legend_label": "━ 提交次數",
            "legend_color": "#7dd3fc",
        }
    #x軸
    x = list(range(days))
    #圖
    fig = Figure(figsize=(10, 3.8), dpi=140)
    #可以在背景畫圖
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    #背景顏色
    fig.patch.set_facecolor("#132b3d")
    ax.set_facecolor("#132b3d")
    ax.plot(x, values,"-o", color=chart_details["legend_color"], lw=2, ms=4)
    if chart_type == "submissions":
        ax.plot(x, solved,"--o" ,color="#34d399", lw=2, markersize=3,)
    #x軸刻度
    tick_positions = [round(index * (days - 1) / 6) for index in range(7)]
    ax.set_xticks(tick_positions)
    ax.set_xticklabels([trend[index]["label"] for index in tick_positions])
    #y軸範圍
    ax.set_ylim(0, max(4, max(values) * 1.2))
    #整數
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    #x軸範圍
    ax.set_xlim(-0.5, days - 0.5)
    #x軸y軸刻度&u刻度文字顏色
    ax.tick_params(colors="#cbd5e1")
    ax.grid(axis="y", color="#355064", alpha=0.7)
    ax.set_axisbelow(True)
    #邊框顏色
    for spine in ax.spines.values():spine.set_color("#355064")
    #x軸y軸文字
    ax.set_xlabel("日期", color="#cbd5e1", fontfamily="Microsoft JhengHei")
    if chart_type == "ai" :
        ax.set_ylabel("次數",color="#cbd5e1", fontfamily="Microsoft JhengHei",)
    else:
        ax.set_ylabel("題數",color="#cbd5e1", fontfamily="Microsoft JhengHei",)
    fig.tight_layout()
    #圖
    with BytesIO() as buffer:
        fig.savefig(buffer, format="png", facecolor=fig.get_facecolor())
        chart_image = base64.b64encode(buffer.getvalue()).decode("ascii")
    fig.clear()
    #切換圖表(題數&AI)
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse({
            "days": days,
            "chart_type": chart_type,
            "chart_details": chart_details,
            "total_count": total_count,
            "chart_image": chart_image,
            "trend_start": start_date.strftime("%Y/%m/%d"),
            "trend_end": today.strftime("%Y/%m/%d"),
            "total_attempts": sum(attempts),
            "active_days": active_days,
        }, headers={"Cache-Control": "private, no-store"})

    return render(request, "pages/submissions.html", {
        "submissions": submissions,
        "chart_image": chart_image,
        "trend": trend,
        "days": days,
        "chart_type": chart_type,
        "chart_details": chart_details,
        "total_count": total_count,
        "day_options": day_options,
        "trend_start": start_date,
        "trend_end": today,
        "total_attempts": sum(attempts),
        "active_days": active_days,
    })

class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Email")

    class Meta:
        model = User
        fields = ["email","username","password1","password2"]
    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("這個Email已經註冊過了，請直接登入，或使用忘記密碼。")
        return email        
    
def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            # 設定裡有兩個驗證後端（帳密 + Google），剛註冊的使用者沒經過 authenticate()，要指定用哪一個
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            request.session["show_onboarding"] = True
            return redirect("/")
    else:
        form = RegisterForm()
    return render(request, "registration/register.html", {"form": form})

@login_required
def set_password(request):
    # Google 註冊的帳號沒有 CodeQuest 密碼，在這裡設一組，之後也能用「帳號或 Email + 密碼」登入
    next_url = request.POST.get("next") or request.GET.get("next") or "/"
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        next_url = "/"

    # 已經有密碼的人不能用這頁改密碼，要改請走「忘記密碼」
    if request.user.has_usable_password():
        return redirect(next_url)

    if request.method == "POST":
        form = SetPasswordForm(request.user, request.POST)
        if form.is_valid():
            form.save()
            # 改了密碼 Django 會讓其他 session 失效，這行讓目前這個 session 保持登入
            update_session_auth_hash(request, form.user)
            return redirect(next_url)
    else:
        form = SetPasswordForm(request.user)

    return render(request, "registration/set_password.html", {"form": form, "next": next_url})

def _teacher_required(user):
    return (
        user.is_authenticated
        and (
            user.is_staff
            or user.is_superuser
            or user.groups.filter(name="Teachers").exists()
        )
    )
@login_required
def uploaded_avatar(request, user_id):
    from PIL import Image, UnidentifiedImageError

    profile = get_object_or_404(UserProfile, user_id=user_id, avatar_choice="custom")
    if not profile.avatar or not profile.avatar.name.startswith("avatars/"):
        raise Http404
    formats = {"PNG": "image/png", "JPEG": "image/jpeg", "GIF": "image/gif", "WEBP": "image/webp"}
    try:
        with profile.avatar.open("rb") as source:
            with Image.open(source) as image:
                content_type = formats.get(image.format)
                image.verify()
        if not content_type:
            raise Http404
        response = FileResponse(profile.avatar.open("rb"), content_type=content_type)
    except (OSError, ValueError, Image.DecompressionBombError):
        raise Http404
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


@login_required
def profile_page(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "choose_default":
            chosen = request.POST.get("avatar_choice")
            if chosen in DEFAULT_AVATAR_IDS:
                profile.avatar_choice = chosen
                profile.save()
            return redirect("profile_page")

        elif action == "upload_custom":
            form = AvatarUploadForm(request.POST, request.FILES, instance=profile)
            if form.is_valid():
                profile = form.save(commit=False)
                profile.avatar_choice = "custom"
                profile.save()
            return redirect("profile_page")

        elif action == "choose_background":
            background_id = request.POST.get("background_id", "")

            if background_id == "":
                profile.selected_background = None
            elif background_id.isdigit():
                owned = UserItem.objects.filter(
                    user=request.user,
                    item_id=background_id,
                    item__category="background",
                ).select_related("item").first()

                if owned and owned.item.image:
                    profile.selected_background = owned.item

            profile.save(update_fields=["selected_background"])
            return redirect("profile_page")
    owned_backgrounds = [owned.item for owned in 
                         UserItem.objects.filter(user=request.user,item__category="background",).select_related("item")if owned.item.image]
    return render(request, "pages/profile.html", {
        "profile": profile,
        "default_avatars": DEFAULT_AVATAR_IDS,
        "owned_backgrounds": owned_backgrounds,
        
    })

class RoleLoginView(LoginView):
    template_name = "registration/login.html"
    # 登入後優先回到 next 指定的頁面，否則回首頁。
    def get_success_url(self):
        return self.get_redirect_url() or settings.LOGIN_REDIRECT_URL

def _student_files_dir():
    submissions_dir = Path(settings.BASE_DIR) / "submissions_dir"
    submissions_dir.mkdir(exist_ok=True)
    return submissions_dir

def _safe_student_file(filename):
    submissions_dir = _student_files_dir().resolve()
    file_path = (submissions_dir / filename).resolve()
    if submissions_dir not in file_path.parents or file_path.suffix not in EDITABLE_STUDENT_FILE_TYPES:
        raise PermissionDenied
    return file_path

def _infer_level_from_filename(filename):
    parts = filename.split("_", 2)
    if len(parts) >= 2:
        return parts[0]
    return "unknown-level"

def _parent_level_for_topic(topic_id,levels_by_id):

    for level_id, chapter in levels_by_id.items():
            for topic in chapter.get("topics", []):
                if topic.get("id") == topic_id:
                    return level_id
                    
    return None


def _find_topic(topic_id, levels_by_id):
    for lvl in levels_by_id.values():
        for topic in lvl.get("topics", []):
            if topic.get("id") == topic_id:
                return topic
    return None


def _topic_variants(level, levels_by_id):
    """這一題各組的測試碼（reference.0.py、reference.1.py ... 裡的測試呼叫）；沒有分組回傳空串列。"""
    topic = _find_topic(level, levels_by_id)
    return (topic.get("test_variants") or []) if topic else []


def _variant_index(variants, id3n):
    # 有分組的題目用「學號後三碼 % 組數」決定用哪一組；同一位學生每次都會拿到同一組
    return int(id3n) % len(variants)


def _test_code_for_level(level, student_id=None, *, levels_by_id=None):
    """批改時接在學生程式後面的測試碼；student_id 是學號後三碼（_student_id3n）。"""
    if levels_by_id is None:
        levels_by_id = get_levels_by_id()
    level_data = levels_by_id.get(level)
    if level_data:
        return level_data.get("test_code")

    topic = _find_topic(level, levels_by_id)
    if topic is None:
        return None
    if topic.get("sno_reference"):
        # 學號後三碼模式：測試呼叫裡的 student_id = "student_id" 也換成這位學生的學號後三碼
        tests = topic.get("sno_tests") or ""
        return apply_student_id(tests, student_id) if student_id is not None else tests

    variants = topic.get("test_variants") or []
    if variants and student_id is not None:
        return variants[_variant_index(variants, student_id)]
    return topic.get("test_code")

def _find_reference_file(level, student_id=None):
    references_dir = Path(settings.BASE_DIR) / "references"
    candidate_levels = [level]

    levels_by_id = get_levels_by_id()
    topic = _find_topic(level, levels_by_id)
    if topic and topic.get("sno_reference"):
        # 學號後三碼模式：每個學號後三碼一份參考檔 references/<題目 id>/<後三碼>.pkl
        if student_id is None:
            return None, f"{level}.sno"
        out_dir = references_dir / level
        ref_path = sno_reference_path(out_dir, student_id)
        if not ref_path.exists():
            # 不在預先編好的範圍（例如 061）：現在替這個後三碼編一份並存起來，之後直接用
            source = Path(topic["sno_reference"])
            compile_ids_in_subprocess(source, out_dir, [int(student_id) % 1000], level, cwd=source.parent)
        return ref_path, f"{level}.{id3n_label(student_id)}"

    variants = (topic.get("test_variants") or []) if topic else []
    if variants and student_id is not None:
        # 分組的題目只用對應那一組的參考檔（<題目 id>.<組別>.pkl），不退回舊的單一參考檔
        variant_level = f"{level}.{_variant_index(variants, student_id)}"
        ref_path = references_dir / f"{variant_level}.pkl"
        return (ref_path if ref_path.exists() else None), variant_level

    parent_level = _parent_level_for_topic(level,levels_by_id)
    if parent_level and parent_level not in candidate_levels:
        candidate_levels.append(parent_level)

    if not level.endswith("-1"):
        candidate_levels.append(f"{level}-1")

    for candidate_level in candidate_levels:
        ref_path = references_dir / f"{candidate_level}.pkl"
        if ref_path.exists():
            return ref_path, candidate_level
    return None, candidate_levels[-1]


def evaluate_student_file(file_path, level=None,test_code=None, reference_path=None,std_id3n=None):
    level = level or _infer_level_from_filename(file_path.name)
    if reference_path is None:
        ref_path, reference_level = _find_reference_file(level, std_id3n)
    else:
        ref_path, reference_level = Path(reference_path), level
    if file_path.suffix not in EVALUATABLE_STUDENT_FILE_TYPES:
        return {
            "filename": file_path.name,
            "level": level,
            "passed": None,
            "steps": None,
            "messages": "此檔案類型不能使用 PyBryt 評測。",
            "feedback": [],
            
        }

    if reference_level.endswith(".sno") and std_id3n is None:
        # 學號後三碼模式的參考檔是每個後三碼一份，不知道是誰交的就沒有參考檔可以比
        return {
            "filename": file_path.name,
            "level": reference_level,
            "passed": None,
            "steps": None,
            "messages": "這一題依學號後三碼批改，缺少學號無法評測。",
            "feedback": [],
        }

    if ref_path is None:
        return {
            "filename": file_path.name,
            "level": level,
            "passed": None,
            "steps": None,
            "messages": f"找不到 {level} 或 {reference_level} 的參考答案。",
            "feedback": [],
        }

    import nbformat
    nb = nbformat.read(str(file_path), as_version=4)
    if test_code:
        #看有沒有學號
        if std_id3n is not None:
            id3n = int(std_id3n)
        elif std_id3n is None:
            id3n = None
        code = f"std_id3n = {id3n!r}\n" + test_code
        nb.cells.append(nbformat.v4.new_code_cell(code))
    
    #寫入暫存檔案給PyBryt執行
    import tempfile
    with tempfile.NamedTemporaryFile(
        suffix=".ipynb", 
        delete=False, 
        mode="w", 
        encoding="utf-8",
        dir=file_path.parent,
    ) as tmp:
        nbformat.write(nb, tmp)
        tmp_path = Path(tmp.name)

    try:
        reference = pybryt.ReferenceImplementation.load(str(ref_path))
        student_impl = pybryt.StudentImplementation(
                str(tmp_path),
                timeout=PYBRYT_EXECUTION_TIMEOUT_SECONDS,
        )
        results = student_impl.check(reference)
    finally:
        tmp_path.unlink(missing_ok=True)  # 清除暫存檔

    result_list = results if isinstance(results, list) else [results]
    first_result = result_list[0]

    feedback = []
    all_passed = True
    for result in result_list:
        if not result.correct:
            all_passed = False
        for ann_res in result.to_dict()["results"]:
            ann = ann_res["annotation"]
            satisfied = ann_res["satisfied"]
            feedback.append({
                "name": ann.get("name", "檢查點"),
                "passed": satisfied,
                "message": ann.get("success_message") if satisfied else ann.get("failure_message"),
            })

    return {
        "filename": file_path.name,
        "level": reference_level,
        "passed": all_passed,
        "steps": student_impl.footprint.num_steps,
        "messages": "\n".join(first_result.messages),
        "feedback": feedback,
    }
# 群組作業與教師參考檔轉檔
def _compile_assignment_reference(source, destination):
    """CLI worker used by manage.py; executes the teacher reference in a child process."""
    notebook = nbformat.read(source, as_version=4)
    reference = pybryt.ReferenceImplementation.compile(notebook, name="group-assignment")
    if not isinstance(reference, pybryt.ReferenceImplementation) or not reference.annotations:
        raise ValueError("參考 Notebook 必須包含一份含 pybryt.Value 等檢查點的參考答案。")
    reference.dump(destination)


def compile_notebook_reference(upload):
    storage = assignment_storage()
    Path(storage.location).mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=storage.location) as folder:
        source = Path(folder) / "reference.ipynb"
        destination = Path(folder) / "reference.pkl"
        source.write_bytes(upload.read())
        upload.seek(0)
        try:
            result = subprocess.run(
                [sys.executable, str(Path(settings.BASE_DIR) / "manage.py"),
                 "compile-assignment-reference", str(source), str(destination)],
                cwd=settings.BASE_DIR, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=120,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except subprocess.TimeoutExpired as exc:
            raise ValueError("參考 Notebook 轉檔超過 120 秒，請檢查是否有無窮迴圈或等待輸入。") from exc
        if result.returncode or not destination.exists():
            lines = (result.stderr or result.stdout).strip().splitlines()
            detail = lines[-1][:500] if lines else "未產生參考檔。"
            raise ValueError("參考 Notebook 轉檔失敗：" + detail)
        return destination.read_bytes()


def _assignment_files_root():
    """群組作業檔案的根資料夾（和作業的 FileField 用同一個位置）。"""
    return Path(GroupAssignment._meta.get_field("compiled_reference").storage.location)


def _precompile_sno_references(upload, sno_range):
    """學號後三碼模式建立作業時：替範圍內的每個學號後三碼各編一份參考檔。
    回傳暫存資料夾（裡面的 refs/ 是編好的 <後三碼>.pkl），作業存好後再搬到作業自己的資料夾。"""
    root = _assignment_files_root()
    root.mkdir(parents=True, exist_ok=True)
    folder = tempfile.mkdtemp(prefix="sno-", dir=root)
    try:
        source = Path(folder) / "reference.ipynb"
        source.write_bytes(upload.read())
        upload.seek(0)
        compile_ids_in_subprocess(source, Path(folder) / "refs", parse_id_range(sno_range),
                                  "group-assignment", cwd=settings.BASE_DIR)
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    return folder


def _assignment_sno_reference(assignment, id3n):
    """學號後三碼模式作業：這位學生那一份參考檔；不在預先編好的範圍時，現在編一份並存起來。"""
    out_dir = assignment.sno_reference_dir()
    path = sno_reference_path(out_dir, id3n)
    if not path.exists():
        compile_ids_in_subprocess(assignment.reference_file.path, out_dir, [id3n],
                                  "group-assignment", cwd=settings.BASE_DIR)
    return path


def _assignment_grading_inputs(assignment, id3n):
    """依作業的批改方式，回傳 (參考檔路徑或 None, 要用的 test.py, 批改依據的說明)。"""
    if assignment.mode == GroupAssignment.MODE_AB:
        if id3n % 2:
            reference, test_code, label = assignment.compiled_reference_b, assignment.test_code_b, "B 卷（學號後三碼單數）"
        else:
            reference, test_code, label = assignment.compiled_reference, assignment.test_code, "A 卷（學號後三碼雙數）"
        return (reference.path if reference else None), test_code, label
    if assignment.mode == GroupAssignment.MODE_SNO:
        test_code = apply_student_id(assignment.test_code, id3n)
        label = f"學號後三碼 {id3n_label(id3n)}"
        if not assignment.reference_file:
            return None, test_code, label
        return _assignment_sno_reference(assignment, id3n), test_code, label + " 的參考答案"
    reference = assignment.compiled_reference
    return (reference.path if reference else None), assignment.test_code, ""


def check_group_access(user, group):
    teacher = _teacher_required(user)
    if group.name == "Teachers" or (not teacher and not user.groups.filter(pk=group.pk).exists()):
        raise PermissionDenied
    return teacher


@login_required
def assignment_groups(request):
    teacher = _teacher_required(request.user)
    groups = Group.objects.exclude(name="Teachers")
    if not teacher:
        groups = groups.filter(user=request.user)
    return render(request, "teacher/files.html", {"teacher_page": "assignment_groups", "groups": groups.order_by("name"), "teacher": teacher})


@login_required
def group_assignments(request, group_id):
    group = get_object_or_404(Group, pk=group_id)
    teacher = check_group_access(request.user, group)
    form = GroupAssignmentForm()
    if request.method == "POST":
        if not teacher:
            raise PermissionDenied
        form = GroupAssignmentForm(request.POST, request.FILES)
        valid = form.is_valid()
        compiled = compiled_b = None
        sno_folder = None
        mode = form.cleaned_data.get("mode") if valid else None
        # 有上傳教師參考答案才需要轉成 PyBryt 參考檔；只有 test.py 的作業由 test.py 自行判分
        if valid and form.cleaned_data.get("reference_file"):
            try:
                if mode == GroupAssignment.MODE_SNO:
                    # 學號後三碼模式：先替範圍內（預設 001～060）的每個後三碼各編一份
                    sno_folder = _precompile_sno_references(form.cleaned_data["reference_file"], form.cleaned_data["sno_range"])
                else:
                    compiled = compile_notebook_reference(form.cleaned_data["reference_file"])
            except ValueError as exc:
                form.add_error("reference_file", str(exc))
                valid = False
        if valid and mode == GroupAssignment.MODE_AB and form.cleaned_data.get("reference_file_b"):
            try:
                compiled_b = compile_notebook_reference(form.cleaned_data["reference_file_b"])
            except ValueError as exc:
                form.add_error("reference_file_b", str(exc))
                valid = False
        if not valid and sno_folder:
            shutil.rmtree(sno_folder, ignore_errors=True)
        if valid:
            assignment = form.save(commit=False)
            assignment.group = group
            assignment.created_by = request.user
            assignment.test_code = form.cleaned_data.get("test_file") or ""
            assignment.test_code_b = form.cleaned_data.get("test_file_b") or ""
            try:
                if compiled is not None:
                    assignment.compiled_reference.save("reference.pkl", ContentFile(compiled), save=False)
                if compiled_b is not None:
                    assignment.compiled_reference_b.save("reference.pkl", ContentFile(compiled_b), save=False)
                assignment.save()
                if sno_folder:
                    shutil.move(str(Path(sno_folder) / "refs"), str(assignment.sno_reference_dir()))
            except Exception:
                for field in [assignment.prompt_file, assignment.reference_file, assignment.compiled_reference,
                              assignment.reference_file_b, assignment.compiled_reference_b]:
                    if field and getattr(field, "_committed", False):
                        field.delete(save=False)
                if assignment.pk:
                    assignment.delete()
                raise
            finally:
                if sno_folder:
                    shutil.rmtree(sno_folder, ignore_errors=True)
            messages.success(request, "作業已建立，群組成員現在可以繳交作業。")
            return redirect("group_assignment_detail", assignment_id=assignment.pk)
    return render(request, "teacher/files.html", {
        "teacher_page": "group_assignments",
        "group": group, "teacher": teacher, "form": form, "assignments": group.assignments.all(),
    })


PENDING_RESULT = {"passed": None, "pending": True, "messages": "已儲存，尚未批改。", "feedback": []}


def _submission_notebook(upload):
    """把上傳的作業存成 Notebook：.py 會自動轉檔，並記下原始檔名（test.py 批改時用來判斷學號）。"""
    name = Path(upload.name).name
    raw = upload.read()
    upload.seek(0)
    if Path(name).suffix.lower() == ".py":
        notebook = build_notebook([(name, decode_source(raw))])
    else:
        notebook = nbformat.reads(raw.decode("utf-8-sig"), as_version=4)
    notebook.metadata[SOURCE_NAME_KEY] = name
    return ContentFile(nbformat.writes(notebook).encode("utf-8"), name="submission.ipynb")


def _batch_upload_submissions(request, assignment):
    """整批上傳：檔名開頭的學號對應到群組成員的帳號；只儲存、不批改（批改由「全部批改」逐一進行）。"""
    members = {user.username.casefold(): user for user in assignment.group.user_set.all()}
    saved, unmatched, invalid = 0, [], []
    for upload in request.FILES.getlist("files"):
        name = Path(upload.name).name
        try:
            validate_assignment_upload(upload, {".ipynb", ".py"})
        except forms.ValidationError as error:
            invalid.append(f"{name}（{error.messages[0]}）")
            continue
        student = members.get(detect_student_id(name, Path(name).stem).casefold())
        if student is None:
            unmatched.append(name)
            continue
        AssignmentSubmission.objects.create(
            assignment=assignment, student=student, uploaded_by=request.user,
            notebook=_submission_notebook(upload), result=dict(PENDING_RESULT),
        )
        saved += 1
    if saved:
        messages.success(request, f"已儲存 {saved} 份作業，尚未批改；請按「全部批改」。")
    if unmatched:
        messages.warning(request, "這些檔案的檔名對不到群組成員的帳號，沒有儲存：" + "、".join(unmatched))
    if invalid:
        messages.warning(request, "這些檔案無法使用，沒有儲存：" + "、".join(invalid))
    if not (saved or unmatched or invalid):
        messages.warning(request, "沒有選擇任何檔案。")


def grade_submission(submission):
    assignment = submission.assignment
    try:
        id3n = _student_id3n(submission.student)
        reference_path, test_code, basis = _assignment_grading_inputs(assignment, id3n)
        if reference_path:
            result = evaluate_student_file(
                Path(submission.notebook.path), level=f"assignment-{submission.assignment_id}",
                test_code=test_code,
                std_id3n=id3n,
                reference_path=reference_path,
            )
        else:
            # 沒有 PyBryt 參考檔的作業：由 test.py 自己執行學生程式並判分
            result = run_test_script(
                Path(submission.notebook.path), test_code,
                student_id=submission.student.username, user_id=submission.student_id,
                cache_dir=Path(assignment_storage().location) / "cache" / str(submission.assignment_id),
            )
        if basis:
            # 讓學生和老師看得出這份是用哪一卷／哪個學號後三碼批改的
            result["basis"] = basis
            result["messages"] = f"批改依據：{basis}\n" + (result.get("messages") or "")
    except Exception as exc:
        result = {"passed": None, "messages": f"批改未完成，可請教師重新批改。原因：{str(exc)[:500]}", "feedback": []}
    submission.result = result
    submission.save(update_fields=["result"])


@login_required
def group_assignment_detail(request, assignment_id):
    assignment = get_object_or_404(GroupAssignment.objects.select_related("group"), pk=assignment_id)
    teacher = check_group_access(request.user, assignment.group)
    form = AssignmentSubmissionForm(group=assignment.group, teacher=teacher)
    if request.method == "POST":
        if request.POST.get("action") == "regrade":
            if not teacher:
                raise PermissionDenied
            submission_id = request.POST.get("submission", "")
            if not submission_id.isdigit():
                raise Http404
            submission = get_object_or_404(assignment.submissions, pk=submission_id)
            grade_submission(submission)
            messages.success(request, "已重新批改，請查看下方結果。")
            return redirect("group_assignment_detail", assignment_id=assignment.pk)
        if request.POST.get("action") == "batch_upload":
            if not teacher:
                raise PermissionDenied
            _batch_upload_submissions(request, assignment)
            return redirect("group_assignment_detail", assignment_id=assignment.pk)
        form = AssignmentSubmissionForm(request.POST, request.FILES, group=assignment.group, teacher=teacher)
        if form.is_valid():
            submission = AssignmentSubmission.objects.create(
                assignment=assignment, uploaded_by=request.user,
                student=form.cleaned_data["student"] if teacher else request.user,
                notebook=_submission_notebook(form.cleaned_data["notebook"]),
            )
            grade_submission(submission)
            messages.success(request, "作業已儲存，請查看下方批改結果。")
            return redirect("group_assignment_detail", assignment_id=assignment.pk)
    submissions = assignment.submissions.select_related("student", "uploaded_by")
    if not teacher:
        submissions = submissions.filter(student=request.user)
    return render(request, "teacher/files.html", {
        "teacher_page": "assignment_detail",
        "assignment": assignment, "teacher": teacher, "form": form, "submissions": submissions,
        # 「全部批改」只批改每位學生最新的一份
        "latest_ids": {submission.pk for submission in _latest_submissions(assignment).values()},
    })


def _latest_submissions(assignment):
    """{學生 id: 最新的一份繳交}。"""
    latest = {}
    for submission in assignment.submissions.select_related("student"):   # 預設依繳交時間由新到舊
        latest.setdefault(submission.student_id, submission)
    return latest


def _result_label(result):
    if result is None:
        return "未繳交"
    if result.get("pending"):
        return "尚未批改"
    return {True: "通過", False: "未通過"}.get(result.get("passed"), "批改未完成")


def _score_text(result):
    return f"{result['score']:g} / {result['full']:g}" if result and result.get("full") else ""


@login_required
@require_POST
def assignment_submission_grade(request, submission_id):
    """批改一份繳交並回傳 JSON；「全部批改」會逐一呼叫，避免一次請求跑太久。"""
    submission = get_object_or_404(
        AssignmentSubmission.objects.select_related("assignment__group", "student"), pk=submission_id)
    if not check_group_access(request.user, submission.assignment.group):
        raise PermissionDenied
    grade_submission(submission)
    result = submission.result
    return JsonResponse({
        "passed": result.get("passed"), "score": result.get("score"), "full": result.get("full"),
        "messages": result.get("messages", ""),
    })


@login_required
def assignment_results(request, assignment_id):
    """下載這份作業的批改結果（純文字）：每位群組成員最新一份繳交的結果；?detail=1 會附上詳細紀錄。"""
    assignment = get_object_or_404(GroupAssignment.objects.select_related("group"), pk=assignment_id)
    if not check_group_access(request.user, assignment.group):
        raise PermissionDenied
    detail = request.GET.get("detail") == "1"
    latest = _latest_submissions(assignment)
    members = list(assignment.group.user_set.order_by("username"))
    # 學號後三碼模式和 A/B 卷多一欄「批改依據」（哪一卷／哪個學號後三碼）
    show_basis = assignment.mode != GroupAssignment.MODE_SINGLE

    lines = [
        f"作業：{assignment.title}（群組：{assignment.group.name}）",
        f"批改方式：{assignment.get_mode_display()}",
        f"產生時間：{timezone.localtime().strftime('%Y-%m-%d %H:%M')}",
        f"已繳交 {sum(member.pk in latest for member in members)} / {len(members)} 人",
        "",
        "===== 總表 =====",
        "\t".join(["學號", "結果", "得分", "繳交時間"] + (["批改依據"] if show_basis else [])),
    ]
    for member in members:
        submission = latest.get(member.pk)
        result = submission.result if submission else None
        submitted = timezone.localtime(submission.submitted_at).strftime("%Y-%m-%d %H:%M") if submission else ""
        row = [member.username, _result_label(result), _score_text(result), submitted]
        if show_basis:
            row.append((result or {}).get("basis", ""))
        lines.append("\t".join(row))

    lines += ["", "===== 各學生明細 ====="]
    for member in members:
        submission = latest.get(member.pk)
        lines += ["", f"---------- {member.username} ----------"]
        if submission is None:
            lines.append("未繳交")
            continue
        result = submission.result
        lines.append(f"結果：{_result_label(result)}" + (f"　得分：{_score_text(result)}" if _score_text(result) else ""))
        if result.get("messages"):
            lines.append(result["messages"])
        for item in result.get("feedback", []):
            mark = {True: "✔", False: "✘"}.get(item.get("passed"), "—")
            score = f"（{item['score']:g} / {item['full']:g}）" if item.get("full") else ""
            lines.append(f"[{mark}] {item.get('name', '')}{score}")
            if item.get("message"):
                lines += ["      " + part for part in item["message"].splitlines()]
        if detail and result.get("log"):
            lines += ["", "····· 詳細紀錄 ·····", result["log"].rstrip()]

    response = HttpResponse("\r\n".join("\n".join(lines).splitlines()) + "\r\n",
                            content_type="text/plain; charset=utf-8")
    response.content = b"\xef\xbb\xbf" + response.content   # 加上 BOM，記事本才不會把中文顯示成亂碼
    response["Content-Disposition"] = content_disposition_header(True, f"批改結果-{assignment.title}.txt")
    return response


@login_required
def assignment_download(request, assignment_id, kind):
    assignment = get_object_or_404(GroupAssignment.objects.select_related("group"), pk=assignment_id)
    teacher = check_group_access(request.user, assignment.group)
    if kind == "prompt":
        field, filename = assignment.prompt_file, f"題目-{assignment.pk}"
    elif kind == "reference" and teacher:
        field, filename = assignment.reference_file, f"參考檔-{assignment.pk}"
    elif kind == "reference_b" and teacher:
        field, filename = assignment.reference_file_b, f"參考檔B卷-{assignment.pk}"
    elif kind in ("test", "test_b") and teacher:
        code = assignment.test_code if kind == "test" else assignment.test_code_b
        if not code:
            raise Http404
        response = HttpResponse(code, content_type="text/x-python; charset=utf-8")
        suffix = "" if kind == "test" else "-B"
        response["Content-Disposition"] = f'attachment; filename="test-{assignment.pk}{suffix}.py"'
        return response
    else:
        raise PermissionDenied
    if not field:
        raise Http404
    return FileResponse(field.open("rb"), as_attachment=True, filename=filename + Path(field.name).suffix)


@login_required
def assignment_submission_download(request, submission_id):
    submission = get_object_or_404(AssignmentSubmission.objects.select_related("assignment__group"), pk=submission_id)
    teacher = check_group_access(request.user, submission.assignment.group)
    if not teacher and submission.student_id != request.user.pk:
        raise PermissionDenied
    return FileResponse(submission.notebook.open("rb"), as_attachment=True, filename=f"作業-{submission.pk}.ipynb")


@login_required
def assignment_reference_example(request):
    if not _teacher_required(request.user):
        raise PermissionDenied
    notebook = nbformat.v4.new_notebook(cells=[
        nbformat.v4.new_markdown_cell("# 教師參考答案\n後台會執行此 Notebook 並產生 PyBryt 參考檔。學生 Notebook 應包含相同測資的呼叫，才能比對執行結果。"),
        nbformat.v4.new_code_cell("import pybryt\n\ndef value(x, y):\n    return x * y if x > 0 and y > 0 else 'ERROR'"),
        nbformat.v4.new_code_cell("result1 = value(26, 6)\nresult2 = value(5, 0)"),
        nbformat.v4.new_code_cell("pybryt.Value(result1, name='一般乘法', success_message='乘法正確', failure_message='請檢查 value(26, 6)')\npybryt.Value(result2, name='零值處理', success_message='零值處理正確', failure_message='請檢查零值處理')"),
    ])
    response = HttpResponse(nbformat.writes(notebook), content_type="application/x-ipynb+json")
    response["Content-Disposition"] = 'attachment; filename="reference-example.ipynb"'
    return response


@login_required
def teacher_groups(request):
    if not _teacher_required(request.user):
        raise PermissionDenied

    groups = Group.objects.exclude(name="Teachers").order_by("name")
    selected_id = request.POST.get("group") if request.method == "POST" else request.GET.get("group")
    selected = get_object_or_404(groups, pk=selected_id) if str(selected_id or "").isdigit() else None
    group_form = TeacherGroupForm()
    add_form = TeacherGroupMembersForm(group=selected, prefix="add") if selected else None
    remove_form = TeacherGroupMembersForm(group=selected, removing=True, prefix="remove") if selected else None

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "create":
            group_form = TeacherGroupForm(request.POST)
            if group_form.is_valid():
                selected = group_form.save()
                messages.success(request, "群組已建立，可以開始加入使用者。")
                return redirect(f"{reverse('teacher_groups')}?group={selected.pk}")
        elif action in {"add", "remove"} and selected:
            form = TeacherGroupMembersForm(
                request.POST, group=selected, removing=action == "remove", prefix=action,
            )
            if form.is_valid():
                users = list(form.cleaned_data["users"])
                if action == "add":
                    selected.user_set.add(*users)
                else:
                    selected.user_set.remove(*users)
                messages.success(request, f"已{'加入' if action == 'add' else '移除'} {len(users)} 位使用者。")
                return redirect(f"{reverse('teacher_groups')}?group={selected.pk}")
            if action == "add":
                add_form = form
            else:
                remove_form = form
        else:
            raise PermissionDenied("請選擇有效的群組與操作。")

    return render(request, "teacher/files.html", {
        "teacher_page": "groups",
        "groups": groups.annotate(member_count=Count("user")),
        "selected": selected, "group_form": group_form,
        "add_form": add_form, "remove_form": remove_form,
    })


#老師查看檔案畫面
@login_required
def teacher_files(request):
    if not _teacher_required(request.user):
        raise PermissionDenied

    groups = list(Group.objects.exclude(name="Teachers").order_by("name"))
    selected_group = request.GET.get("group", "").strip()
    selected_user = request.GET.get("user", "").strip()
    users_query = User.objects.order_by("username")
    submissions = Submission.objects.all()

    if selected_group:
        if selected_group not in {str(group.pk) for group in groups}:
            raise PermissionDenied("找不到可篩選的群組")
        users_query = users_query.filter(groups__id=selected_group).distinct()
        submissions = submissions.filter(user__groups__id=selected_group)

    users = list(users_query)
    if selected_user:
        if selected_user not in {str(user.pk) for user in users}:
            raise PermissionDenied("找不到該使用者")
        submissions = submissions.filter(user_id=selected_user)

    filenames = None
    if selected_group or selected_user:
        filenames = set(submissions.values_list("filename", flat=True))

    submissions_dir = _student_files_dir()

    files = [
        {
            "name": path.relative_to(submissions_dir).as_posix(),
            "size": path.stat().st_size,
            "modified_at": datetime.fromtimestamp(path.stat().st_mtime),
            "can_review": path.suffix in EVALUATABLE_STUDENT_FILE_TYPES,
        }
        #找notebook的檔案
        for path in submissions_dir.rglob("*.ipynb")
        if path.is_file() and path.suffix in EDITABLE_STUDENT_FILE_TYPES
        and (filenames is None or path.relative_to(submissions_dir).as_posix() in filenames)
    ]
    files.sort(key=lambda item: item["modified_at"], reverse=True)
    return render(request, "teacher/files.html", {
        "teacher_page": "files",
        "files": files,
        "review_results": [],
        "groups": groups,
        "users": users,
        "selected_group": selected_group,
        "selected_user": selected_user,
    })
def _student_id_for_file(file_path):
    """提交檔放在 submissions_dir/<使用者 id>/；不在這種資料夾裡的舊檔改查提交紀錄，查不到回傳 None。"""
    folder = file_path.parent.name
    if folder.isdigit():
        return int(folder)
    return Submission.objects.filter(filename=file_path.name).values_list("user_id", flat=True).first()


def _review_student_file(file_path):
    """教師重新評測一個提交檔，回傳 (評測結果, 是否順利跑完評測)。"""
    level = _infer_level_from_filename(file_path.name)
    result = {"filename": file_path.name, "level": level, "passed": None, "steps": None, "feedback": []}
    try:
        owner_id = _student_id_for_file(file_path)
        owner = User.objects.filter(pk=owner_id).first() if owner_id is not None else None
        if owner is None:
            # 測資是依學號後三碼產生的，不知道是誰交的就沒辦法評測
            result["messages"] = "找不到這個檔案是哪位學生提交的，無法用該學生的測資評測。"
            return result, False
        id3n = _student_id3n(owner)
        return evaluate_student_file(file_path, level, _test_code_for_level(level, id3n), std_id3n=id3n), True
    except Exception as e:
        result.update(passed=False, messages=f"評測錯誤：{str(e)}")
        return result, False


#老師審查、評測檔案（會執行學生的程式，所以只接受 POST）
@login_required
@require_POST
def teacher_review_one_file(request, filename):
    if not _teacher_required(request.user):
        raise PermissionDenied

    file_path = _safe_student_file(filename)
    if not file_path.exists() or not file_path.is_file():
        raise PermissionDenied

    result, _ = _review_student_file(file_path)
    return JsonResponse(result)

@login_required
def teacher_file_edit(request, filename):
    if not _teacher_required(request.user):
        raise PermissionDenied

    file_path = _safe_student_file(filename)
    if not file_path.exists() or not file_path.is_file():
        raise PermissionDenied
    message = ""
    review_result = None
    if request.method == "POST":
        review_result, completed = _review_student_file(file_path)
        message = "已完成 PyBryt 評測。" if completed else "PyBryt 評測失敗。"

    content = file_path.read_text(encoding="utf-8")
    return render(
        request,
        "teacher/file_edit.html",
        {
            "filename": file_path.name,
            "content": content,
            "message": message,
            "review_result": review_result,
        },
    )

# 上傳多個 .py → 轉成 .ipynb 回傳（合併成一本，或各自轉換後打包 zip）
# 開放給所有登入的使用者；上傳的程式碼只當文字切成 cell，伺服器不會執行、也不會存檔。
PY2IPYNB_MAX_FILES = 50
PY2IPYNB_MAX_FILE_BYTES = 1 * 1024 * 1024  # 單檔 1MB

@login_required
@require_POST
def py_to_ipynb(request):
    uploads = request.FILES.getlist("files")
    if not uploads:
        return JsonResponse({"error": "請選擇至少一個 .py 檔"}, status=400)
    if len(uploads) > PY2IPYNB_MAX_FILES:
        return JsonResponse({"error": f"一次最多 {PY2IPYNB_MAX_FILES} 個檔案"}, status=400)

    sources = []
    for f in uploads:
        name = Path(f.name).name  # 去掉瀏覽器可能帶的路徑
        if Path(name).suffix.lower() != ".py":
            return JsonResponse({"error": f"{name} 不是 .py 檔"}, status=400)
        if f.size > PY2IPYNB_MAX_FILE_BYTES:
            return JsonResponse({"error": f"{name} 超過 1MB"}, status=400)
        try:
            sources.append((name, decode_source(f.read())))
        except UnicodeDecodeError:
            return JsonResponse({"error": f"{name} 編碼無法辨識（請存成 UTF-8）"}, status=400)

    sources.sort(key=lambda s: natural_key(s[0]))
    label = request.POST.get("label") == "1"

    if request.POST.get("mode") == "each":
        buf = BytesIO()
        used_names = set()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for name, src in sources:
                stem = Path(name).stem
                out_name, n = f"{stem}.ipynb", 2
                while out_name in used_names:  # 不同資料夾選到同名檔時避免 zip 內檔名重複
                    out_name, n = f"{stem} ({n}).ipynb", n + 1
                used_names.add(out_name)
                zf.writestr(out_name, nbformat.writes(build_notebook([(name, src)], label)))
        buf.seek(0)
        return FileResponse(buf, as_attachment=True, filename="notebooks.zip",
                            content_type="application/zip")

    nb = build_notebook(sources, label)
    out_name = Path(sources[0][0]).stem + ".ipynb" if len(sources) == 1 else "merged.ipynb"
    buf = BytesIO(nbformat.writes(nb).encode("utf-8"))
    return FileResponse(buf, as_attachment=True, filename=out_name,
                        content_type="application/x-ipynb+json")

#商店購買
@login_required
def shop(request,item_id):
    if not getattr(settings, "SHOP_ENABLED", False):
        return JsonResponse({"error":"商店目前暫停開放"},status=503)
    if request.method != "POST":
        return JsonResponse({"error":"不允許"},status=405)
    profile, created = UserProfile.objects.get_or_create(user=request.user)

    try:
        item = ShopItem.objects.get(id=item_id, is_active=True, category__in=SUPPORTED_SHOP_CATEGORIES)
    except ShopItem.DoesNotExist:
        return JsonResponse({"error":"找不到商品"},status=404)
    if UserItem.objects.filter(user=request.user,item=item).exists():
        return JsonResponse({"error":"你已經購買這件物品"},status=400)
    try:
        # 扣點與建立擁有紀錄要一起成功或一起失敗；「點數夠才扣」交給資料庫一次判斷，連點也不會重複扣
        with transaction.atomic():
            paid = UserProfile.objects.filter(pk=profile.pk, points__gte=item.price).update(points=F("points") - item.price)
            if not paid:
                return JsonResponse({"error":"你沒有可以支付這件物品的費用"},status=400)
            UserItem.objects.create(user=request.user,item=item)
    except IntegrityError:
        return JsonResponse({"error":"你已經購買這件物品"},status=400)
    profile.refresh_from_db(fields=["points"])

    return JsonResponse({
        "message":"購買成功",
        "points":profile.points,
        "item":{
            "id":item.id,
            "name":item.name,
            "price":item.price,
        }
    })



def _fixed_ai_code(level, topic):
    """取得本題固定的 AI 程式碼；第一次有人問這題時才產生並存起來，所有學生共用同一段。"""
    saved = AiTopicCode.objects.filter(topic_id=topic["id"]).first()
    if saved:
        return saved.code

    response = client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=16000,
        system=build_ai_code_prompt(level, topic),
        # 要在心裡逐一驗證埋的錯誤，思考預算給多一點；每題只會跑一次
        thinking={"type": "enabled", "budget_tokens": 4096},
        messages=[{"role": "user", "content": "請寫出本題的程式碼。"}],
    )
    code = clean_ai_reply("".join(
        block.text for block in response.content if block.type == "text"
    ))
    if not code:
        return None
    # 兩個人同時第一次問同一題時，以先存進去的那段為準
    saved, _ = AiTopicCode.objects.get_or_create(topic_id=topic["id"], defaults={"code": code})
    return saved.code


def _claim_ai_chat_use(user):
    """呼叫模型前先佔用一次 AI 使用額度，回傳 (usage, "free" / "paid" / None)。

    「還有免費次數」和「點數夠才扣」都交給資料庫一次判斷，
    同時送出好幾個問題也不會多拿免費次數，或把點數扣成負的。
    """
    usage, _ = AiChatUsage.objects.get_or_create(user=user, date=timezone.localdate())
    profile, _ = UserProfile.objects.get_or_create(user=user)
    if AiChatUsage.objects.filter(pk=usage.pk, count__lt=AI_CHAT_FREE_DAILY_LIMIT).update(count=F("count") + 1):
        return usage, "free"
    with transaction.atomic():
        paid = UserProfile.objects.filter(
            pk=profile.pk, points__gte=AI_CHAT_POINT_COST
        ).update(points=F("points") - AI_CHAT_POINT_COST)
        if not paid:
            return usage, None
        AiChatUsage.objects.filter(pk=usage.pk).update(count=F("count") + 1)
    return usage, "paid"


def _refund_ai_chat_use(usage, claim):
    """AI 沒有產生回答時，把先佔用的次數（和點數）還回去。"""
    with transaction.atomic():
        AiChatUsage.objects.filter(pk=usage.pk, count__gt=0).update(count=F("count") - 1)
        if claim == "paid":
            UserProfile.objects.filter(user_id=usage.user_id).update(points=F("points") + AI_CHAT_POINT_COST)


@login_required
def ai_chat(request):
    if request.method =="POST":
        usage = claim = None
        answered = False
        try:
            data = json.loads(request.body)
            user_message = data.get("message", "")
            if not user_message:
                return JsonResponse({"error":"輸入內容不能為空"},status=400)

            # 先佔用次數（或扣點）再問 AI；沒有得到回答時，最下面的 finally 會還回去
            usage, claim = _claim_ai_chat_use(request.user)
            if claim is None:
                return JsonResponse(
                    {"error": f"今日免費次數已用完，且點數不足（需要 {AI_CHAT_POINT_COST} 點）。"},
                    status=402,
                )

            # 依目前關卡與題目決定 AI 協助程度；關卡資料一律由後端查，不採用前端傳來的難度
            levels_by_id = get_levels_by_id()
            level = levels_by_id.get(data.get("level_id") or "")
            topic = None
            topic_id = data.get("topic_id") or ""
            parent_level_id = _parent_level_for_topic(topic_id, levels_by_id) if topic_id else None
            if parent_level_id:
                level = levels_by_id[parent_level_id]
                topic = next(t for t in level["topics"] if t.get("id") == topic_id)
            try:
                fixed_code = None
                if needs_fixed_code(level, topic):
                    fixed_code = _fixed_ai_code(level, topic)
                    if not fixed_code:
                        return JsonResponse({"error": "AI 這次沒有產生回答，請再問一次（不會扣次數）。"}, status=502)
                # AI 要看到學生那一組的題目說明；固定程式碼則全班共用一段（兩組題目要求相同，只有數字不同）
                system_prompt, help_level = build_ai_system_prompt(level, _topic_for_user(topic, request.user), fixed_code)
                response = client.messages.create(
                    model="claude-haiku-4-5",
                    # budget_tokens 只是建議值，思考可能超過；max_tokens 要留足空間，否則回答會被切掉或變成空的
                    max_tokens=16000,
                    system=system_prompt,
                    thinking={"type": "enabled", "budget_tokens": 1024},
                    messages=[{"role": "user", "content": user_message}],
                )
            except Exception as model_err:
                err_msg = str(model_err)
                if "overloaded" in err_msg.lower() or "529" in err_msg or "503" in err_msg:
                    return JsonResponse({"error":"模型忙碌中，請稍後再試。"},status=503)
                raise

            reply_text = clean_ai_reply("".join(
                block.text for block in response.content if block.type == "text"
            ))
            if fixed_code:
                reply_text = reply_text.replace(FIXED_CODE_PLACEHOLDER, fixed_code)
            # 沒有產生回答時直接回錯誤，不扣免費次數和點數
            if not reply_text:
                return JsonResponse({"error": "AI 這次沒有產生回答，請再問一次（不會扣次數）。"}, status=502)

            answered = True
            usage.refresh_from_db(fields=["count"])
            profile = UserProfile.objects.get(user=request.user)

            remaining_free = max(AI_CHAT_FREE_DAILY_LIMIT - usage.count, 0)
            return JsonResponse({
                "reply": reply_text,
                "remaining_free_uses": remaining_free,
                "points": profile.points,
                "help_level": help_level,
            })
        
        except json.JSONDecodeError:
            return JsonResponse({"error":"無效的 JSON 格式"},status=400)
        
        except anthropic.AuthenticationError:
            return JsonResponse({"error":"Claude API 驗證失敗，請檢查 API Key。"},status=500)
        except anthropic.APIError:
            return JsonResponse({"error":"Claude API 暫時無法使用，請稍後再試。"},status=502)
        finally:
            if claim and not answered:
                _refund_ai_chat_use(usage, claim)
            
    today = timezone.localdate()
    usage, _ = AiChatUsage.objects.get_or_create(user=request.user, date=today)
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    remaining_free = max(AI_CHAT_FREE_DAILY_LIMIT - usage.count, 0)
    return render(request, 'ai/ai_chat.html', {
        "remaining_free_uses": remaining_free,
        "points": profile.points,
        "free_daily_limit": AI_CHAT_FREE_DAILY_LIMIT,
    })
    
def _record_timed_completion(user, challenge_id, received_at):
    attempt = LevelAttempt.objects.select_for_update().filter(
        user=user, level=challenge_id, started_at__lte=received_at,
    ).first()
    if attempt is None:
        return None

    duration = received_at - attempt.started_at
    LevelCompletion.objects.create(user=user, level=challenge_id, duration=duration)
    attempt.delete()
    return duration


def submit_solution(request):
    if request.method != "POST":
        return JsonResponse({"message": "Only POST requests are accepted."}, status=405)

    if not request.user.is_authenticated:
        return JsonResponse({"message": "請先登入才能提交關卡。"}, status=401)


    received_at = timezone.now()
    raw_level = request.POST.get("level", "unknown-level").replace("/", "-").replace("\\", "-")
    level = raw_level

    # 檔名裡的名字一律用登入帳號，不採用前端傳來的值，避免冒用別人的名字
    player = request.user.username
    player_id = request.user.id
    notebook_json = request.POST.get("notebook", "").strip()

    levels_by_id = get_levels_by_id()
    parent_level_id = _parent_level_for_topic(level, levels_by_id) or level

    unlock_status = get_unlock_status(request.user, levels_by_id)
    level_unlock_info = unlock_status.get(parent_level_id)
    if level_unlock_info and not level_unlock_info["unlocked"]:
        return JsonResponse({"message": "此關卡尚未解鎖，無法提交。"}, status=403)
    
    if not notebook_json:
        return JsonResponse({"message": "請先輸入要提交的程式碼。"}, status=400)

    try:
        notebook_data = json.loads(notebook_json)
    except json.JSONDecodeError:
        return JsonResponse({"message": "Notebook 格式錯誤。"}, status=400)

    submitted_at = datetime.now().strftime("%Y%m%d-%H%M%S")
    submissions_dir = Path(settings.BASE_DIR) / "submissions_dir" / str(player_id)
    submissions_dir.mkdir(parents=True,exist_ok=True)
    filename = f"{level}_{player}_{submitted_at}.ipynb"
    file_path = submissions_dir / filename
    file_path.write_text(
        json.dumps(notebook_data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    try:
        # 測資（分組或個人化）都依學號後三碼決定；提交檔的資料夾仍用帳號編號（player_id），教師重新批改時靠它找學生
        id3n = _student_id3n(request.user)
        test_code = _test_code_for_level(level, id3n, levels_by_id=levels_by_id)
        review_result = evaluate_student_file(file_path, level, test_code, std_id3n=id3n)
        all_passed = review_result["passed"]
        reward_points = 0
        total_points = None
        daily_point = 0
        day_complete = None
        topic_duration = None

        if request.user.is_authenticated:
            #更改資料，有問題就回復紀錄
            with transaction.atomic():
                profile, created = UserProfile.objects.get_or_create(user=request.user)
                today = timezone.localdate()
                already_passed = Submission.objects.filter(
                    user=request.user,
                    level=level,
                    passed=True,
                ).exists()

                if all_passed:
                    if not already_passed:
                        reward_points = 10

                    # 通過測試才計入每日任務，同一題每天只建立一次紀錄。
                    _, goal_created = DailyGoal.objects.get_or_create(
                        user=request.user,
                        date=today,
                        level=level,
                    )
                    if goal_created:
                        final_count = DailyGoal.objects.filter(
                            user=request.user,
                            date=today,
                        ).count()
                        daily_point = Day_Goal_Point.get(final_count, 0)

                add_point = reward_points + daily_point
                if add_point:
                    UserProfile.objects.filter(pk=profile.pk).update(points=F("points") + add_point)
                profile.refresh_from_db(fields=["points"])
                total_points = profile.points

                Submission.objects.create(
                    user=request.user,
                    level=level,
                    filename=f"{player_id}/{filename}",
                    passed=all_passed,
                )

                if all_passed and _is_timed_challenge(level, parent_level_id, levels_by_id):
                    topic_duration = _record_timed_completion(request.user, level, received_at)

                #顯示使用者今日完成題數最多三筆
                day_complete = min(DailyGoal.objects.filter(
                    user=request.user,
                    date=today,
                ).count(), 3)

        if all_passed is None:
            # 沒有評測（例如找不到這一題的參考答案），不是學生答錯
            message = f"這一題目前無法評測，請通知老師。（{review_result['messages']}）"
        else:
            message = "全部通過！" if all_passed else "部分未通過"

        return JsonResponse({
            "message": message,
            "filename": filename,
            "passed": all_passed,
            "reward_points": reward_points,
            "total_points": total_points,
            "steps": review_result["steps"],
            "messages": review_result["messages"],
            "feedback": review_result["feedback"],
            "daily_point": daily_point,
            "day_complete": day_complete,
            "topic_completion_seconds": topic_duration.total_seconds() if topic_duration is not None else None,
        })

    except TimeoutError:
        # 學生的程式跑太久被中斷，算一次未通過的提交
        Submission.objects.create(user=request.user, level=level, filename=f"{player_id}/{filename}", passed=False)
        return JsonResponse({
            "message": f"程式執行超過 {PYBRYT_EXECUTION_TIMEOUT_SECONDS} 秒被中斷，請檢查是否有無窮迴圈或在等待 input()。",
            "filename": filename,
            "passed": False,
            "feedback": []
        })
    except Exception:
        # 詳細錯誤只寫進伺服器紀錄；提交紀錄照樣建立（passed=None 表示沒有評測結果），教師才找得到這個檔案
        logger.exception("評測失敗：%s/%s", player_id, filename)
        Submission.objects.create(user=request.user, level=level, filename=f"{player_id}/{filename}", passed=None)
        return JsonResponse({
            "message": "已儲存你的程式，但評測時發生錯誤。請稍後再提交一次；如果一直失敗請通知老師。",
            "filename": filename,
            "passed": None,
            "feedback": []
        }, status=500)



