package com.pocketwar.service;

import ai.onnxruntime.*;
import com.pocketwar.model.*;
import jakarta.annotation.PostConstruct;
import jakarta.annotation.PreDestroy;
import lombok.extern.slf4j.Slf4j;
import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Service;

import java.io.InputStream;
import java.nio.FloatBuffer;
import java.util.*;

@Slf4j
@Service
public class AiService {

    private static final int BOARD_W = 26;
    private static final int BOARD_H = 16;
    private static final int NUM_CHANNELS = 52;
    private static final int PIECE_FEAT_DIM = 8;
    private static final int MAX_STACK = 3;
    private static final int MY_STACK_BASE = 0;
    private static final int ENEMY_STACK_BASE = MY_STACK_BASE + MAX_STACK * PIECE_FEAT_DIM;
    private static final int TERRAIN_BASE = ENEMY_STACK_BASE + MAX_STACK * PIECE_FEAT_DIM;
    private static final int MASK_BASE = TERRAIN_BASE + 2;
    private static final double MAX_ATK = 800.0;
    private static final double MAX_DEF = 400.0;
    private static final int NUM_AGENTS = 38;
    private static final int ACTIONS_PER_AGENT = 57;

    private static final List<String> PIECE_ORDER = List.of(
        "A-总部", "A-1军", "A-2军", "A-3军",
        "A-坦克1旅", "A-炮兵1团", "A-步兵1师", "A-步兵2师", "A-步兵3师",
        "A-坦克2旅", "A-炮兵2团", "A-步兵4师", "A-步兵5师", "A-步兵6师",
        "A-坦克3旅", "A-炮兵3团", "A-步兵7师", "A-步兵8师", "A-步兵9师",
        "B-总部", "B-1军", "B-2军", "B-3军",
        "B-坦克1旅", "B-炮兵1团", "B-步兵1师", "B-步兵2师", "B-步兵3师",
        "B-坦克2旅", "B-炮兵2团", "B-步兵4师", "B-步兵5师", "B-步兵6师",
        "B-坦克3旅", "B-炮兵3团", "B-步兵7师", "B-步兵8师", "B-步兵9师"
    );

    private OrtEnvironment env;
    private OrtSession session;

    private static class MaskData {
        final float[][] mask;
        final List<List<Position>> movesList;
        final List<List<Position>> attacksList;

        MaskData(float[][] mask, List<List<Position>> movesList, List<List<Position>> attacksList) {
            this.mask = mask;
            this.movesList = movesList;
            this.attacksList = attacksList;
        }
    }

    @PostConstruct
    public void init() {
        try {
            env = OrtEnvironment.getEnvironment();
            InputStream modelStream = new ClassPathResource("ai_model.onnx").getInputStream();
            session = env.createSession(modelStream.readAllBytes());
            log.info("ONNX model loaded successfully (input: {}x{}, output: {}x{})",
                NUM_CHANNELS, BOARD_H * BOARD_W, NUM_AGENTS, ACTIONS_PER_AGENT);
        } catch (Exception e) {
            log.error("Failed to load ONNX model, will use random fallback", e);
            session = null;
        }
    }

    @PreDestroy
    public void cleanup() {
        if (session != null) {
            try { session.close(); } catch (OrtException ignored) {}
        }
    }

    public String selectAction(GameState gameState, List<String> legalActions) {
        if (session == null) {
            return legalActions.get(new Random().nextInt(legalActions.size()));
        }
        try {
            List<Piece> agents = buildAgentList(gameState);
            float[][][] stateChannels = buildState(gameState, Player.PLAYER_B);
            float[] flatState = flattenState(stateChannels);
            MaskData maskData = buildActionMask(agents, legalActions);

            OnnxTensor inputTensor = OnnxTensor.createTensor(env, FloatBuffer.wrap(flatState),
                new long[]{1, NUM_CHANNELS, BOARD_H, BOARD_W});
            OrtSession.Result result = session.run(Map.of("state", inputTensor));
            float[][][] logits = (float[][][]) result.get("logits").orElseThrow().getValue();

            return selectActionFromLogits(logits[0], maskData, legalActions, agents);
        } catch (Exception e) {
            log.error("AI inference failed, falling back to random", e);
            return legalActions.get(new Random().nextInt(legalActions.size()));
        }
    }

    private List<Piece> buildAgentList(GameState gameState) {
        Map<String, Piece> pieceMap = new HashMap<>();
        for (Piece p : gameState.getPieces()) {
            pieceMap.put(p.getId(), p);
        }
        List<Piece> agents = new ArrayList<>();
        for (String id : PIECE_ORDER) {
            agents.add(pieceMap.get(id));
        }
        return agents;
    }

