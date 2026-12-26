"""Decoded PID series with sample gaps and time-weighted speed."""

from collections import defaultdict
from obd_codec import decode

def analyze(data):
    channels=defaultdict(list)
    bad=0
    for frame in sorted(data["frames"],key=lambda x:x["time"]):
        try:
            name,value=decode(frame["hex"])
            channels[name].append((frame["time"],value))
        except (ValueError,IndexError,TypeError):
            bad+=1
    stats={}
    for name,samples in channels.items():
        duration=sum(max(0,b[0]-a[0]) for a,b in zip(samples,samples[1:]))
        weighted=sum(a[1]*max(0,b[0]-a[0]) for a,b in zip(samples,samples[1:]))
        stats[name]={"samples":len(samples),"minimum":min(x[1] for x in samples),
                     "maximum":max(x[1] for x in samples),"time_weighted_mean":weighted/duration if duration else samples[-1][1]}
    return {"channels":stats,"invalid_frames":bad}
