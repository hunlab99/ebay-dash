import math

from ebay_dash.aggregations import calculate_category_metrics, normalize_items


def test_normalize_and_metrics_from_sample():
    raw_items = [
        {
            "itemId": "1",
            "title": "Test Item",
            "categoryId": "123",
            "categoryName": "Test Category",
            "price": {"value": "10", "currency": "USD"},
            "seller": {"username": "seller1", "feedbackScore": 100},
            "estimatedAvailableQuantity": 5,
            "soldQuantity": 15,
        },
        {
            "itemId": "2",
            "title": "Test Item 2",
            "categoryId": "123",
            "categoryName": "Test Category",
            "price": {"value": "20", "currency": "USD"},
            "seller": {"username": "seller2", "feedbackScore": 150},
            "estimatedAvailableQuantity": 3,
            "soldQuantity": 5,
        },
    ]

    normalized = normalize_items(raw_items)
    metrics = calculate_category_metrics(normalized)

    assert len(metrics) == 1
    metric = metrics[0]
    assert metric["total_listings"] == 2
    assert metric["total_sold"] == 20
    assert math.isclose(metric["avg_price"], 15.0)
    assert metric["seller_count"] == 2