    private float[][][] buildState(GameState gameState, Player myPlayer) {
        float[][][] state = new float[NUM_CHANNELS][BOARD_H][BOARD_W];
        Player enemyPlayer = myPlayer == Player.PLAYER_A ? Player.PLAYER_B : Player.PLAYER_A;

        Map<Position, List<Piece>> myPiecesByPos = new HashMap<>();
        Map<Position, List<Piece>> enemyPiecesByPos = new HashMap<>();
        for (Piece p : gameState.getPieces()) {
            Position pos = p.getPos();
            if (p.getOwner() == myPlayer) {
                myPiecesByPos.computeIfAbsent(pos, k -> new ArrayList<>()).add(p);
            } else if (p.getOwner() == enemyPlayer) {
                enemyPiecesByPos.computeIfAbsent(pos, k -> new ArrayList<>()).add(p);
            }
        }

        for (Map.Entry<Position, List<Piece>> e : myPiecesByPos.entrySet()) {
            int x = e.getKey().x(), y = e.getKey().y();
            List<Piece> pieces = e.getValue();
            pieces.sort(Comparator.comparing(Piece::getId));
            fillPieceLayers(state, MY_STACK_BASE, pieces, x, y);
        }
        for (Map.Entry<Position, List<Piece>> e : enemyPiecesByPos.entrySet()) {
            int x = e.getKey().x(), y = e.getKey().y();
            List<Piece> pieces = e.getValue();
            pieces.sort(Comparator.comparing(Piece::getId));
            fillPieceLayers(state, ENEMY_STACK_BASE, pieces, x, y);
        }

        Set<Position> townSet = new HashSet<>(gameState.getTowns());
        Set<Position> mtnSet = new HashSet<>(gameState.getMountains());
        for (int y = 0; y < BOARD_H; y++) {
            for (int x = 0; x < BOARD_W; x++) {
                Position pos = new Position(x, y);
                state[TERRAIN_BASE][y][x] = townSet.contains(pos) ? 1.0f : 0.0f;
                state[TERRAIN_BASE + 1][y][x] = mtnSet.contains(pos) ? 1.0f : 0.0f;
            }
        }

        Map<Position, List<Piece>> posMap = new HashMap<>();
        for (Piece p : gameState.getPieces()) {
            posMap.computeIfAbsent(p.getPos(), k -> new ArrayList<>()).add(p);
        }
        for (Piece p : gameState.getPieces()) {
            if (p.getOwner() != myPlayer) continue;
            if (p.getActionType() != null || p.getMountStunTurns() > 0) continue;
            int sx = p.getPos().x(), sy = p.getPos().y();
            int mr = p.getMoveRange(), ar = p.getAttackRange();
            for (int y = 0; y < BOARD_H; y++) {
                for (int x = 0; x < BOARD_W; x++) {
                    if (x == sx && y == sy) continue;
                    Position target = new Position(x, y);
                    int dist = p.getPos().hexDistanceTo(target);
                    if (dist <= mr) {
                        List<Piece> targets = posMap.get(target);
                        boolean hasEnemy = targets != null && targets.stream().anyMatch(t -> t.getOwner() != myPlayer);
                        if (!hasEnemy) {
                            long friendlies = targets == null ? 0 :
                                targets.stream().filter(t -> t.getOwner() == myPlayer).count();
                            if (friendlies < 3) {
                                state[MASK_BASE][y][x] = 1.0f;
                            }
                        }
                    }
                    if (dist >= 1 && dist <= ar) {
                        List<Piece> targets = posMap.get(target);
                        if (targets != null && targets.stream().anyMatch(t -> t.getOwner() != myPlayer)) {
                            state[MASK_BASE + 1][y][x] = 1.0f;
                        }
                    }
                }
            }
        }
        return state;
    }

    private void fillPieceLayers(float[][][] state, int base, List<Piece> pieces, int x, int y) {
        for (int li = 0; li < Math.min(pieces.size(), MAX_STACK); li++) {
            Piece p = pieces.get(li);
            int ch = base + li * PIECE_FEAT_DIM;
            state[ch][y][x] = 1.0f;
            state[ch + 1][y][x] = (float) (p.getHp() / p.getMaxHp());
            state[ch + 2][y][x] = (float) (p.getAtk() / MAX_ATK);
            state[ch + 3][y][x] = (float) (p.getDef() / MAX_DEF);
            state[ch + 4][y][x] = (p.getActionType() == null && p.getMountStunTurns() == 0) ? 1.0f : 0.0f;
            float[] bits = pieceTypeBits(p.getType());
            state[ch + 5][y][x] = bits[0];
            state[ch + 6][y][x] = bits[1];
            state[ch + 7][y][x] = bits[2];
        }
    }

    private static float[] pieceTypeBits(PieceType type) {
        return switch (type) {
            case PLAYER_HQ -> new float[]{1, 0, 0};
            case ARMY_HQ -> new float[]{0, 1, 1};
            case TANK_BRIGADE -> new float[]{0, 0, 1};
            case ARTILLERY_REGIMENT -> new float[]{0, 1, 0};
            default -> new float[]{0, 0, 0};
        };
    }

    private float[] flattenState(float[][][] state) {
        float[] flat = new float[NUM_CHANNELS * BOARD_H * BOARD_W];
        int idx = 0;
        for (int c = 0; c < NUM_CHANNELS; c++) {
            for (int y = 0; y < BOARD_H; y++) {
                System.arraycopy(state[c][y], 0, flat, idx, BOARD_W);
                idx += BOARD_W;
            }
        }
        return flat;
    }

