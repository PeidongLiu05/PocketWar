package com.pocketwar.model;

import java.util.List;

public record AttackRecord(Position from, Position to, String attackerId, List<String> targetIds) {}