package com.pocketwar.service;

import com.pocketwar.dto.ActionResult;
import com.pocketwar.dto.ActionRequest;
import com.pocketwar.entity.GameMove;
import com.pocketwar.entity.TurnSnapshot;
import com.pocketwar.model.*;
import com.pocketwar.repository.GameMoveRepository;
import com.pocketwar.repository.TurnSnapshotRepository;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.stream.Collectors;

@Service
@Slf4j
public class GameService {

    private final GameMoveRepository gameMoveRepository;
    private final TurnSnapshotRepository turnSnapshotRepository;
    private final AiService aiService;

    private static final int BOARD_WIDTH = 26;
    private static final int BOARD_HEIGHT = 16;
    private static final int MAX_STACK = 3;

    private final Map<String, GameState> activeGames = new ConcurrentHashMap<>();
    private final Map<String, List<ActionLog>> gameHistory = new ConcurrentHashMap<>();
    private final Map<String, String> gameModes = new ConcurrentHashMap<>();
    private final Map<String, List<AttackRecord>> currentTurnAttacks = new ConcurrentHashMap<>();
    private final Map<String, Integer> lastSavedHistoryIndex = new ConcurrentHashMap<>();
    private volatile String latestActiveGameId;

    public GameService(GameMoveRepository gameMoveRepository,
                       TurnSnapshotRepository turnSnapshotRepository,
                       AiService aiService) {
        this.gameMoveRepository = gameMoveRepository;
        this.turnSnapshotRepository = turnSnapshotRepository;
        this.aiService = aiService;
    }

    public GameState createNewGame(String mode) {
        return createNewGame(mode, null, null);
    }

    public GameState createNewGame(String mode, Long seed, Double strength) {
        String gameId = UUID.randomUUID().toString();

        Random rand = (seed != null) ? new Random(seed) : new Random();
        List<Position> towns = new ArrayList<>();
        towns.addAll(generateTowns(rand, 1, 9));
        towns.addAll(generateTowns(rand, 16, 24));

        List<Position> mountains = new ArrayList<>();
        mountains.addAll(generateMountains(rand, 0, 12));
        mountains.addAll(generateMountains(rand, 13, 25));

        GameState state = GameState.builder()
                .gameId(gameId)
                .currentTurn(Player.PLAYER_A)
                .turnNumber(1)
                .pieces(initializePieces(rand))
                .towns(towns)
                .mountains(mountains)
                .isGameOver(false)
                .winner(null)
                .build();

        // Apply perturbation before mountain stun check
        double s = (strength != null) ? Math.max(0.0, Math.min(1.0, strength)) : 0.0;
        if (s > 0.0) {
            perturbPositions(state.getPieces(), s, rand);
            perturbTerrain(state.getTowns(), state.getMountains(), state.getPieces(), s, rand);
        }

        // Pieces starting on a mountain cannot move in the first round
        for (Piece piece : state.getPieces()) {
            Position p = piece.getPos();
            boolean onMountain = mountains.stream().anyMatch(m -> m.x() == p.x() && m.y() == p.y());
            if (onMountain) {
                piece.setMountStunTurns(2);
            }
        }

        activeGames.put(gameId, state);
        latestActiveGameId = gameId;
        gameHistory.put(gameId, new ArrayList<>());
        gameModes.put(gameId, mode);
        currentTurnAttacks.put(gameId, new ArrayList<>());
        lastSavedHistoryIndex.put(gameId, 0);

        // Save turn 0 snapshot (initial deployment) for replay
        for (Piece piece : state.getPieces()) {
            TurnSnapshot snapshot = TurnSnapshot.builder()
                    .gameId(gameId)
                    .turnNumber(0)
                    .player(piece.getOwner().name())
                    .pieceId(piece.getId())
                    .pieceType(piece.getType().name())
                    .posX(piece.getPos().x())
                    .posY(piece.getPos().y())
                    .hp(piece.getHp())
                    .maxHp(piece.getMaxHp())
                    .atk(piece.getAtk())
                    .defense(piece.getDef())
                    .alive(true)
                    .build();
            turnSnapshotRepository.save(snapshot);
        }

        log.info("Created new game: {} mode: {} seed: {} strength: {}", gameId, mode, seed, strength);
        return state;
    }

    // ---------- 扰动方法 ----------

