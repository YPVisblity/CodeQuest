"""在子程序裡替每個學號後三碼編譯參考檔；網站透過 pages.sno_reference.compile_ids_in_subprocess 呼叫。

用法：python manage.py compile_sno_references <參考答案 .py/.ipynb> <輸出資料夾> <學號後三碼，例如 1-60 或 23> <名稱>
"""
from django.core.management.base import BaseCommand, CommandError

from pages.sno_reference import compile_ids, parse_id_range


class Command(BaseCommand):
    help = "替每個學號後三碼各編一份 PyBryt 參考檔（學號後三碼模式）"

    def add_arguments(self, parser):
        parser.add_argument("source")
        parser.add_argument("out_dir")
        parser.add_argument("ids")
        parser.add_argument("name")

    def handle(self, *args, source, out_dir, ids, name, **options):
        try:
            compile_ids(source, out_dir, parse_id_range(ids), name)
        except Exception as exc:
            raise CommandError(f"{type(exc).__name__}: {exc}") from exc
