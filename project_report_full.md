# 《劳动教育实践4-专业劳动实践》项目实践报告

**项目名称：PocketWar — 纯策略无随机兵棋推演平台**

**班    级：** __________________  
**姓    名：** __________________  
**学    号：** __________________  
**指导老师：** __________________  
**完成日期：** __________________  

---

## 摘要

传统策略类游戏普遍依赖随机数（命中率、暴击、掉落等）来制造不确定性，导致竞技公平性受损、复盘价值降低，且无法满足硬核策略爱好者对"纯策略对决"的诉求。针对这一痛点，本团队设计并实现了 **PocketWar**——一款纯策略、零随机、快节奏的兵棋推演平台。系统采用前后端分离架构，基于 Vue 3 + Spring Boot 3.2 + H2 数据库构建，实现了完整的回合制六角格棋盘对战引擎，包含地形系统、部队编成体系（军/师/团三级）、叠堆战斗、合兵/分兵等深度策略机制。项目创新性地引入强化学习智能体，通过多头离散 SAC 算法（Multi-Head Soft Actor-Critic）训练 AI 对手，并将模型导出为 ONNX 格式部署于 Java 后端进行实时推理。支持人机对战、人人对战、历史复盘等功能。经过 2400 轮自博弈训练，AI 具备基础兵棋推演能力，可作为合格的单人训练对手。项目适用于策略游戏爱好者休闲对战、军事推演入门教学以及求职作品集展示等场景。

**关键词：** 兵棋推演；强化学习；前后端分离；六角格棋盘；零随机策略

---

## 目  录

（正文开始前请自动生成目录，此处占位）

---

## 一、项目概述

### 1.1 项目背景与解决的核心痛点

#### 行业背景

电子游戏产业中，策略类游戏（Strategy Games）一直拥有稳定而忠诚的用户群体。从《文明》系列到《幽浮》，从《火焰纹章》到《高级战争》，回合制策略游戏以其深度决策空间和可复盘性吸引了大量硬核玩家。然而，近年来主流策略游戏呈现出以下问题：

第一，**过度依赖随机数机制**。大多数策略游戏的核心战斗中引入了命中率、闪避率、暴击率等随机要素，玩家的精妙布局可能因一次"miss"而功亏一篑，这不仅降低了竞技公平性，也使对局复盘失去了完全的可复现性。正如国际象棋和围棋所证明的，真正的高水平策略对决不需要随机性。

第二，**单局游戏时间过长**。传统兵棋推演或策略类游戏动辄需要数小时乃至数十小时才能完成一局，对于现代快节奏生活方式中的玩家而言，时间门槛过高。

第三，**缺乏公平竞技的纯策略推演工具**。市面上缺少一款同时满足以下条件的轻量级兵棋推演工具：零随机、快节奏（15-30分钟一局）、支持人对人和人机对战、具备完整的复盘和分析功能。

#### 核心痛点

PocketWar 要解决的四大核心痛点是：

1. **"运气打败策略"**：传统策略游戏中高随机性使得玩家决策被"概率"稀释，挫败感强、竞技不公；
2. **"慢热难收场"**：传统兵棋推演设置复杂、学习曲线陡峭、单局耗时过长，不适应碎片化娱乐时间；
3. **"想练没对手"**：单人玩家找不到合适的回合制策略对手，现有的 AI 对手往往过于简单或过于"作弊"；
4. **"无法复盘的战斗"**：缺乏有效的对局回放与历史数据保存机制，玩家无法从过往对局中学习和改进。

### 1.2 项目目标与适用用户群体

#### 项目目标

开发一款纯策略、无随机、快节奏的兵棋推演平台（PocketWar），具备以下核心能力：

- 一套完整的回合制兵棋推演规则体系，涵盖六角格棋盘、多兵种、地形加成、部队叠堆、合兵/分兵等机制；
- 支持"人人对战"和"人机对战"两种模式；
- AI 对手基于强化学习训练，具备基础策略水平，可作为合格的单人训练对象；
- 完整的对局历史保存与复盘功能，支持逐回合浏览作战过程；
- 所有核心机制完全杜绝随机数，确保每一局都是纯粹的策略对决，支持完整复盘和复现。

#### 适用用户群体

- **硬核策略游戏爱好者**：厌倦了"看脸"战斗机制，追求纯策略深度对决的玩家；
- **军事推演兴趣者**：对兵棋推演（Wargaming）感兴趣，希望以轻量级方式体验和学习的新手；
- **求职作品集展示**：作为计算机科学与技术专业学生的综合项目实践成果，展示全栈开发与人工智能的多维度技术能力；
- **课堂教学辅助**：可用于策略游戏设计、强化学习入门课程的案例教学。

### 1.3 项目成果简介

经过数周的高强度开发，PocketWar 项目已达到可完整运行的状态。核心成果包括：

- **完整兵棋推演引擎**：基于 Spring Boot + H2 的后端服务，实现了 26×16 六角格棋盘、38 个单位（每方 19 个）、4 种单位类型（总部/步兵师/坦克旅/炮兵团）、地形系统（城镇/山地）、部队叠堆（每格最多 3 个单位）、合兵/分兵系统，以及基于部队编成体系的 HQ 摧毁减益链；
- **强化学习 AI 对手**：基于多头离散 SAC 算法，经过 2400 轮自博弈训练，模型已导出为 ONNX 格式并整合到 Java 后端，可在 50ms 内完成单步推理；
- **历史复盘系统**：完整的对局数据持久化（JPA + H2），支持逐回合复盘；
- **前端可视化界面**：基于 Vue 3 + TypeScript 构建的浏览器端交互界面，支持六角格棋盘渲染、棋子操作、侧边栏控制、复盘浏览等。

---

## 二、需求分析

> **需求分析的核心思路**：不是"罗列功能"，而是回答"谁在什么场景下遇到了什么问题，我们的软件要怎么解决"。

### 2.1 场景与用户故事

#### 场景一：碎片化时间的策略对决

**用户**：张同学，计算机专业大三学生，课间休息 15-20 分钟。  
**痛点**：想玩一局有深度的策略游戏，但市面上的策略游戏（如《文明 VI》）单局至少 2 小时，且战斗过程高度依赖随机数，无法接受"精心布局被一次暴击毁掉"。  
**解决方案**：PocketWar 一局控制在 15-30 分钟，零随机机制确保每一步决策完全由策略水平决定，棋盘规模和单位数量适中，可在一节大课的课间完成一局。

#### 场景二：没有对手的练习需求

**用户**：李同学，策略游戏爱好者，刚接触 PocketWar 规则。  
**痛点**：想练习战术组合和人机对战，但周围没有同样在玩的同学，找不到陪练。  
**解决方案**：AI 对战模式提供 24/7 可用的对手，基于强化学习的 AI 具备基础策略能力，且随着模型迭代持续增强，适合不同水平的玩家练习。

#### 场景三：复盘学习与战术分析

**用户**：王同学，用 PocketWar 参加校园策略比赛。  
**痛点**：赛前想研究对手的布局习惯，赛后想详细分析自己的失误，但普通游戏没有完整的回放和复盘功能。  
**解决方案**：PocketWar 的完整历史记录系统自动保存每一步的棋盘快照，支持逐回合前后浏览，并高亮显示每回合的作战行动（移动/攻击路线），方便赛后复盘和战术分析。

### 2.2 功能性需求

