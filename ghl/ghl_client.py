import time
import requests

DEFAULT_BASE_URL = "https://services.leadconnectorhq.com"
DEFAULT_API_VERSION = "2021-07-28"


class GHLClient:
    def __init__(
        self,
        access_token: str,
        base_url: str = DEFAULT_BASE_URL,
        api_version: str = DEFAULT_API_VERSION,
    ) -> None:
        if not access_token:
            raise ValueError("access_token é obrigatório para instanciar GHLClient")
        self.base_url = base_url.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {access_token}",
            "Version": api_version,
            "Accept": "application/json",
        }

    def get(self, path: str, params: dict | None = None, max_retries: int = 5, timeout: int = 30) -> dict:
        url = f"{self.base_url}{path}"
        delay = 1.0

        for attempt in range(1, max_retries + 1):
            try:
                resp = requests.get(url, headers=self.headers, params=params, timeout=timeout)
            except (requests.Timeout, requests.ConnectionError):
                if attempt == max_retries:
                    raise
                time.sleep(delay)
                delay = min(delay * 2, 30.0)
                continue

            if resp.status_code == 429 or resp.status_code >= 500:
                if attempt == max_retries:
                    resp.raise_for_status()
                retry_after = resp.headers.get("Retry-After")
                sleep_time = float(retry_after) if retry_after and retry_after.isdigit() else delay
                time.sleep(sleep_time)
                delay = min(delay * 2, 30.0)
                continue

            resp.raise_for_status()
            return resp.json()

        raise RuntimeError(f"Falha após {max_retries} tentativas em {url}")

    def get_pipelines_map(self, location_id: str) -> dict[str, dict]:
        data = self.get("/opportunities/pipelines", params={"locationId": location_id})
        pipelines_map: dict[str, dict] = {}

        for p in data.get("pipelines", []):
            p_id = p.get("id")
            if not p_id:
                continue
            stages_map = {
                s["id"]: s.get("name", "")
                for s in p.get("stages", [])
                if s.get("id")
            }
            pipelines_map[p_id] = {
                "name": p.get("name", ""),
                "stages": stages_map,
            }
        return pipelines_map

    def list_conversations(
        self,
        location_id: str,
        limit: int = 50,
        max_items: int = 0,
        sort: str = "desc",
        sort_by: str = "last_message_date",
        sleep_sec: float = 0.25,
        on_page=None,
    ) -> list[dict]:
        conversations: list[dict] = []
        start_after_date = None
        page = 0

        while True:
            batch_limit = min(limit, max_items - len(conversations)) if max_items > 0 else limit
            if batch_limit <= 0:
                break

            params = {
                "locationId": location_id,
                "limit": batch_limit,
                "sort": sort,
                "sortBy": sort_by,
            }
            if start_after_date:
                params["startAfterDate"] = start_after_date

            data = self.get("/conversations/search", params=params)
            batch = data.get("conversations", [])
            if not batch:
                break

            page += 1
            conversations.extend(batch)
            if on_page:
                on_page(page, len(batch), len(conversations))

            if max_items > 0 and len(conversations) >= max_items:
                break

            last_item = batch[-1]
            next_cursor = last_item.get("sort") or last_item.get("lastMessageDate")
            if len(batch) < batch_limit or not next_cursor or next_cursor == start_after_date:
                break

            start_after_date = next_cursor
            time.sleep(sleep_sec)

        return conversations

    def list_messages(self, conversation_id: str, limit: int = 50, sleep_sec: float = 0.25) -> list[dict]:
        messages: list[dict] = []
        last_message_id = None

        while True:
            params = {"limit": limit}
            if last_message_id:
                params["lastMessageId"] = last_message_id

            data = self.get(f"/conversations/{conversation_id}/messages", params=params)
            container = data.get("messages", data)
            batch = container.get("messages", []) if isinstance(container, dict) else []
            if not batch:
                break

            messages.extend(batch)
            has_next = container.get("nextPage", False) if isinstance(container, dict) else False
            last_message_id = (
                container.get("lastMessageId")
                if isinstance(container, dict)
                else batch[-1].get("id")
            )

            if not has_next or not last_message_id:
                break

            time.sleep(sleep_sec)

        return messages