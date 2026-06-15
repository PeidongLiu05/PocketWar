\# Technical Design Document: PocketWar MVP



\*\*版本：\*\* 1.0  

\*\*状态：\*\* 可实施  

\*\*对应 PRD：\*\* PRD-PocketWar-MVP.md  

\*\*目标交付：\*\* 7 天（电脑端 + 手机端完整可玩）



\---



\## 1. 执行摘要



\*\*系统名称：\*\* PocketWar  

\*\*架构模式：\*\* 双轨制（电脑端：前后端分离 REST；手机端：全前端本地逻辑）  

\*\*核心约束：\*\* 零成本、无随机、纯策略、一周交付  

\*\*技术债务承诺：\*\* 手机端与电脑端规则通过文档同步，允许实现细节微小差异（2A 原则）。



\---



\## 2. 整体架构



\### 2.1 双轨架构图（电脑端 vs 手机端）



```mermaid

graph LR

&#x20;   subgraph Desktop

&#x20;       A1\[Vue 3 Frontend] -- REST/HTTP --> B1\[Spring Boot Backend]

&#x20;       B1 -- JDBC --> C1\[H2 Database]

&#x20;       B1 --> D1\[AI Service - Random]

&#x20;   end



&#x20;   subgraph Mobile

&#x20;       A2\[Ionic + Vue + Capacitor] --> C2\[localStorage / Preferences]

&#x20;       A2 --> D2\[AI Module - TypeScript]

&#x20;   end



&#x20;   style Desktop fill:#e1f5fe

&#x20;   style Mobile fill:#fff3e0

```



\### 2.2 设计原则



| 原则 | 说明 |

|------|------|

| \*\*规则一致性\*\* | 移动/攻击/行动点/胜负判定在两端必须完全一致。通过共享设计文档 + 相同单元测试用例保证。 |

| \*\*后端权威\*\* | 电脑端所有合法操作由后端 `GameService` 验证，前端仅负责渲染和发送动作。 |

| \*\*前端自治\*\* | 手机端不依赖后端，全部逻辑用 TypeScript 实现，实现完全离线对战和复盘。 |

| \*\*无随机性\*\* | AI 只在合法动作集合中随机选择，不引入概率。移动/攻击结果确定。 |



\---



\## 3. 技术栈决定



\### 电脑端



| 层 | 技术选型 | 理由 |

|----|----------|------|

| 前端 | Vue 3 + Vite | 轻量、组合式 API、易于快速开发棋盘交互 |

| 后端 | Spring Boot 3.x | 熟悉度高、REST 快速搭建、内置 H2 |

| 数据库 | H2 (文件模式) | 零安装、单文件存储、支持 JDBC |

| API 风格 | REST | 简单直观，符合 MVP 需求 |

| 部署 | 后端打包为 jar，前端静态托管至 GitHub Pages | 免费、无需云服务 |



\### 手机端



| 层 | 技术选型 | 理由 |

|----|----------|------|

| 框架 | Ionic 7 + Vue 3 | 跨平台、Capacitor 打包原生 APK、UI 组件丰富 |

| 核心逻辑 | TypeScript 5 | 类型安全、易于移植 Java 规则 |

| 存储 | Capacitor Preferences / localStorage | 轻量、无需后端 |

| 打包 | Android Studio (debug 签名) | 免费、生成可安装 APK |



\### 共通



| 领域 | 方案 |

|------|------|

| 规则文档 | Markdown，包含所有合法性公式、行动点计算、胜负条件 |

| 单元测试 | 电脑端: JUnit 5；手机端: Vitest |

| 版本控制 | Git (GitHub) |



\---



\## 4. 数据模型与 API 设计



\### 4.1 核心数据结构（Java / TypeScript 共用）



```java

// 位置

record Position(int x, int y) {}



// 棋子（双方各3个步兵，可扩展）

enum PieceType { INFANTRY }

enum Player { PLAYER\_A, PLAYER\_B }



class Piece {

&#x20;   String id;

&#x20;   Player owner;

&#x20;   PieceType type;

&#x20;   Position pos;

}



// 游戏状态

class GameState {

&#x20;   String gameId;

&#x20;   Player currentTurn;

&#x20;   int currentActionPoints;  // 0..3

&#x20;   List<Piece> pieces;

&#x20;   boolean isGameOver;

&#x20;   Player winner;

}

```