    private void perturbPositions(List<Piece> pieces, double strength, Random rand) {
        for (Piece piece : pieces) {
            if (rand.nextDouble() >= strength) continue;

            Position pos = piece.getPos();
            int sx = pos.x();
            int sy = pos.y();
            int mr = piece.getMoveRange();

            List<Position> candidates = new ArrayList<>();
            for (int y = Math.max(0, sy - mr); y < Math.min(BOARD_HEIGHT, sy + mr + 1); y++) {
                for (int x = Math.max(0, sx - mr); x < Math.min(BOARD_WIDTH, sx + mr + 1); x++) {
                    if (x == sx && y == sy) continue;
                    Position candidate = new Position(x, y);
                    if (pos.hexDistanceTo(candidate) > mr) continue;

                    boolean hasEnemy = false;
                    int friendlyCount = 0;
                    for (Piece other : pieces) {
                        if (other == piece) continue;
                        if (other.getPos().x() == x && other.getPos().y() == y) {
                            if (!other.getOwner().equals(piece.getOwner())) {
                                hasEnemy = true;
                                break;
                            }
                            friendlyCount++;
                        }
                    }
                    if (hasEnemy) continue;
                    if (friendlyCount >= MAX_STACK) continue;
                    candidates.add(candidate);
                }
            }

            if (!candidates.isEmpty()) {
                piece.setPos(candidates.get(rand.nextInt(candidates.size())));
            }
        }
    }

    private void perturbTerrain(List<Position> towns, List<Position> mountains,
                                List<Piece> pieces, double strength, Random rand) {
        Set<Position> townSet = new HashSet<>(towns);
        Set<Position> mtnSet = new HashSet<>(mountains);
        Set<Position> dirty = new HashSet<>();

        for (Piece piece : pieces) {
            Position pos = piece.getPos();
            if (dirty.contains(pos)) continue;
            if (rand.nextDouble() >= strength) continue;

            boolean isTown = townSet.contains(pos);
            boolean isMtn = mtnSet.contains(pos);
            double roll = rand.nextDouble();

            if (isTown && isMtn) {
                if (roll < 0.33) mtnSet.remove(pos);
                else if (roll < 0.66) townSet.remove(pos);
                else { townSet.remove(pos); mtnSet.remove(pos); }
            } else if (isTown) {
                if (roll < 0.5) { townSet.remove(pos); mtnSet.add(pos); }
                else { townSet.remove(pos); }
            } else if (isMtn) {
                if (roll < 0.5) { mtnSet.remove(pos); townSet.add(pos); }
                else { mtnSet.remove(pos); }
            } else {
                if (roll < 0.33) townSet.add(pos);
                else if (roll < 0.66) mtnSet.add(pos);
            }
            dirty.add(pos);
        }

        towns.clear();
        towns.addAll(townSet.stream().toList());
        mountains.clear();
        mountains.addAll(mtnSet.stream().toList());
    }

    private static final double DIV_HP = 3500;
    private static final double DIV_ATK = 500;
    private static final double DIV_DEF = 300;

    private static final double TANK_BRIGADE_HP = 2000;
    private static final double TANK_BRIGADE_ATK = 800;
    private static final double TANK_BRIGADE_DEF = 400;

    private static final double ARTILLERY_HP = 1000;
    private static final double ARTILLERY_ATK = 400;
    private static final double ARTILLERY_DEF = 200;

    private static final double PLAYER_HQ_HP = 500;
    private static final double PLAYER_HQ_ATK = 100;
    private static final double PLAYER_HQ_DEF = 100;

    private static final double ARMY_HQ_HP = 300;
    private static final double ARMY_HQ_ATK = 80;
    private static final double ARMY_HQ_DEF = 80;

    private static final double DEBUFF_ARMY = 0.6;
    private static final double DAMAGE_MIN = 30;
    private static final double TOWN_BUFF = 1.6;
    private static final double MOUNTAIN_BUFF = 1.3;

    private static final PieceType[] ARMY_UNIT_TYPES = {
            PieceType.TANK_BRIGADE, PieceType.ARTILLERY_REGIMENT,
            PieceType.DIVISION, PieceType.DIVISION, PieceType.DIVISION
    };

    private List<Position> positionsInCols(int colStart, int colEnd) {
        List<Position> ps = new ArrayList<>();
        for (int x = colStart; x <= colEnd; x++) {
            for (int y = 0; y < BOARD_HEIGHT; y++) {
                ps.add(new Position(x, y));
            }
        }
        return ps;
    }

    private List<Position> pickRandom(List<Position> pool, int count, Random rand) {
        Collections.shuffle(pool, rand);
        return pool.subList(0, count);
    }

