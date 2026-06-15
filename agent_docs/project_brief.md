# Project Brief (Persistent)

## 产品愿景
**Product Vision:** 一款纯策略、无随机、快节奏的手机/电脑兵棋推演工具。让讨厌运气的策略爱好者在几分钟内完成一场公平、可复盘、有真实感的战役推演。

## 项目目标
- 作为作品集案例，展示前后端分离架构（电脑端）+ 跨平台移动端（Ionic+Capacitor）的开发能力
- 7天内完成电脑端 + 手机端可玩 MVP
- 包含双人对战、人机AI、复盘功能

## 编码规范

### 命名约定
- **文件命名:** 驼峰式 (camelCase)
- **类命名:** PascalCase
- **方法命名:** 驼峰式 (camelCase)
- **变量命名:** 驼峰式 (camelCase)
- **常量命名:** 全大写下划线分隔
- **数据库表:** 蛇形命名 (snake_case)

### 架构原则
- **后端权威:** 电脑端所有合法操作由后端 `GameService` 验证
- **前端自治:** 手机端不依赖后端，全部逻辑用 TypeScript 实现
- **规则一致性:** 移动/攻击/行动点/胜负判定在两端必须完全一致
- **无随机性:** AI 只在合法动作集合中随机选择

### 代码风格
- 使用 ESLint + Prettier 进行代码格式化
- TypeScript 严格模式，避免 `any` 类型
- Java 使用 Spring Boot 标准风格

## 质量门

### 测试要求
- 电脑端: JUnit 5 单元测试
- 手机端: Vitest 单元测试
- 核心规则测试覆盖率 > 80%

### 预提交检查
- 代码格式化检查
- 类型检查
- 测试通过

### 代码审查规则
- 所有核心逻辑变更需要审查
- 数据库 schema 变更需要审查
- 第三方依赖变更需要审查

## 关键命令

### 电脑端后端
```bash
cd pocketwar-desktop/backend
mvn spring-boot:run    # 启动开发服务器
mvn test               # 运行单元测试
mvn package            # 打包 jar
```

### 电脑端前端
```bash
cd pocketwar-desktop/frontend
npm install            # 安装依赖
npm run dev            # 启动开发服务器
npm run build          # 生产构建
npm run lint           # 代码检查
```

### 手机端
```bash
cd pocketwar-mobile
npm install            # 安装依赖
ionic serve            # 启动开发服务器
ionic build            # 构建
npx cap add android    # 添加 Android 平台
npx cap sync           # 同步资源
```

## 更新频率
- 每次完成一个功能模块后更新此文档
- 每周进行一次文档审查
- 架构变更时立即更新

## 团队协作
- 使用 GitHub 进行版本控制
- 使用 AGENTS.md 作为主计划文档
- 使用 MEMORY.md 记录架构决策和已知问题