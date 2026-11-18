from pathlib import Path
from tempfile import TemporaryDirectory

sample_log_directory = TemporaryDirectory()
sample_log_path = Path(sample_log_directory.name) / "sample_mission_log.txt"
sample_log_path.write_text(
    "ARIA,85\nNOVA,92\n\nBOLT,abc\nECHO\nZED,70\n",
    encoding="utf-8",
)
