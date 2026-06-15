# Product Requirements Document: PocketWar MVP (Final)

**版本：** 1.0  
**状态：** 已确认，进入技术设计  
**更新日期：** 2026-06-02  
**目标交付：** 7 天内完成电脑端 + 手机端可玩 MVP（含双人对战、人机AI、复盘）

---

## 1. 产品概述（不变）

**App 名称：** PocketWar  
**一句话定位：** 一款纯策略、无随机、快节奏的手机/电脑兵棋推演工具。  
**核心价值：** 让讨厌运气的策略爱好者在几分钟内完成一场公平、可复盘、有真实感的战役推演。  
**展示目标：** 作为作品集案例，展示前后端分离架构（电脑端） + 跨平台移动端（Ionic+Capacitor）的开发能力。

---

## 2. 目标用户（不变）

与上一版 PRD 相同，核心用户是喜欢战棋、讨厌运气成分、希望在手机/电脑上快速对战的普通玩家。

---

## 3. 用户旅程（不变）

小明 → 发现作品集 → 打开电脑端或手机端 → 选择人机对战 → 每回合有限行动点 → 胜利 → 复盘分析 → 还想再来一局。

---

## 4. MVP 功能列表（确认）

| ID | 功能 | 电脑端实现 | 手机端实现 | 优先级 |
|----|------|-----------|-----------|--------|
| F1 | 双人对战（同一设备轮流） | Vue前端调用Spring Boot API | Ionic+Vue内置游戏引擎 | P0 |
| F2 | 简单人机AI（随机合法移动） | 后端Java AI模块 | 前端TS版AI（规则移植） | P0 |
| F3 | 对局保存与复盘 | 后端H2数据库存储每一步，前端回放 | localStorage存储，前端回放 | P0 |
| F4 | 非传统回合制（行动点+按兵不动） | 后端核心逻辑 | 前端核心逻辑 | P0 |

**注意：** 两端的规则通过共享设计文档保证一致，允许实现细节微小差异（2A）。

---

## 5. 技术架构（详细）

### 5.1 电脑端（Vue + Spring Boot）

```
电脑端项目结构
pocketwar-desktop/
├── backend/                 # Spring Boot (Maven)
│   ├── src/main/java/com/pocketwar/
│   │   ├── controller/      # GameController, HistoryController
│   │   ├── service/         # GameService (核心引擎), AIService
│   │   ├── model/           # Board, Piece, GameState, ActionLog
│   │   ├── repository/      # GameRepository (H2)
│   │   └── config/          # WebConfig (CORS)
│   └── pom.xml
└── frontend/                # Vue 3 + Vite
    ├── src/
    │   ├── components/      # Chessboard, Piece, StatusBar
    │   ├── views/           # GameView, HistoryView, ReplayView
    │   ├── services/        # api.js (axios)
    │   └── App.vue
    └── package.json
```

**核心逻辑位置：** 后端 Java 类 `GameService` 包含棋盘初始化、移动/攻击合法性、行动点管理、回合切换、胜负判定。  
**AI：** `AIService` 收集所有合法动作，随机选择一个执行。  
**数据库：** H2 文件模式，存储每局游戏的每一步（`move_number`, `from_x`, `from_y`, `to_x`, `to_y`, `action_type`）及结果。

**API 设计（REST）：**
- `POST /api/game/new` – 创建新游戏（可选参数：模式 human_vs_human / human_vs_ai）
- `POST /api/game/{gameId}/action` – 执行动作（移动/攻击/结束回合），返回最新状态
- `GET /api/game/{gameId}/state` – 获取当前棋盘状态
- `POST /api/game/{gameId}/save` – 保存当前对局到数据库
- `GET /api/history` – 获取历史对局列表
- `GET /api/history/{gameId}/moves` – 获取某局的所有步数用于回放

### 5.2 手机端（Ionic + Vue + Capacitor）

```
pocketwar-mobile/
├── src/
│   ├── app/                 # Vue 主入口
│   ├── components/          # 复用棋盘组件
│   ├── views/               # GameView, HistoryView, ReplayView
│   ├── game-engine/         # 核心游戏逻辑（TypeScript）
│   │   ├── Board.ts
│   │   ├── Piece.ts
│   │   ├── GameEngine.ts    # 移动/攻击/行动点/胜负
│   │   ├── AI.ts            # 随机合法AI
│   │   └── storage.ts       # localStorage 存取对局
│   └── theme/               # 低多边形风格CSS
├── capacitor.config.ts
└── package.json
```

