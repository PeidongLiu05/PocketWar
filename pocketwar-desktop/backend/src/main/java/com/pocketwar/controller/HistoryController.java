package com.pocketwar.controller;

import com.pocketwar.dto.ErrorResponse;
import com.pocketwar.dto.SaveGameRequest;
import com.pocketwar.dto.TurnData;
import com.pocketwar.entity.GameRecord;
import com.pocketwar.model.ActionLog;
import com.pocketwar.service.HistoryService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/history")
@RequiredArgsConstructor
public class HistoryController {
    
    private final HistoryService historyService;
    
    @GetMapping
    public ResponseEntity<List<GameRecord>> getHistory() {
        return ResponseEntity.ok(historyService.getAllGames());
    }
    
    @GetMapping("/{gameId}/moves")
    public ResponseEntity<?> getMoves(@PathVariable String gameId) {
        try {
            List<ActionLog> moves = historyService.getMovesByGameId(gameId);
            return ResponseEntity.ok(moves);
        } catch (IllegalArgumentException e) {
            return ResponseEntity.notFound().build();
        }
    }

    @GetMapping("/{gameId}/turns")
    public ResponseEntity<?> getTurns(@PathVariable String gameId) {
        try {
            List<TurnData> turns = historyService.getTurnsByGameId(gameId);
            return ResponseEntity.ok(turns);
        } catch (IllegalArgumentException e) {
            return ResponseEntity.notFound().build();
        }
    }
    
    @PostMapping("/{gameId}/save")
    public ResponseEntity<?> saveGame(
            @PathVariable String gameId,
            @RequestBody SaveGameRequest request) {
        try {
            historyService.saveGame(gameId, request.getSaveName());
            return ResponseEntity.ok(Map.of("saved", true));
        } catch (IllegalArgumentException e) {
            return ResponseEntity.badRequest().body(new ErrorResponse(e.getMessage()));
        }
    }
    
    @PutMapping("/{gameId}/rename")
    public ResponseEntity<?> renameGame(
            @PathVariable String gameId,
            @RequestBody SaveGameRequest request) {
        try {
            historyService.renameGame(gameId, request.getSaveName());
            return ResponseEntity.ok(Map.of("renamed", true));
        } catch (IllegalArgumentException e) {
            return ResponseEntity.badRequest().body(new ErrorResponse(e.getMessage()));
        }
    }

    @DeleteMapping("/{gameId}")
    public ResponseEntity<?> deleteGame(@PathVariable String gameId) {
        historyService.deleteGame(gameId);
        return ResponseEntity.ok(Map.of("deleted", true));
    }
}