\### 4.2 动作类型



```java

enum ActionType {

&#x20;   MOVE,       // 移动棋子

&#x20;   ATTACK,     // 攻击（移除相邻敌方棋子）

&#x20;   END\_TURN    // 结束回合（消耗剩余行动点）

}

```



\### 4.3 电脑端 REST API



| 方法 | 路径 | 请求体 | 响应 | 说明 |

|------|------|--------|------|------|

| POST | `/api/game/new` | `{ "mode": "HUMAN\_VS\_HUMAN" \\| "HUMAN\_VS\_AI" }` | `{ gameId, initialState }` | 创建新对局 |

| POST | `/api/game/{gameId}/action` | `{ "actionType": "MOVE", "pieceId": "...", "toX": 1, "toY": 2 }` 或 `{ "actionType": "END\_TURN" }` | `{ newState, legalActions }` | 执行动作并返回最新状态 |

| GET | `/api/game/{gameId}/state` | - | `{ gameState }` | 获取当前棋盘快照 |

| POST | `/api/game/{gameId}/save` | `{ "saveName": "vs\_ai\_01" }` | `{ saved }` | 将当前对局（含所有历史动作）存入 H2 |

| GET | `/api/history` | - | `\[ { gameId, saveName, createdAt, winner } ]` | 历史对局列表 |

| GET | `/api/history/{gameId}/moves` | - | `\[ { moveNumber, from, to, actionType } ]` | 用于回放的动作序列 |



\*\*重要\*\*：`/action` 接口返回的 `legalActions` 应包括当前玩家所有可能的移动/攻击（坐标列表），以便前端高亮。AI 只需从该列表中随机选择。



\### 4.4 数据库表设计（H2）



```sql

\-- 对局记录

CREATE TABLE game\_record (

&#x20;   id VARCHAR(36) PRIMARY KEY,

&#x20;   save\_name VARCHAR(100),

&#x20;   mode VARCHAR(20),

&#x20;   winner VARCHAR(10),

&#x20;   created\_at TIMESTAMP

);



\-- 每一步动作

CREATE TABLE game\_move (

&#x20;   id INT AUTO\_INCREMENT PRIMARY KEY,

&#x20;   game\_id VARCHAR(36) FOREIGN KEY REFERENCES game\_record(id),

&#x20;   move\_number INT,

&#x20;   action\_type VARCHAR(10),

&#x20;   piece\_id VARCHAR(36),

&#x20;   from\_x INT,

&#x20;   from\_y INT,

&#x20;   to\_x INT,

&#x20;   to\_y INT

);

```



\*\*手机端 localStorage 结构\*\*（JSON 数组）：



```typescript

interface SavedGame {

&#x20; id: string;

&#x20; saveName: string;

&#x20; mode: 'human\_vs\_human' | 'human\_vs\_ai';

&#x20; winner: 'A' | 'B' | null;

&#x20; moves: ActionLog\[];   // 同电脑端 game\_move 结构

&#x20; finalState: GameState; // 可选，用于快速加载

}

```



\---



\## 5. 核心游戏规则实现细节



\### 5.1 合法性检查伪代码（电脑端 Java / 手机端 TS 一致）



```java

boolean isValidMove(GameState state, Piece piece, Position newPos) {

&#x20;   // 1. 必须是当前玩家的棋子

&#x20;   if (!piece.owner.equals(state.currentTurn)) return false;

&#x20;   // 2. 目标位置在棋盘内 (0..5)

&#x20;   if (!isInBoard(newPos)) return false;

&#x20;   // 3. 目标位置不能有己方棋子

&#x20;   if (getPieceAt(newPos) != null \&\& getPieceAt(newPos).owner.equals(piece.owner)) return false;

&#x20;   // 4. 移动距离 = 曼哈顿距离 == 1（相邻上下左右）

&#x20;   if (Math.abs(piece.pos.x - newPos.x) + Math.abs(piece.pos.y - newPos.y) != 1) return false;

&#x20;   // 5. 有足够的行动点（调用方先检查）

&#x20;   return true;

}



boolean isValidAttack(GameState state, Piece attacker, Position targetPos) {

&#x20;   Piece target = getPieceAt(targetPos);

&#x20;   if (target == null) return false;

&#x20;   if (target.owner.equals(attacker.owner)) return false;

&#x20;   // 攻击范围：相邻

&#x20;   if (Math.abs(attacker.pos.x - targetPos.x) + Math.abs(attacker.pos.y - targetPos.y) != 1) return false;

&#x20;   return true;

}

```



