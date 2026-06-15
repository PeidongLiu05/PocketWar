package com.pocketwar.model;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.ArrayList;
import java.util.List;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class GameState {
    private String gameId;
    private Player currentTurn;
    @Builder.Default
    private int turnNumber = 0;
    @Builder.Default
    private List<Piece> pieces = new ArrayList<>();
    @Builder.Default
    private java.util.Set<String> destroyedHeadquarters = new java.util.HashSet<>();
    @Builder.Default
    private List<Position> towns = new ArrayList<>();
    @Builder.Default
    private List<Position> mountains = new ArrayList<>();
    @Builder.Default
    private List<AttackRecord> lastTurnAttacks = new ArrayList<>();
    private boolean isGameOver;
    private Player winner;
}