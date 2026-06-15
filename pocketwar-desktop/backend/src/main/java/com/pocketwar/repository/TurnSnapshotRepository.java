package com.pocketwar.repository;

import com.pocketwar.entity.TurnSnapshot;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface TurnSnapshotRepository extends JpaRepository<TurnSnapshot, Long> {
    List<TurnSnapshot> findByGameIdOrderByTurnNumber(String gameId);
    void deleteByGameId(String gameId);
    void deleteByGameIdAndTurnNumber(String gameId, Integer turnNumber);
}
