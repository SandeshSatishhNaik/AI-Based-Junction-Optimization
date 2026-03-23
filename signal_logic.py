MIN_GREEN = 10   # seconds
MAX_GREEN = 60   # seconds
BASE_TIME = 20

def calculate_signal_times(counts):
    total = sum(counts.values())
    timings = {}

    if total == 0:
        for lane in counts:
            timings[lane] = BASE_TIME
        return timings

    for lane, count in counts.items():
        ratio = count / total
        time = MIN_GREEN + int(ratio * (MAX_GREEN - MIN_GREEN))
        timings[lane] = time

    return timings

def get_active_signal(timings):
    # Lane with highest green time gets priority
    return max(timings, key=timings.get)