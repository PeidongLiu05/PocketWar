package com.pocketwar.dto;

import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@NoArgsConstructor
@AllArgsConstructor
public class ActionRequest {
    private String actionType;
    private String pieceId;
    private int toX;
    private int toY;
    private String targetChildId;
}