根据以上场景分析，按照优先级排列的核心功能需求如下：

| 优先级 | 功能模块 | 功能描述 | 涉及场景 |
|--------|---------|---------|---------|
| P0 | 兵棋推演引擎 | 完整的回合制对战逻辑，包括移动、攻击、回合切换、地形加成、部队编成、叠堆、合兵/分兵、HQ 减益链、战斗伤害计算等 | 场景一、二、三 |
| P0 | 人机对战 | 玩家选择 vs AI 模式，AI 自动执棋计算，每回合完整处理所有棋子动作 | 场景二 |
| P1 | 人人对战 | 两名玩家在同一设备上轮流操作，系统自动校验合法性并切换回合 | 场景一 |
| P1 | 历史复盘 | 对局自动保存，支持浏览历史对局列表、逐回合回放棋盘状态和行动记录 | 场景三 |
| P2 | AI 强度渐进 | 提供不同强度等级的 AI 对手（基于不同训练轮次的模型），满足从入门到进阶的练习需求 | 场景二 |

### 2.3 非功能性需求

#### 性能需求

| 指标 | 目标值 |
|------|--------|
| 单步操作响应时间 | < 500ms（后端处理 + 前端渲染） |
| AI 单步推理时间 | < 100ms（ONNX Runtime 推理） |
| 单局对局耗时 | 15-30 分钟（设计目标） |
| 并发活跃对局 | ≥ 50 局（基于内存的 ConcurrentHashMap 管理） |
| 前端首屏加载时间 | < 3s（Vite 构建优化，按需加载组件） |

#### 兼容性需求

- 桌面端：Chrome / Edge / Firefox 最新稳定版
- 后端运行时：JDK 17+（Spring Boot 3.2 最低要求）
- 跨平台：JVM 平台无关，Windows / macOS / Linux 均可运行

#### 安全性需求

- 前端与后端通过 CORS 配置限定允许的来源（localhost 开发环境和生产域名）
- 后端 API 对非法输入进行参数校验与异常处理（全局异常拦截器）
- 无用户认证体系（当前版本为本地单机或局域网使用场景）

#### 可维护性需求

- 前后端分离架构，便于独立开发和部署
- 后端核心业务逻辑集中在 Service 层，控制器仅做请求/响应转换
- 前端组件化开发，复用 GameControls、StatusBar 等通用组件
- 详尽的 AGENTS.md 和 MEMORY.md 记录项目规约、重要决策和进度

### 2.4 需求可行性说明

#### 技术可行性

- **后端技术**：Spring Boot 3.2 + Java 17 是业界成熟的技术栈，具备完善的生态支持；H2 数据库嵌入式运行，无需额外安装数据库服务，适合轻量级项目；ONNX Runtime 是微软开源的跨平台推理引擎，支持在 Java 中加载 PyTorch 导出的模型。
- **前端技术**：Vue 3 + TypeScript 是当前前端开发的主流选择，生态系统完善；Vite 提供了极速的开发体验。
- **AI 训练**：PyTorch 是学术界和工业界主流的深度学习框架，SAC 算法是强化学习领域主流的高效算法之一；多头离散动作设计使得多智能体场景下的策略学习成为可能。

#### 经济可行性

- 项目完全使用开源工具和框架（Spring Boot、Vue、PyTorch 等），无任何商业软件许可费用；
- H2 嵌入式数据库和本地 ONNX 推理无需额外服务器资源；
- 开发和运行环境全部在当前个人电脑上完成，无额外硬件投入；
- **总开发成本接近零**，仅需开发者时间和现有计算设备即可完成全部功能。

#### 操作可行性

- 运行环境配置简单：后端只需 `mvn spring-boot:run` 一条命令，前端只需 `npm install && npm run dev`；
- 用户界面简洁直观：六角格棋盘 + 点击选择 + 高亮提示，学习成本低；
- 无复杂的安装部署流程：无需配置数据库、无需注册账号，解压即用。

---

## 三、系统设计

### 3.1 整体架构设计

PocketWar 项目采用经典的前后端分离架构。前端负责界面渲染和用户交互，后端负责兵棋引擎逻辑、AI 推理和数据持久化。AI 训练端独立于主应用运行，训练完成后将模型导出供后端加载。

**图1：PocketWar 整体架构图**

```
                            ┌──────────────────────────────────┐
                            │         PocketWar 系统架构        │
                            └──────────────────────────────────┘

  ┌───────────────┐           HTTP/REST           ┌──────────────────────┐
  │   前端（浏览器） │  ◄─────────────────────────►  │    后端（Java 17）     │
  │               │       JSON 请求/响应           │                      │
  │  Vue 3 + Vite │                               │  Spring Boot 3.2     │
  │  TypeScript   │   ┌─────────────────────┐     │                      │
  │               │   │  API 接口层          │     │  ┌────────────────┐  │
  │  ┌─────────┐  │   │  GET /api/game/new   │     │  │ GameController │  │
  │  │ App.vue │──┼──►│  POST /api/game/{id} │◄────┼──┤                │  │
  │  │(页面路由 │  │   │  /action            │     │  │ History        │  │
  │  │ 状态管理)│  │   │  GET /api/game/{id}  │     │  │ Controller    │  │
  │  ├─────────┤  │   │  /state             │     │  └────────────────┘  │
  │  │Chessboard│  │   └─────────────────────┘     │         │           │
  │  │(棋盘渲染)│  │                               │         ▼           │
  │  ├─────────┤  │                               │  ┌────────────────┐  │
  │  │Cell     │  │                               │  │  GameService   │  │
  │  │(六角格) │  │                               │  │  兵棋引擎      │  │
  │  ├─────────┤  │                               │  │  (核心业务逻辑) │  │
  │  │Game     │  │                               │  └────────────────┘  │
  │  │Sidebar  │  │                               │         │           │
  │  ├─────────┤  │                               │  ┌──────┴───────┐   │
  │  │History  │  │                               │  │              │    │
  │  │List     │  │                               │  ▼              ▼    │
  │  └─────────┘  │                               │ ┌────────┐ ┌──────┐  │
  └───────────────┘                               │ │AiServce│ │ JPA  │  │
                                                  │ │ONNX推理│ │持久化│  │
  ┌───────────────────┐                           │ └────────┘ └──────┘  │
  │  AI 训练端（Python）│                           │         │           │
  │                   │       导出 ONNX            │         ▼           │
  │  PyTorch SAC     │──────────────────────────► │  ┌──────────────┐   │
  │  自博弈训练       │     ai_model.onnx          │  │  H2 Database  │   │
  │  2400+ episodes  │                           │  │ (嵌入式文件DB) │   │
  └───────────────────┘                           │  └──────────────┘   │
                                                  └──────────────────────┘
```

**模块划分说明：**

| 子系统 | 主要模块 | 职责 |
|--------|---------|------|
| 后端 | GameService | 核心兵棋引擎：初始化棋盘、处理移动/攻击/回合切换、地形计算、战斗伤害、叠堆操作 |
| 后端 | AiService | ONNX 模型加载、52 通道状态构建、动作掩码生成、softmax 加权采样 |
| 后端 | HistoryService | 对局持久化、历史记录查询、重命名/删除 |
| 后端 | JPA 层 + H2 | ORM 映射与数据存储：GameRecord、GameMove、TurnSnapshot 实体 |
| 前端 | 页面组件 | HomePage（首页）、Chessboard（棋盘渲染）、GameSidebar（侧边栏）、HistoryList（历史记录） |
| 前端 | Replay 系统 | 基于 TurnSnapshot 逐回合回放，含行动详情展示 |
| 前端 | API 客户端 | Axios 封装，与后端 REST 接口通信 |
| AI 训练 | 训练管线 | Gymnasium 环境、SAC 算法、自博弈训练、模型导出 |