\### 5.2 行动点管理



\- 回合开始时 `currentActionPoints = 3`

\- 每次成功移动或攻击消耗 1 点

\- 玩家可以选择“结束回合”消耗剩余所有点数（无需剩余点数 > 0）

\- 当一方行动点耗尽且没有合法动作时，自动切换回合（由 `canPlayerMakeAnyAction` 决定）



\### 5.3 胜负判定（简化版）



```java

boolean isGameOver(GameState state) {

&#x20;   boolean aHasPieces = state.pieces.stream().anyMatch(p -> p.owner == Player.PLAYER\_A);

&#x20;   boolean bHasPieces = state.pieces.stream().anyMatch(p -> p.owner == Player.PLAYER\_B);

&#x20;   if (!aHasPieces) { state.winner = Player.PLAYER\_B; return true; }

&#x20;   if (!bHasPieces) { state.winner = Player.PLAYER\_A; return true; }

&#x20;   // 可选：底线占领（MVP 先不做，保持全灭胜利）

&#x20;   return false;

}

```



\### 5.4 AI 实现（双方都使用相同逻辑）



```text

function getAIAction(state, gameId):

&#x20;   legalActions = getAllLegalActions(state)   // 包含移动、攻击、结束回合

&#x20;   if legalActions.isEmpty(): return null

&#x20;   randomAction = random.choice(legalActions)

&#x20;   // 通过 REST (电脑端) 或直接调用 GameEngine (手机端) 执行 randomAction

&#x20;   return randomAction

```



\*\*注意\*\*：电脑端 AI 通过 `AIService` 调用 `/action` 接口；手机端 AI 直接调用 `GameEngine.executeAction`。



\---



\## 6. 电脑端实现要点



\### 6.1 项目结构（Maven + Vue）



```

pocketwar-desktop/

├── backend/

│   ├── src/main/java/com/pocketwar/

│   │   ├── PocketWarApplication.java

│   │   ├── controller/

│   │   │   ├── GameController.java

│   │   │   └── HistoryController.java

│   │   ├── service/

│   │   │   ├── GameService.java      # 核心规则、状态管理

│   │   │   └── AIService.java

│   │   ├── model/

│   │   │   ├── GameState.java

│   │   │   ├── Piece.java

│   │   │   └── ActionLog.java

│   │   ├── repository/

│   │   │   └── GameRepository.java   # JPA / JdbcTemplate

│   │   └── config/

│   │       └── WebConfig.java        # CORS 全局配置

│   └── pom.xml

└── frontend/

&#x20;   ├── src/

&#x20;   │   ├── components/Board.vue

&#x20;   │   ├── views/GameView.vue, HistoryView.vue, ReplayView.vue

&#x20;   │   ├── services/api.js

&#x20;   │   └── main.js

&#x20;   └── package.json

```



\### 6.2 后端关键类设计



\*\*GameService\*\*：



\- `createNewGame(mode)` → 生成 gameId，初始化棋盘（双方各 3 个步兵摆放在第 0 行和第 5 行），存入内存 Map 或 H2。

\- `processAction(gameId, actionRequest)` → 验证合法性 → 修改状态 → 扣除行动点 → 检查胜负 → 记录 actionLog → 若游戏未结束且当前玩家是 AI 且模式为 human\_vs\_ai，则立即递归调用 AI 动作（注意避免无限循环）。

\- `getLegalActions(state, player)` → 返回所有可用的 Move/Attack/EndTurn 动作。



\*\*并发注意事项\*\*：MVP 不使用持久化 session，每次请求通过 `gameId` 从内存 Map 或数据库中加载最新状态。由于是单用户本地运行，无需考虑分布式锁。



\### 6.3 前端 Vue 交互



\- 使用 `axios` 调用后端 API。

\- 棋盘网格用 `<div>` 或 `<table>` 实现，点击格子触发移动/攻击。

\- 状态栏显示：当前玩家、行动点数、胜负信息。

\- 人机模式下，玩家动作后前端轮询或等待后端返回的 AI 动作自动刷新。