    private List<Piece> initializePieces(Random rand) {
        List<Piece> pieces = new ArrayList<>();
        Set<Position> occupied = new HashSet<>();

        // ===== PLAYER_A (蓝方 / 左) =====
        Position aHQPos = pickRandom(positionsInCols(1, 3), 1, rand).get(0);
        pieces.add(createPiece("A-总部", Player.PLAYER_A, PieceType.PLAYER_HQ, aHQPos, null));
        occupied.add(aHQPos);

        // 随机选择右边上下分界：7/9, 8/8, 9/7
        int upperRows = 7 + rand.nextInt(3);

        String[] aArmyHQIds = {"A-1军", "A-2军", "A-3军"};
        String[][] aArmyUnitIds = {
                {"A-坦克1旅", "A-炮兵1团", "A-步兵1师", "A-步兵2师", "A-步兵3师"},
                {"A-坦克2旅", "A-炮兵2团", "A-步兵4师", "A-步兵5师", "A-步兵6师"},
                {"A-坦克3旅", "A-炮兵3团", "A-步兵7师", "A-步兵8师", "A-步兵9师"}
        };

        // 左区域 (col 2-6, row 3-12)
        pieces.addAll(placeArmyInZone(rand, occupied,
                aArmyHQIds[0], "A-总部", Player.PLAYER_A, aArmyUnitIds[0],
                2, 6, 3, 12, 2, 11));

        // 右上半区域 (col 7-11, row 0 ~ upperRows-1)
        pieces.addAll(placeArmyInZone(rand, occupied,
                aArmyHQIds[1], "A-总部", Player.PLAYER_A, aArmyUnitIds[1],
                7, 11, 0, upperRows - 1, 2, 11));

        // 右下半区域 (col 7-11, row upperRows ~ 15)
        pieces.addAll(placeArmyInZone(rand, occupied,
                aArmyHQIds[2], "A-总部", Player.PLAYER_A, aArmyUnitIds[2],
                7, 11, upperRows, BOARD_HEIGHT - 1, 2, 11));

        // ===== PLAYER_B (红方 / 右) =====
        Position bHQPos = pickRandom(positionsInCols(22, 24), 1, rand).get(0);
        pieces.add(createPiece("B-总部", Player.PLAYER_B, PieceType.PLAYER_HQ, bHQPos, null));
        occupied.add(bHQPos);

        String[] bArmyHQIds = {"B-1军", "B-2军", "B-3军"};
        String[][] bArmyUnitIds = {
                {"B-坦克1旅", "B-炮兵1团", "B-步兵1师", "B-步兵2师", "B-步兵3师"},
                {"B-坦克2旅", "B-炮兵2团", "B-步兵4师", "B-步兵5师", "B-步兵6师"},
                {"B-坦克3旅", "B-炮兵3团", "B-步兵7师", "B-步兵8师", "B-步兵9师"}
        };

        // 右区域 (col 19-23, row 3-12) — 镜像蓝方左区域
        pieces.addAll(placeArmyInZone(rand, occupied,
                bArmyHQIds[0], "B-总部", Player.PLAYER_B, bArmyUnitIds[0],
                19, 23, 3, 12, 14, 23));

        // 左上半区域 (col 14-18, row 0 ~ upperRows-1)
        pieces.addAll(placeArmyInZone(rand, occupied,
                bArmyHQIds[1], "B-总部", Player.PLAYER_B, bArmyUnitIds[1],
                14, 18, 0, upperRows - 1, 14, 23));

        // 左下半区域 (col 14-18, row upperRows ~ 15)
        pieces.addAll(placeArmyInZone(rand, occupied,
                bArmyHQIds[2], "B-总部", Player.PLAYER_B, bArmyUnitIds[2],
                14, 18, upperRows, BOARD_HEIGHT - 1, 14, 23));

        return pieces;
    }