    private MaskData buildActionMask(List<Piece> agents, List<String> legalActionStrs) {
        Map<String, List<Position>> pieceMoves = new HashMap<>();
        Map<String, List<Position>> pieceAttacks = new HashMap<>();

        for (String s : legalActionStrs) {
            if ("END_TURN:".equals(s) || s.isEmpty()) continue;
            String[] parts = s.split(":");
            String atype = parts[0];
            String pid = parts[1];
            String[] coords = parts[2].split(",");
            int x = Integer.parseInt(coords[0].trim());
            int y = Integer.parseInt(coords[1].trim());
            if ("MOVE".equals(atype)) {
                pieceMoves.computeIfAbsent(pid, k -> new ArrayList<>()).add(new Position(x, y));
            } else if ("ATTACK".equals(atype)) {
                pieceAttacks.computeIfAbsent(pid, k -> new ArrayList<>()).add(new Position(x, y));
            }
        }

        float[][] mask = new float[NUM_AGENTS][ACTIONS_PER_AGENT];
        List<List<Position>> movesList = new ArrayList<>(Collections.nCopies(NUM_AGENTS, null));
        List<List<Position>> attacksList = new ArrayList<>(Collections.nCopies(NUM_AGENTS, null));

        for (int i = 0; i < NUM_AGENTS; i++) {
            Piece piece = agents.get(i);
            if (piece == null) { mask[i][0] = 1.0f; continue; }
            String pid = piece.getId();
            List<Position> moves = pieceMoves.get(pid);
            List<Position> attacks = pieceAttacks.get(pid);
            boolean noMoves = moves == null || moves.isEmpty();
            boolean noAttacks = attacks == null || attacks.isEmpty();
            if (noMoves && noAttacks) { mask[i][0] = 1.0f; continue; }

            mask[i][0] = 1.0f;

            if (!noMoves) {
                moves.sort(Comparator.comparingInt(p -> p.y() * BOARD_W + p.x()));
                movesList.set(i, moves);
                for (int j = 0; j < Math.min(moves.size(), 19); j++) {
                    mask[i][1 + j] = 1.0f;
                }
            }
            if (!noAttacks) {
                attacks.sort(Comparator.comparingInt(p -> p.y() * BOARD_W + p.x()));
                attacksList.set(i, attacks);
                for (int j = 0; j < Math.min(attacks.size(), 37); j++) {
                    mask[i][20 + j] = 1.0f;
                }
            }
        }
        return new MaskData(mask, movesList, attacksList);
    }

    private String selectActionFromLogits(float[][] logits, MaskData maskData,
                                           List<String> legalActions, List<Piece> agents) {
        Random rand = new Random();
        int endTurnIdx = -1;
        List<ScoredAction> scored = new ArrayList<>();

        for (int i = 0; i < legalActions.size(); i++) {
            String action = legalActions.get(i);
            if ("END_TURN:".equals(action)) {
                endTurnIdx = i;
                continue;
            }
            String[] parts = action.split(":");
            String atype = parts[0];
            String pid = parts[1];
            String[] coords = parts[2].split(",");
            int x = Integer.parseInt(coords[0].trim());
            int y = Integer.parseInt(coords[1].trim());
            Position target = new Position(x, y);

            int agentIdx = PIECE_ORDER.indexOf(pid);
            if (agentIdx < 0) continue;

            int actionIdx = -1;
            if ("MOVE".equals(atype)) {
                List<Position> moves = maskData.movesList.get(agentIdx);
                if (moves != null) {
                    int idx = moves.indexOf(target);
                    if (idx >= 0 && idx < 19) actionIdx = 1 + idx;
                }
            } else if ("ATTACK".equals(atype)) {
                List<Position> attacks = maskData.attacksList.get(agentIdx);
                if (attacks != null) {
                    int idx = attacks.indexOf(target);
                    if (idx >= 0 && idx < 37) actionIdx = 20 + idx;
                }
            }
            if (actionIdx >= 0) {
                scored.add(new ScoredAction(i, Math.exp(logits[agentIdx][actionIdx])));
            }
        }

        if (endTurnIdx >= 0) {
            double endTurnScore = 0;
            for (int i = 19; i < NUM_AGENTS; i++) {
                Piece p = agents.get(i);
                if (p != null && p.getActionType() == null && p.getMountStunTurns() == 0) {
                    endTurnScore += Math.exp(logits[i][0]);
                }
            }
            scored.add(new ScoredAction(endTurnIdx, endTurnScore));
        }

        if (scored.isEmpty()) {
            return legalActions.get(rand.nextInt(legalActions.size()));
        }

        double totalWeight = scored.stream().mapToDouble(s -> s.score).sum();
        if (totalWeight <= 0) {
            return legalActions.get(rand.nextInt(legalActions.size()));
        }

        double r = rand.nextDouble() * totalWeight;
        double cum = 0;
        for (ScoredAction sa : scored) {
            cum += sa.score;
            if (r < cum) return legalActions.get(sa.index);
        }
        return legalActions.get(scored.get(scored.size() - 1).index);
    }

    private record ScoredAction(int index, double score) {}
}