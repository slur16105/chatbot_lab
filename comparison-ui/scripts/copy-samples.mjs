// 🎲 예시 질문: shared가 단일 소유자 — 빌드 시 정적 복사 (스파인 AR-13)
import { copyFileSync, existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
const here = dirname(fileURLToPath(import.meta.url));
const src = join(here, "../../shared/data/sample_questions.json");
if (!existsSync(src)) {
  console.error("❌ shared/data/sample_questions.json이 없습니다 — 데이터 준비(Story 1.x)를 먼저 실행하세요");
  process.exit(1);
}
copyFileSync(src, join(here, "../app/sample-questions.json"));
console.log("sample_questions.json 복사 완료");
