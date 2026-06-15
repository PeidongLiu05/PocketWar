package com.pocketwar.model;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class ActionLog {
    private int turnNumber;
    private int moveNumber;
    private ActionType actionType;
    private String pieceId;
    private String owner;
    private int fromX;
    private int fromY;
    private int toX;
    private int toY;
    private double hp;
    private double atk;
    private double def;
    private boolean alive;
}