# ID 測資：std_id3n 由後端提供；直接開啟 Notebook 時可用 0 示範。
import pybryt
from copy import deepcopy as _id_copy
user_id = int(std_id3n)
pybryt.set_initial_conditions({"cq_user_id": user_id})
_id_observations = {}

def observe(checkpoint, value):
    signature = ('chapter-4-bonus-1-1', checkpoint, user_id, _id_copy(value))
    _id_observations[checkpoint] = signature
    return signature

cases = [
 [{'hour':8,'value':20+user_id},{'hour':9,'value':None},{'hour':10,'value':0},{'hour':11,'value':35+user_id},{'hour':12,'value':28+user_id}],
 [{'hour':15,'value':None},{'hour':13,'value':18+user_id},{'hour':17,'value':30+user_id},{'hour':14,'value':None},{'hour':16,'value':24+user_id}],
]
for i,readings in enumerate(cases,1):
    ax = plot_sensor_trend(readings)
    observe(f'data{i}',[(list(line.get_xdata()),list(line.get_ydata())) for line in ax.lines])
    observe(f'limits{i}',(tuple(float(x) for x in ax.get_xlim()),tuple(float(x) for x in ax.get_ylim())))
    observe(f'title{i}',ax.get_title())
observe('all_none',plot_sensor_trend([{'hour':8,'value':None},{'hour':9,'value':None}]))
observe('empty',plot_sensor_trend([]))
