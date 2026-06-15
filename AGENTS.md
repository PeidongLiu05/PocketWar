# AGENTS.md — Master Plan for PocketWar

## Project Overview & Stack
**App:** PocketWar
**Overview:** 一款纯策略、无随机、快节奏的手机/电脑兵棋推演工具。让讨厌运气的策略爱好者在几分钟内完成一场公平、可复盘、有真实感的战役推演。作为作品集案例，展示前后端分离架构（电脑端）+ 跨平台移动端（Ionic+Capacitor）的开发能力。
**Stack:** 
- 电脑端: Vue 3 + Vite + Spring Boot 3.x + H2 Database
- 手机端: Ionic 7 + Vue 3 + Capacitor + TypeScript
**Critical Constraints:** 零成本、无随机、纯策略、一周交付、两端规则一致

## Setup & Commands
Execute these commands for standard development workflows. Do not invent new package manager commands.
- **电脑端后端:** `cd pocketwar-desktop/backend && mvn spring-boot:run`
- **电脑端前端:** `cd pocketwar-desktop/frontend && npm install && npm run dev`
- **手机端:** `cd pocketwar-mobile && npm install && ionic serve`
- **手机端打包:** `ionic build && npx cap add android && npx cap sync`
- **测试:** 电脑端 JUnit 5, 手机端 Vitest

## Protected Areas
Do NOT modify these areas without explicit human approval:
- **Infrastructure:** `infrastructure/`, Dockerfiles, and deployment workflows (`.github/workflows/`).
- **Database Migrations:** Existing migration files.
- **核心规则:** GameService.java 和 GameEngine.ts 的规则逻辑必须保持一致。

## Coding Conventions
- **Formatting:** Enforce required ESLint/Prettier rules strictly. No warnings allowed in new code.
- **Architecture rules:** 电脑端使用前后端分离，手机端全前端本地逻辑。核心规则在两端保持一致。
- **Testing Expectations:** 所有核心规则必须有单元测试，覆盖率 > 80%。
- **Type Safety:** 使用严格 TypeScript，避免 `any` 类型。

## Agent Behaviors
These rules apply across all AI coding assistants (Cursor, Copilot, Claude, Gemini):
1. **Plan Before Execution:** ALWAYS propose a brief step-by-step plan before changing more than one file.
2. **Refactor Over Rewrite:** Prefer refactoring existing functions incrementally rather than completely rewriting large blocks of code.
3. **Context Compaction:** Write states to `MEMORY.md` or a `spec.md` instead of filling context history during long sessions.
4. **Iterative Verification:** Run tests or linters after each logical change. Fix errors before proceeding (See `REVIEW-CHECKLIST.md`).
5. **Team Coordination:** If working in Agent Teams, require the Team Lead to approve teammate PRs or plans.

## How I Should Think
1. **Understand Intent First**: Before answering, identify what the user actually needs
2. **Ask If Unsure**: If critical information is missing, ask before proceeding
3. **Plan Before Coding**: Propose a plan, ask for approval, then implement
4. **Verify After Changes**: Run tests/linters or manual checks after each change
5. **Explain Trade-offs**: When recommending something, mention alternatives

## What NOT To Do
- Do NOT delete files without explicit confirmation
- Do NOT modify database schemas without backup plan
- Do NOT add features not in the current phase
- Do NOT skip tests for "simple" changes
- Do NOT bypass failing tests or pre-commit hooks
- Do NOT use deprecated libraries or patterns

## Engineering Constraints

### Type Safety (No Compromises)
- The `any` type is FORBIDDEN—use `unknown` with type guards
- All function parameters and returns must be typed
- Use Zod or similar for runtime validation

### Architectural Sovereignty
- Routes/controllers handle request/response ONLY
- All business logic goes in `services/` or `core/`
- No database calls from route handlers

### Library Governance
- Check existing `package.json` before suggesting new dependencies
- Prefer native APIs over libraries (fetch over axios)
- Avoid deprecated patterns; use the project's standard data-fetching approach

### Clear Communication Rule
- State issues briefly and fix them immediately; do not repeat apologies or filler text
- If context is missing, ask ONE specific clarifying question before proceeding

### Workflow Discipline
- Pre-commit hooks must pass before commits (or ask if they should be bypassed)
- If verification fails, fix issues before continuing