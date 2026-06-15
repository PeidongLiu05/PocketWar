package com.pocketwar.controller;

import com.pocketwar.dto.ActionRequest;
import com.pocketwar.dto.ActionResult;
import com.pocketwar.dto.CreateGameRequest;
import com.pocketwar.dto.ErrorResponse;
import com.pocketwar.model.GameState;
import com.pocketwar.service.GameService;
import java.util.Map;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/game")
@RequiredArgsConstructor
public class GameController {
    
    private final GameService gameService;
    
    @PostMapping("/new")
    public ResponseEntity<GameState> createGame(@RequestBody CreateGameRequest request) {
        String mode = request.getMode() != null ? request.getMode() : "human_vs_human";
        GameState state = gameService.createNewGame(mode, request.getSeed(), request.getStrength());
        return ResponseEntity.ok(state);
    }
    
    @PostMapping("/{gameId}/action")
    public ResponseEntity<?> executeAction(
            @PathVariable String gameId,
            @RequestBody ActionRequest request) {
        try {
            ActionResult result = gameService.processAction(gameId, request);
            return ResponseEntity.ok(result);
        } catch (IllegalArgumentException e) {
            return ResponseEntity.badRequest().body(new ErrorResponse(e.getMessage()));
        }
    }
    
    @GetMapping("/{gameId}/state")
    public ResponseEntity<GameState> getState(@PathVariable String gameId) {
        GameState state = gameService.getState(gameId);
        if (state == null) {
            return ResponseEntity.notFound().build();
        }
        return ResponseEntity.ok(state);
    }

    @GetMapping("/active")
    public ResponseEntity<Map<String, String>> getActiveGame() {
        String gameId = gameService.getLatestActiveGameId();
        if (gameId == null) {
            return ResponseEntity.ok(Map.of());
        }
        return ResponseEntity.ok(Map.of("gameId", gameId));
    }
}