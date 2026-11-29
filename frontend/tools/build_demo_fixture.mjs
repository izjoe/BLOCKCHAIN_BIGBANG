// Trích 3 ca demo S01, S11, S21 từ scenarios.json của nhóm Dataset thành js/fixture-demo.js
// để DApp (chạy trong trình duyệt, không đọc được file ngoài thư mục web) dùng đúng số liệu fixture.
//
//   node tools/build_demo_fixture.mjs [thư-mục-fixture]
//
// Mặc định tìm ../data/snapshots/v3.0.1-level2 (khi DApp nằm trong frontend/ của repo nhóm).
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, "..");
export function findFixtureDir(arg) {
  const candidates = [arg, process.env.FIXTURE_DIR,
    join(root, "..", "data", "snapshots", "v3.0.1-level2")].filter(Boolean);
  const dir = candidates.find((d) => existsSync(join(d, "scenarios.json")));
  if (!dir) throw new Error(`Không tìm thấy scenarios.json. Đã thử:\n  ${candidates.join("\n  ")}`);
  return dir;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const dir = findFixtureDir(process.argv[2]);
  const data = JSON.parse(readFileSync(join(dir, "scenarios.json"), "utf8"));
  const pick = {};
  for (const id of ["S01", "S11", "S21"]) {
    const s = data.scenarios.find((x) => x.scenarioId === id);
    if (!s) throw new Error(`Thiếu ${id} trong scenarios.json`);
    pick[id] = {
      category: s.category, path: s.path, itemCode: s.itemCode, deliveryId: s.deliveryId,
      quantities: s.quantities, expectedOutcome: s.expectedOutcome,
      steps: s.executionSteps.map((st) => ({
        stepNumber: st.stepNumber, functionName: st.functionName, callerAddress: st.callerAddress,
        parameters: st.parameters, expectedStateAfter: st.expectedStateAfter, emitsEvent: st.emitsEvent,
      })),
    };
  }
  const out = `// TỰ SINH bởi tools/build_demo_fixture.mjs từ scenarios.json (version ${data.version}). Không sửa tay.
export const DEMO_FIXTURE_VERSION = ${JSON.stringify(data.version)};
export const DEMO_SCENARIOS = ${JSON.stringify(pick, null, 2)};
`;
  writeFileSync(join(root, "js", "fixture-demo.js"), out);
  console.log(`OK: js/fixture-demo.js (version ${data.version}) từ ${dir}`);
}