\---



\## 7. 手机端实现要点



\### 7.1 项目结构（Ionic + Vue + TS）



```

pocketwar-mobile/

├── src/

│   ├── views/

│   │   ├── GameView.vue

│   │   ├── HistoryView.vue

│   │   └── ReplayView.vue

│   ├── components/

│   │   └── Chessboard.vue

│   ├── game-engine/

│   │   ├── GameEngine.ts      # 状态机、动作执行、合法性、胜负

│   │   ├── Board.ts

│   │   ├── Piece.ts

│   │   ├── AI.ts              # 随机合法动作选择器

│   │   └── storage.ts         # localStorage 读写

│   └── theme/                 # 全局 CSS

├── capacitor.config.ts

└── package.json

```



\### 7.2 GameEngine 单例设计



```typescript

class GameEngine {

&#x20; private state: GameState;

&#x20; private moveHistory: ActionLog\[] = \[];



&#x20; init(mode: 'human\_vs\_human' | 'human\_vs\_ai') { /\* 重置棋盘 \*/ }

&#x20; executeAction(action: Action): { newState: GameState, error?: string } { /\* 核心逻辑 \*/ }

&#x20; getLegalActions(player: Player): Action\[] { /\* 同后端实现 \*/ }

&#x20; undo() { /\* 可选，MVP 中不需要，但保留用于调试 \*/ }

&#x20; saveCurrentGame(name: string) { storage.save({ id: uuid(), moves: this.moveHistory, ... }) }

}

```



手机端 AI 调用：`executeAction(AI.getAction(gameEngine.getLegalActions(currentPlayer)))`。



\### 7.3 手机端双人对战流程



1\. 玩家 A 点击自己的棋子，再点击相邻格子 → `executeAction` 更新状态 → 重新渲染。

2\. 自动切换玩家。

3\. 无需网络。



\### 7.4 回放实现



\- 从 localStorage 读取 `SavedGame.moves` 数组。

\- 按索引顺序依次应用动作到临时 `GameEngine` 实例，每步展示棋盘。

\- 提供“下一步/上一步”按钮。



\---



\## 8. 一周开发计划（细化到每日可验收）



| 天数 | 电脑端 | 手机端 | 每日验收标准 |

|------|--------|--------|--------------|

| \*\*Day 1\*\* | Spring Boot 初始化，定义 `GameState`, `Piece`, `Position`，创建 H2 配置，编写 `GameService` 空壳。 | Ionic + Vue 项目创建，实现棋盘网格组件（静态 6x6），支持点击输出坐标。 | 后端启动无报错；手机端显示棋盘。 |

| \*\*Day 2\*\* | 实现 `GameService` 中移动/攻击合法性、行动点扣除、回合切换、胜负判定；编写 JUnit 测试覆盖关键路径。 | 用 TypeScript 实现 `GameEngine` 完全相同的规则，编写 Vitest 单元测试。 | 两端各自通过单元测试（模拟简单对局）。 |

| \*\*Day 3\*\* | 实现 REST API（`/new`, `/action`, `/state`），前端 Vue 调用 API 完成双人对战交互，CORS 配置完成。 | 手机端 `GameView` 集成 `GameEngine`，完成双人对战（两名玩家轮流点击）。 | 电脑端和手机端都可以进行双人对战（同一设备）。 |

| \*\*Day 4\*\* | 实现 `AIService` 随机合法动作，扩展 `/new` 支持 `human\_vs\_ai` 模式，前端增加 AI 模式选项。 | 手机端实现 `AI.ts` 随机合法动作，集成到 `GameView`，增加人机模式开关。 | 两端人机对战可玩，AI 不卡死。 |

| \*\*Day 5\*\* | 后端实现 `/save`、`/history`、`/history/{id}/moves`；前端增加保存按钮、历史列表页、回放页面（步进）。 | 手机端实现 localStorage 存储对局（保存每步 `ActionLog`），实现历史列表和回放界面。 | 两端均可保存已结束对局并完整回放。 |

| \*\*Day 6\*\* | 美化界面（低多边形风格），响应式布局；完善异常处理（非法移动提示）；编写 README 并测试 jar 包运行。 | 完善手机端样式适配各种屏幕；测试 Capacitor 打包流程，生成 debug APK 并在真机安装测试。 | 电脑端可演示完整流程；手机端 APK 可正常安装游玩。 |

