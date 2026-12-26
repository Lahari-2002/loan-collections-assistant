from collections import defaultdict
_data=defaultdict(list)
def record(k,v):_data[k].append(float(v));_data[k]=_data[k][-500:]
def snapshot():return {k:{'count':len(v),'avg':round(sum(v)/len(v),3),'last':round(v[-1],3)} for k,v in _data.items() if v}