**特点：** 不依赖后端，所有逻辑在前端 TypeScript 中实现，规则与电脑端 Java 逻辑保持一致（通过文档同步）。  
**存储：** 使用 Capacitor Preferences 或直接 localStorage 保存每局记录（JSON 格式）。  
**打包 APK：** `ionic build` → `npx cap add android` → `npx cap sync` → Android Studio 生成 APK。

---

## 6. 游戏规则（快速参考）

- **棋盘：** 6x6 或 8x8 方格（建议 6x6 减少 MVP 工作量）。
- **单位：** 每方 3 个基本单位（如步兵）。移动范围：相邻格子（上下左右）。攻击范围：相邻格子，攻击即移除对方单位。
- **行动点：** 每回合 3 点。移动或攻击各消耗 1 点。剩余行动点可主动结束回合（按兵不动）。
- **获胜条件：** 消灭对方所有单位，或占领对方底线（可选简化：仅全灭）。
- **无随机性：** 移动和攻击结果确定，无骰子、无概率。

---

## 7. 成功指标（不变）

- 朋友玩完后觉得“还想再来一局”。
- 手机端 APK 能在真机安装并离线完成双人对战 + 人机对战 + 复盘。
- 电脑端通过 REST API 完整实现所有功能并提供历史记录。

---

## 8. 一周开发计划（细化到每天产出）

| 天数 | 电脑端任务 | 手机端任务 | 每日验收 |
|------|------------|------------|----------|
| **第1天** | 搭建 Spring Boot 项目，定义数据模型（Board, Piece, GameState），创建 H2 数据库配置。 | 创建 Ionic + Vue 项目，设计棋盘网格组件，实现静态棋盘显示。 | 电脑端：能启动后端；手机端：显示棋盘。 |
| **第2天** | 实现 `GameService` 核心逻辑：移动/攻击合法性、行动点消耗、回合切换、胜负判定（写单元测试）。 | 移植规则为 TypeScript 版 `GameEngine`，实现相同的移动/攻击/行动点逻辑。 | 两端的核心逻辑独立完成初步单元测试（可在控制台测试）。 |
| **第3天** | 实现 REST API（创建游戏、执行动作、获取状态），并配置 CORS；前端 Vue 简单调用 API，完成双人对战交互。 | 手机端实现双人对战 UI（两个玩家轮流点击），集成 GameEngine，完成双人对战全流程。 | 电脑端和手机端都能进行双人对战（同一设备）。 |
| **第4天** | 实现 `AIService`（随机合法移动），并添加到 API（支持 human_vs_ai 模式）。 | 手机端实现 AI 对手（同样随机合法移动），集成到 GameView。 | 两端的人机对战模式可玩，AI 不卡死。 |
| **第5天** | 实现保存对局：后端增加 `/save` 接口，将当前游戏状态和所有动作存入 H2；实现历史列表和回放 API。 | 手机端实现 localStorage 存储对局（保存每步记录），实现历史列表和回放界面（步进播放）。 | 两端都能保存/回放已结束的对局。 |
| **第6天** | 美化电脑端界面（低多边形风格），优化响应式布局；调试跨域、异常处理；编写 README 启动说明。 | 美化手机端界面，适配各种屏幕尺寸；测试 Capacitor 打包流程，生成测试 APK。 | 电脑端作品集可运行；手机端 APK 安装后能正常游戏。 |
| **第7天** | 整合测试、修复 bug；录制演示视频/截图；部署电脑端前端到 GitHub Pages（后端仍须本地运行，提供下载包）。 | 手机端发布 APK 文件供下载；编写手机端使用说明。 | 两端完整功能演示，收集朋友反馈。 |

---

## 9. 风险与应对

| 风险 | 概率 | 应对措施 |
|------|------|----------|
| 两端规则实现不一致导致策略差异 | 中 | 提前写好规则文档（Markdown），两端的开发者（您自己）同步实现，并编写相同的一组测试用例。 |
| 手机端打包 APK 遇到签名问题 | 低 | 使用调试签名即可，不影响展示。 |
| 一周时间不够同时完成两端完整功能 | 中 | 优先保证电脑端完整功能 + 手机端双人对战+复盘，手机端人机 AI 可简化或稍后补充（但您已选 3B，尽力完成）。 |
| Spring Boot 与 Vue 联调 CORS 问题 | 低 | 配置 `@CrossOrigin` 或 WebConfig 允许所有源（开发环境）。 |

---

## 10. 成本确认（零成本可行性）

- **开发工具：** IntelliJ IDEA Community / VS Code / Android Studio – 免费
- **后端：** Spring Boot + H2 – 免费
- **前端：** Vue, Ionic, Capacitor – 免费
- **打包：** Android Studio 生成 APK – 免费
- **部署：** GitHub 仓库 + GitHub Pages（仅前端静态） – 免费
- **无任何付费 API 或云服务** – 满足要求