| \*\*Day 7\*\* | 整体测试，修复 bug；录制演示视频或截图；部署前端到 GitHub Pages，后端 jar 提供下载。 | 导出 APK 文件供下载，编写手机端使用说明。 | 两端功能完整，朋友可测试并反馈“还想再来一局”。 |



\---



\## 9. 风险与应对



| 风险 | 概率 | 应对措施 |

|------|------|----------|

| 两端规则微小差异导致策略不一致 | 中 | 使用同一份 Markdown 规则文档，并编写相同的测试用例集（电脑端 JUnit，手机端 Vitest），每次修改规则时同时修改两端的实现并跑通测试。 |

| 手机端打包后 Capacitor 插件调用失败 | 低 | 优先使用 `localStorage`（跨平台兼容），避免使用原生插件；真机调试确认 Preferences 可用。 |

| 一周内无法完成手机端 AI | 中 | 优先级：双人对战 > 复盘 > AI。若时间不足，手机端 AI 可暂时仅支持随机移动（无攻击），后续补丁升级。 |

| Spring Boot 与 Vue 联调 CORS | 低 | 开发环境使用 `@CrossOrigin(origins = "\*")` 或配置 `WebConfig` 允许所有源，生产环境可关闭或限制为前端地址。 |



\---



\## 10. 成本确认（保持零成本）



| 资源 | 方案 | 费用 |

|------|------|------|

| IDE | IntelliJ IDEA Community / VS Code / Android Studio | 0 |

| 后端运行 | Spring Boot + H2 (本地 jar) | 0 |

| 前端托管 | GitHub Pages | 0 |

| 手机端打包 | Capacitor + Android Studio debug 签名 | 0 |

| 版本控制 | GitHub 私有/公开仓库 | 0 |

| 无任何云服务、数据库付费层 | 全部本地或静态 | 0 |



\---



\## 11. AI 辅助开发策略



对于开发者，建议使用以下 AI 工具组合加速开发：



| 任务 | 推荐工具 | 示例提示 |

|------|----------|----------|

| 生成 Spring Boot 控制器 | Cursor / Claude | “根据以下 API 设计生成 GameController 和 DTO 类，包含异常处理” |

| 移植 Java 规则到 TypeScript | Cursor + Claude | “将这段 Java 合法性检查代码转换为 TypeScript，保持逻辑完全一致” |

| 编写单元测试 | GitHub Copilot | “为 GameService 的 isValidMove 方法生成 JUnit 测试用例，覆盖边界条件” |

| 调试 CORS 或 H2 问题 | ChatGPT | “Spring Boot 配置 CORS 允许所有源，但前端仍报错，可能原因是什么？” |

| 生成棋盘 Vue 组件 | v0 / Claude | “创建一个 6x6 网格棋盘组件，每个格子可点击，并根据数据模型显示红蓝棋子” |

| 手机端存储逻辑 | Cursor | “实现 localStorage 的读写封装，支持保存游戏动作序列和回放” |



\---



\## 12. 成功指标（技术视角）



\- \[ ] 电脑端 `mvn spring-boot:run` 后，前端 `npm run dev` 可完全游玩双人对战、人机、保存、回放。

\- \[ ] 手机端 `ionic serve` 浏览器测试通过，`npx cap run android` 真机 APK 安装后所有功能正常。

\- \[ ] 所有 API 均返回明确的错误信息（如“行动点不足”、“不是你的回合”）。

\- \[ ] 两端的核心规则单元测试覆盖率 > 80%。

\- \[ ] 朋友测试后反馈“无 bug，想再玩一局”。



\---



\## 13. 维护与演进建议



\- 规则文档与代码注释保持同步，后续若增加新单位或地图，优先在电脑端后端实现，再移植到手机端。

\- 当前 H2 数据库仅用于存档，若未来需要多人联机，可替换为 PostgreSQL 并部署到免费云（如 Railway）。

\- 手机端若需增加网络对战，可使用 WebSocket + 轻量后端，但超出 MVP 范围。



\---



\*\*文档版本：\*\* 1.0  

\*\*最后更新：\*\* 2026-06-02  

\*\*对应 PRD 版本：\*\* 1.0  

\*\*技术负责人：\*\* （开发者）

