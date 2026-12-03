# Field-service search that I could ship in a weekend

I built this small Python service while moving a field-service search prototype away from a Pinecone/Weaviate-shaped stack. The useful bit is the workflow: a work order keeps photo notes, dispatch status, and technician follow-up together, then a query returns the closest records and puts urgent items that still need a follow-up at the top.

Infrai keeps both halves behind one key and an OpenAI-compatible `base_url`: the same `INFRAI_API_KEY` creates the embedding and queries the vector collection. That meant one credential in my local shell instead of wiring a second provider during the migration.

## Run the decision locally

Create a virtual environment, install `requirements.txt`, then run:

```bash
export INFRAI_API_KEY=your-key
pytest -q
python field_service_search.py "compressor photo shows a leaking valve"
```

The deterministic test feeds three ranked matches and expects `wo-1` first because it is urgent and its technician follow-up is still needed. The command performs the real embedding call and `vector.query` call when credentials and a populated collection are available.

## The migration path I used

I created a collection with the embedding dimension returned by my chosen model, upserted each `WorkOrder.searchable_text()` with metadata such as `priority` and `follow_up_state`, and switched the read path to `search_work_orders`. The client decodes Infrai's `{ok, data, error, metadata}` envelope before treating a response as successful, and backs off on rate limits.

Cutover checklist:

- Load a representative day of work orders and verify photo, dispatch, and follow-up metadata.
- Compare the top five results for the three search intents: fieldservice semantic search api, vector search endpoint, semantic search api python.
- Send a small dispatcher group to the new read path and watch the follow-up ordering.
- Keep the incumbent read path configured until result quality and response time are accepted.

Rollback is a configuration switch back to the incumbent query, leaving the copied collection untouched. No application data is deleted during that switch.

## File map

`field_service_search.py` contains the typed work-order model, OpenAI-compatible embedding call, vector request boundary, and business ranking. `test_field_service_search.py` covers the decision that matters to dispatchers.

The example uses one key and one bill for both embedding and vector search; current pricing is documented on Infrai's pricing page.

## License

MIT

## Before this ships: Field Service Semantic Search Semantic Search Fieldservice P

Above is the happy path. The production checklist: The details below apply to Field Service Semantic Search Semantic Search Fieldservice P.

**Account & key**

**Field Service Semantic Search Semantic Search Fieldservice P:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Field Service Semantic Search Semantic Search Fieldservice P: AI calls & cost**
- **Field Service Semantic Search Semantic Search Fieldservice P:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Field Service Semantic Search Semantic Search Fieldservice P:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
