# System Memory & Context
<!--
AGENTS: Update this file after every major milestone, structural change, or resolved bug.
DO NOT delete historical context if it is still relevant. Compress older completed items.
-->

## Active Phase & Goal
**Current Task:** Phase 2 — 合兵/分兵系统 & 数值系统完善
**Overall Progress:** 桌面端核心游戏逻辑基本完成；手机端落后需追赶；两端规则不一致

## Project Status Summary (2026-06-08)

### Desktop Backend (GameService.java, 1090 lines) — ~85% complete
- [x] 10x8 六边形棋盘
- [x] 棋子层级体系 (军/师/团) 及命名格式 `A-1军-1师-1团`
- [x] 行动点系统 (3 AP/turn)
- [x] HP 血条战斗系统 (`delta_hp = atk - def/2`)
- [x] 编制面板 (右侧树状展开)
- [x] 分兵功能 (军→师→团, 含跨级分兵)
- [x] 合兵功能 (SAME_UNIT/INDIRECT_SAME/DIFFERENT_UNIT/WITH_HQ 4种衰减)
- [x] HQ 机制 (指挥部/军部/师部, 200HP/50攻防, 不受衰减)
- [x] 消灭敌军指挥部 debuff (0.8/0.65/0.5 衰减链)
- [x] 合兵后重新分兵 (consumedChildren 跟踪, 空壳解散)
- [x] AI 对手 (随机合法动作)
- [x] 对局保存/复盘 (H2 + JPA)
- [x] REST API (GameController, HistoryController)
- [x] 合兵/分兵/禁合边界测试 (新增10个测试, 共20个)
- [ ] 伤害公式/Debuff/跨兵种战斗测试缺失
- [ ] AI 使用 Random (违反"无随机"约束)
- [ ] 无集成测试、无 Controller 测试

### Desktop Frontend (App.vue, 732 lines) — ~75% complete
- [x] 棋盘渲染 (Cell.vue / Chessboard.vue, 点顶六边形)
- [x] 编制面板 UI (树状展开/折叠)
- [x] 合兵/分兵前端交互
- [x] 回放模式 (客户端重放 ActionLog[])
- [x] 历史对局管理 (HistoryPanel.vue)
- [ ] App.vue 过大 (732行), 需抽取 composable
- [ ] 六边形偏移量定义重复4次 (magic number)
- [ ] 多处 `catch (error: any)` 违反类型安全
- [ ] vue-tsc ^1.x 与 Vue 3.4 不兼容
- [ ] 无任何前端测试
- [ ] 初始棋子位置硬编码 (应从后端获取)

### Mobile (pocketwar-mobile, GameEngine.ts) — ~30% complete
- [x] 基本游戏循环 (MOVE/ATTACK/END_TURN)
- [x] 13个单元测试 (Vitest)
- [x] localStorage 保存/加载
- [ ] 6x6 方格棋盘 (应为 10x8 六边形)
- [ ] 无棋子层级 (扁平 INFANTRY 类型, 无军/师/团)
- [ ] 无 HP 系统 (秒杀模式)
- [ ] 无合兵/分兵功能
- [ ] 无 HQ 机制
- [ ] Ionic UI 库已添加但未使用
- [ ] 两端规则不一致 (违反 AGENTS.md 核心约束)

## Architectural Decisions
- 2026-06-02 — 双轨架构: 电脑端前后端分离 REST；手机端全前端本地逻辑
- 2026-06-02 — H2 持久化对局记录；手机端 localStorage
- 2026-06-08 — 后端功能远超手机端，需优先对齐

## Known Issues & Quirks
1. AI 使用 `Random` 选择动作 — 违反"无随机"约束
2. `computeCompositeStats` 使用硬编码 0.95 而非命名常量
3. 六边形邻接逻辑在 `GameService` 和 `Position` 类中重复实现
4. `dist/` 目录存在于前端 git 中 (不应提交构建产物)
5. 手机端 Ionic 库已安装但组件未使用 (仅用原生 CSS)

## Completed Phases
- [x] Phase 1 — 项目初始化 & 数据模型定义
- [x] Phase 2a — 棋盘渲染 & 基本游戏循环
- [x] Phase 2b — 战斗数值系统 & HQ 机制
- [x] Phase 2c — 合兵/分兵系统
- [x] Phase 2d — 对局保存/复盘功能
- [ ] Phase 3 — 两端规则对齐 & 手机端追赶
- [ ] Phase 4 — 代码质量 (测试覆盖, 重构, 类型安全)
- [ ] Phase 5 — 美化 & 打包部署
