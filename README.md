# eBay South Korea Seller Dashboard

한국 발송(Item Location South Korea) 셀러 중 높은 판매율을 가진 카테고리를 빠르게 파악할 수 있는 데이터 파이프라인과 대시보드 예제입니다. eBay Browse/Sell Analytics API를 통해 데이터를 적재하고, Streamlit 기반 UI로 시각화합니다.

## 구성 요소

| 계층 | 구성 | 설명 |
| --- | --- | --- |
| 수집 | `src/ebay_dash/ebay_client.py` | eBay Browse API 호출, 지역/카테고리/가격 필터 |
| 정규화 | `src/ebay_dash/aggregations.py` | 필드 정규화, 판매율/GMV/평균 단가 지표 계산 |
| 저장 | `src/ebay_dash/repository.py` | SQLite(`data/cache.db`)에 원천·지표 테이블 저장 |
| 대시보드 | `src/ebay_dash/dashboard.py` | Streamlit UI, 카테고리·셀러 필터/차트 제공 |
| CLI | `python -m ebay_dash.cli` | 샌드박스/실데이터 수집 파이프라인 실행 |

## 사전 준비

1. [eBay Developer Program](https://developer.ebay.com/) 가입 및 Production 키 확보  
2. OAuth 토큰 발급 후 환경 변수 설정:
   ```bash
   export EBAY_OAUTH_TOKEN="v^1.xxxx"
   export EBAY_APP_ID="..."
   export DASHBOARD_DB_PATH="data/cache.db"
   ```
3. (선택) `.env` 파일을 만들어 위 변수를 저장하면 자동 로드됩니다.

## 설치

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 데이터 적재

샘플 데이터로 빠르게 검증:
```bash
PYTHONPATH=src python3 -m ebay_dash.cli ingest --use-sample
```

실제 eBay Browse API 호출:
```bash
PYTHONPATH=src python3 -m ebay_dash.cli ingest \
  --keyword "kpop" \
  --category-ids 11450 26395 \
  --min-price 20 --max-price 250 \
  --max-pages 3
```

주요 옵션

| 옵션 | 설명 |
| --- | --- |
| `--keyword` | 검색 키워드(공백은 `"`로 감쌈) |
| `--category-ids` | 공백 구분 카테고리 ID 리스트 |
| `--conditions` | eBay Condition ID 목록 (예: `1000`=New) |
| `--min-price`, `--max-price` | USD 기준 가격 필터 |
| `--max-pages` | 페이지네이션 한도 (기본 5) |
| `--use-sample` | API 대신 `data/sample_items.json` 사용 |

## 대시보드 실행

```bash
PYTHONPATH=src streamlit run src/ebay_dash/dashboard.py
```

기능

- 날짜 필터 기반 리프레시 타임라인
- 카테고리별 판매율/GMV Top N 차트
- 셀러 뷰: 피드백 스코어, 평균 판매가, 최근 리스팅

## 데이터 모델

### `items`

| 필드 | 설명 |
| --- | --- |
| `item_id` | eBay itemId |
| `title` | 상품명 |
| `category_id` / `category_name` | 카테고리 정보 |
| `seller_username` | 셀러 ID |
| `price` / `currency` | 가격 |
| `sold_quantity` | 판매 수량(없을 시 0) |
| `available_quantity` | 재고 |
| `sell_through_ratio` | 계산되지 않음 — `category_metrics`에서 집계 |

### `category_metrics`

- `total_listings`, `total_sold`, `sell_through_ratio`
- `avg_price`, `gmv` (총 거래액)
- `top_sellers` JSON(상위 3개 셀러 및 판매량)

## 테스트

```bash
PYTHONPATH=src python3 -m pytest
```

## 운영 고려 사항

- **Rate Limit**: Browse API 일일 한도를 초과하지 않도록 `--max-pages` 및 호출 간 지연을 조정하세요.
- **토큰 갱신**: Refresh Token 플로우 구현 필요. 현재 예제는 발급된 OAuth Access Token을 직접 사용합니다.
- **데이터 품질**: eBay 응답에 `soldQuantity`가 없을 경우 `estimatedAvailableQuantity` 기반 추정 로직을 확장하세요.