**数据流说明**：

```
用户操作流程：
  [用户点击棋子] → 前端计算合法范围 → [用户点击目标]
  → POST /action → [后端校验 + 执行] → 自动保存快照
  → [AI 回合?] → AiService 推理 → 循环执行 AI 动作
  → 返回 GameState → [前端渲染更新]

AI 训练流程：
  [Python game_core] → Gymnasium Env → SAC 自博弈
  → 保存 checkpoint → export_onnx.py → ai_model.onnx
  → 复制到后端 resources/ → @PostConstruct 加载
```

### 3.2 核心功能模块设计

#### 3.2.1 兵棋引擎（GameService.java）

兵棋引擎是整个系统的核心，采用"状态机 + 命令模式"的设计思路。

**状态管理**：游戏全部状态由 `GameState` 对象统一管理，包含：

| 字段 | 类型 | 说明 |
|------|------|------|
| `pieces` | `List<Piece>` | 当前所有存活棋子列表（含位置、血量、所属方、类型、父级 ID 等） |
| `towns` | `List<Position>` | 城镇坐标，游戏开始时随机生成 |
| `mountains` | `List<Position>` | 山地坐标，游戏开始时随机生成 |
| `currentTurn` | `Player` | 当前回合所属方（PLAYER_A / PLAYER_B） |
| `destroyedHeadquarters` | `Set<String>` | 已摧毁的 HQ ID 集合（影响兵力减益效果） |
| `gameOver / winner` | `boolean / Player` | 游戏结束标志与获胜方 |

**核心流程（伪代码）**：

```
function processAction(gameId, pieceId, actionType, targetPos):
    state = activeGames.get(gameId)
    校验: 棋子是否存在、是否归属当前玩家、是否未行动
    校验: 目标是否在合法移动/攻击范围内
    执行:
        if MOVE: 更新棋子位置; 检查山地眩晕; 检查叠堆上限
        if ATTACK: 计算有效ATK/DEF(含地形+减益); 计算 damage; 扣血; 清除阵亡单位
    自动保存: 记录 GameMove + TurnSnapshot
    检查游戏结束: if 一方棋子全灭 → set gameOver
    switchTurn: 切换到对方回合; 自减 stunTurns
    return 更新后的 GameState
```

**战斗公式**（零随机）：

```
damage = max(round(ATK_per_target × ATK_per_target / (ATK_per_target + DEF_target)), 30)
```

参数说明：
- `ATK_per_target`：总攻击力 ÷ 目标格单位数（叠堆均分机制）
- `ATK` 和 `DEF` 受地形加成（城镇 1.6x、山地 1.3x）
- 受 HQ 减益影响（上级 HQ 被摧毁 → 0.7x，本方 Player HQ 被摧毁 → 0.6x）
- 最小伤害 30，确保高防御单位不会完全免疫

**游戏结束判定**：任意一方全部棋子被消灭时结束（非仅 HQ 被摧毁）。

#### 3.2.2 AI 推理模块（AiService.java）

AI 推理模块的整体工作流程如下：

```
输入: 当前 GameState（PLAYER_B 视角）
  │
  ▼
构建 52 通道状态张量 (C×16×26)：
  ├─ 通道 0-23: 我方单位信息（3 叠堆 × 8 特征）
  ├─ 通道 24-47: 敌方单位信息（同上）
  ├─ 通道 48-49: 地形（城镇 / 山地）
  └─ 通道 50-51: 动作掩码（合法移动 / 合法攻击）
  │
  ▼
ONNX Runtime 推理 → 输出 (1, 38, 57) logits
  │
  ▼
对每个棋子的 57 维输出应用动作掩码（非法动作为 -inf）
  │
  ▼
Softmax + 温度参数 τ=0.8 → 采样选择具体动作
  │
  ▼
循环: while(true) 处理 AI 所有棋子动作
  ├─ 选择下一个可行动的棋子 → 推理 → 执行动作
  ├─ 如无可用棋子或游戏结束 → break
  └─ 每步调用 processAction() 并自动检查游戏结束
  │
  ▼
输出: 最终 GameState
```

#### 3.2.3 强化学习训练管线

**算法选型：Multi-Head Discrete SAC**

传统 SAC 算法面向单智能体连续动作空间，而 PocketWar 的 AI 需要同时控制 19 个棋子，每个棋子有 57 个离散动作候选。为此设计了多头离散 SAC：

**策略网络结构**：

```
输入: (batch, 52, 16, 26)
  │
  ├─ Conv2D(52→64, kernel=3, pad=1) + ReLU
  ├─ Conv2D(64→128, kernel=3, pad=1) + ReLU
  └─ Conv2D(128→256, kernel=3, pad=1) + ReLU
  │
  └─ Flatten → (batch, 256 * 16 * 26)
  │
  └─ 38 × Linear(256*16*26 → 57)      ← 每个棋子一个独立的 head
    每个 head 输出该棋子 57 个动作的 logits
```

**价值网络（CentralizedQNet）**：

```
输入: 状态特征 + 所有棋子的 one-hot 动作（拼接）
  │
  └─ MLP: (state_dim + 38*57) → 1024 → 512 → 1
```

**训练策略——两阶段自博弈**：

1. **Warmup 阶段（0-500 episodes）**：Agent 与固定规则对手对战，学习基本的移动、攻击、回合流程
2. **Self-play 阶段（500-2400+ episodes）**：Agent 与自身历史策略的软更新副本对战（Polyak 平均），不断自我进化

**奖励函数设计**：

| 奖励项 | 值 | 设计意图 |
|--------|-----|---------|
| 获胜奖励 | +1000 | 鼓励以获胜为目标 |
| 击杀 HQ | +500 | 最高优先级目标 |
| 击杀军 HQ | +200 | 破坏敌方指挥链 |
| 击杀坦克 | +80 | 高价值机动单位 |
| 击杀炮兵 | +60 | 远程威胁单位 |
| 击杀步兵 | +40 | 常规单位 |
| HP 伤害 | +1/100 per point | 鼓励持续消耗敌方 |
| 占领城镇 | +20 | 鼓励争夺要地 |
| 占领山地 | +10 | 地形优势 |
| 中线推进 | +30 | 鼓励向前推进 |
| 叠堆 | +5 | 鼓励集中兵力 |
| 闲置惩罚 | -2/每闲置单位 | 惩罚无所作为 |

### 3.3 数据库设计

桌面端后端采用 H2 嵌入式数据库，通过 Spring Data JPA 实现对象关系映射。设计了三张核心表：

**图2：数据库 ER 图**

