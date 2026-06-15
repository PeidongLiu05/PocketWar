package com.pocketwar.service;

import com.pocketwar.dto.TurnData;
import com.pocketwar.entity.GameMove;
import com.pocketwar.entity.GameRecord;
import com.pocketwar.entity.TurnSnapshot;
import com.pocketwar.model.ActionLog;
import com.pocketwar.model.ActionType;
import com.pocketwar.model.GameState;
import com.pocketwar.model.Piece;
import com.pocketwar.model.Position;
import com.pocketwar.repository.GameMoveRepository;
import com.pocketwar.repository.GameRecordRepository;
import com.pocketwar.repository.TurnSnapshotRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
@Slf4j
public class HistoryService {

    private final GameRecordRepository gameRecordRepository;
    private final GameMoveRepository gameMoveRepository;
    private final TurnSnapshotRepository turnSnapshotRepository;
    private final GameService gameService;

    public void autoSaveTurn(String gameId, int turnNumber, String player,
                              List<ActionLog> turnActions,
                              List<Piece> allPieces,
                              List<Position> towns,
                              List<Position> mountains) {
        for (ActionLog logEntry : turnActions) {
            GameMove move = GameMove.builder()
                    .gameId(gameId)
                    .turnNumber(turnNumber)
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

        for (Piece piece : allPieces) {
            TurnSnapshot snapshot = TurnSnapshot.builder()
                    .gameId(gameId)
                    .turnNumber(turnNumber)
                    .player(player)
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
                turnNumber, gameId, turnActions.size(), allPieces.size());
    }

    public void saveGame(String gameId, String saveName) {
        gameService.flushPendingActions(gameId);

        GameState state = gameService.getState(gameId);
        if (state == null) {
            throw new IllegalArgumentException("Game not found: " + gameId);
        }

        GameRecord record = GameRecord.builder()
                .id(gameId)
                .saveName(saveName)
                .mode(gameService.getGameMode(gameId))
                .winner(state.getWinner() != null ? state.getWinner().name() : null)
                .createdAt(LocalDateTime.now())
                .build();

        gameRecordRepository.save(record);

        log.info("Saved game: {} as {}", gameId, saveName);
    }

    public List<GameRecord> getAllGames() {
        return gameRecordRepository.findAllByOrderByCreatedAtDesc();
    }

    public List<ActionLog> getMovesByGameId(String gameId) {
        return gameMoveRepository.findByGameIdOrderByTurnNumber(gameId).stream()
                .map(this::toActionLog)
                .collect(Collectors.toList());
    }

    public List<TurnSnapshot> getSnapshotsByGameId(String gameId) {
        return turnSnapshotRepository.findByGameIdOrderByTurnNumber(gameId);
    }

    private ActionLog toActionLog(GameMove move) {
        return ActionLog.builder()
                .turnNumber(move.getTurnNumber() != null ? move.getTurnNumber() : 0)
                .moveNumber(move.getMoveNumber())
                .actionType(ActionType.valueOf(move.getActionType()))
                .pieceId(move.getPieceId())
                .owner(move.getOwner())
                .fromX(move.getFromX() != null ? move.getFromX() : 0)
                .fromY(move.getFromY() != null ? move.getFromY() : 0)
                .toX(move.getToX() != null ? move.getToX() : 0)
                .toY(move.getToY() != null ? move.getToY() : 0)
                .hp(move.getHp() != null ? move.getHp() : 0)
                .atk(move.getAtk() != null ? move.getAtk() : 0)
                .def(move.getDefense() != null ? move.getDefense() : 0)
                .alive(move.getAlive() != null ? move.getAlive() : true)
                .build();
    }

    public List<TurnData> getTurnsByGameId(String gameId) {
        List<GameMove> moves = gameMoveRepository.findByGameIdOrderByTurnNumber(gameId);
        List<TurnSnapshot> snapshots = turnSnapshotRepository.findByGameIdOrderByTurnNumber(gameId);

        Map<Integer, List<GameMove>> movesByTurn = moves.stream()
                .collect(Collectors.groupingBy(GameMove::getTurnNumber, java.util.TreeMap::new, Collectors.toList()));

        Map<Integer, List<TurnSnapshot>> snapshotsByTurn = snapshots.stream()
                .filter(s -> s.getTurnNumber() != null)
                .collect(Collectors.groupingBy(TurnSnapshot::getTurnNumber, java.util.TreeMap::new, Collectors.toList()));

        Set<Integer> allTurnNumbers = new java.util.TreeSet<>();
        allTurnNumbers.addAll(movesByTurn.keySet());
        allTurnNumbers.addAll(snapshotsByTurn.keySet());

        return allTurnNumbers.stream()
                .map(turnNumber -> {
                    List<ActionLog> actions = movesByTurn.getOrDefault(turnNumber, List.of())
                            .stream().map(this::toActionLog).collect(Collectors.toList());
                    String player = actions.isEmpty()
                            ? snapshotsByTurn.getOrDefault(turnNumber, List.of()).stream()
                                .findFirst().map(TurnSnapshot::getPlayer).orElse("")
                            : actions.get(0).getOwner();
                    List<TurnSnapshot> turnSnapshots = snapshotsByTurn.getOrDefault(turnNumber, List.of());
                    return new TurnData(turnNumber, player, actions, turnSnapshots);
                })
                .collect(Collectors.toList());
    }

    public void renameGame(String gameId, String newName) {
        GameRecord record = gameRecordRepository.findById(gameId)
                .orElseThrow(() -> new IllegalArgumentException("Game not found: " + gameId));
        record.setSaveName(newName);
        gameRecordRepository.save(record);
        log.info("Renamed game: {} to {}", gameId, newName);
    }

    public void deleteGame(String gameId) {
        gameMoveRepository.deleteByGameId(gameId);
        turnSnapshotRepository.deleteByGameId(gameId);
        gameRecordRepository.deleteById(gameId);
        log.info("Deleted game: {}", gameId);
    }
}