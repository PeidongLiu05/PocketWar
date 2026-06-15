package com.pocketwar.repository;

import com.pocketwar.entity.GameMove;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface GameMoveRepository extends JpaRepository<GameMove, Long> {
    List<GameMove> findByGameIdOrderByTurnNumber(String gameId);
    List<GameMove> findByGameIdAndTurnNumberOrderByMoveNumber(String gameId, Integer turnNumber);
    void deleteByGameId(String gameId);
}