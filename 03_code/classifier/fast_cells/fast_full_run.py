# ---- FAST full run: parallel, resumes from checkpoint, skips dev rows already done ----
CHECKPOINT_PATH = "classification_results_v4.csv"
done = pd.read_csv(CHECKPOINT_PATH, dtype={"student_id": str}) if os.path.exists(CHECKPOINT_PATH) else pd.DataFrame()
if os.path.exists("dev_results_v4.csv"):
    done = pd.concat([done, pd.read_csv("dev_results_v4.csv", dtype={"student_id": str})], ignore_index=True)
done_keys = set(zip(done["student_id"].astype(str), done["event_time"])) if len(done) else set()
todo = [c for c in conversations if (str(c["student_id"]), c["event_time"]) not in done_keys]
print(f"Already done: {len(done_keys)}  To do: {len(todo)}")

lock = threading.Lock()
new_rows = []
def job(rec):
    return {"student_id": rec["student_id"], "event_time": rec["event_time"], **classify_conversation(rec["response"])}
with ThreadPoolExecutor(WORKERS) as ex:
    for n, fut in enumerate(as_completed([ex.submit(job, r) for r in todo]), 1):
        with lock:
            new_rows.append(fut.result())
            if n % 40 == 0 or n == len(todo):
                pd.concat([done, pd.DataFrame(new_rows)], ignore_index=True).drop_duplicates(["student_id", "event_time"]).to_csv(CHECKPOINT_PATH, index=False)
                print(f"Checkpoint {n}/{len(todo)}")

full_results = pd.concat([done, pd.DataFrame(new_rows)], ignore_index=True).drop_duplicates(["student_id", "event_time"])
full_results["student_id"] = full_results["student_id"].astype(str)
full_results.to_csv(CHECKPOINT_PATH, index=False)
print("Done. Saved", len(full_results), "classifications to", CHECKPOINT_PATH)
