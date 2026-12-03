from field_service_search import rank_follow_up


def test_urgent_work_needing_follow_up_is_first():
    results = [
        {"id": "wo-2", "metadata": {"priority": "normal", "follow_up_state": "needed"}},
        {"id": "wo-1", "metadata": {"priority": "urgent", "follow_up_state": "needed"}},
        {"id": "wo-3", "metadata": {"priority": "urgent", "follow_up_state": "done"}},
    ]
    assert [item["id"] for item in rank_follow_up(results)] == ["wo-1", "wo-3", "wo-2"]
