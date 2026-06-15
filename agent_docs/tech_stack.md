# Tech Stack & Tools

## 电脑端 (Desktop)

### 后端
- **框架:** Spring Boot 3.x
- **语言:** Java 21
- **构建工具:** Maven
- **数据库:** H2 (文件模式)
- **API风格:** REST

### 前端
- **框架:** Vue 3 + Vite
- **语言:** TypeScript
- **HTTP客户端:** Axios

## 手机端 (Mobile)

- **框架:** Ionic 7 + Vue 3 + Capacitor
- **语言:** TypeScript 5
- **存储:** Capacitor Preferences / localStorage

## 共通

- **版本控制:** Git (GitHub)
- **单元测试:** 电脑端 JUnit 5; 手机端 Vitest
- **部署:** 电脑端前端托管至 GitHub Pages，后端打包为 jar

## 核心数据结构

```java
// 位置
record Position(int x, int y) {}

// 棋子类型
enum PieceType { INFANTRY }
enum Player { PLAYER_A, PLAYER_B }

// 棋子
class Piece {
    String id;
    Player owner;
    PieceType type;
    Position pos;
}

// 游戏状态
class GameState {
    String gameId;
    Player currentTurn;
    int currentActionPoints;  // 0..3
    List<Piece> pieces;
    boolean isGameOver;
    Player winner;
}
```

## 动作类型

```java
enum ActionType {
    MOVE,       // 移动棋子
    ATTACK,     // 攻击相邻敌方棋子
    END_TURN    // 结束回合
}
```

## 启动命令

### 电脑端后端
```bash
cd pocketwar-desktop/backend
mvn spring-boot:run
```

### 电脑端前端
```bash
cd pocketwar-desktop/frontend
npm install
npm run dev
```

### 手机端开发
```bash
cd pocketwar-mobile
npm install
ionic serve
```

### 手机端打包
```bash
ionic build
npx cap add android
npx cap sync
# 然后在 Android Studio 中生成 APK
```

## Error Handling

```java
// 后端异常处理示例
@ExceptionHandler(IllegalArgumentException.class)
public ResponseEntity<ErrorResponse> handleIllegalArgument(IllegalArgumentException e) {
    return ResponseEntity.badRequest().body(new ErrorResponse(e.getMessage()));
}
```

```typescript
// 前端错误处理示例
try {
    const response = await api.executeAction(action);
    return response.data;
} catch (error) {
    console.error('Action failed:', error.response?.data?.message || error.message);
    throw new Error(error.response?.data?.message || '操作失败');
}
```

## Naming Conventions

- **文件命名:** 驼峰式 (camelCase)，如 `GameService.java`, `gameEngine.ts`
- **类命名:** PascalCase，如 `GameState`, `Piece`
- **方法命名:** 驼峰式 (camelCase)，如 `createNewGame()`, `executeAction()`
- **变量命名:** 驼峰式 (camelCase)，如 `currentTurn`, `actionPoints`
- **常量命名:** 全大写下划线分隔，如 `MAX_ACTION_POINTS`
- **数据库表:** 蛇形命名 (snake_case)，如 `game_record`, `game_move`

## 架构约束

- **后端权威:** 电脑端所有合法操作由后端 `GameService` 验证
- **前端自治:** 手机端不依赖后端，全部逻辑用 TypeScript 实现
- **规则一致性:** 移动/攻击/行动点/胜负判定在两端必须完全一致
- **无随机性:** AI 只在合法动作集合中随机选择，不引入概率