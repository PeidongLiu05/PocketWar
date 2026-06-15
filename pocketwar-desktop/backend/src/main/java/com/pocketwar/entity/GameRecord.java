package com.pocketwar.entity;

import jakarta.persistence.*;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

@Entity
@Table(name = "game_record")
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class GameRecord {
    @Id
    private String id;
    
    @Column(name = "save_name")
    private String saveName;
    
    private String mode;
    
    private String winner;
    
    @Column(name = "created_at")
    private LocalDateTime createdAt;
}