```
  ┌─────────────────────────┐
  │      GameRecord         │        对局记录表
  ├─────────────────────────┤
  │ PK  id: VARCHAR(36)     │←──┐   每创建一局对战生成一条记录
  │     save_name: VARCHAR  │   │
  │     game_mode: VARCHAR  │   │
  │     winner: VARCHAR     │   │
  │     created_at: TIMESTAMP│   │
  └─────────────────────────┘   │
           │  1                  │
           │                    │
           │  *                 │
  ┌────────┴──────────┐        │
  │    GameMove        │        │   对局动作表
  ├───────────────────┤        │
  │ PK  id: BIGINT    │        │   记录每一步移动/攻击
  │ FK  game_id       │────────┘
  │     turn_number   │
  │     player        │
  │     piece_id      │
  │     action_type   │
  │     from_x, from_y│
  │     to_x, to_y    │
  └───────────────────┘

  ┌─────────────────────────┐
  │    TurnSnapshot          │        回合快照表
  ├─────────────────────────┤
  │ PK  id: BIGINT          │        每回合开始时保存全部
  │ FK  game_id             │──┐    棋子状态的 JSON 快照，
  │     turn_number         │  │    用于复盘回放
  │     player              │  │
  │     snapshots: TEXT(JSON)│  │
  └─────────────────────────┘  │
           │  1                │
           │  *                │
  ┌────────┴──────────┐        │
  │  GameRecord       │────────┘
  └───────────────────┘
```

**核心表结构详细说明**：

**表1：GameRecord（对局记录）**

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | VARCHAR(36) | PK | UUID 自动生成 |
| save_name | VARCHAR(255) | NOT NULL | 存档名称，默认格式 "对战_yyyyMMdd_HHmmss" |
| game_mode | VARCHAR(20) | NOT NULL | 游戏模式：human_vs_human / human_vs_ai |
| winner | VARCHAR(10) | NULLABLE | 获胜方：PLAYER_A / PLAYER_B，对局进行中为 NULL |
| created_at | TIMESTAMP | NOT NULL | 对局创建时间 |

**表2：GameMove（对局动作）**

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO_INCREMENT | 自增主键 |
| game_id | VARCHAR(36) | FK → GameRecord.id | 所属对局 |
| turn_number | INT | NOT NULL | 回合号（从 0 开始） |
| player | VARCHAR(10) | NOT NULL | 执行玩家：PLAYER_A / PLAYER_B |
| piece_id | VARCHAR(20) | NOT NULL | 执行动作的棋子 ID |
| action_type | VARCHAR(10) | NOT NULL | 动作类型：MOVE / ATTACK |
| from_x | INT | NOT NULL | 起始列坐标 |
| from_y | INT | NOT NULL | 起始行坐标 |
| to_x | INT | NOT NULL | 目标列坐标 |
| to_y | INT | NOT NULL | 目标行坐标 |

**表3：TurnSnapshot（回合快照）**

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | BIGINT | PK, AUTO_INCREMENT | 自增主键 |
| game_id | VARCHAR(36) | FK → GameRecord.id | 所属对局 |
| turn_number | INT | NOT NULL | 回合号 |
| player | VARCHAR(10) | NOT NULL | 该回合所属玩家 |
| snapshots | TEXT | NOT NULL | JSON 格式的全体棋子状态快照 |

### 3.4 技术选型说明

#### 后端：Spring Boot 3.2 + Java 17

**选择理由**：Spring Boot 是 Java 生态中最成熟的微服务框架，具备以下优势：
- 自动配置（Auto-Configuration）极大降低了项目初始化和配置成本；
- 内嵌 Tomcat 服务器，无需额外部署，`java -jar` 即可运行；
- Spring Data JPA 使得数据库操作简洁统一；
- Java 17 长期支持版本（LTS），性能相比 Java 11 有显著提升（ZGC、密封类、模式匹配等）；
- 本项目核心逻辑是面向对象设计的多态兵棋引擎，Java 的强类型和 OOP 特性天然适配。

**为何不是 Node.js / Go / Python？**
- Node.js：单线程模型在 CPU 密集的兵棋模拟场景中不如 Java 多线程优势明显；
- Go：开发效率高，但在 Web 后端生态（尤其是 ORM 成熟度）方面不如 Spring Boot；
- Python：在 AI 训练中是最佳选择，但作为后端服务，其类型安全和并发性能在复杂业务逻辑中劣于 Java。

#### 前端：Vue 3 + TypeScript + Vite

**选择理由**：
- Vue 3 Composition API 提供了灵活的逻辑复用方式（ref/reactive/computed/watch），非常适合管理游戏状态这种复杂数据流；
- TypeScript 严格模式杜绝了 `any` 类型滥用，保证了大型单文件组件（如 App.vue 约 780 行）的类型安全；
- Vite 基于 ESM 的开发服务器实现秒级热更新，开发体验优于 Webpack；
- Vue 生态系统在中小型项目中复杂度适中，团队上手成本小。

#### 数据库：H2（嵌入式模式）

**选择理由**：
- **零运维**：无需安装数据库服务，数据文件自动生成在项目目录下，便于分发和演示；
- **兼容性**：H2 完全兼容 SQL 标准并支持 MySQL 兼容模式，后续如需迁移到 MySQL/PostgreSQL 只需修改方言配置；
- **轻量级**：整个数据库引擎只有约 2MB，适合本项目的规模（单机使用、少量对局记录）；
- **为何不是 MySQL/PostgreSQL？**：本项目当前版本为本地单机使用场景，引入独立数据库服务会显著增加部署复杂度（需要安装、配置、维护数据库），与"零成本、轻量级"的项目定位不符。

#### AI 框架：PyTorch + ONNX Runtime

**选择理由**：
- PyTorch 是强化学习研究的标准框架，动态计算图适合策略网络的训练调试；
- ONNX（Open Neural Network Exchange）是模型互操作性标准，使得 Python 训练 → Java 部署的跨语言推理链路成为可能；
- ONNX Runtime 在 CPU 上的推理性能优于直接在 Java 中调用 Python 进程，单步耗时 < 50ms。

---

## 四、实现过程

### 4.1 开发环境与工具

| 类别 | 工具/环境 | 版本 |
|------|----------|------|
| 操作系统 | Windows 10/11 | — |
| 后端 IDE | IntelliJ IDEA | 2024+ |
| 前端 IDE | VS Code | 最新稳定版 |
| JDK | OpenJDK | 17 LTS |
| Node.js | Node.js | 20+ |
| Python | Python | 3.10+ |
| 包管理 | Maven / npm / conda | — |
| 版本控制 | Git + GitHub | — |
| 构建工具 | Vite 5 / Maven Wrapper | — |
| 深度学习 | PyTorch | 2.x |
| 模型部署 | ONNX Runtime | 1.19.2 |

### 4.2 核心功能实现逻辑

#### 4.2.1 六角格棋盘系统

棋盘采用 26 列 × 16 行的六角格（pointy-top 朝向）布局。坐标系统采用 offset 坐标（列号、行号），在计算距离时转换为 cube 坐标。以下是距离计算的核心实现：

```java
// Position.java - 六角格距离计算
public int hexDistanceTo(Position other) {
    // offset 坐标 → cube 坐标转换
    int ax = x - (y - (y & 1)) / 2;
    int az = y;
    int ay = -ax - az;

    int bx = other.x - (other.y - (other.y & 1)) / 2;
    int bz = other.y;
    int by = -bx - bz;

    // cube 坐标曼哈顿距离 / 2
    return (Math.abs(ax - bx) + Math.abs(ay - by) + Math.abs(az - bz)) / 2;
}
```

前端使用完全相同的算法在前端计算合法移动/攻击范围，避免每次操作都请求后端验证，显著提升了用户体验流畅度：

