// 🎲 예시 질문 + 실험 조건: shared가 단일 소유자 — 빌드 시 정적 복사/추출 (AR-13/AD-6)
import { copyFileSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
const here = dirname(fileURLToPath(import.meta.url));

const src = join(here, "../../shared/data/sample_questions.json");
if (!existsSync(src)) {
  console.error("❌ shared/data/sample_questions.json이 없습니다 — 데이터 준비(Story 1.x)를 먼저 실행하세요");
  process.exit(1);
}
copyFileSync(src, join(here, "../app/sample-questions.json"));

// 실험 조건 추출 — experiment.py가 유일한 원천, UI 하드코딩 금지
const expPath = join(here, "../../shared/config/experiment.py");
const exp = readFileSync(expPath, "utf-8");
const grab = (name) => {
  const m = exp.match(new RegExp(`^${name}\\s*=\\s*["']?([^"'#\\n]+)["']?`, "m"));
  return m ? m[1].trim() : "?";
};
const docsPath = join(here, "../../shared/data/docs_ko.json");
const docCount = existsSync(docsPath) ? JSON.parse(readFileSync(docsPath, "utf-8")).length : 0;
const info = {
  llm: grab("LLM_MODEL"),
  embed: grab("EMBED_MODEL"),
  top_k: grab("TOP_K"),
  search_mode: grab("SEARCH_MODE"),
  dataset: `HotpotQA-KO ${docCount.toLocaleString()}문단`,
};
writeFileSync(join(here, "../app/experiment-info.json"), JSON.stringify(info, null, 1));
console.log("sample_questions + experiment-info 생성 완료:", info);