    private List<Piece> placeArmyInZone(Random rand, Set<Position> occupied,
                                        String armyHQId, String playerHQId, Player player,
                                        String[] unitIds, int zoneXMin, int zoneXMax,
                                        int zoneYMin, int zoneYMax, int sideXMin, int sideXMax) {
        int radius = 4;

        // 军部内部区域：从各方向向里缩 2 格（含军之间交界）
        int hqXMin = zoneXMin + 2;
        int hqXMax = zoneXMax - 2;
        int hqYMin = zoneYMin + 2;
        int hqYMax = zoneYMax - 2;

        // 中心选在内部区域内，确保军部（距离≤2）一定落在内部区域
        Position center = new Position(
                hqXMin + rand.nextInt(hqXMax - hqXMin + 1),
                hqYMin + rand.nextInt(hqYMax - hqYMin + 1));

        List<Position> hqCandidates = new ArrayList<>();
        List<Position> allCandidates = new ArrayList<>();
        for (int y = 0; y < BOARD_HEIGHT; y++) {
            for (int x = 0; x < BOARD_WIDTH; x++) {
                if (x < sideXMin || x > sideXMax) continue;
                Position pos = new Position(x, y);
                if (occupied.contains(pos)) continue;
                int dist = center.hexDistanceTo(pos);
                if (dist <= radius) {
                    allCandidates.add(pos);
                    // 不在圈层最外两圈，且不在区域/交界边缘两格内
                    if (dist <= radius - 2 && x >= hqXMin && x <= hqXMax
                            && y >= hqYMin && y <= hqYMax) {
                        hqCandidates.add(pos);
                    }
                }
            }
        }

        // 军部从内部区域随机选择
        Position hqPos = hqCandidates.get(rand.nextInt(hqCandidates.size()));
        List<Piece> armyPieces = new ArrayList<>();
        armyPieces.add(createPiece(armyHQId, player, PieceType.ARMY_HQ, hqPos, playerHQId));
        occupied.add(hqPos);
        allCandidates.remove(hqPos);

        // 其余棋子随机分布在半径内
        Collections.shuffle(allCandidates, rand);
        for (int i = 0; i < unitIds.length; i++) {
            Position unitPos = allCandidates.get(i);
            armyPieces.add(createPiece(unitIds[i], player, ARMY_UNIT_TYPES[i], unitPos, armyHQId));
            occupied.add(unitPos);
        }

        return armyPieces;
    }

    private List<Position> generateTowns(Random rand, int colStart, int colEnd) {
        int targetCount = 9 + rand.nextInt(3);
        List<Position> pool = positionsInCols(colStart, colEnd);
        Collections.shuffle(pool, rand);
        List<Position> towns = new ArrayList<>();
        for (Position pos : pool) {
            if (towns.size() >= targetCount) break;
            boolean adjacent = false;
            for (Position t : towns) {
                if (pos.hexDistanceTo(t) <= 1) {
                    adjacent = true;
                    break;
                }
            }
            if (!adjacent) {
                towns.add(pos);
            }
        }
        return towns;
    }

    private boolean isOnTown(Piece piece, GameState state) {
        if (state.getTowns() == null) return false;
        Position p = piece.getPos();
        return state.getTowns().stream().anyMatch(t -> t.x() == p.x() && t.y() == p.y());
    }

    private List<Position> generateMountains(Random rand, int colStart, int colEnd) {
        int targetCount = 20 + rand.nextInt(6);
        List<Position> pool = positionsInCols(colStart, colEnd);
        Collections.shuffle(pool, rand);
        return pool.subList(0, Math.min(targetCount, pool.size()));
    }

    private boolean isOnMountain(Piece piece, GameState state) {
        if (state.getMountains() == null) return false;
        Position p = piece.getPos();
        return state.getMountains().stream().anyMatch(m -> m.x() == p.x() && m.y() == p.y());
    }

    private double getTerrainMultiplier(Piece piece, GameState state) {
        double mult = 1.0;
        if (isOnTown(piece, state)) mult *= TOWN_BUFF;
        if (isOnMountain(piece, state)) mult *= MOUNTAIN_BUFF;
        return mult;
    }

    private Piece createPiece(String id, Player owner, PieceType type, Position pos, String parentId) {
        Piece.PieceBuilder builder = Piece.builder()
                .id(id)
                .owner(owner)
                .type(type)
                .pos(pos)
                .parentPieceId(parentId);

        if (type == PieceType.DIVISION) {
            builder.hp(DIV_HP).maxHp(DIV_HP).atk(DIV_ATK).def(DIV_DEF);
        } else if (type == PieceType.TANK_BRIGADE) {
            builder.hp(TANK_BRIGADE_HP).maxHp(TANK_BRIGADE_HP).atk(TANK_BRIGADE_ATK).def(TANK_BRIGADE_DEF).moveRange(2).attackRange(2);
        } else if (type == PieceType.ARTILLERY_REGIMENT) {
            builder.hp(ARTILLERY_HP).maxHp(ARTILLERY_HP).atk(ARTILLERY_ATK).def(ARTILLERY_DEF).attackRange(3);
        } else if (type == PieceType.PLAYER_HQ) {
            builder.hp(PLAYER_HQ_HP).maxHp(PLAYER_HQ_HP).atk(PLAYER_HQ_ATK).def(PLAYER_HQ_DEF).isHeadquarters(true);
        } else if (type == PieceType.DIVISION_HQ || type == PieceType.ARMY_HQ) {
            builder.hp(ARMY_HQ_HP).maxHp(ARMY_HQ_HP).atk(ARMY_HQ_ATK).def(ARMY_HQ_DEF).isHeadquarters(true);
        }

        return builder.build();
    }