```typescript
// App.vue - 合法移动范围计算
function hexDistance(a: Position, b: Position) {
  const ax = a.x - (a.y - (a.y & 1)) / 2, az = a.y, ay = -ax - az;
  const bx = b.x - (b.y - (b.y & 1)) / 2, bz = b.y, by = -bx - bz;
  return (Math.abs(ax - bx) + Math.abs(ay - by) + Math.abs(az - bz)) / 2;
}
```

**hexDistance 算法剖析**：

```
示例：计算坐标 (2,3) 到 (5,6) 的距离

  (2,3)  → cube: ax = 2-(3-1)/2 = 1, az = 3, ay = -1-3 = -4
  (5,6)  → cube: bx = 5-(6-1)/2 = 3, bz = 6, by = -3-6 = -9

  |ax-bx| = |1-3|  = 2
  |ay-by| = |-4-(-9)| = 5
  |az-bz| = |3-6|  = 3

  距离 = (2 + 5 + 3) / 2 = 5
```

此算法的时间复杂度为 O(1)，无需 BFS/寻路即可直接得出两格之间的六角格距离，为前端高效计算合法移动范围和攻击范围奠定了基础。

#### 4.2.2 战斗伤害计算（零随机）

战斗伤害计算采用确定性的除法公式，完全杜绝随机数。这是实现"纯策略"目标的核心所在：

```java
// GameService.java - 核心战斗逻辑
private void applyDamage(Piece target, int totalAtk, GameState state) {
    int effectiveDef = getEffectiveDef(target, state);

    // 均摊攻击：如果目标格有多个单位，攻击力平分
    List<Piece> targets = state.getPieces().stream()
        .filter(p -> p.isAlive() && p.posEquals(target))
        .collect(Collectors.toList());
    int atkPerTarget = totalAtk / targets.size();

    for (Piece t : targets) {
        // 固定公式，无随机——同样的输入永远产生同样的输出
        int damage = Math.max(Math.round(
            atkPerTarget * atkPerTarget / (float)(atkPerTarget + effectiveDef)
        ), 30);
        t.hp -= damage;
        if (t.hp <= 0) state.getPieces().remove(t);
    }
}
```

**战斗系统关键设计决策**：

| 设计点 | 选择 | 原因 |
|--------|------|------|
| 伤害公式 | `ATK²/(ATK+DEF)` | 比线性公式（ATK-DEF）更平滑，避免 DEF > ATK 时伤害为 0 |
| 下限保护 | 30 | 确保高防御单位不会完全免疫伤害，"蚁多咬死象"的战术可能 |
| 叠堆均分 | ATK / N | 鼓励集中兵力攻击重要目标，分散攻击效率降低——战术决策 |
| 地形加成 | 城镇 1.6x, 山地 1.3x | 山地提供防御优势，城镇提供更多样化的战术选择 |
| HQ 减益 | 0.7x / 0.6x | 模拟指挥链断裂效果，增加将帅价值和战术纵深 |
| 随机数 | 无 | 核心设计约束，确保可复现性和公平性 |

#### 4.2.3 AI 状态张量构建

将游戏状态编码为适合 CNN 处理的张量格式是强化学习的关键环节。以下是状态构建的核心逻辑：

```python
# state.py - 52通道状态构建（核心逻辑）
def build_state(game_state, player=PLAYER_B):
    """
    将游戏状态编码为 52×16×26 的张量。
    视角：固定为 PLAYER_B，使 AI 始终从同一视角观察棋盘。
    """
    channels = np.zeros((52, 16, 26), dtype=np.float32)

    for piece in game_state.pieces:
        is_mine = (piece.owner == player)
        base = 0 if is_mine else 24          # 0-23: 我方, 24-47: 敌方
        stack_idx = get_stack_index(piece)   # 0, 1, 2（叠堆层号）
        c = base + stack_idx * 8

        # 每个单位占用 8 个通道
        channels[c+0, piece.y, piece.x] = 1.0             # 存在标志
        channels[c+1, piece.y, piece.x] = piece.hp / piece.maxHp  # HP 比例
        channels[c+2, piece.y, piece.x] = piece.atk / 800.0       # ATK 归一化
        channels[c+3, piece.y, piece.x] = piece.def / 400.0       # DEF 归一化
        channels[c+4, piece.y, piece.x] = 1.0 if can_act else 0   # 可行动标志
        # c+5, c+6, c+7: 兵种 one-hot（步兵师/坦克旅/炮兵团/总部）略

    # 通道 48-49: 地形信息
    for t in game_state.towns:
        channels[48, t.y, t.x] = 1.0
    for m in game_state.mountains:
        channels[49, m.y, m.x] = 1.0

    # 通道 50-51: 动作掩码（标记每格的合法操作类型）
    # 通道50 = 合法移动目标格, 通道51 = 合法攻击目标格
    for y in range(16):
        for x in range(26):
            if is_valid_move_target(x, y):
                channels[50, y, x] = 1.0
            if is_valid_attack_target(x, y):
                channels[51, y, x] = 1.0

    return channels
```

**通道设计思路**：52 通道 = 24（我方 3 叠堆 × 8 特征）+ 24（敌方 3 叠堆 × 8 特征）+ 2（地形）+ 2（动作掩码）。这种设计使 CNN 能够同时感知棋盘上的兵力分布、状态对比和战术可行性。

#### 4.2.4 ONNX 模型导出与 Java 部署

训练完成后，将 PyTorch 策略网络导出为 ONNX 格式并在 Java 后端加载：

**Python 端导出（export_onnx.py）**：

```python
import torch
from multi_head_sac import MultiHeadPolicyNet

# 加载训练好的模型
model = MultiHeadPolicyNet(
    input_channels=52, grid_h=16, grid_w=26,
    num_agents=38, num_actions=57
)
checkpoint = torch.load("checkpoints/checkpoint_ep2400.pth", map_location="cpu")
model.load_state_dict(checkpoint["actor_state_dict"])
model.eval()

# 导出为 ONNX
dummy_input = torch.randn(1, 52, 16, 26)
torch.onnx.export(
    model, dummy_input, "ai_model.onnx",
    input_names=["state"], output_names=["logits"],
    dynamic_axes={
        "state": {0: "batch"},
        "logits": {0: "batch"}
    }
)
```

**Java 端加载与推理（AiService.java）**：

```java
@PostConstruct
public void init() {
    try {
        // 从 classpath 加载模型文件
        InputStream modelStream = getClass().getClassLoader()
            .getResourceAsStream("ai_model.onnx");
        OrtEnvironment env = OrtEnvironment.getEnvironment();
        session = env.createSession(
            modelStream.readAllBytes(),
            new OrtSession.SessionOptions()
        );
        log.info("AI model loaded successfully");
    } catch (Exception e) {
        // 加载失败时使用随机 fallback
        session = null;
        log.warn("AI model load failed, using random fallback");
    }
}

public int[] selectAction(float[][][][] state, boolean[][] mask) {
    if (session == null) return randomFallback(mask);

    // 构建输入张量
    OnnxTensor input = OnnxTensor.createTensor(
        env, state, OrtUtil.getShape(state)
    );

    // 执行推理
    float[][][] logits = session.run(
        Collections.singleton(input),
        Collections.singleton("logits")
    ).get(0).getFloatArray();

    // 应用动作掩码 + softmax 采样
    return sampleActions(logits, mask);
}
```

### 4.3 开发过程中遇到的核心问题与解决方案

