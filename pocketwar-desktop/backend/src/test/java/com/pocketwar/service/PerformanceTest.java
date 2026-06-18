package com.pocketwar.service;

import com.pocketwar.dto.ActionRequest;
import com.pocketwar.dto.ActionResult;
import com.pocketwar.model.*;
import com.pocketwar.repository.GameMoveRepository;
import com.pocketwar.repository.TurnSnapshotRepository;
import org.junit.jupiter.api.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class PerformanceTest {

    private GameService gameService;
    private GameMoveRepository gameMoveRepository;
    private TurnSnapshotRepository turnSnapshotRepository;

    @BeforeEach
    void setUp() {
        gameMoveRepository = mock(GameMoveRepository.class);
        turnSnapshotRepository = mock(TurnSnapshotRepository.class);
        gameService = new GameService(gameMoveRepository, turnSnapshotRepository, null);
    }

    @Test
    @DisplayName("性能测试: 后端 processAction 响应耗时")
    void restApiResponseTime() {
        int iterations = 20;
        long totalNs = 0;
        int actionsDone = 0;

        for (int i = 0; i < iterations; i++) {
            GameState state = gameService.createNewGame("human_vs_human");
            Piece piece = state.getPieces().stream()
                    .filter(p -> p.getOwner() == Player.PLAYER_A && p.getType() == PieceType.DIVISION)
                    .findFirst().orElseThrow();
            piece.setMountStunTurns(0);

            // Find a valid move target (clustered layout may block simple x+1)
            Position target = findValidMove(state, piece);
            if (target == null) continue;

            ActionRequest request = new ActionRequest();
            request.setActionType("MOVE");
            request.setPieceId(piece.getId());
            request.setToX(target.x());
            request.setToY(target.y());

            long start = System.nanoTime();
            ActionResult result = gameService.processAction(state.getGameId(), request);
            long end = System.nanoTime();
            if (result.getNewState() != null) {
                totalNs += (end - start);
                actionsDone++;
            }
        }
        double avgMs = totalNs / 1_000_000.0 / actionsDone;
        System.out.printf("[后端 processAction 响应] %d 次有效操作平均耗时: %.2f ms%n", actionsDone, avgMs);
        assertTrue(avgMs < 100, "processAction 响应应 < 100ms");
    }

    private Position findValidMove(GameState state, Piece piece) {
        int[][] offsets = {{-1, 0}, {1, 0}, {0, -1}, {0, 1}, {-1, -1}, {1, -1}};
        for (int[] off : offsets) {
            int tx = piece.getPos().x() + off[0];
            int ty = piece.getPos().y() + off[1];
            Position target = new Position(tx, ty);
            if (gameService.isValidMove(state, piece, target)) {
                return target;
            }
        }
        return null;
    }

    @Test
    @DisplayName("性能测试: H2 数据库写入耗时模拟")
    void databaseWriteTime() {
        GameState state = gameService.createNewGame("human_vs_human");

        // Measure mock repository save time
        long totalNs = 0;
        int iterations = 1000;

        long start = System.nanoTime();
        for (int i = 0; i < iterations; i++) {
            gameMoveRepository.save(any());
            turnSnapshotRepository.save(any());
        }
        long end = System.nanoTime();
        double avgMs = (end - start) / 1_000_000.0 / iterations;

        System.out.printf("[H2 写入模拟] %d 次 mock save 平均耗时: %.3f ms%n", iterations, avgMs);
    }

    @Test
    @DisplayName("性能测试: 并发 50 局内存占用")
    void concurrentGamesMemoryUsage() {
        int gameCount = 50;
        java.util.Map<String, GameState> games = new java.util.concurrent.ConcurrentHashMap<>();

        Runtime runtime = Runtime.getRuntime();
        System.gc();
        long beforeMem = runtime.totalMemory() - runtime.freeMemory();

        for (int i = 0; i < gameCount; i++) {
            GameState state = gameService.createNewGame("human_vs_human");
            games.put(state.getGameId(), state);
        }

        System.gc();
        long afterMem = runtime.totalMemory() - runtime.freeMemory();
        long memUsed = afterMem - beforeMem;

        System.out.printf("[并发 50 局] 额外占用内存: %.2f MB (平均 %.2f MB/局)%n",
                memUsed / 1_048_576.0, memUsed / 1_048_576.0 / gameCount);
        assertTrue(memUsed < 300 * 1_048_576L, "50 局并发内存应 < 300MB");
    }

    @Test
    @DisplayName("性能测试: 新建游戏耗时")
    void createGameTime() {
        int iterations = 100;
        long totalNs = 0;

        for (int i = 0; i < iterations; i++) {
            long start = System.nanoTime();
            GameState state = gameService.createNewGame("human_vs_human");
            long end = System.nanoTime();
            totalNs += (end - start);
        }
        double avgMs = totalNs / 1_000_000.0 / iterations;
        System.out.printf("[新建游戏] %d 次平均耗时: %.2f ms%n", iterations, avgMs);
        assertTrue(avgMs < 50, "新建游戏应 < 50ms");
    }
}
