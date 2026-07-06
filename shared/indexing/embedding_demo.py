"""임베딩 감 잡기 데모 (Story 1.4 Task 2 — 학습용, 파이프라인 아님).

실행: uv run python -m shared.indexing.embedding_demo

무엇을 보여주나:
  1) 문장 1개 → bge-m3 가 숫자 1,024개(벡터)로 바꾼다. 앞 8개만 미리보기.
  2) "의미가 비슷한 두 문장"과 "무관한 두 문장"의 코사인 유사도를 비교한다.
     비슷할수록 1에 가깝고, 무관할수록 0(또는 그 이하)에 가깝다.

이 스크립트는 창고(Supabase)에 아무것도 쓰지 않는다. 순수 관찰용이다.
"""

import math

import ollama

from shared.config.settings import get_settings


def cosine(a: list[float], b: list[float]) -> float:
    """두 벡터가 '같은 방향'을 얼마나 가리키는지(-1~1). 1이면 의미가 매우 비슷."""
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb)


def main() -> int:
    client = ollama.Client(host=get_settings().ollama_host)

    # (1) 문장 하나가 벡터로 바뀌는 모습
    sentence = "불 테리어는 영국이 원산지인 견종이다."
    vec = client.embed(model="bge-m3", input=[sentence])["embeddings"][0]
    print("■ 문장 →  숫자 벡터")
    print(f"  문장   : {sentence}")
    print(f"  차원   : {len(vec)}개의 숫자")
    preview = ", ".join(f"{x:+.3f}" for x in vec[:8])
    print(f"  앞 8개 : [{preview}, ...]")
    print()

    # (2) 유사도 비교
    base = "이 개의 원산지는 어디인가?"
    similar = "불 테리어는 어느 나라에서 왔는가?"   # 의미가 가까움
    unrelated = "오늘 서울의 점심 메뉴로 뭐가 좋을까?"  # 무관함

    embs = client.embed(model="bge-m3", input=[base, similar, unrelated])["embeddings"]
    sim_close = cosine(embs[0], embs[1])
    sim_far = cosine(embs[0], embs[2])

    print("■ 유사도 비교 (기준 문장과의 코사인 유사도)")
    print(f"  기준   : {base}")
    print(f"  비슷함 : {similar}")
    print(f"           → 유사도 {sim_close:.3f}")
    print(f"  무관함 : {unrelated}")
    print(f"           → 유사도 {sim_far:.3f}")
    print()

    if sim_close > sim_far:
        print(f"✔ 비슷한 문장({sim_close:.3f})이 무관한 문장({sim_far:.3f})보다 높다 — 검색이 이렇게 동작한다.")
        return 0
    print(f"❌ 예상과 다름: 비슷함 {sim_close:.3f} ≤ 무관함 {sim_far:.3f}")
    return 1


if __name__ == "__main__":
    import sys

    sys.exit(main())