    public ActionResult processAction(String gameId, ActionRequest request) {
        GameState state = activeGames.get(gameId);
        if (state == null) {
            throw new IllegalArgumentException("Game not found: " + gameId);
        }

        if (state.isGameOver()) {
            throw new IllegalArgumentException("Game is already over");
        }

        ActionType actionType = ActionType.valueOf(request.getActionType().toUpperCase());
        List<ActionLog> history = gameHistory.get(gameId);

        switch (actionType) {
            case MOVE:
                return processMove(state, request, history);
            case ATTACK:
                return processAttack(state, request, history);
            case END_TURN:
                return processEndTurn(state, history);
            default:
                throw new IllegalArgumentException("Unknown action type: " + actionType);
        }
    }

    private ActionResult processMove(GameState state, ActionRequest request, List<ActionLog> history) {
        Piece piece = findPieceById(state, request.getPieceId());
        if (piece == null) {
            throw new IllegalArgumentException("Piece not found: " + request.getPieceId());
        }

        if (!piece.getOwner().equals(state.getCurrentTurn())) {
            throw new IllegalArgumentException("Not your piece");
        }

        if (piece.getActionType() != null) {
            throw new IllegalArgumentException("Piece has already acted this turn");
        }

        Position targetPos = new Position(request.getToX(), request.getToY());
        if (!isValidMove(state, piece, targetPos)) {
            throw new IllegalArgumentException("Invalid move");
        }

        // Execute move
        Position oldPos = piece.getPos();
        piece.setPos(targetPos);
        piece.setHasMoved(true);
        piece.setActionType("MOVE");

        // If the target is a mountain, the piece skips one turn
        boolean onMountain = state.getMountains().stream()
                .anyMatch(m -> m.x() == targetPos.x() && m.y() == targetPos.y());
        if (onMountain) {
            piece.setMountStunTurns(3);
        }

        double effAtk = getEffectiveAtk(piece, state);
        double effDef = getEffectiveDef(piece, state);

        history.add(ActionLog.builder()
                .turnNumber(state.getTurnNumber())
                .moveNumber(history.size() + 1)
                .actionType(ActionType.MOVE)
                .pieceId(piece.getId())
                .owner(piece.getOwner().name())
                .fromX(oldPos.x())
                .fromY(oldPos.y())
                .toX(targetPos.x())
                .toY(targetPos.y())
                .hp(piece.getHp())
                .atk(effAtk)
                .def(effDef)
                .alive(true)
                .build());

        return checkGameOverAndSwitchTurn(state, history);
    }

    private ActionResult processAttack(GameState state, ActionRequest request, List<ActionLog> history) {
        Piece attacker = findPieceById(state, request.getPieceId());
        if (attacker == null) {
            throw new IllegalArgumentException("Piece not found: " + request.getPieceId());
        }

        if (!attacker.getOwner().equals(state.getCurrentTurn())) {
            throw new IllegalArgumentException("Not your piece");
        }

        if (attacker.getActionType() != null) {
            throw new IllegalArgumentException("Piece has already acted this turn");
        }

        Position targetPos = new Position(request.getToX(), request.getToY());
        if (!isValidAttack(state, attacker, targetPos)) {
            throw new IllegalArgumentException("Invalid attack");
        }

        List<Piece> targets = findEnemiesAt(state, targetPos, attacker.getOwner());
        if (targets.isEmpty()) {
            throw new IllegalArgumentException("No enemy at target position");
        }

        // Sort targets by damage priority: non-HQ first, then ARMY_HQ, then PLAYER_HQ
        int minPriority = targets.stream().mapToInt(this::getDamagePriority).min().getAsInt();
        List<Piece> eligibleTargets = targets.stream()
                .filter(t -> getDamagePriority(t) == minPriority)
                .collect(Collectors.toList());

        Position oldPos = attacker.getPos();

        double atkA = getEffectiveAtk(attacker, state);
        double atkPerTarget = Math.round(atkA / eligibleTargets.size());

        for (Piece target : eligibleTargets) {
            double defB = getEffectiveDef(target, state);
            double baseDmg = atkPerTarget * (atkPerTarget / (atkPerTarget + defB));
            double deltaHp = Math.max(Math.round(baseDmg), DAMAGE_MIN);

            double newHp = Math.round(target.getHp() - deltaHp);
            if (newHp <= 0) {
                if (target.isHeadquarters()) {
                    state.getDestroyedHeadquarters().add(target.getId());
                }
                state.getPieces().remove(target);
            } else {
                target.setHp(newHp);
            }
        }

        attacker.setHasMoved(true);
        attacker.setActionType("ATTACK");

        List<String> targetIds = targets.stream().map(Piece::getId).toList();
        currentTurnAttacks.get(state.getGameId()).add(new AttackRecord(oldPos, targetPos, attacker.getId(), targetIds));

        boolean attackerAlive = state.getPieces().stream().anyMatch(p -> p.getId().equals(attacker.getId()));

        history.add(ActionLog.builder()
                .turnNumber(state.getTurnNumber())
                .moveNumber(history.size() + 1)
                .actionType(ActionType.ATTACK)
                .pieceId(attacker.getId())
                .owner(attacker.getOwner().name())
                .fromX(oldPos.x())
                .fromY(oldPos.y())
                .toX(targetPos.x())
                .toY(targetPos.y())
                .hp(attacker.getHp())
                .atk(getEffectiveAtk(attacker, state))
                .def(getEffectiveDef(attacker, state))
                .alive(attackerAlive)
                .build());

        return checkGameOverAndSwitchTurn(state, history);
    }

