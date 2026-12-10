import sys
import pandas as pd
import numpy as np
import uuid
from datetime import datetime, timedelta
import time

# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

SEED = 42
N_YEARS = 2
START = "1/1/2026 1:30 PM"
END ="5/15/2026 4:50 AM"

rng = np.random.default_rng(SEED)
'''
CATEGORIES = [
    "Academic", 
    "Social", 
    "Relationships",
    "Financial", 
    "Adjustment", 
    "Identity / belonging", 
    "Grief / loss",
    "Work / career", 
    "General wellness"
]
'''
LABELS = [
    "ACA",
    "SOC",
    "REL",
    "FIN", 	
    "ADJ", 	
    "IDN", 	
    "GRF",	
    "WRK",	
    "WEL", 	
]


DETAILS = {
    "ACA": { "category": "Academic", "examples":"Exam anxiety, workload, procrastination, probation, performance pressure"},
    "SOC": { "category": "Social", "examples":"Loneliness, isolation, peer conflict, belonging, roommate problems"},
    "REL": { "category": "Relationships", "examples":"Breakups, family conflict, romantic difficulties"},
    "FIN": { "category": "Financial", "examples":"Tuition, debt, housing insecurity, food insecurity"},
    "ADJ": { "category": "Adjustment", "examples":"Homesickness, college transition, cultural adjustment"},
    "IDN": { "category": "Identity / belonging", "examples":"Self-esteem, identity exploration, discrimination experiences"},
    "GRF": { "category": "Grief / loss"	, "examples":"Bereavement, significant personal loss"},
    "WRK": { "category": "Work / career" , "examples":"	Internship stress, employment uncertainty, career anxiety"},
    "WEL": { "category": "General wellness"	, "examples":"Sleep hygiene, exercise, self-care, burnout"},
}

SEVERITY =  ["Minor", "Moderate", "Severe"]

START_DATE = datetime(2024, 1, 1)
END_DATE = START_DATE + timedelta(days=365 * N_YEARS)

ANSWER_SCORE = ["TP", "FP"] # calculate the others later

# ---------------------------------------------------------
# Helpers
# ---------------------------------------------------------

def sigmoid(x):
    return 1 / (1 + np.exp(-x))


def random_date():
    days = (END_DATE - START_DATE).days
    return START_DATE + timedelta(days=int(rng.integers(0, days)))

def str_time_prop(start, end, time_format, prop):
    """Get a time at a proportion of a range of two formatted times.

    start and end should be strings specifying times formatted in the
    given format (strftime-style), giving an interval [start, end].
    prop specifies how a proportion of the interval to be taken after
    start.  The returned time will be in the specified format.
    """

    stime = time.mktime(time.strptime(start, time_format))
    etime = time.mktime(time.strptime(end, time_format))

    ptime = stime + prop * (etime - stime)

    return time.strftime(time_format, time.localtime(ptime))


def random_datetime(start, end, prop):
    return str_time_prop(start, end, '%m/%d/%Y %I:%M %p', prop)


def new_id(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:10].upper()}"



def run_scoring(counts, scores):
    total_tp = 0
    total_fp = 0
    total_fn = 0
    total_tn = 0
    total_pos = 0
    total_neg = 0
    for label in counts:
        if label == "total":
            continue
        pos = counts[label]
        neg = counts["total"] - pos
        tp = scores[label]["TP"]
        fp = scores[label]["FP"]
        fn = pos - tp
        tn = neg - fp
        specificity = tn/(tn+fp)
        sensitivity = tp/(tp+fn)
        accuracy = (tp+tn)/(neg+pos)
        precision = tp/(tp+fp)
        recall = tp/(tp+fn)
        fscore = 2*precision*recall/(precision+recall)
        print(f"{label}:{specificity:.2f},{sensitivity:.2f},{accuracy:.2f},{precision:.2f},{recall:.2f},{fscore:.2f}")

        total_tp += tp
        total_fp += fp
        total_fn += fn
        total_tn += tn
        total_neg += neg
        total_pos += pos
    
    neg = total_neg
    pos = total_pos
    tp = total_tp
    fp = total_fp
    fn = total_fn
    tn = total_tn
    specificity = tn/(tn+fp)
    sensitivity = tp/(tp+fn)
    accuracy = (tp+tn)/(neg+pos)
    precision = tp/(tp+fp)
    recall = tp/(tp+fn)
    fscore = 2*precision*recall/(precision+recall)
    print(f"total:{specificity:.2f},{sensitivity:.2f},{accuracy:.2f},{precision:.2f},{recall:.2f},{fscore:.2f}")


def main():
    # ---------------------------------------------------------
    # Main
    # ---------------------------------------------------------

    ground_truth = pd.read_csv("ground_truth_full.csv")
    ground_truth = pd.read_csv("ground_truth_events.csv")
    # this will have the event, diagnosis type, diagnosis_severity
    answers = pd.read_csv("event_answers.csv")
    events_gt = {}
    scores = {}
    counts = {}
    '''
    for label in LABELS:
        scores[label] = {}
        for severity in SEVERITY:
            scores[label][severity] = {}
            for tf in ANSWER_SCORE:
                scores[label][severity][tf]=0
    '''
    for label in LABELS:
        scores[label] = {}
        counts[label] = 0
        for tf in ANSWER_SCORE:
            scores[label][tf]=0
    counts["total"] = 0
    #print(contacts)
    #sys.exit(0)
    for _, event in ground_truth.iterrows():
        #print(event)
        events_gt[event["contact_datetime"]] = {"label":event["label"], "severety":event["severety"]}
        
    for _, event in answers.iterrows():
        label = event["label"]
        # look up event
        
        if event["contact_datetime"] not in events_gt:
            print(f"""Did not find event {event["contact_datetime"]}""")
            sys.exit(0)
        if label == events_gt[event["contact_datetime"]]["label"]:
            print(f"label {label} correct")
            # mark TP
            scores[label]["TP"] += 1
        else:
            # mark FP
            print(f"""label {label} incorrect; should be { events_gt[event["contact_datetime"]]["label"]}""") 
            scores[label]["FP"] += 1
        counts[label] += 1
        counts["total"] += 1
 
    print(counts)
    print(scores)
    run_scoring(counts, scores)

if __name__ == "__main__":
    main()