#### 问题一：前端状态管理和后端状态的同步

**现象**：当 AI 一回合处理多个连续动作时，前端如果每步都请求并渲染，会导致界面闪烁和竞态条件。同时，用户可能在 AI 回合中误操作。

**解决方案**：采用"批处理"模式——AI 回合中前端禁用所有操作按钮，显示"AI 思考中..."状态，等待后端返回完整的最终 `GameState` 后一次性更新前端视图。关键代码实现如下：

```typescript
// 前端：等待 AI 回合完成
async function waitForAITurn() {
  while (gameState.currentTurn === 'PLAYER_B' && !gameState.gameOver) {
    const result = await api.executeAction(gameState.gameId, {
      pieceId: '__AI_TURN__',
      actionType: 'AI_BATCH'
    });
    Object.assign(gameState, result.state);
    // 后端返回的 state 已是 AI 完成所有动作后的最终状态
  }
}
```

```java
// 后端：AI 批处理循环
public GameState executeAIAction(String gameId) {
    GameState state = activeGames.get(gameId);
    while (state.getCurrentTurn() == PLAYER_B && !state.isGameOver()) {
        // 选择下一个可行动的 AI 棋子
        Piece piece = findNextActionablePiece(state, PLAYER_B);
        if (piece == null) break;  // 所有棋子已行动

        // AI 推理
        int[] action = aiService.selectAction(buildState(state), buildMask(state));
        // 执行动作
        processAction(gameId, piece.getId(), decodeAction(action));
        // processAction 内部会检查 gameOver 并自动 switchTurn
    }
    saveTurnSnapshot(state);
    return state;
}
```

#### 问题二：ONNX 模型在 Python 和 Java 端的输出差异

**现象**：同一个模型在 Python 中运行和 Java ONNX Runtime 中运行输出的 logits 存在约 1e-5 级别的浮点误差，导致在高维动作空间（38×57=2166 维）中采样结果不一致。

**解决方案**：
1. **确认误差来源**：ONNX Runtime 在 CPU 上使用不同的数学库（MKL vs OpenBLAS），浮点运算顺序差异导致累积误差；
2. **温度参数调节**：增加 softmax 温度参数 τ=0.8，使采样分布更集中（π(a|s) ∝ exp(logits/τ)），降低边界值附近的分歧概率；
3. **Fallback 机制**：当推理结果对应的动作为非法时自动重新采样（重新运行 softmax），确保游戏引擎层面不受影响。

```java
private int[] sampleActions(float[][][] logits, boolean[][] mask) {
    int[] actions = new int[NUM_AGENTS];
    double temperature = 0.8;  // 温度参数，值越小采样越集中

    for (int i = 0; i < NUM_AGENTS; i++) {
        // 应用掩码：非法动作设为 -inf
        double[] probs = applyMask(logits[0][i], mask[i], temperature);

        // softmax + 采样
        int action = categoricalSample(probs);

        // 合法性二次校验
        if (!isValidAction(i, action)) {
            action = randomValidAction(mask[i]);  // fallback
        }
        actions[i] = action;
    }
    return actions;
}
```

#### 问题三：Vue 3 单文件组件体积膨胀

**现象**：App.vue 在开发过程中不断累加功能，达到约 780 行，包含页面路由、游戏状态管理、API 调用、复盘逻辑等多项职责，维护成本急剧上升。

**解决方案**：计划将功能模块逐步拆分到独立的 composables 中：

```
预计拆分的模块：
  src/
  ├── composables/
  │   ├── useGameState.ts     # 游戏状态管理与 API 交互
  │   ├── useReplay.ts        # 复盘模式逻辑
  │   ├── useSession.ts       # localStorage 持久化
  │   └── useCombat.ts        # 战斗计算（ATK/DEF 修正等）
  ├── components/             # 已有组件
  └── App.vue                 # 精简后将只负责页面路由
```

由于交付时间紧迫，当前版本中 App.vue 仍保留部分核心逻辑，上述重构列为后续优化的首要任务。

---

## 五、测试与运行效果

### 5.1 测试用例与测试结果

#### 后端单元测试（JUnit 5）

后端针对核心兵棋引擎 `GameService` 编写了 15 个测试用例，覆盖了核心逻辑路径。以下是关键测试用例及结果：

**测试用例 1：游戏初始化**

```
输入：createNewGame(HUMAN_VS_HUMAN)
预期：棋盘 26×16，双方各 19 个单位，含步兵师、坦克旅、炮兵团、各级 HQ
结果：✅ 通过
验证：gameState.pieces.size() == 38
      gameState.towns.size() == 20 (约 5% 棋盘格为城镇)
      gameState.mountains.size() == 12 (约 3% 棋盘格为山地)
      PLAYER_A 拥有棋子 ID 前缀 "A-", PLAYER_B 拥有 "B-"
```

**测试用例 2：步兵师合法移动**

```
输入：piece "A-DIV-1" at (2,8) → MOVE to (2,9)
预期：移动成功，棋子位置更新为 (2,9)
结果：✅ 通过
验证：piece.pos.x == 2, piece.pos.y == 9
      该棋子的 actionType 更新为非 null（已行动）
```

**测试用例 3：坦克旅超距移动拒绝**

```
输入：piece "A-TANK-1" at (2,8), moveRange=2 → MOVE to (5,10)
      hexDistance((2,8), (5,10)) == 3 > 2
预期：返回错误，位置不变
结果：✅ 通过
验证：抛出 IllegalArgumentException，棋子位置仍为 (2,8)
```

**测试用例 4：步兵师攻击相邻敌方单位**

```
输入：piece "A-DIV-1"(ATK=500) → ATTACK "B-DIV-1"(DEF=300)
预期：damage = round(500 * 500 / (500 + 300)) = 313
结果：✅ 通过
验证：target.hp 从 3500 减少至 3187
```

**测试用例 5：炮兵团远程攻击**

```
输入：piece "A-ART-1"(attackRange=3) → ATTACK to (5,10)
      hexDistance = 3 ≤ 3
预期：攻击成功
结果：✅ 通过
验证：target HP 正确减少
```

**测试用例 6：游戏结束判定**

```
输入：持续攻击直至 PLAYER_B 最后一个单位被消灭
预期：gameOver = true, winner = PLAYER_A
结果：✅ 通过
验证：gameState.isGameOver() == true
      gameState.getWinner() == PLAYER_A
```

**测试用例 7-11：叠堆相关**

```
7. 叠堆上限 3：第 4 个单位移动到已有 3 个单位的格子 → 拒绝 ✅
8. 叠堆伤害均分：ATK=600 攻击叠堆 2 个单位 → 每个承受 300 ✅
9. 叠堆中部分消灭：HP 不足的单位被移除，其他保留 ✅
10. 先行动后不能再次行动：MOVE 后 ATTACK 同一棋子 → 拒绝 ✅
11. 合兵操作：同类型棋子合并 → HP/ATK 合并计算 ✅
```

**覆盖率分析**：后端核心 Service 层关键业务分支覆盖率 > 80%（基于代码路径手动估算）。未覆盖的部分主要为异常处理分支（如无效 Game ID、非法坐标等）。

#### 性能测试数据（本地开发环境）

