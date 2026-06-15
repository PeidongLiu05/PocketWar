package com.pocketwar.entity;

import jakarta.persistence.*;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Entity
@Table(name = "game_move")
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class GameMove {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "game_id")
    private String gameId;

    @Column(name = "turn_number")
    private Integer turnNumber;

    @Column(name = "move_number")
    private Integer moveNumber;

    @Column(name = "action_type")
    private String actionType;

    @Column(name = "piece_id")
    private String pieceId;

    private String owner;

    @Column(name = "from_x")
    private Integer fromX;

    @Column(name = "from_y")
    private Integer fromY;

    @Column(name = "to_x")
    private Integer toX;

    @Column(name = "to_y")
    private Integer toY;

    private Double hp;

    private Double atk;

    private Double defense;

    private Boolean alive;
}