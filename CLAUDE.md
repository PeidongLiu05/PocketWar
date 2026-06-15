# CLAUDE.md — Claude Code Configuration for PocketWar

## Project Context
**App:** PocketWar  
**Stack:** Vue 3 + Spring Boot 3.x + H2 (电脑端) | Ionic 7 + Vue 3 + Capacitor (手机端)  
**Stage:** Phase 3 — 两端规则对齐 & 代码质量提升  
**User Level:** B) Developer — I code with AI assistance  

## Directives
1. **Master Plan:** Read `AGENTS.md` first. It contains the current phase and tasks.
2. **Memory:** Read `MEMORY.md` for detailed progress tracking and known issues.
3. **Plan-First:** Propose a brief plan and wait for approval before coding.
4. **Incremental Build:** Build one small feature at a time. Test frequently.
5. **Pre-Commit:** If hooks exist, run them before commits; fix failures.
6. **No Linting:** Do not act as a linter. Use `npm run lint` if needed.
7. **Communication:** Be concise. Ask clarifying questions when needed.
8. **Rule Consistency:** Game rules MUST be identical between Java (backend) and TypeScript (mobile).

## Commands
- **电脑端后端:** `cd pocketwar-desktop/backend && mvn spring-boot:run`
- **电脑端前端:** `cd pocketwar-desktop/frontend && npm run dev`
- **手机端:** `cd pocketwar-mobile && npx vite` (ionic serve not used directly)
- **测试:** 电脑端 `mvn test` | 手机端 `npx vitest run`
- **类型检查:** 电脑端 `mvn compile` | 手机端 `npx vue-tsc --noEmit`
- **构建:** 电脑端前端 `npm run build` | 手机端 `ionic build`

## Current Phase
Phase 3 — 两端规则对齐 & 代码质量提升
Priority tasks:
1. 手机端 GameEngine.ts 重构 — 匹配桌面端 10x8 六边形棋盘、HP 战斗、棋子层级、合兵/分兵
2. 桌面端测试覆盖 — 合兵/分兵/伤害公式单元测试
3. 前端代码质量 — 抽取 App.vue composable、消除 any 类型、vue-tsc 升级
4. AI 重写 — 移除 Random，改用确定性评价函数

## MVP Feature List
| ID | Feature | Desktop | Mobile |
|----|---------|---------|--------|
| F1 | 双人对战 | Done | Partial |
| F2 | 人机AI | Done (needs fix) | Done (needs fix) |
| F3 | 对局保存与复盘 | Done | Done |
| F4 | 行动点回合制 | Done | Done |
| F5 | 合兵/分兵 | Done | Missing |
| F6 | 编制体系 (军/师/团) | Done | Missing |
| F7 | HP 战斗系统 | Done | Missing |

## How to Start
1. Read `AGENTS.md` for complete project overview
2. Read `MEMORY.md` for current progress and known issues
3. Refer to `agent_docs/` for tech stack details
4. Work on one task at a time; check `MEMORY.md` for verified items

## Important Files
- `pocketwar-desktop/backend/src/main/java/com/pocketwar/service/GameService.java` (1090 lines) — 核心游戏逻辑
- `pocketwar-desktop/frontend/src/App.vue` (732 lines) — 前端主逻辑
- `pocketwar-mobile/src/game-engine/GameEngine.ts` (325 lines) — 手机端游戏引擎 (需重写)
- `pocketwar-mobile/src/types/game.ts` — 手机端类型定义 (需扩展)
- `MEMORY.md` — 进度跟踪和已知问题

## What NOT To Do
- Do NOT modify database schemas without backup plan
- Do NOT add features not in the current phase
- Do NOT skip tests for "simple" changes
- Do NOT use deprecated libraries or patterns
- Do NOT introduce randomness — AI must use deterministic evaluation
- Do NOT use `any` type — use `unknown` with type guards
