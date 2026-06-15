# Code Patterns & Best Practices

## 设计模式

### 状态机模式 (State Machine Pattern)
用于管理游戏状态转换。

```java
// 电脑端 GameService 状态管理
public class GameService {
    private final Map<String, GameState> activeGames = new ConcurrentHashMap<>();
    
    public GameState createNewGame(String mode) {
        GameState state = new GameState();
        state.setGameId(UUID.randomUUID().toString());
        state.setCurrentTurn(Player.PLAYER_A);
        state.setCurrentActionPoints(3);
        state.setPieces(initializePieces());
        activeGames.put(state.getGameId(), state);
        return state;
    }
    
    public ActionResult processAction(String gameId, ActionRequest request) {
        GameState state = activeGames.get(gameId);
        // 验证动作合法性
        // 执行动作
        // 更新状态
        // 检查胜负
        return new ActionResult(state, getLegalActions(state));
    }
}
```

```typescript
// 手机端 GameEngine 状态管理
class GameEngine {
  private state: GameState;
  private moveHistory: ActionLog[] = [];

  init(mode: 'human_vs_human' | 'human_vs_ai') {
    this.state = {
      gameId: crypto.randomUUID(),
      currentTurn: 'PLAYER_A',
      currentActionPoints: 3,
      pieces: this.initializePieces(),
      isGameOver: false,
      winner: null
    };
    this.moveHistory = [];
  }

  executeAction(action: Action): GameState {
    // 验证并执行动作
    // 更新状态
    // 记录历史
    return this.state;
  }
}
```

### 策略模式 (Strategy Pattern)
用于AI策略选择（未来扩展不同AI难度）。

```java
public interface AIStrategy {
    Action selectAction(GameState state, List<Action> legalActions);
}

public class RandomAIStrategy implements AIStrategy {
    @Override
    public Action selectAction(GameState state, List<Action> legalActions) {
        if (legalActions.isEmpty()) return null;
        return legalActions.get(new Random().nextInt(legalActions.size()));
    }
}
```

## API 设计模式

### RESTful API 规范

```java
// Controller 层 - 仅处理请求响应
@RestController
@RequestMapping("/api/game")
public class GameController {
    
    @Autowired
    private GameService gameService;
    
    @PostMapping("/new")
    public ResponseEntity<GameState> createGame(@RequestBody CreateGameRequest request) {
        GameState state = gameService.createNewGame(request.getMode());
        return ResponseEntity.ok(state);
    }
    
    @PostMapping("/{gameId}/action")
    public ResponseEntity<ActionResult> executeAction(
            @PathVariable String gameId,
            @RequestBody ActionRequest request) {
        try {
            ActionResult result = gameService.processAction(gameId, request);
            return ResponseEntity.ok(result);
        } catch (IllegalArgumentException e) {
            return ResponseEntity.badRequest().build();
        }
    }
    
    @GetMapping("/{gameId}/state")
    public ResponseEntity<GameState> getState(@PathVariable String gameId) {
        GameState state = gameService.getState(gameId);
        if (state == null) {
            return ResponseEntity.notFound().build();
        }
        return ResponseEntity.ok(state);
    }
}
```

### 错误处理模式

```java
// 自定义异常
public class GameNotFoundException extends RuntimeException {
    public GameNotFoundException(String gameId) {
        super("Game not found: " + gameId);
    }
}

// 全局异常处理
@RestControllerAdvice
public class GameExceptionHandler {
    
    @ExceptionHandler(GameNotFoundException.class)
    public ResponseEntity<ErrorResponse> handleGameNotFound(GameNotFoundException e) {
        return ResponseEntity.status(HttpStatus.NOT_FOUND)
                .body(new ErrorResponse(e.getMessage()));
    }
    
    @ExceptionHandler(IllegalArgumentException.class)
    public ResponseEntity<ErrorResponse> handleIllegalArgument(IllegalArgumentException e) {
        return ResponseEntity.badRequest()
                .body(new ErrorResponse(e.getMessage()));
    }
    
    @ExceptionHandler(Exception.class)
    public ResponseEntity<ErrorResponse> handleGenericError(Exception e) {
        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                .body(new ErrorResponse("An unexpected error occurred"));
    }
}
```

## 数据访问模式

### 仓库模式 (Repository Pattern)