    double getEffectiveAtk(Piece piece, GameState state) {
        double mult = getDebuffMultiplier(piece, state) * getTerrainMultiplier(piece, state);
        return Math.round(piece.getAtk() * mult);
    }

    double getEffectiveDef(Piece piece, GameState state) {
        double mult = getDebuffMultiplier(piece, state) * getTerrainMultiplier(piece, state);
        return Math.round(piece.getDef() * mult);
    }

    private double getDebuffMultiplier(Piece piece, GameState state) {
        if (piece.isHeadquarters()) return 1.0;
        Set<String> destroyed = state.getDestroyedHeadquarters();
        double multiplier = 1.0;

        if (piece.getParentPieceId() != null && destroyed.contains(piece.getParentPieceId())) {
            multiplier *= DEBUFF_ARMY;
        }

        return multiplier;
    }

    private ActionResult processEndTurn(GameState state, List<ActionLog> history) {
        Player finishedPlayer = state.getCurrentTurn();
        int prevHistorySize = history.size();

        history.add(ActionLog.builder()
                .turnNumber(state.getTurnNumber())
                .moveNumber(history.size() + 1)
                .actionType(ActionType.END_TURN)
                .pieceId("")
                .owner(finishedPlayer.name())
                .build());

        ActionResult result = switchTurn(state);

        state.setTurnNumber(state.getTurnNumber() + 1);

        autoSaveTurn(state, finishedPlayer.name(), history);

        return result;
    }

    private ActionResult checkGameOverAndSwitchTurn(GameState state, List<ActionLog> history) {
        if (isGameOver(state)) {
            state.setGameOver(true);
            state.setWinner(state.getCurrentTurn());
            state.setTurnNumber(state.getTurnNumber() + 1);

            autoSaveTurn(state, state.getWinner().name(), history);

            log.info("Game {} ended. Winner: {}", state.getGameId(), state.getWinner());
            return ActionResult.builder()
                    .newState(state)
                    .legalActions(new ArrayList<>())
                    .build();
        }

        if (hasLegalActions(state)) {
            return ActionResult.builder()
                    .newState(state)
                    .legalActions(getLegalActionDescriptions(state))
                    .build();
        }

        return switchTurn(state);
    }

    private ActionResult switchTurn(GameState state) {
        List<AttackRecord> buffer = currentTurnAttacks.get(state.getGameId());
        state.setLastTurnAttacks(new ArrayList<>(buffer == null ? new ArrayList<>() : buffer));
        if (buffer != null) buffer.clear();

        state.setCurrentTurn(state.getCurrentTurn().getOpponent());

        // Decrement mount stun counters (for the new current turn's pieces)
        for (Piece piece : state.getPieces()) {
            if (piece.getMountStunTurns() > 0) {
                piece.setMountStunTurns(piece.getMountStunTurns() - 1);
            }
        }

        for (Piece piece : state.getPieces()) {
            if (piece.getOwner().equals(state.getCurrentTurn())) {
                piece.setHasMoved(false);
                piece.setActionType(null);
            }
        }

        String mode = gameModes.get(state.getGameId());
        if ("human_vs_ai".equalsIgnoreCase(mode) && state.getCurrentTurn() == Player.PLAYER_B) {
            return executeAIAction(state.getGameId(), state);
        }

        return ActionResult.builder()
                .newState(state)
                .legalActions(getLegalActionDescriptions(state))
                .build();
    }

