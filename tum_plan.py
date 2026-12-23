"""Planned distances of the ID.3/CUPRA trips in stream order (input of longfix.py). python tum_plan.py --inputs=L1"""
import pandas as pd
import final_test

d = final_test.new_trips()
d = pd.concat([g.sort_values("start_time").reset_index(drop=True) for _, g in d.groupby("platform")])
d[["platform", "start_time", "dist_km", "true_km", "dsoc"]].to_csv("results/tum_plan.csv", index=False)
print(d.groupby("platform").size().to_string())
