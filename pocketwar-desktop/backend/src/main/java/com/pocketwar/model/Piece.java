package com.pocketwar.model;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.ArrayList;
import java.util.List;

/**
 * 棋子实体类
 * 包含棋子的基本信息：ID、所有者、类型、位置、移动状态、父棋子ID、战斗属性
 */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class Piece {
    private String id;
    private Player owner;
    private PieceType type;
    private Position pos;
    
    @Builder.Default
    @JsonProperty("hasMoved")
    private boolean hasMoved = false;
    
    @Builder.Default
    @JsonProperty("actionType")
    private String actionType = null;
    
    private String parentPieceId;
    
    @Builder.Default
    private double hp = 1000;
    
    @Builder.Default
    private double maxHp = 1000;
    
    @Builder.Default
    private double atk = 100;
    
    @Builder.Default
    private double def = 100;
    
    @Builder.Default
    @JsonProperty("isHeadquarters")
    private boolean isHeadquarters = false;

    @Builder.Default
    private int attackRange = 1;

    @Builder.Default
    private int moveRange = 1;

    @Builder.Default
    private int mountStunTurns = 0;
}