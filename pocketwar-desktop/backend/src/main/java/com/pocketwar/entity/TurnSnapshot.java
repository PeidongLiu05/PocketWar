package com.pocketwar.entity;

import jakarta.persistence.*;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Entity
@Table(name = "turn_snapshot")
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class TurnSnapshot {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "game_id")
    private String gameId;

    @Column(name = "turn_number")
    private Integer turnNumber;

    private String player;

    @Column(name = "piece_id")
    private String pieceId;

    @Column(name = "piece_type")
    private String pieceType;

    @Column(name = "pos_x")
    private Integer posX;

    @Column(name = "pos_y")
    private Integer posY;

    private Double hp;

    @Column(name = "max_hp")
    private Double maxHp;

    private Double atk;

    private Double defense;

    private Boolean alive;
}
