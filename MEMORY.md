# System Memory & Context
<!--
AGENTS: Update this file after every major milestone, structural change, or resolved bug.
DO NOT delete historical context if it is still relevant. Compress older completed items.
-->

## Active Phase & Goal
**Current Task:** Phase 2 — Deployment & Combat mechanics
**Overall Progress:** 桌面端核心游戏逻辑基本完成；手机端未同步

## Project Status Summary (2026-06-16)

### Desktop Backend (GameService.java, ~957 lines) — ~90% complete
- [x] 26x16 六边形棋盘, 最大堆叠 3
- [x] 棋子类型: PLAYER_HQ, ARMY_HQ, DIVISION, TANK_BRIGADE, ARTILLERY_REGIMENT
- [x] 半径 3 军群部署: 中心点限制在侧面+上下边界内, 3 军群互不重叠
- [x] HQ 覆灭即时胜利 (PLAYER_HQ) + 下属 debuff 0.6× (ARMY_HQ)
- [x] 六边形攻击优先: non-HQ → ARMY_HQ → PLAYER_HQ
- [x] 伤害公式: `baseDmg = atk * atk/(atk+def)`, MIN_DMG=30
- [x] 地形加成: 城镇 1.6×, 山地 1.3×
- [x] 山地眩晕: 部署或移动至山地后 3 回合无法行动
- [x] 扰动系统: 按 strength 随机偏移棋子/改变地形
- [x] 后手攻击记录 + 切换回合
- [x] AI 对手 (随机合法动作)
- [x] 对局保存/复盘 (H2 + JPA)
- [x] REST API (GameController, HistoryController)
- [x] 21 个测试 (17 GameServiceTest + 4 PerformanceTest)
- [ ] AI 使用 Random (违反"无随机"约束)
- [ ] 无集成测试、无 Controller 测试

### Desktop Frontend (App.vue) — ~75% complete
- [x] 棋盘渲染 (Cell.vue / Chessboard.vue, 点顶六边形)
- [x] 六边形操作 (选择/移动/攻击)
- [x] 有效攻防展示 (需匹配后端 0.6 debuff)
- [ ] 待重构 (composable 抽取, 类型安全)

### Mobile (pocketwar-mobile) — ~0% complete (落后)
- [ ] 需要从桌面端同步完整游戏逻辑

## Current Rules Summary
- **棋盘**: 26×16 六边形 (轴向坐标), 半行偏移
- **每方棋子**: 1× PLAYER_HQ + 3× ARMY_HQ + 3× TANK_BRIGADE + 3× ARTILLERY_REGIMENT + 9× DIVISION = 19/side, 38 total
- **部署**: 每方 3 个军群, 半径 3, 中心限制在边界内随机, 军群互不重叠 (hexDistance ≥ 6)
- **军群组成**: 1× ARMY_HQ (中心或距离 1) + 5× 单位 (随机半径内)
- **PLAYER_HQ 位置**: 蓝 col 1-3, 红 col 22-24, 不在任何军群半径内
- **单位归属**: non-HQ 棋子绑定 ARMY_HQ (parentPieceId)
- **攻击优先**: 同一格按类型优先级伤害: non-HQ(1) → ARMY_HQ(2) → PLAYER_HQ(3)
- **游戏结束**: PLAYER_HQ 被摧毁 → 攻击方即时胜利
- **PLAYER_HQ 覆灭**: 即时胜利, 不等全灭
- **ARMY_HQ 覆灭**: 下属单位 ATK/DEF ×0.6
- **地形**: 城镇 +60%, 山地 +30%, 山地眩晕 3 回合

## Architectural Decisions
- 2026-06-02 — 双轨架构: 电脑端前后端分离 REST；手机端全前端本地逻辑
- 2026-06-16 — 部署半径: 4→3 以确保完整圆在边界内且 3 军不重叠
- 2026-06-16 — 中心点范围限制: 蓝 x∈[3,9] y∈[3,12], 红 x∈[16,22] y∈[3,12]

## Known Issues & Quirks
1. AI 使用 `Random` 选择动作 — 违反"无随机"约束
2. `dist/` 目录存在于前端 git 中 (不应提交构建产物)
3. 手机端严重落后桌面端

## Completed Phases
- [x] Phase 1 — 项目初始化 & 数据模型定义
- [x] Phase 2a — 棋盘渲染 & 基本游戏循环  
- [x] Phase 2b — 战斗数值系统 & HQ 机制 (伤害公式, debuff, 攻击优先)
- [x] Phase 2c — 部署系统 (半径集群, 边界约束, 互不重叠)
- [x] Phase 2d — 对局保存/复盘功能
- [ ] Phase 3 — 两端规则对齐 & 手机端追赶
- [ ] Phase 4 — 代码质量 (测试覆盖, 重构, 类型安全)
- [ ] Phase 5 — 美化 & 打包部署
