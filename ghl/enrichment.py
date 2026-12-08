import re
import time
import unicodedata
from .ghl_client import GHLClient


def _normalize_pipeline_label(value: str) -> str:
    """Remove emojis/simbolos e normaliza espacos e caixa para comparacao segura."""
    if not value:
        return ""
    cleaned_chars: list[str] = []
    for ch in str(value):
        cat = unicodedata.category(ch)
        # Mantem letras (L*), numeros (N*), espacos (Zs) e hifens/pontuacao basica
        if cat.startswith(("L", "N")) or ch.isspace() or ch in {"-", "_", "/"}:
            cleaned_chars.append(ch)
    normalized = re.sub(r"\s+", " ", "".join(cleaned_chars)).strip().lower()
    return normalized


def extract_lost_reason(opp: dict) -> str:
    for key in ("lostReason", "lostReasonName", "lossReason", "reasonForLoss"):
        val = opp.get(key)
        if isinstance(val, dict):
            name = val.get("name") or val.get("reason") or val.get("title") or ""
            if name:
                return str(name)
        elif val:
            return str(val)

    custom_fields = opp.get("customFields")
    if isinstance(custom_fields, list):
        for cf in custom_fields:
            if isinstance(cf, dict):
                label = str(cf.get("name") or cf.get("key") or "").lower()
                if "perda" in label or "lost" in label or "motivo" in label:
                    v = cf.get("value") or cf.get("fieldValue")
                    if v:
                        return str(v)

    if opp.get("lostReasonId"):
        return str(opp.get("lostReasonId"))

    return ""


class OpportunityEnricher:
    def __init__(
        self,
        client: GHLClient,
        location_id: str,
        pipelines_map: dict[str, dict],
        allowed_pipelines: list[str] | None = None,
    ) -> None:
        self.client = client
        self.location_id = location_id
        self.pipelines_map = pipelines_map
        self.allowed_pipelines = allowed_pipelines or []
        self._allowed_norm = {
            _normalize_pipeline_label(item)
            for item in self.allowed_pipelines
            if _normalize_pipeline_label(item)
        }
        self._allowed_raw_lower = {
            item.strip().lower()
            for item in self.allowed_pipelines
            if item.strip()
        }
        self._cache: dict[str, dict] = {}

    def _is_allowed_pipeline(self, pipeline_id: str, pipeline_name: str) -> bool:
        if not self.allowed_pipelines:
            return True
        if pipeline_id and pipeline_id.strip().lower() in self._allowed_raw_lower:
            return True
        if pipeline_name and pipeline_name.strip().lower() in self._allowed_raw_lower:
            return True
        norm_name = _normalize_pipeline_label(pipeline_name)
        if norm_name and norm_name in self._allowed_norm:
            return True
        return False

    @staticmethod
    def empty_meta() -> dict:
        return {
            "hasOpportunity": False,
            "opportunityId": "",
            "pipelineId": "",
            "pipelineName": "",
            "stageId": "",
            "stageName": "",
            "opportunityStatus": "",
            "monetaryValue": "",
            "assignedTo": "",
            "opportunitySource": "",
            "opportunityTags": "",
            "lostReason": "",
            "lastStageChangeAt": "",
            "lastStatusChangeAt": "",
            "_embeddedContact": {},
        }

    def get_meta(self, contact_id: str) -> dict:
        if not contact_id:
            return self.empty_meta()
        if contact_id in self._cache:
            return self._cache[contact_id]

        had_error = False
        try:
            data = self.client.get(
                "/opportunities/search",
                params={"location_id": self.location_id, "contact_id": contact_id, "limit": 10},
            )
            opps = data.get("opportunities", [])
            candidates = opps
            if self.allowed_pipelines:
                candidates = [
                    c for c in opps
                    if self._is_allowed_pipeline(
                        c.get("pipelineId") or "",
                        self.pipelines_map.get(c.get("pipelineId") or "", {}).get("name", ""),
                    )
                ]

            if not candidates:
                meta = self.empty_meta()
            else:
                chosen = candidates[0]
                p_id = chosen.get("pipelineId") or ""
                s_id = chosen.get("pipelineStageId") or ""
                p_info = self.pipelines_map.get(p_id, {})
                opp_tags = chosen.get("tags") or []
                opp_source = chosen.get("source") or chosen.get("leadSource") or ""
                embedded_contact = (
                    chosen.get("contact") if isinstance(chosen.get("contact"), dict) else {}
                )

                meta = {
                    "hasOpportunity": True,
                    "opportunityId": chosen.get("id", "") or "",
                    "pipelineId": p_id,
                    "pipelineName": p_info.get("name", "") or "",
                    "stageId": s_id,
                    "stageName": p_info.get("stages", {}).get(s_id, "") or "",
                    "opportunityStatus": chosen.get("status", "") or "",
                    "monetaryValue": (
                        chosen.get("monetaryValue", "")
                        if chosen.get("monetaryValue") is not None
                        else ""
                    ),
                    "assignedTo": chosen.get("assignedTo", "") or "",
                    "opportunitySource": str(opp_source) if opp_source else "",
                    "opportunityTags": (
                        ", ".join(opp_tags) if isinstance(opp_tags, list) else str(opp_tags)
                    ),
                    "lostReason": extract_lost_reason(chosen),
                    "lastStageChangeAt": str(chosen.get("lastStageChangeAt") or ""),
                    "lastStatusChangeAt": str(chosen.get("lastStatusChangeAt") or ""),
                    "_embeddedContact": embedded_contact,
                }
        except Exception as exc:
            had_error = True
            print(f"[Aviso] Falha ao buscar oportunidade do contato {contact_id}: {exc}")
            meta = self.empty_meta()

        if not had_error:
            self._cache[contact_id] = meta
        time.sleep(0.15)
        return meta

    def matches_funnel(self, opp_meta: dict, require_opportunity: bool = True) -> bool:
        if require_opportunity and not opp_meta.get("hasOpportunity"):
            return False
        return self._is_allowed_pipeline(
            opp_meta.get("pipelineId", ""),
            opp_meta.get("pipelineName", ""),
        )


class ContactEnricher:
    def __init__(self, client: GHLClient, enabled: bool = True) -> None:
        self.client = client
        self.enabled = enabled
        self._cache: dict[str, dict] = {}

    def get_meta(self, contact_id: str, embedded: dict | None = None) -> dict:
        empty = {"contactPhone": "", "contactEmail": "", "contactTags": ""}
        if not contact_id or not self.enabled:
            return empty
        if contact_id in self._cache:
            return self._cache[contact_id]

        if isinstance(embedded, dict) and embedded:
            tags = embedded.get("tags") or []
            meta = {
                "contactPhone": embedded.get("phone", "") or "",
                "contactEmail": embedded.get("email", "") or "",
                "contactTags": ", ".join(tags) if isinstance(tags, list) else str(tags),
            }
            self._cache[contact_id] = meta
            return meta

        had_error = False
        try:
            data = self.client.get(f"/contacts/{contact_id}")
            contact = data.get("contact", data)
            tags = contact.get("tags") or []
            meta = {
                "contactPhone": contact.get("phone", "") or "",
                "contactEmail": contact.get("email", "") or "",
                "contactTags": ", ".join(tags) if isinstance(tags, list) else str(tags),
            }
        except Exception as exc:
            had_error = True
            print(f"[Aviso] Falha ao buscar contato {contact_id}: {exc}")
            meta = empty

        if not had_error:
            self._cache[contact_id] = meta
        time.sleep(0.15)
        return meta