    private ActionResult executeAIAction(String gameId, GameState state) {
        while (true) {
            List<String> legalActions = getLegalActionDescriptions(state);
            if (legalActions.isEmpty()) {
                return switchTurn(state);
            }

            String selectedAction = aiService.selectAction(state, legalActions);

            if (selectedAction.startsWith("END_TURN")) {
                return switchTurn(state);
            }

            String[] parts = selectedAction.split(":");
            ActionRequest request = new ActionRequest();
            request.setActionType(parts[0]);
            request.setPieceId(parts[1]);
            String[] coords = parts[2].split(",");
            request.setToX(Integer.parseInt(coords[0].trim()));
            request.setToY(Integer.parseInt(coords[1].trim()));

            ActionResult result = processAction(gameId, request);
            state = result.getNewState();

            if (state.isGameOver() || state.getCurrentTurn() != Player.PLAYER_B) {
                return result;
            }
        }
    }

    public boolean isValidMove(GameState state, Piece piece, Position targetPos) {
        if (piece.getMountStunTurns() > 0) {
            return false;
        }

        if (!targetPos.isValid()) {
            return false;
        }

        if (targetPos.equals(piece.getPos())) {
            return false;
        }

        if (!piece.getPos().isWithinRange(targetPos, piece.getMoveRange())) {
            return false;
        }

        List<Piece> piecesAtTarget = findPiecesAt(state, targetPos);

        // Check for enemy pieces — cannot move onto enemy-occupied cell
        for (Piece p : piecesAtTarget) {
            if (!p.getOwner().equals(piece.getOwner())) {
                return false;
            }
        }

        // Check stacking limit
        if (piecesAtTarget.size() >= MAX_STACK) {
            return false;
        }

        return true;
    }

    public boolean isValidAttack(GameState state, Piece attacker, Position targetPos) {
        if (!targetPos.isValid()) return false;
        if (!attacker.getPos().isWithinRange(targetPos, attacker.getAttackRange())) return false;

        List<Piece> targets = findPiecesAt(state, targetPos);
        return targets.stream().anyMatch(t -> !t.getOwner().equals(attacker.getOwner()));
    }

    public boolean isGameOver(GameState state) {
        boolean aHasPieces = state.getPieces().stream()
                .anyMatch(p -> p.getOwner() == Player.PLAYER_A);
        boolean bHasPieces = state.getPieces().stream()
                .anyMatch(p -> p.getOwner() == Player.PLAYER_B);

        boolean aHQDestroyed = state.getDestroyedHeadquarters().contains("A-总部");
        boolean bHQDestroyed = state.getDestroyedHeadquarters().contains("B-总部");

        return !aHasPieces || !bHasPieces || aHQDestroyed || bHQDestroyed;
    }

    private boolean hasLegalActions(GameState state) {
        for (Piece piece : state.getPieces()) {
            if (!piece.getOwner().equals(state.getCurrentTurn())) continue;
            if (piece.getActionType() != null) continue;

            int range = Math.max(piece.getMoveRange(), piece.getAttackRange());
            List<Position> candidates = getPositionsInRange(piece.getPos(), range);
            for (Position pos : candidates) {
                if (isValidMove(state, piece, pos)) return true;
                if (isValidAttack(state, piece, pos)) return true;
            }
        }
        return false;
    }

    private List<String> getLegalActionDescriptions(GameState state) {
        List<String> actions = new ArrayList<>();

        for (Piece piece : state.getPieces()) {
            if (!piece.getOwner().equals(state.getCurrentTurn())) continue;
            if (piece.getActionType() != null) continue;

            int range = Math.max(piece.getMoveRange(), piece.getAttackRange());
            List<Position> candidates = getPositionsInRange(piece.getPos(), range);

            for (Position newPos : candidates) {
                if (isValidMove(state, piece, newPos)) {
                    List<Piece> atTarget = findPiecesAt(state, newPos);
                    if (atTarget.isEmpty()) {
                        actions.add("MOVE:" + piece.getId() + ":" + newPos.x() + "," + newPos.y());
                    }
                }

                if (isValidAttack(state, piece, newPos)) {
                    actions.add("ATTACK:" + piece.getId() + ":" + newPos.x() + "," + newPos.y());
                }
            }
        }

        actions.add("END_TURN:");
        return actions;
    }

