# ID 測資：std_id3n 由後端提供；直接開啟 Notebook 時可用 0 示範。
import pybryt
from copy import deepcopy as _id_copy
user_id = int(std_id3n)
pybryt.set_initial_conditions({"cq_user_id": user_id})
_id_observations = {}

def observe(checkpoint, value):
    signature = ('chapter-3-bonus-1-1', checkpoint, user_id, _id_copy(value))
    _id_observations[checkpoint] = signature
    return signature

from pathlib import Path
from tempfile import TemporaryDirectory
logs = {
 'mixed_log': f'ARIA_{user_id},{85+user_id}\nNOVA_{user_id}, {92+user_id}\n\nBOLT_{user_id},abc\nECHO_{user_id}\nZED_{user_id},{70+user_id}\n',
 'tie_and_bad': f'  KAI_{user_id} , {60+user_id}  \nLUNA_{user_id},{60+user_id}\nMAX_{user_id},-{5+user_id}\nREX_{user_id},1,2\nIVY_{user_id},3.5\n',
 'all_negative': f'A_{user_id},-{10+user_id}\nB_{user_id},-{3+user_id}\nC_{user_id},-{7+user_id}\n',
 'no_valid': f'\n   \nX_{user_id},\nY_{user_id},abc\n',
}
with TemporaryDirectory(prefix=f'cq_{user_id}_') as folder:
    base = Path(folder)
    observe('missing_file',summarize_log(str(base/'missing.txt')))
    for checkpoint,content in logs.items():
        log_file = base/f'{checkpoint}.txt'
        log_file.write_text(content,encoding='utf-8')
        observe(checkpoint,summarize_log(str(log_file)))
