package com.pocketwar.repository;

import com.pocketwar.entity.GameRecord;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface GameRecordRepository extends JpaRepository<GameRecord, String> {
    List<GameRecord> findAllByOrderByCreatedAtDesc();
}