    private List<Position> getPositionsInRange(Position pos, int range) {
        List<Position> positions = new ArrayList<>();
        for (int y = 0; y < BOARD_HEIGHT; y++) {
            for (int x = 0; x < BOARD_WIDTH; x++) {
                Position target = new Position(x, y);
                if (pos.isWithinRange(target, range) && !(pos.x() == x && pos.y() == y)) {
                    positions.add(target);
                }
            }
        }
        return positions;
    }

    private Piece findPieceById(GameState state, String pieceId) {
        return state.getPieces().stream()
                .filter(p -> p.getId().equals(pieceId))
                .findFirst()
                .orElse(null);
    }

    private List<Piece> findPiecesAt(GameState state, Position pos) {
        return state.getPieces().stream()
                .filter(p -> p.getPos().x() == pos.x() && p.getPos().y() == pos.y())
                .collect(Collectors.toList());
    }

    private List<Piece> findEnemiesAt(GameState state, Position pos, Player owner) {
        return state.getPieces().stream()
                .filter(p -> p.getPos().x() == pos.x() && p.getPos().y() == pos.y()
                        && !p.getOwner().equals(owner))
                .collect(Collectors.toList());
    }

    private int getDamagePriority(Piece piece) {
        if (piece.getType() == PieceType.PLAYER_HQ) return 3;
        if (piece.getType() == PieceType.ARMY_HQ || piece.getType() == PieceType.DIVISION_HQ) return 2;
        return 1;
    }

    public GameState getState(String gameId) {
        return activeGames.get(gameId);
    }

    public String getLatestActiveGameId() {
        if (latestActiveGameId != null && activeGames.containsKey(latestActiveGameId)) {
            return latestActiveGameId;
        }
        return null;
    }

    public List<ActionLog> getHistory(String gameId) {
        return gameHistory.getOrDefault(gameId, new ArrayList<>());
    }

    public void removeGame(String gameId) {
        activeGames.remove(gameId);
        gameHistory.remove(gameId);
        gameModes.remove(gameId);
    }

    public void flushPendingActions(String gameId) {
        GameState state = activeGames.get(gameId);
        if (state == null) return;
        List<ActionLog> history = gameHistory.get(gameId);
        if (history == null) return;
        int savedIdx = lastSavedHistoryIndex.getOrDefault(gameId, 0);
        if (savedIdx >= history.size()) return;
        autoSaveTurn(state, state.getCurrentTurn().name(), history);
    }

    public String getGameMode(String gameId) {
        return gameModes.get(gameId);
    }

    private void autoSaveTurn(GameState state, String player, List<ActionLog> history) {
        String gameId = state.getGameId();
        int savedIdx = lastSavedHistoryIndex.getOrDefault(gameId, 0);
        List<ActionLog> turnActions = new ArrayList<>();
        for (int i = savedIdx; i < history.size(); i++) {
            turnActions.add(history.get(i));
        }
        lastSavedHistoryIndex.put(gameId, history.size());

        for (ActionLog logEntry : turnActions) {
            GameMove move = GameMove.builder()
                    .gameId(gameId)
                    .turnNumber(state.getTurnNumber())
                    .moveNumber(logEntry.getMoveNumber())
                    .actionType(logEntry.getActionType().name())
                    .pieceId(logEntry.getPieceId())
                    .owner(logEntry.getOwner())
                    .fromX(logEntry.getFromX())
                    .fromY(logEntry.getFromY())
                    .toX(logEntry.getToX())
                    .toY(logEntry.getToY())
                    .hp(logEntry.getHp())
                    .atk(logEntry.getAtk())
                    .defense(logEntry.getDef())
                    .alive(logEntry.isAlive())
                    .build();
            gameMoveRepository.save(move);
        }

        turnSnapshotRepository.deleteByGameIdAndTurnNumber(gameId, state.getTurnNumber());

        for (Piece piece : state.getPieces()) {
            TurnSnapshot snapshot = TurnSnapshot.builder()
                    .gameId(gameId)
                    .turnNumber(state.getTurnNumber())
                    .player(piece.getOwner().name())
                    .pieceId(piece.getId())
                    .pieceType(piece.getType().name())
                    .posX(piece.getPos().x())
                    .posY(piece.getPos().y())
                    .hp(piece.getHp())
                    .maxHp(piece.getMaxHp())
                    .atk(piece.getAtk())
                    .defense(piece.getDef())
                    .alive(true)
                    .build();
            turnSnapshotRepository.save(snapshot);
        }

        log.debug("Saved turn {} for game {} ({} actions, {} pieces)",
                state.getTurnNumber(), gameId, turnActions.size(), state.getPieces().size());
    }
}
