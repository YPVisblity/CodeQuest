"""
URL configuration for mysite project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
import sys
from django.urls import path, include, re_path
from django.contrib.staticfiles.views import serve as serve_staticfiles
from pages import views as page_views


urlpatterns = [
    path('', page_views.home, name='home'),
    path('submit-solution/', page_views.submit_solution, name='submit_solution'),
    path(
        'accounts/login/',
        page_views.RoleLoginView.as_view(),
        name='login',
    ),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('session/keepalive/', page_views.session_keepalive, name='session_keepalive'),
    path('ai-chat/', page_views.ai_chat, name='ai_chat'),
    path('admin/', admin.site.urls),
    path("accounts/register/", page_views.register, name="register"),
    path("my-submissions/", page_views.my_submissions, name="submissions"),
    path("tools/py-to-ipynb/", page_views.py_to_ipynb, name="py_to_ipynb"),
    path("shop/items/<int:item_id>/buy/",page_views.shop,name="buy_shop_item"),

    path("teacher/files/", page_views.teacher_files, name="teacher_files"),
    path("teacher/groups/", page_views.teacher_groups, name="teacher_groups"),
    path("assignments/", page_views.assignment_groups, name="assignment_groups"),
    path("assignments/reference-example/", page_views.assignment_reference_example, name="assignment_reference_example"),
    path("groups/<int:group_id>/assignments/", page_views.group_assignments, name="group_assignments"),
    path("assignments/<int:assignment_id>/", page_views.group_assignment_detail, name="group_assignment_detail"),
    path("assignments/<int:assignment_id>/download/<str:kind>/", page_views.assignment_download, name="assignment_download"),
    path("assignment-submissions/<int:submission_id>/download/", page_views.assignment_submission_download, name="assignment_submission_download"),
    path("assignment-submissions/<int:submission_id>/grade/", page_views.assignment_submission_grade, name="assignment_submission_grade"),
    path("assignments/<int:assignment_id>/results.txt", page_views.assignment_results, name="assignment_results"),
    path("teacher/files/<path:filename>/review/",page_views.teacher_review_one_file,name="teacher_review_one_file",),
    path("teacher/files/<path:filename>/", page_views.teacher_file_edit, name="teacher_file_edit"),

    path("accounts/password-reset/", page_views.EmailCheck.as_view(), name="password_reset"),
    path("accounts/password-reset/email-not-found/",page_views.password_reset_not_email,name="password_reset_not_email"),
    path("accounts/password-reset/done/", auth_views.PasswordResetDoneView.as_view(template_name="registration/password_reset_done.html"), name="password_reset_done"),
    path("accounts/password-reset-confirm/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(template_name="registration/password_reset_confirm.html"), name="password_reset_confirm"),
    path("accounts/password-reset-complete/", auth_views.PasswordResetCompleteView.as_view(template_name="registration/password_reset_complete.html"), name="password_reset_complete"),
    path("accounts/set-password/", page_views.set_password, name="set_password"),


    path("api/posts/", page_views.get_posts, name="get_posts"),
    path("api/posts/create/", page_views.create_post, name="create_post"),
    path("api/posts/<int:post_id>/like/", page_views.toggle_like, name="toggle_like"),
    path("api/posts/<int:post_id>/reply/", page_views.create_reply, name="create_reply"),
    path("api/emojis/owned/", page_views.owned_emojis, name="owned_emojis"),
    
    path("levels/<str:level_id>/unlock/", page_views.unlock_level, name="unlock_level"),
    path("levels/<str:level_id>/challenge/", page_views.level_challenge, name="level_challenge"),
    path("levels/unlock-status/", page_views.levels_unlock_status, name="levels_unlock_status"),

    path("profile/avatar/<int:user_id>/", page_views.uploaded_avatar, name="uploaded_avatar"),
    path("profile/", page_views.profile_page, name="profile_page"),
    path("accounts/", include("allauth.urls")),   # 一定要放最後 最後處理google
]
# Serve existing public static assets during local runserver previews, even with DEBUG=False.
# Uploaded user files and deployed WSGI/ASGI behavior are unchanged.
if "runserver" in sys.argv:
    urlpatterns += [
        re_path(r"^static/(?P<path>.*)$", serve_staticfiles, {"insecure": True}),
    ]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
