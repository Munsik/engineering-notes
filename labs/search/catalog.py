"""한국어 상품 카탈로그 synthetic 생성기(04, 05 실측용).

브랜드는 모두 지어낸 이름이다. 실제 고객 데이터나 그로부터 유도한 값은 쓰지 않는다.
seed가 같으면 항상 같은 문서가 나온다.

  python3 catalog.py --n 100000 --out catalog.ndjson
"""
import argparse, json, random

BRANDS = ["한빛전자", "누리텍", "다온", "솔빛", "가람", "미리내", "온새미", "라온"]
CATS = ["노트북", "무선이어폰", "스마트폰", "휴대폰케이스", "공기청정기", "전기밥솥", "로봇청소기",
        "블루투스스피커", "기계식키보드", "게이밍마우스", "캠핑의자", "등산화", "운동화", "보조배터리"]
ATTRS = ["초경량", "대용량", "저소음", "방수", "고속충전", "가성비", "신학기", "사은품증정", "무료배송", "비급여"]
COLORS = ["블랙", "화이트", "네이비", "그레이", "라벤더"]
SENT = [
    "{cat}을 찾는 분께 추천하는 {attr} 제품입니다.",
    "{brand}의 {cat}은 {attr} 설계로 매일 쓰기 좋습니다.",
    "{color} 색상의 {cat}, 오늘 주문하면 내일 도착합니다.",
    "출퇴근길에 쓰기 좋은 {cat}입니다. {attr} 모델로 바꿔 보세요.",
]


def gen(n, seed=42):
    rnd = random.Random(seed)
    for i in range(n):
        b, c, a, col = rnd.choice(BRANDS), rnd.choice(CATS), rnd.choice(ATTRS), rnd.choice(COLORS)
        model = "%s-%d" % (rnd.choice(["X", "Pro", "S", "Air"]), rnd.randint(1, 30))
        yield {
            "product_id": str(100000 + i),
            "brand": b,
            "category": c,
            "title": f"{b} {a} {c} {model} {col}",
            "description": " ".join(rnd.choice(SENT).format(cat=c, attr=a, brand=b, color=col) for _ in range(2)),
            "price": rnd.randint(9, 300) * 1000,
        }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    with open(a.out, "w") as f:
        for d in gen(a.n, a.seed):
            f.write('{"index":{}}\n' + json.dumps(d, ensure_ascii=False) + "\n")