```java
@Repository
public class GameRepository {
    
    @Autowired
    private JdbcTemplate jdbcTemplate;
    
    public void saveGameRecord(GameRecord record) {
        String sql = "INSERT INTO game_record (id, save_name, mode, winner, created_at) " +
                     "VALUES (?, ?, ?, ?, ?)";
        jdbcTemplate.update(sql, 
            record.getId(),
            record.getSaveName(),
            record.getMode(),
            record.getWinner(),
            record.getCreatedAt()
        );
    }
    
    public List<GameRecord> getAllRecords() {
        String sql = "SELECT * FROM game_record ORDER BY created_at DESC";
        return jdbcTemplate.query(sql, new GameRecordRowMapper());
    }
    
    public List<GameMove> getMovesByGameId(String gameId) {
        String sql = "SELECT * FROM game_move WHERE game_id = ? ORDER BY move_number";
        return jdbcTemplate.query(sql, new Object[]{gameId}, new GameMoveRowMapper());
    }
}
```

## 前端模式

### Vue 组件通信

```vue
<!-- 父组件 GameView.vue -->
<template>
  <div class="game-container">
    <Board 
      :pieces="gameState.pieces"
      :current-turn="gameState.currentTurn"
      @piece-clicked="handlePieceClick"
      @cell-clicked="handleCellClick"
    />
    <StatusBar 
      :current-turn="gameState.currentTurn"
      :action-points="gameState.currentActionPoints"
      :is-game-over="gameState.isGameOver"
      :winner="gameState.winner"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue';
import Board from './Board.vue';
import StatusBar from './StatusBar.vue';
import { api } from '../services/api';

const gameState = reactive<GameState>({
  gameId: '',
  currentTurn: 'PLAYER_A',
  currentActionPoints: 3,
  pieces: [],
  isGameOver: false,
  winner: null
});

const selectedPiece = ref<string | null>(null);

async function handlePieceClick(pieceId: string) {
  if (selectedPiece.value === pieceId) {
    selectedPiece.value = null;
  } else {
    selectedPiece.value = pieceId;
  }
}

async function handleCellClick(x: number, y: number) {
  if (!selectedPiece.value) return;
  
  try {
    const response = await api.executeAction({
      gameId: gameState.gameId,
      actionType: 'MOVE',
      pieceId: selectedPiece.value,
      toX: x,
      toY: y
    });
    
    Object.assign(gameState, response.data.newState);
    selectedPiece.value = null;
  } catch (error) {
    console.error('Action failed:', error);
  }
}
</script>
```

### API 服务封装

```typescript
// services/api.ts
import axios from 'axios';

const apiClient = axios.create({
  baseURL: process.env.VUE_APP_API_URL || 'http://localhost:8080/api',
  headers: {
    'Content-Type': 'application/json'
  }
});

export const api = {
  async createGame(mode: 'human_vs_human' | 'human_vs_ai') {
    const response = await apiClient.post('/game/new', { mode });
    return response;
  },
  
  async executeAction(action: ActionRequest) {
    const response = await apiClient.post(`/game/${action.gameId}/action`, {
      actionType: action.actionType,
      pieceId: action.pieceId,
      toX: action.toX,
      toY: action.toY
    });
    return response;
  },
  
  async getGameState(gameId: string) {
    const response = await apiClient.get(`/game/${gameId}/state`);
    return response;
  },
  
  async saveGame(gameId: string, saveName: string) {
    const response = await apiClient.post(`/game/${gameId}/save`, { saveName });
    return response;
  },
  
  async getHistory() {
    const response = await apiClient.get('/history');
    return response;
  },
  
  async getMoves(gameId: string) {
    const response = await apiClient.get(`/history/${gameId}/moves`);
    return response;
  }
};
```

## 存储模式

### 手机端 localStorage 封装

```typescript
// game-engine/storage.ts
interface SavedGame {
  id: string;
  saveName: string;
  mode: 'human_vs_human' | 'human_vs_ai';
  winner: 'PLAYER_A' | 'PLAYER_B' | null;
  moves: ActionLog[];
  createdAt: number;
}

const STORAGE_KEY = 'pocketwar_saved_games';

export const storage = {
  saveGame(game: Omit<SavedGame, 'createdAt'>): void {
    const savedGames = this.getAllGames();
    savedGames.push({
      ...game,
      createdAt: Date.now()
    });
    localStorage.setItem(STORAGE_KEY, JSON.stringify(savedGames));
  },
  
  getAllGames(): SavedGame[] {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : [];
  },
  
  getGameById(id: string): SavedGame | undefined {
    return this.getAllGames().find(game => game.id === id);
  },
  
  deleteGame(id: string): void {
    const savedGames = this.getAllGames().filter(game => game.id !== id);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(savedGames));
  },
  
  clearAll(): void {
    localStorage.removeItem(STORAGE_KEY);
  }
};
```

