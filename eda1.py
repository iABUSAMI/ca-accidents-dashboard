import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
df = pd.read_csv("accidents_clean.csv", usecols=["Severity","Hour","Weekday","Month","Duration_min","Rush_Hour","Weather_Group"])
order=["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False})

# 1 severity
fig,ax=plt.subplots(1,2,figsize=(10,3.8))
c=df.Severity.value_counts().sort_index(); pct=c/c.sum()*100
ax[0].bar(c.index.astype(str),c.values,color="#3b6ea5"); ax[0].set_title("Accidents by severity (linear)"); ax[0].set_xlabel("Severity (1 = least, 4 = most)"); ax[0].set_ylabel("Accidents")
ax[1].bar(c.index.astype(str),c.values,color="#3b6ea5"); ax[1].set_yscale("log"); ax[1].set_title("Same data, log scale"); ax[1].set_xlabel("Severity")
for i,(k,v) in enumerate(c.items()): ax[1].text(i,v*1.1,f"{pct[k]:.1f}%",ha="center")
plt.tight_layout(); plt.savefig("eda/01_severity.png",dpi=130); plt.close()

# 2 heatmap
h=df.pivot_table(index="Weekday",columns="Hour",values="Severity",aggfunc="size").reindex(order)
fig,ax=plt.subplots(figsize=(10,3.8)); im=ax.imshow(h.values,aspect="auto",cmap="YlOrRd")
ax.set_xticks(range(24)); ax.set_yticks(range(7)); ax.set_yticklabels(order); ax.set_xlabel("Hour of day"); ax.set_title("Accidents by weekday and hour")
plt.colorbar(im,label="Accidents"); plt.tight_layout(); plt.savefig("eda/02_heatmap.png",dpi=130); plt.close()
print("peak cell:",h.stack().idxmax(), h.stack().max())
print("hourly totals top3:",df.Hour.value_counts().head(3).to_dict(), "lowest:",df.Hour.value_counts().tail(3).to_dict())
wd=df.Weekday.value_counts().reindex(order); print("weekday totals:",wd.to_dict())
print("rush share of accidents 26.7% vs share of weekday-hours:", round(5*5/ (7*24)*100,1),"% (5 weekdays x 5 rush hours)")

# 3 duration hist
d=df.Duration_min[df.Duration_min<=24*60]
fig,ax=plt.subplots(1,2,figsize=(10,3.8))
ax[0].hist(d.clip(upper=600),bins=60,color="#3b6ea5"); ax[0].set_title("Duration (clipped at 10 h)"); ax[0].set_xlabel("Minutes"); ax[0].set_ylabel("Accidents")
ax[1].hist(np.log10(d),bins=60,color="#3b6ea5"); ax[1].set_title("Duration, log10 scale"); ax[1].set_xlabel("log10(minutes)")
plt.tight_layout(); plt.savefig("eda/03_duration.png",dpi=130); plt.close()
print("duration median/mean/p95:",d.median().round(1),d.mean().round(1),d.quantile(.95).round(1))
print(df.groupby("Severity").Duration_min.median().round(1).to_dict())

# 4 monthly
m=df.groupby("Month").size()
fig,ax=plt.subplots(figsize=(10,3.6)); ax.plot(m.index,m.values,marker="o",color="#3b6ea5"); plt.xticks(rotation=45)
ax.set_title("Accidents per month"); ax.set_ylabel("Accidents"); plt.tight_layout(); plt.savefig("eda/04_monthly.png",dpi=130); plt.close()
print(m.to_dict())
