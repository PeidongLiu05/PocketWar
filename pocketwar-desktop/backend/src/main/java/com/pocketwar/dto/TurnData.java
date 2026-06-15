package com.pocketwar.dto;

import com.pocketwar.entity.TurnSnapshot;
import com.pocketwar.model.ActionLog;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.List;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class TurnData {
    private int turnNumber;
    private String player;
    private List<ActionLog> actions;
    private List<TurnSnapshot> snapshots;
}