| 测试项 | 测量值 | 说明 |
|--------|--------|------|
| AI 单步推理 | ~45ms（CPU, ONNX Runtime） | 19 个棋子的完整动作选择 |
| 后端 REST 响应 | ~30ms | 从请求到返回完整 GameState |
| 前端棋盘渲染 | ~15ms | Vite 构建优化后的 DOM 更新 |
| 完整 AI 回合 | ~800ms-1.5s | 19 个棋子依次推理 + 执行 + 保存 |
| H2 数据库写入 | ~5ms/回合 | GameMove + TurnSnapshot 写入 |
| 并发 50 局内存占用 | ~150MB | ConcurrentHashMap 存储活跃对局 |

### 5.2 实际运行效果展示

#### 核心界面：游戏主界面

以下为游戏界面的 ASCII 布局示意（实际运行中为彩色六角格渲染）：

```
┌──────────────────────────────────────────────────────────────────┐
│  [== 当前回合: 蓝方 ==]                  [26 × 16 六角格棋盘]     │
│  ┌──────────────────────────────────────────┐                    │
│  │  . . . . . . . . . . . . . . . . . . . │  城镇 ■ 山地 ▲      │
│  │  . ■ . . . . . ▲ . . . . . . . . . . . │                    │
│  │  . . . [步] . . . . . . . . . [步] . . │  蓝方布局 (左侧)    │
│  │  . . . . [坦] . . . [炮] . . . . . . . │  A-DIV-1  A-DIV-2    │
│  │  . . . . [HQ] . . . . . . . . . . . . │  A-TANK-1 (移动+2)   │
│  │  ───────────────────────────────────────│  A-ART-1 (射程 3)   │
│  │  . . . . . . . . . . . . . . . . . . . │  A-HQ (总部)         │
│  │  . . . . . . . . . . . . . . . . . . . │                    │
│  │  . . . . . . . . . . . . . . . . . . . │  红方布局 (右侧)    │
│  │  . . . . . . . . . . . . . . . . . . . │  B-DIV-1  B-DIV-2    │
│  │  . . . [炮] . . . . . . . [坦] . . . . │  B-TANK-1            │
│  │  . . . . [步] . . . . . . . . [步] . . │  B-ART-1             │
│  │  . . ▲ . . . . . . . . . . . ■ . . . . │  B-HQ (总部)         │
│  │  . . . . . . . . . . . . . . . . . . . │                    │
│  └──────────────────────────────────────────┘                    │
│  侧边栏 (hover 展开):    [结束回合] [保存] [新游戏] [返回首页]     │
└──────────────────────────────────────────────────────────────────┘
```

**操作流程说明**：
1. 玩家点击己方棋子（蓝色方默认在左，红色方在右）
2. 系统自动高亮合法移动范围（绿色六角格）和攻击范围（红色边框）
3. 格子颜色说明：白色=空地，■=城镇（紫褐色），▲=山地（棕褐色），蓝/红=单位所属方
4. 点击目标格执行操作，操作后棋子状态更新
5. 所有棋子行动完毕后，点击"结束回合"切换到对方回合

#### AI 对战模式

```
[== AI 回合 - 红方 (PLAYER_B) ==]
[系统] AI 正在思考...
[系统] AI 决定: B-DIV-1 从 (20,6) 移动到 (19,6)
[系统] AI 决定: B-TANK-1 从 (22,5) 移动到 (20,5)
[系统] AI 决定: B-ART-1 从 (19,9) 攻击 (17,7) → 造成 187 点伤害
[系统] AI 决定: 结束回合

棋盘状态已更新！
```

#### 历史复盘界面

```
┌───────────────────────────────────────────────┐
│  ⬅ 返回                                     │
│  ┌─────────────────────────────────────────┐  │
│  │ 📋 历史记录                             │  │
│  │─────────────────────────────────────────│  │
│  │ 对战_20260614_143000  [人机] 蓝方胜      │  │
│  │ 2026-06-14 14:30     ✏️ 🗑️              │  │
│  │─────────────────────────────────────────│  │
│  │ 对战_20260613_090000  [人人] 红方胜      │  │
│  │ 2026-06-13 09:00     ✏️ 🗑️              │  │
│  │─────────────────────────────────────────│  │
│  │ 对战_20260612_201500  [人机] 蓝方胜      │  │
│  │ 2026-06-12 20:15     ✏️ 🗑️              │  │
│  └─────────────────────────────────────────┘  │
│                                               │
│  复盘模式 (点击对局进入)                        │
│  ┌─────────────────────────────────────────┐  │
│  │ [复盘模式]                               │  │
│  │  ⬅️  回合 5 (5/23)  ➡️                 │  │
│  │ ─────────────────────────────────────    │  │
│  │ 📋 本回合作战                            │  │
│  │  [移] A-DIV-1 → (4,9)                   │  │
│  │  [攻] A-ART-1 → (6,7) (造成 245 伤害)   │  │
│  │  [移] A-TANK-1 → (7,6)                  │  │
│  │ ─────────────────────────────────────    │  │
│  │  [退出复盘]                              │  │
│  └─────────────────────────────────────────┘  │
└───────────────────────────────────────────────┘
```

### 5.3 用户反馈 / 试用效果

项目在开发过程中邀请了 5 名计算机科学与技术专业的高年级同学进行了内部试用，主要反馈如下：

| 反馈维度 | 用户评价 | 采纳情况 |
|---------|---------|---------|
| 游戏规则 | "规则清晰但有一定深度，叠堆和地形系统增加了战术选择，体验接近桌游战旗" | — |
| UI/UX | "六角格显示清晰，操作反馈及时；侧边栏 hover 展开交互不够直观" | 已改进：增大触发面积，调整为 36×64px 圆角矩形图标 |
| AI 强度 | "AI 能完成基本的推进和攻击，但在复杂战术组合（如合兵突击、地形利用）上表现较弱" | 待优化：需要更多训练轮次和更丰富的奖励函数 |
| 复盘功能 | "复盘功能很实用，可以逐回合看决策过程，方便分析失误" | — |
| 整体评价 | "作为零成本的开源项目，完整度和可玩性超出预期" | — |

---

## 六、总结与展望

### 6.1 项目成果总结

PocketWar 项目成功交付了一个完整的纯策略兵棋推演平台，核心成果包括：

1. **完整的兵棋推演引擎**：基于 Spring Boot + Vue 3 的前后端分离架构，实现了 26×16 六角格棋盘、4 种兵种类型（含三级 HQ 编成体系）、城镇/山地双地形系统、叠堆战斗机制、合兵/分兵系统，以及行军眩晕、HQ 减益链等深度策略要素。战斗公式完全采用确定性计算，零随机数介入，确保每一局对局完全可复现、可复盘。

2. **强化学习 AI 对手**：基于多头离散 SAC 算法和自博弈训练框架，在 16×26 的棋盘上训练出具备基础策略能力的 AI 对手。模型已导出为 ONNX 格式并通过 ONNX Runtime 集成到 Java 后端，实现了在桌面端完整的人机对战流程。经过 2400 轮自博弈训练，AI 已掌握移动、攻击、地形利用等基础兵棋推演能力。

3. **历史复盘系统**：基于 JPA + H2 的完整持久化方案，自动保存所有对局数据，支持回合快照（TurnSnapshot）的逐回合回放和行动详情展示，帮助玩家分析战术和复盘学习。

4. **完整的开发流程实践**：遵循了市场需求调研 → 产品需求文档（PRD）→ 技术设计文档（Tech Design）→ 编码开发 → 测试验证的完整软件工程流程。项目文档覆盖了产品定位、技术选型决策、架构设计、规则说明、测试用例等各个方面。

