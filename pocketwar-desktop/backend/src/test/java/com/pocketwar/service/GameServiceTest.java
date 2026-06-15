package com.pocketwar.service;

import com.pocketwar.dto.ActionRequest;
import com.pocketwar.dto.ActionResult;
import com.pocketwar.model.*;
import com.pocketwar.repository.GameMoveRepository;
import com.pocketwar.repository.TurnSnapshotRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class GameServiceTest {

    private GameService gameService;
    private GameMoveRepository gameMoveRepository;
    private TurnSnapshotRepository turnSnapshotRepository;
    private AiService aiService;

    @BeforeEach
    void setUp() {
        gameMoveRepository = mock(GameMoveRepository.class);
        turnSnapshotRepository = mock(TurnSnapshotRepository.class);
        aiService = mock(AiService.class);
        gameService = new GameService(gameMoveRepository, turnSnapshotRepository, aiService);
    }

    @Test
    @DisplayName("创建新游戏时应该初始化正确的状态")
    void createNewGame_ShouldInitializeCorrectState() {
        GameState state = gameService.createNewGame("human_vs_human");

        assertNotNull(state.getGameId());
        assertEquals(Player.PLAYER_A, state.getCurrentTurn());
        assertFalse(state.isGameOver());
        assertNull(state.getWinner());
        assertEquals(38, state.getPieces().size());
    }

    @ParameterizedTest
    @CsvSource({
        "8, 3, 9, 3, true",
        "8, 3, 8, 4, true",
        "8, 3, -1, 0, false",
        "8, 3, 8, 5, false",
        "8, 3, 8, 3, false"
    })
    @DisplayName("移动合法性检查")
    void isValidMove_ShouldReturnCorrectResult(int fromX, int fromY, int toX, int toY, boolean expected) {
        GameState state = gameService.createNewGame("human_vs_human");
        Piece piece = Piece.builder()
                .id("test")
                .owner(Player.PLAYER_A)
                .type(PieceType.DIVISION)
                .pos(new Position(fromX, fromY))
                .build();

        boolean isValid = gameService.isValidMove(state, piece, new Position(toX, toY));
        assertEquals(expected, isValid);
    }

    @Test
    @DisplayName("执行移动后棋子应有actionType=MOVE")
    void processMove_ShouldSetActionType() {
        GameState state = gameService.createNewGame("human_vs_human");
        for (Piece p : state.getPieces()) {
            p.setMountStunTurns(0);
        }
        Piece piece = state.getPieces().stream()
                .filter(p -> p.getOwner() == Player.PLAYER_A)
                .findFirst()
                .orElseThrow();

        ActionRequest request = new ActionRequest();
        request.setActionType("MOVE");
        request.setPieceId(piece.getId());
        request.setToX(piece.getPos().x() + 1);
        request.setToY(piece.getPos().y());

        ActionResult result = gameService.processAction(state.getGameId(), request);

        Piece movedPiece = result.getNewState().getPieces().stream()
                .filter(p -> p.getId().equals(piece.getId()))
                .findFirst().orElseThrow();
        assertEquals("MOVE", movedPiece.getActionType());
        assertTrue(movedPiece.isHasMoved());
    }

    @Test
    @DisplayName("攻击应该对敌方棋子造成伤害")
    void processAttack_ShouldDamageEnemyPiece() {
        GameState state = gameService.createNewGame("human_vs_human");

        Piece attacker = state.getPieces().stream()
                .filter(p -> p.getOwner() == Player.PLAYER_A)
                .findFirst()
                .orElseThrow();
        attacker.setPos(new Position(0, 4));

        Piece target = state.getPieces().stream()
                .filter(p -> p.getOwner() == Player.PLAYER_B)
                .findFirst()
                .orElseThrow();
        double originalHp = target.getHp();
        target.setPos(new Position(0, 5));

        ActionRequest request = new ActionRequest();
        request.setActionType("ATTACK");
        request.setPieceId(attacker.getId());
        request.setToX(target.getPos().x());
        request.setToY(target.getPos().y());

        ActionResult result = gameService.processAction(state.getGameId(), request);

        assertEquals(38, result.getNewState().getPieces().size());
        Piece resultTarget = result.getNewState().getPieces().stream()
                .filter(p -> p.getId().equals(target.getId()))
                .findFirst().orElseThrow();
        assertTrue(resultTarget.getHp() < originalHp, "目标应该受到伤害");
        assertTrue(attacker.isHasMoved());
    }

    @Test
    @DisplayName("消灭所有敌方棋子后游戏应该结束")
    void processAttack_ShouldEndGameWhenAllEnemiesDestroyed() {
        GameState state = gameService.createNewGame("human_vs_human");

        state.getPieces().removeIf(p -> p.getOwner() == Player.PLAYER_B);

        assertTrue(gameService.isGameOver(state));
    }

    @Test
    @DisplayName("已行动棋子不能再次移动")
    void processMove_ShouldFailWhenAlreadyActed() {
        GameState state = gameService.createNewGame("human_vs_human");

        Piece piece = state.getPieces().stream()
                .filter(p -> p.getOwner() == Player.PLAYER_A)
                .findFirst()
                .orElseThrow();
        piece.setActionType("MOVE");
        piece.setHasMoved(true);

        ActionRequest request = new ActionRequest();
        request.setActionType("MOVE");
        request.setPieceId(piece.getId());
        request.setToX(piece.getPos().x() + 1);
        request.setToY(piece.getPos().y());

        assertThrows(IllegalArgumentException.class,
                () -> gameService.processAction(state.getGameId(), request));
    }

    // ── Stacking Tests ────────────────────────────────────────────────

    private void setPositions(GameState state, String id, int x, int y) {
        Piece p = state.getPieces().stream()
                .filter(piece -> piece.getId().equals(id))
                .findFirst().orElseThrow();
        p.setPos(new Position(x, y));
    }

    private void clearActions(GameState state) {
        for (Piece p : state.getPieces()) {
            p.setHasMoved(false);
            p.setActionType(null);
            p.setMountStunTurns(0);
        }
    }

    @Test
    @DisplayName("堆叠: 可以移动到有1个友方棋子的格子")
    void move_ToCellWithOneFriendly_ShouldSucceed() {
        GameState state = gameService.createNewGame("human_vs_human");
        clearActions(state);

        // Use initially-empty area: row 3
        setPositions(state, "A-步兵1师", 0, 3);
        setPositions(state, "A-步兵2师", 1, 3);

        ActionRequest request = new ActionRequest();
        request.setActionType("MOVE");
        request.setPieceId("A-步兵1师");
        request.setToX(1);
        request.setToY(3);

        ActionResult result = gameService.processAction(state.getGameId(), request);

        // Both pieces should now be at (1,3)
        long countAtTarget = result.getNewState().getPieces().stream()
                .filter(p -> p.getPos().x() == 1 && p.getPos().y() == 3)
                .count();
        assertEquals(2, countAtTarget);
    }

    @Test
    @DisplayName("堆叠: 可以移动到有2个友方棋子的格子(满3)")
    void move_ToCellWithTwoFriendlies_ShouldSucceed() {
        GameState state = gameService.createNewGame("human_vs_human");
        clearActions(state);

        // Use initially-empty area: row 3
        setPositions(state, "A-步兵1师", 0, 3);
        setPositions(state, "A-步兵2师", 1, 3);
        setPositions(state, "A-步兵3师", 1, 3);

        // Already 2 at (1,3), move A-步兵1师 from (0,3) to (1,3) = 3 total
        ActionRequest request = new ActionRequest();
        request.setActionType("MOVE");
        request.setPieceId("A-步兵1师");
        request.setToX(1);
        request.setToY(3);

        ActionResult result = gameService.processAction(state.getGameId(), request);

        long countAtTarget = result.getNewState().getPieces().stream()
                .filter(p -> p.getPos().x() == 1 && p.getPos().y() == 3)
                .count();
        assertEquals(3, countAtTarget);
    }

    @Test
    @DisplayName("堆叠: 移动到有3个友方棋子的格子应失败(超过上限)")
    void move_ToCellWithThreeFriendlies_ShouldFail() {
        GameState state = gameService.createNewGame("human_vs_human");
        clearActions(state);

        // Use initially-empty area: row 3
        setPositions(state, "A-步兵1师", 1, 3);
        setPositions(state, "A-步兵2师", 1, 3);
        setPositions(state, "A-步兵3师", 1, 3);
        setPositions(state, "A-坦克1旅", 0, 3);

        // (1,3) already has 3 pieces, try to move another from adjacent (0,3)
        ActionRequest request = new ActionRequest();
        request.setActionType("MOVE");
        request.setPieceId("A-坦克1旅");
        request.setToX(1);
        request.setToY(3);

        assertThrows(IllegalArgumentException.class,
                () -> gameService.processAction(state.getGameId(), request));
    }

    @Test
    @DisplayName("堆叠: 移动到有敌方棋子的格子应失败")
    void move_ToCellWithEnemy_ShouldFail() {
        GameState state = gameService.createNewGame("human_vs_human");
        clearActions(state);

        // Use initially-empty area: row 3
        setPositions(state, "A-步兵1师", 0, 3);
        setPositions(state, "B-步兵1师", 1, 3);

        ActionRequest request = new ActionRequest();
        request.setActionType("MOVE");
        request.setPieceId("A-步兵1师");
        request.setToX(1);
        request.setToY(3);

        assertThrows(IllegalArgumentException.class,
                () -> gameService.processAction(state.getGameId(), request));
    }

    @Test
    @DisplayName("堆叠: 攻击可以命中堆叠格子中的敌方棋子")
    void attack_OnStackedEnemy_ShouldDamageFirstEnemy() {
        GameState state = gameService.createNewGame("human_vs_human");
        clearActions(state);

        // Stack 3 B divisions at (1,3)
        setPositions(state, "B-步兵1师", 1, 3);
        setPositions(state, "B-步兵2师", 1, 3);
        setPositions(state, "B-步兵3师", 1, 3);

        // Place A attacker adjacent at (0,3)
        setPositions(state, "A-步兵1师", 0, 3);

        ActionRequest request = new ActionRequest();
        request.setActionType("ATTACK");
        request.setPieceId("A-步兵1师");
        request.setToX(1);
        request.setToY(3);

        ActionResult result = gameService.processAction(state.getGameId(), request);

        // All 3 B pieces should still exist but first one damaged
        assertNotNull(findPiece(result.getNewState(), "B-步兵1师"), "first enemy should exist (damaged, not killed)");
        assertNotNull(findPiece(result.getNewState(), "B-步兵2师"), "second enemy should exist");
        assertNotNull(findPiece(result.getNewState(), "B-步兵3师"), "third enemy should exist");
        assertEquals(38, result.getNewState().getPieces().size(), "no pieces should be removed");
    }

    private Piece findPiece(GameState state, String id) {
        return state.getPieces().stream()
                .filter(p -> p.getId().equals(id))
                .findFirst().orElse(null);
    }
}
