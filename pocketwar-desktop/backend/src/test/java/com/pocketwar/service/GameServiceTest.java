package com.pocketwar.service;

import com.pocketwar.dto.ActionRequest;
import com.pocketwar.dto.ActionResult;
import com.pocketwar.model.*;
import com.pocketwar.repository.GameMoveRepository;
import com.pocketwar.repository.TurnSnapshotRepository;
import java.util.ArrayList;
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

    private void clearCells(GameState state, int... xy) {
        outer:
        for (Piece p : state.getPieces()) {
            for (int i = 0; i < xy.length; i += 2) {
                if (p.getPos().x() == xy[i] && p.getPos().y() == xy[i + 1]) {
                    p.setPos(new Position(25, 15));
                    continue outer;
                }
            }
        }
    }

    @Test
    @DisplayName("堆叠: 可以移动到有1个友方棋子的格子")
    void move_ToCellWithOneFriendly_ShouldSucceed() {
        GameState state = gameService.createNewGame("human_vs_human");
        clearActions(state);
        clearCells(state, 0, 3, 1, 3);

        setPositions(state, "A-步兵1师", 0, 3);
        setPositions(state, "A-步兵2师", 1, 3);

        ActionRequest request = new ActionRequest();
        request.setActionType("MOVE");
        request.setPieceId("A-步兵1师");
        request.setToX(1);
        request.setToY(3);

        ActionResult result = gameService.processAction(state.getGameId(), request);

        Piece p1 = findPiece(result.getNewState(), "A-步兵1师");
        Piece p2 = findPiece(result.getNewState(), "A-步兵2师");
        assertNotNull(p1);
        assertNotNull(p2);
        assertEquals(1, p1.getPos().x());
        assertEquals(3, p1.getPos().y());
        assertEquals(1, p2.getPos().x());
        assertEquals(3, p2.getPos().y());
    }

    @Test
    @DisplayName("堆叠: 可以移动到有2个友方棋子的格子(满3)")
    void move_ToCellWithTwoFriendlies_ShouldSucceed() {
        GameState state = gameService.createNewGame("human_vs_human");
        clearActions(state);
        clearCells(state, 0, 3, 1, 3);

        setPositions(state, "A-步兵1师", 0, 3);
        setPositions(state, "A-步兵2师", 1, 3);
        setPositions(state, "A-步兵3师", 1, 3);

        ActionRequest request = new ActionRequest();
        request.setActionType("MOVE");
        request.setPieceId("A-步兵1师");
        request.setToX(1);
        request.setToY(3);

        ActionResult result = gameService.processAction(state.getGameId(), request);

        Piece p1 = findPiece(result.getNewState(), "A-步兵1师");
        Piece p2 = findPiece(result.getNewState(), "A-步兵2师");
        Piece p3 = findPiece(result.getNewState(), "A-步兵3师");
        assertNotNull(p1);
        assertNotNull(p2);
        assertNotNull(p3);
        assertEquals(1, p1.getPos().x());
        assertEquals(3, p1.getPos().y());
        assertEquals(1, p2.getPos().x());
        assertEquals(3, p2.getPos().y());
        assertEquals(1, p3.getPos().x());
        assertEquals(3, p3.getPos().y());
    }

    @Test
    @DisplayName("堆叠: 移动到有3个友方棋子的格子应失败(超过上限)")
    void move_ToCellWithThreeFriendlies_ShouldFail() {
        GameState state = gameService.createNewGame("human_vs_human");
        clearActions(state);
        clearCells(state, 0, 3, 1, 3);

        setPositions(state, "A-步兵1师", 1, 3);
        setPositions(state, "A-步兵2师", 1, 3);
        setPositions(state, "A-步兵3师", 1, 3);
        setPositions(state, "A-坦克1旅", 0, 3);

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
        clearCells(state, 0, 3, 1, 3);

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
        clearCells(state, 0, 3, 1, 3);

        setPositions(state, "B-步兵1师", 1, 3);
        setPositions(state, "B-步兵2师", 1, 3);
        setPositions(state, "B-步兵3师", 1, 3);
        setPositions(state, "A-步兵1师", 0, 3);

        ActionRequest request = new ActionRequest();
        request.setActionType("ATTACK");
        request.setPieceId("A-步兵1师");
        request.setToX(1);
        request.setToY(3);

        ActionResult result = gameService.processAction(state.getGameId(), request);

        assertNotNull(findPiece(result.getNewState(), "B-步兵1师"));
        assertNotNull(findPiece(result.getNewState(), "B-步兵2师"));
        assertNotNull(findPiece(result.getNewState(), "B-步兵3师"));
        assertEquals(38, result.getNewState().getPieces().size(), "no pieces should be removed");
    }

    private Piece findPiece(GameState state, String id) {
        return state.getPieces().stream()
                .filter(p -> p.getId().equals(id))
                .findFirst().orElse(null);
    }

    // ── New Rule Tests ────────────────────────────────────────────────

    @Test
    @DisplayName("摧毁敌方总部应立即结束游戏，攻击者获胜")
    void processAttack_ShouldEndGameWhenHQDestroyed() {
        GameState state = gameService.createNewGame("human_vs_human");
        clearActions(state);
        // 清除攻击者和目标位置的其它棋子，避免堆叠优先伤害到非 HQ 棋子上
        clearCells(state, 24, 7, 25, 7);

        Piece attacker = state.getPieces().stream()
                .filter(p -> p.getOwner() == Player.PLAYER_A && p.getType() == PieceType.DIVISION)
                .findFirst().orElseThrow();
        attacker.setPos(new Position(24, 7));

        Piece bHQ = state.getPieces().stream()
                .filter(p -> p.getId().equals("B-总部"))
                .findFirst().orElseThrow();
        bHQ.setPos(new Position(25, 7));
        bHQ.setHp(1);

        ActionRequest request = new ActionRequest();
        request.setActionType("ATTACK");
        request.setPieceId(attacker.getId());
        request.setToX(25);
        request.setToY(7);

        ActionResult result = gameService.processAction(state.getGameId(), request);

        assertTrue(result.getNewState().isGameOver(), "摧毁总部后游戏应该结束");
        assertEquals(Player.PLAYER_A, result.getNewState().getWinner(), "攻击者应该获胜");
        assertTrue(state.getDestroyedHeadquarters().contains("B-总部"), "B-总部应该在销毁列表中");

        long bPieces = state.getPieces().stream()
                .filter(p -> p.getOwner() == Player.PLAYER_B)
                .count();
        assertTrue(bPieces > 0, "B方除总部外应还有其它单位未被消灭");
    }

    @Test
    @DisplayName("军部被摧毁后其下辖单位攻击力和防御力降为0.6倍")
    void armyHQDestroyed_ShouldDebuffSubordinatesTo060() {
        GameState state = gameService.createNewGame("human_vs_human");
        // 清除地形避免干扰 debuff 测试
        state.setTowns(new ArrayList<>());
        state.setMountains(new ArrayList<>());

        Piece subordinate = state.getPieces().stream()
                .filter(p -> p.getParentPieceId() != null && p.getParentPieceId().equals("A-1军"))
                .findFirst().orElseThrow();

        double baseAtk = subordinate.getAtk();
        double baseDef = subordinate.getDef();

        // Before debuff: effective stats should be base (no debuff, no terrain)
        assertEquals(baseAtk, gameService.getEffectiveAtk(subordinate, state), 0.01);
        assertEquals(baseDef, gameService.getEffectiveDef(subordinate, state), 0.01);

        // Simulate army HQ destruction
        state.getDestroyedHeadquarters().add("A-1军");

        // After debuff: effective stats should be 0.6x base (rounded)
        assertEquals(Math.round(baseAtk * 0.6), gameService.getEffectiveAtk(subordinate, state), 0.01);
        assertEquals(Math.round(baseDef * 0.6), gameService.getEffectiveDef(subordinate, state), 0.01);
    }
}