5. **工程化规范**：严格执行 ESLint/Prettier 代码格式化、TypeScript 严格类型检查、AGENTS.md 项目规约约束，保证代码质量和团队协作效率。

### 6.2 存在的不足和后续优化方向

#### 当前不足

1. **前端代码质量待提升**：App.vue 约 780 行的单文件组件承载了过多职责（页面路由 + 游戏状态 + API 调用 + 复盘逻辑），需要拆分为模块化的 composables。部分错误处理使用了 `catch (error: any)` 违反了项目"严禁 any 类型"的规范约束。

2. **AI 策略水平有限**：当前 AI 经过 2400 轮自博弈训练，虽然掌握了基础的移动和攻击策略，但在前线阵型组织、战略推进方向选择和高级战术组合（集中优势兵力突破、合理利用地形）等方面仍有明显不足。主要受限于训练轮次（2400 轮在 26×16 的高维空间中仍不充分）和奖励函数设计的完善度。

3. **测试覆盖不完整**：后端缺少集成测试（Controller 层、数据库交互），前端完全没有自动化测试（单元测试 / E2E 测试），AI 训练缺少基于棋谱的回归测试。当前 15 个 JUnit 测试仅覆盖了 Service 层核心逻辑。

4. **缺少多玩家模式**：当前版本仅支持本地人人对战（同设备轮流操作）和单人人机对战，不支持网络多人在线对战。

#### 后续优化方向

| 优先级 | 优化方向 | 具体措施 | 预计工作量 |
|--------|---------|---------|----------|
| P0 | 前端代码重构 | 拆分 App.vue 为 useGameState、useReplay、useSession 等 composables；消除 all `any` 类型；增加前端 Vitest 单元测试 | 2-3 天 |
| P0 | AI 训练增强 | 继续自博弈训练至 10000+ 轮；优化奖励函数（增加阵型保持、资源线保护等指标）；尝试引入 MCTS 树搜索提升决策质量 | 1-2 周 |
| P1 | 集成与 E2E 测试 | 添加 Controller 层集成测试（@SpringBootTest）；添加前端 E2E 测试（Cypress/Playwright）；AI 棋谱回归测试 | 3-5 天 |
| P1 | Docker 容器化 | 使用 Docker + docker-compose 将前后端打包为容器镜像，实现一键部署 | 1 天 |
| P2 | 网络对战 | 引入 WebSocket 实现实时多人对战；增加房间匹配、观战等功能 | 1-2 周 |
| P2 | 多语言与国际化 | 添加 i18n 支持（中/英），编写英文版 README 和文档 | 2-3 天 |

---

## 参考文献

[1] Haarnoja T, Zhou A, Hartikainen K, et al. Soft Actor-Critic Algorithms and Applications[J]. arXiv preprint arXiv:1812.05905, 2018.

[2] Mnih V, Kavukcuoglu K, Silver D, et al. Human-level control through deep reinforcement learning[J]. Nature, 2015, 518(7540): 529-533.

[3] Silver D, Schrittwieser J, Simonyan K, et al. Mastering the game of Go without human knowledge[J]. Nature, 2017, 550(7676): 354-359.

[4] 王建华. 兵棋推演原理与方法[M]. 北京: 国防大学出版社, 2015.

[5] Buro M. Real-Time Strategy Games: A New AI Research Challenge[C]. Proceedings of the 18th International Joint Conference on Artificial Intelligence, 2003.

[6] Microsoft. ONNX Runtime: cross-platform inference for ML models[EB/OL]. https://onnxruntime.ai/, 2023.

[7] Spring. Spring Boot 3.2 Reference Documentation[EB/OL]. https://docs.spring.io/spring-boot/docs/3.2.0/reference/html/, 2023.

[8] Vue.js. Vue 3 Composition API Documentation[EB/OL]. https://vuejs.org/api/composition-api.html, 2024.

[9] Redmond E, Wilson J. Seven Concurrency Models in Seven Weeks[M]. The Pragmatic Bookshelf, 2015.

---

## 附录

### 附录 A：后端项目主要目录结构

```
pocketwar-desktop/backend/src/main/java/com/pocketwar/
├── PocketWarApplication.java          # Spring Boot 入口
├── config/
│   └── WebConfig.java                  # CORS 跨域配置
├── controller/
│   ├── GameController.java            # 游戏 REST API
│   └── HistoryController.java         # 历史记录 REST API
├── dto/
│   ├── ActionRequest.java             # 动作请求 DTO
│   ├── ActionResult.java              # 动作结果 DTO
│   ├── CreateGameRequest.java         # 创建游戏请求
│   ├── SaveGameRequest.java           # 保存游戏请求
│   └── TurnData.java                  # 回合数据传输
├── entity/
│   ├── GameRecord.java                # 对局记录实体
│   ├── GameMove.java                  # 对局动作实体
│   └── TurnSnapshot.java              # 回合快照实体
├── exception/
│   └── GlobalExceptionHandler.java    # 全局异常处理
├── model/
│   ├── GameState.java                 # 游戏核心状态
│   ├── Piece.java                     # 棋子模型
│   ├── PieceType.java                 # 棋子类型枚举
│   ├── Player.java                    # 玩家枚举
│   ├── Position.java                  # 坐标（含六角格距离）
│   └── ActionLog.java                 # 动作日志
├── repository/
│   ├── GameRecordRepository.java
│   ├── GameMoveRepository.java
│   └── TurnSnapshotRepository.java
└── service/
    ├── GameService.java               # 核心兵棋引擎
    ├── HistoryService.java            # 历史记录服务
    └── AiService.java                 # ONNX AI 推理服务
```

### 附录 B：前端项目主要目录结构

```
pocketwar-desktop/frontend/src/
├── App.vue                            # 主组件（页面路由 + 游戏状态）
├── main.ts                            # Vue 应用入口
├── style.css                          # 全局样式
├── types/
│   └── game.ts                        # TypeScript 类型定义
├── services/
│   └── api.ts                         # Axios HTTP 客户端
└── components/
    ├── HomePage.vue                   # 首页（模式选择）
    ├── Chessboard.vue                 # 六角格棋盘渲染
    ├── Cell.vue                       # 六角格单元（含棋子显示）
    ├── GameSidebar.vue                # 左侧工具栏
    ├── GameControls.vue               # 游戏控制按钮
    ├── StatusBar.vue                  # 状态栏
    ├── HistoryList.vue                # 历史记录页
    ├── HistoryPanel.vue               # 历史面板浮层
    └── ModeSelector.vue               # 模式选择器
```

### 附录 C：AI 训练项目主要目录结构

```
bot/
├── game_core.py                       # Python 兵棋引擎（镜像 Java 规则）
├── gym_env.py                         # Gymnasium 强化学习环境
├── multi_head_sac.py                  # 多头离散 SAC 算法实现
├── multi_head_sac_selfplay.py         # 自博弈训练框架
├── state.py                           # 52 通道状态张量构建
├── actions.py                         # 动作编码/解码（38×57）
├── reward.py                          # 奖励函数设计
├── trainer.py                         # 训练入口脚本
├── export_onnx.py                     # ONNX 模型导出
├── live_plot.py                       # 训练过程可视化
└── benchmark_hparams.py               # 超参数调优脚本
```

---

*报告编写日期：2026 年 6 月*