## 测试模式

### 参数化测试

```java
// JUnit 5 参数化测试示例
@ParameterizedTest
@CsvSource({
    "0, 0, 1, 0, true",   // 有效移动：向右
    "0, 0, 0, 1, true",   // 有效移动：向下
    "0, 0, -1, 0, false", // 无效移动：出界
    "0, 0, 2, 0, false",  // 无效移动：距离超过1
    "0, 0, 0, 0, false"   // 无效移动：原地不动
})
void testMoveValidity(int fromX, int fromY, int toX, int toY, boolean expected) {
    GameState state = createInitialState();
    Piece piece = new Piece("test", Player.PLAYER_A, PieceType.INFANTRY, new Position(fromX, fromY));
    
    boolean isValid = gameService.isValidMove(state, piece, new Position(toX, toY));
    assertEquals(expected, isValid);
}
```

```typescript
// Vitest 参数化测试示例
describe('isValidMove', () => {
  const testCases = [
    { from: { x: 0, y: 0 }, to: { x: 1, y: 0 }, expected: true },
    { from: { x: 0, y: 0 }, to: { x: 0, y: 1 }, expected: true },
    { from: { x: 0, y: 0 }, to: { x: -1, y: 0 }, expected: false },
    { from: { x: 0, y: 0 }, to: { x: 2, y: 0 }, expected: false },
  ];
  
  test.each(testCases)(
    'from ($from.x, $from.y) to ($to.x, $to.y) should be $expected',
    ({ from, to, expected }) => {
      const engine = new GameEngine();
      engine.init('human_vs_human');
      
      const piece = {
        id: 'test',
        owner: 'PLAYER_A',
        type: 'INFANTRY',
        pos: from
      };
      
      expect(engine.isValidMove(piece, to)).toBe(expected);
    }
  );
});
```

## 性能优化模式

### 游戏状态不可变性

```typescript
// 使用不可变状态更新
function updateState(state: GameState, action: Action): GameState {
  return {
    ...state,
    pieces: state.pieces.map(piece => {
      if (piece.id === action.pieceId) {
        return { ...piece, pos: { x: action.toX, y: action.toY } };
      }
      return piece;
    }),
    currentActionPoints: state.currentActionPoints - 1,
    moveHistory: [...state.moveHistory, action]
  };
}
```

### 懒加载组件

```vue
<!-- Vue 懒加载路由组件 -->
const routes = [
  {
    path: '/game',
    name: 'Game',
    component: () => import('../views/GameView.vue')
  },
  {
    path: '/history',
    name: 'History',
    component: () => import('../views/HistoryView.vue')
  },
  {
    path: '/replay/:gameId',
    name: 'Replay',
    component: () => import('../views/ReplayView.vue')
  }
];
```

## 安全模式

### 输入验证

```java
// 后端输入验证
public ActionResult processAction(String gameId, ActionRequest request) {
    // 验证游戏存在
    GameState state = activeGames.get(gameId);
    if (state == null) {
        throw new GameNotFoundException(gameId);
    }
    
    // 验证游戏未结束
    if (state.isGameOver()) {
        throw new IllegalArgumentException("Game is already over");
    }
    
    // 验证是当前玩家的回合
    if (!state.getCurrentTurn().equals(request.getPlayer())) {
        throw new IllegalArgumentException("Not your turn");
    }
    
    // 验证有足够行动点
    if (state.getCurrentActionPoints() <= 0) {
        throw new IllegalArgumentException("No action points remaining");
    }
    
    // 执行动作...
}
```

### CORS 配置

```java
@Configuration
public class WebConfig implements WebMvcConfigurer {
    
    @Override
    public void addCorsMappings(CorsRegistry registry) {
        registry.addMapping("/api/**")
                .allowedOrigins("http://localhost:5173", "http://localhost:8100")
                .allowedMethods("GET", "POST", "PUT", "DELETE")
                .allowedHeaders("*")
                .allowCredentials(true);
    }
}
```