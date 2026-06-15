# Testing Strategy

## 测试框架

### 电脑端 (Spring Boot)
- **单元测试:** JUnit 5
- **断言库:** AssertJ
- **Mock框架:** Mockito

### 手机端 (Ionic + Vue)
- **单元测试:** Vitest
- **断言库:** Vitest 内置断言
- **组件测试:** Vue Test Utils

## 测试范围

### 单元测试

#### 电脑端后端
- GameService: 移动合法性、攻击合法性、行动点管理、回合切换、胜负判定
- AIService: AI 动作选择逻辑
- Controller: API 请求响应处理

#### 手机端
- GameEngine: 与后端相同的规则测试
- AI: 随机合法动作选择
- Storage: localStorage 读写操作

### 集成测试

#### 电脑端
- API 集成测试: 完整游戏流程测试
- 数据库测试: 对局保存和读取

### E2E 测试（可选）
- 电脑端: Cypress（MVP 阶段可跳过）
- 手机端: Ionic Native Testing（MVP 阶段可跳过）

## 测试用例示例

### 核心规则测试

```java
// 电脑端 JUnit 示例
@Test
void testValidMove() {
    GameState state = createInitialState();
    Piece piece = state.getPieces().get(0); // 获取玩家A的第一个棋子
    
    boolean isValid = gameService.isValidMove(state, piece, new Position(1, 0));
    assertTrue(isValid);
}

@Test
void testInvalidMoveOutOfBounds() {
    GameState state = createInitialState();
    Piece piece = state.getPieces().get(0);
    
    boolean isValid = gameService.isValidMove(state, piece, new Position(-1, 0));
    assertFalse(isValid);
}

@Test
void testActionPointsConsumed() {
    GameState state = createInitialState();
    state.setCurrentActionPoints(3);
    
    ActionResult result = gameService.processAction(gameId, createMoveAction());
    assertEquals(2, result.getNewState().getCurrentActionPoints());
}

@Test
void testGameOverWhenAllPiecesDestroyed() {
    GameState state = createStateWithOnlyOnePiece();
    
    boolean isOver = gameService.isGameOver(state);
    assertFalse(isOver);
    
    // 移除最后一个棋子
    state.getPieces().clear();
    isOver = gameService.isGameOver(state);
    assertTrue(isOver);
}
```

```typescript
// 手机端 Vitest 示例
describe('GameEngine', () => {
  it('should validate adjacent move', () => {
    const engine = new GameEngine();
    engine.init('human_vs_human');
    
    const piece = engine.state.pieces[0];
    const isValid = engine.isValidMove(piece, { x: 1, y: 0 });
    
    expect(isValid).toBe(true);
  });

  it('should consume action points on move', () => {
    const engine = new GameEngine();
    engine.init('human_vs_human');
    
    const initialPoints = engine.state.currentActionPoints;
    const piece = engine.state.pieces[0];
    
    engine.executeAction({
      type: 'MOVE',
      pieceId: piece.id,
      toX: 1,
      toY: 0
    });
    
    expect(engine.state.currentActionPoints).toBe(initialPoints - 1);
  });

  it('should end game when all enemy pieces destroyed', () => {
    const engine = new GameEngine();
    engine.init('human_vs_human');
    
    // 移除所有敌方棋子
    engine.state.pieces = engine.state.pieces.filter(p => p.owner === 'PLAYER_A');
    
    expect(engine.isGameOver()).toBe(true);
    expect(engine.state.winner).toBe('PLAYER_A');
  });
});
```

## 手动检查

### 功能测试清单
- [ ] 双人对战：两个玩家可以轮流操作
- [ ] 人机对战：AI 可以自动执行合法动作
- [ ] 行动点：每回合 3 点，移动/攻击消耗 1 点
- [ ] 胜负判定：消灭所有敌方单位后游戏结束
- [ ] 保存功能：可以保存当前对局
- [ ] 复盘功能：可以回放已保存的对局
- [ ] 错误提示：非法操作有明确提示

### 跨平台测试
- [ ] 电脑端：Vue 前端正常运行
- [ ] 手机端：浏览器测试通过
- [ ] 手机端：APK 安装后正常运行

## 预提交钩子

### 电脑端后端
- `mvn test` - 运行单元测试
- `mvn checkstyle:check` - 代码风格检查

### 电脑端前端
- `npm run lint` - ESLint 检查
- `npm run typecheck` - TypeScript 类型检查
- `npm test` - 运行测试

### 手机端
- `npm run lint` - ESLint 检查
- `npm run typecheck` - TypeScript 类型检查
- `npm test` - Vitest 测试

## 验证循环

1. 实现一个功能
2. 编写/更新相关测试
3. 运行测试确保通过
4. 运行 linter 确保代码质量
5. 修复任何问题
6. 重复直到所有检查通过

## 测试覆盖率目标

- 核心游戏规则：> 80%
- API 层：> 70%
- UI 组件：> 50%（MVP 阶段）