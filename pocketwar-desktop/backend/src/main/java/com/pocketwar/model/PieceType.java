package com.pocketwar.model;

/**
 * 棋子类型枚举
 * 定义游戏中的兵种等级：军→师 + 指挥部/兵团
 */
public enum PieceType {
    ARMY,
    DIVISION,
    DIVISION_HQ,
    ARMY_HQ,
    PLAYER_HQ,
    TANK_BRIGADE,
    ARTILLERY_REGIMENT
}