import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False})
df=pd.read_csv("accidents_clean.csv",low_memory=False)
B="#3b6ea5"
# 1 per-day monthly
df["day"]=df.Start_Time.str[:10]
g=df.groupby("Month").agg(n=("ID","size"),days=("day","nunique")); g["per_day"]=g.n/g.days
fig,ax=plt.subplots(figsize=(10,3.6)); ax.plot(g.index,g.per_day,marker="o",color=B); plt.xticks(rotation=45)
ax.axvline("2022-09",color="grey",ls="--",lw=1); ax.text("2022-09",g.per_day.max(),"  Source2/3 stop after Sep 2022",va="top",fontsize=8,color="grey")
ax.set_title("Average accidents per day, by month"); ax.set_ylabel("Accidents per day"); plt.tight_layout(); plt.savefig("eda/05_monthly_perday.png",dpi=130); plt.close()
print(g.per_day.round(0).to_dict())
# 2 counties
c=df.County.value_counts().head(10)[::-1]
fig,ax=plt.subplots(figsize=(8,4)); ax.barh(c.index,c.values,color=B); ax.set_title("Top 10 counties by accidents"); ax.set_xlabel("Accidents"); plt.tight_layout(); plt.savefig("eda/06_counties.png",dpi=130); plt.close()
print("top10 share %.1f%%, LA share %.1f%%, counties %d"%(c.sum()/len(df)*100,c.iloc[-1]/len(df)*100,df.County.nunique()))
sev34=df.assign(s34=df.Severity>=3).groupby("County").agg(n=("ID","size"),r=("s34","mean")); sev34=sev34[sev34.n>5000].sort_values("r",ascending=False)
print("share severity>=3 by county (n>5000):\n",(sev34.r*100).round(1).head(5).to_dict(),(sev34.r*100).round(1).tail(3).to_dict())
# 3 severity by weather (100%)
w=pd.crosstab(df.Weather_Group,df.Severity,normalize="index")*100
print((w.round(1)).assign(n=df.Weather_Group.value_counts()).to_string())
w=w.loc[w.index!="Unknown"].sort_values(3,ascending=False)
fig,ax=plt.subplots(figsize=(9,4)); w.plot(kind="barh",stacked=True,ax=ax,color=["#b7d3e8","#3b6ea5","#e8a33d","#c0392b"]); ax.set_xlim(80,100)
ax.set_title("Severity mix by weather (zoomed to 80-100%)"); ax.set_xlabel("% of accidents"); plt.tight_layout(); plt.savefig("eda/07_severity_weather.png",dpi=130); plt.close()
# 4 boxplot duration by severity
d=df[df.Duration_min<=24*60]
fig,ax=plt.subplots(figsize=(7,4)); ax.boxplot([d[d.Severity==s].Duration_min for s in [1,2,3,4]],tick_labels=["1","2","3","4"],showfliers=False); ax.set_title("Duration by severity (outliers hidden)"); ax.set_xlabel("Severity"); ax.set_ylabel("Minutes"); plt.tight_layout(); plt.savefig("eda/08_box_duration.png",dpi=130); plt.close()
print(d.groupby("Severity").Duration_min.describe()[["count","25%","50%","75%"]].round(0).to_string())
# 5 road features -> share sev>=3 and share of accidents
for f in ["Junction","Traffic_Signal","Crossing","Stop","Railway","Station","Roundabout","Amenity","Bump","Give_Way","No_Exit","Traffic_Calming"]:
    print(f,"present %.1f%%"%(df[f].mean()*100),"| sev>=3 when present %.1f%% vs absent %.1f%%"%((df[df[f]].Severity>=3).mean()*100,(df[~df[f]].Severity>=3).mean()*100))
# 6 day vs night
print(df.groupby("Sunrise_Sunset").agg(n=("ID","size")).T.to_dict(), (df.groupby("Sunrise_Sunset").Severity.apply(lambda s:(s>=3).mean()*100)).round(2).to_dict())
# 7 correlation
num=df[["Severity","Distance(mi)","Duration_min","Temperature(F)","Humidity(%)","Pressure(in)","Visibility(mi)","Wind_Speed(mph)","Precipitation(in)","Hour"]]
cm=num.corr(method="spearman").round(2); print(cm.Severity.to_dict())
fig,ax=plt.subplots(figsize=(7,6)); im=ax.imshow(cm,cmap="RdBu_r",vmin=-1,vmax=1); ax.set_xticks(range(len(cm))); ax.set_yticks(range(len(cm))); ax.set_xticklabels(cm.columns,rotation=60,ha="right"); ax.set_yticklabels(cm.columns)
for i in range(len(cm)):
    for j in range(len(cm)): ax.text(j,i,f"{cm.iloc[i,j]:.1f}",ha="center",va="center",fontsize=7)
plt.colorbar(im); ax.set_title("Spearman correlation"); plt.tight_layout(); plt.savefig("eda/09_corr.png",dpi=130); plt.close()
print(cm.loc[["Temperature(F)","Humidity(%)","Visibility(mi)","Precipitation(in)"],["Temperature(F)","Humidity(%)","Visibility(mi)"]].to_string())
