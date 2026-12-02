"""Optional read-only Google Ads connector via official SDK, no mutation calls."""
import os,time,json
from pathlib import Path
class AdsReader:
    def __init__(self,root):
        self.root=Path(root);self.customer=os.environ.get("HYPERBRAIN_ADS_CUSTOMER_ID","").replace("-","")
        self.config=os.environ.get("HYPERBRAIN_ADS_CONFIG","");self.last=0;self.error=""
    def ready(self):
        return len(self.customer)==10 and self.customer.isdigit() and bool(self.config)
    def report(self):
        try:return json.loads((self.root/"ads_observed.json").read_text(encoding="utf-8"))
        except (OSError,ValueError):return {}
    def cycle(self):
        if not self.ready() or (self.last and time.monotonic()-self.last<3600):return
        self.last=time.monotonic()
        try:
            from google.ads.googleads.client import GoogleAdsClient
            from datetime import datetime,timezone
            client=GoogleAdsClient.load_from_storage(self.config)
            service=client.get_service("GoogleAdsService")
            account=list(service.search(customer_id=self.customer,query="SELECT customer.currency_code FROM customer LIMIT 1"))
            currency=account[0].customer.currency_code if account else ""
            if currency!="EUR":raise ValueError("Compte EUR requis")
            query="SELECT campaign.id, campaign.name, segments.date, metrics.cost_micros, metrics.clicks, metrics.impressions, metrics.conversions FROM campaign WHERE segments.date DURING LAST_30_DAYS"
            rows=[]
            for row in service.search(customer_id=self.customer,query=query):
                rows.append(dict(campaign_id=str(row.campaign.id),campaign_name=row.campaign.name,date=row.segments.date,cost_micros=int(row.metrics.cost_micros),clicks=int(row.metrics.clicks),impressions=int(row.metrics.impressions),conversions=float(row.metrics.conversions)))
                if len(rows)>10000:raise ValueError("Trop de lignes")
            out=dict(mode="read_only",currency=currency,timestamp=datetime.now(timezone.utc).isoformat(),rows=rows,total_cost_micros=sum(x["cost_micros"] for x in rows))
            self.root.mkdir(parents=True,exist_ok=True)
            p=self.root/"ads_observed.tmp";p.write_text(json.dumps(out,ensure_ascii=False),encoding="utf-8");p.replace(self.root/"ads_observed.json")
            self.error=""
        except Exception as e:self.error=type(e).__name__+": lecture Google Ads indisponible"
