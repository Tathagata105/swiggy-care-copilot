import pandas as pd
import numpy as np
from pathlib import Path
df=pd.read_csv('data/raw/orders.csv')
clean=pd.read_csv('data/processed/orders_clean.csv')
cols=['order_value_inr','delivery_distance_km','actual_delivery_min','restaurant_rating']
summary=clean[cols].describe().loc[['min','25%','50%','75%','max']].T
def md(df):
    x=df.copy().reset_index(); x=x.rename(columns={x.columns[0]:"field"})
    headers=list(map(str,x.columns)); out='| '+' | '.join(headers)+' |\n| '+' | '.join(['---']*len(headers))+' |\n'
    for row in x.itertuples(index=False,name=None): out+='| '+' | '.join(str(v) for v in row)+' |\n'
    return out
audit='# Part A — data audit and cleaning\n\n'
audit+=f"Python 3.12.16; NumPy {np.__version__}; pandas {pd.__version__}. Raw shape: **{df.shape}**. Exact duplicate rows: **{df.duplicated().sum()}**. Unique-order refunds: **{int(clean.refund_requested.sum())}/{len(clean)} ({clean.refund_requested.mean()*100:.3f}%)**.\n\n"
audit+='## Column types and missing values\n\n| Column | dtype | missing |\n|---|---|---:|\n'
for c in df: audit+=f'| {c} | {df[c].dtype} | {df[c].isna().sum()} |\n'
audit+='\n## Numeric describe\n\n'+md(df.select_dtypes('number').describe().T.round(3))+'\n'
audit+='\n## Cleaning choices\n\nExact duplicate rows are removed while keeping the first copy. The date is parsed with the explicit `%d-%m-%Y` format. Missing `restaurant_rating` and `customer_age` values are filled with the respective median: the median is resistant to skew and the high-order-value tail. Outlier orders are flagged using the 1.5×IQR rule instead of removed, since high order values may be valid care cases.\n\n'
audit+='Distance bins use edges `(-∞, 2, 5, 8, +∞)` km and labels near, local, mid, far. Membership uses Basic=0, Silver=1, Gold=2. Alphabetical encoding would impose an arbitrary order unrelated to membership progression. Scaling is left to the training pipeline so the test set does not influence train means or variances. Cleaning and customer segmentation statistics use all rows by assignment design, a known simplification.\n\n'
audit+=f"Clean table: **{clean.shape}**, missing cells **{clean.isna().sum().sum()}**, unique order IDs **{clean.order_id.nunique()}**. Feature table: **{pd.read_csv('data/processed/orders_features.csv').shape}**.\n"
Path('docs/data_audit.md').write_text(audit,encoding='utf-8')
eda='# Part A — exploratory findings\n\n'
eda+='EDA calculations use the deduplicated, imputed 4,000-row `orders_clean.csv` table, so repeated raw source rows do not inflate group counts or refund totals.\n\n'
eda+='## Five-number summaries\n\n'+md(summary.round(3))+'\n\n'
rows=[]
for c in cols:
 q1,q3=clean[c].quantile([.25,.75]); iqr=q3-q1; lo=q1-1.5*iqr; hi=q3+1.5*iqr; rows.append({'column':c,'lower_fence':lo,'upper_fence':hi,'outlier_count':int(((clean[c]<lo)|(clean[c]>hi)).sum())})
eda+='## 1.5×IQR outlier counts\n\n'+md(pd.DataFrame(rows).round(3))+'\n\n'
corr=clean.select_dtypes('number').corr()['refund_requested'].drop('refund_requested').to_frame('correlation').assign(abs_corr=lambda x:x.correlation.abs()).sort_values('abs_corr',ascending=False)
eda+='## Numeric correlations with refund_requested\n\n'+md(corr.round(4))+'\n\n'
eda+='## Refund rate by group\n\n'
for c in ['city_tier','payment_mode','weather']:
 t=clean.groupby(c,observed=True).refund_requested.agg(['count','sum','mean']).rename(columns={'sum':'refunds','mean':'refund_rate'}); t.refund_rate*=100
 eda+=f'### {c}\n\n'+md(t.round(3))+'\n\n'
eda+='The most skewed of the four columns is `order_value_inr`, because the generator deliberately injects eight very large order values and the right tail is long.\n'
Path('docs/eda_findings.md').write_text(eda,encoding='utf-8')
