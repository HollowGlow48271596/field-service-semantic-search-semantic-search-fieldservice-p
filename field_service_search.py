"""Semantic search workflow for field-service work orders."""
from dataclasses import dataclass
import json
import os
import time
from typing import Any, Dict, List, Optional
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from openai import OpenAI


@dataclass
class WorkOrder:
    work_order_id: str
    photo_notes: str
    dispatch_status: str
    technician_follow_up: str
    priority: str = "normal"

    def searchable_text(self) -> str:
        return (f"Work order {self.work_order_id}. Photo notes: {self.photo_notes}. "
                f"Dispatch status: {self.dispatch_status}. Technician follow-up: "
                f"{self.technician_follow_up}. Priority: {self.priority}.")


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected ({code})")
        self.code, self.detail, self.status = code, detail, status


class InfraiVectorClient:
    def __init__(self, api_key: Optional[str] = None, base_url: str = "https://api.infrai.cc"):
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")
        self.embedding_client = OpenAI(api_key=self.api_key, base_url="https://api.infrai.cc/v1")

    def embed(self, text: str) -> List[float]:
        result = self.embedding_client.embeddings.create(model="text-embedding-3-small", input=text)
        return list(result.data[0].embedding)

    def request(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        for attempt in range(4):
            req = Request(self.base_url + path, data=body, method="POST", headers={
                "Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json",
            })
            try:
                with urlopen(req, timeout=30) as response:
                    status, raw, headers = response.status, response.read(), response.headers
            except HTTPError as exc:
                status, raw, headers = exc.code, exc.read(), exc.headers
            except URLError as exc:
                raise RuntimeError(f"transport error: {exc.reason}") from exc
            env = json.loads(raw.decode("utf-8"))
            if status == 429:
                delay = float(headers.get("Retry-After", 2 ** attempt))
                time.sleep(delay)
                continue
            if not env.get("ok"):
                detail = env.get("error") or {}
                raise InfraiError(detail.get("code", "request rejected"), detail, status)
            return env["data"]
        raise RuntimeError("request retry budget exhausted")

    def query(self, collection: str, text: str, top_k: int = 5) -> Dict[str, Any]:
        embedding = self.embed(text)
        return self.request("/v1/vector/query", {
            "collection": collection, "embedding": embedding, "top_k": top_k,
            "filter": {}, "include_metadata": True,
        })


def rank_follow_up(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Put urgent work orders needing technician action first."""
    def score(item: Dict[str, Any]) -> int:
        metadata = item.get("metadata", {})
        return (2 if metadata.get("priority") == "urgent" else 0) + (1 if metadata.get("follow_up_state") == "needed" else 0)
    return sorted(results, key=score, reverse=True)


def search_work_orders(client: InfraiVectorClient, collection: str, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    return rank_follow_up(client.query(collection, query, top_k).get("matches", []))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Search field-service work orders")
    parser.add_argument("query")
    parser.add_argument("--collection", default="field-service-work-orders")
    args = parser.parse_args()
    print(json.dumps(search_work_orders(InfraiVectorClient(), args.collection, args.query), indent=2))
