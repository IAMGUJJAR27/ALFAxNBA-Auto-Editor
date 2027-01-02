from dataclasses import dataclass,asdict
from pathlib import Path

@dataclass
class AssetRecord:
    asset_id:str
    title:str
    event:str
    source_url:str
    owner:str
    source_date:str
    authenticity:str
    license_status:str
    local_path:str=""
    intended_scenes:str=""
    def as_dict(self):
        return asdict(self)

class NBAVisualResearcher:
    CLEARED={"PUBLIC_DOMAIN_VERIFIED","LICENSED_WRITTEN_PERMISSION","CC_LICENSE_VERIFIED"}
    HISTORICAL={"game_footage","event_photo","archival_document","player_historical_photo"}

    def validate_manifest(self,records,base_dir=None,require_all=True):
        issues=[]
        base=Path(base_dir or ".")
        for record in records:
            asset_id=record.get("asset_id","unnamed")
            if not record.get("source_url"):
                issues.append(f"{asset_id}: source URL missing")
            if not record.get("authenticity"):
                issues.append(f"{asset_id}: authenticity status missing")
            if record.get("asset_type") in self.HISTORICAL and record.get("license_status") not in self.CLEARED:
                issues.append(f"{asset_id}: historical asset not rights-cleared ({record.get('license_status')})")
            local=record.get("local_path","")
            if require_all and (not local or not (base/local).resolve().exists()):
                issues.append(f"{asset_id}: local media file missing")
        return {"valid":not issues,"issues":issues,"asset_count":len(records)}

    @classmethod
    def classify_rights(cls,status):
        if status in cls.CLEARED:
            return "cleared"
        if status=="FACTUAL_SOURCE_ONLY":
            return "fact source only; create an original data graphic"
        return "blocked pending documented rights"
