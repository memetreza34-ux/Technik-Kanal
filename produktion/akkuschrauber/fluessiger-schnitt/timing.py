def smooth(p):
    p = min(1.0, max(0.0, p))
    return p*p*(3.0-2.0*p)

def source_time(t):
    lift = .76*smooth((t-5.58)/1.24)
    settle = .40*smooth((t-7.10)/2.70)
    reset = .36*smooth((t-10.45)/1.15)
    return t+lift-settle-reset

def target_time(t):
    lo, hi = 0.0, 15.0
    for _ in range(28):
        middle = (lo+hi)*.5
        if source_time(middle)<t:
            lo=middle
        else:
            hi=middle
    return (lo+hi)*.5
