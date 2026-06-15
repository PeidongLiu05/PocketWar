package com.pocketwar.model;

public record Position(int x, int y) {
    public boolean isValid() {
        return x >= 0 && x < 26 && y >= 0 && y < 16;
    }
    
    public boolean isAdjacentTo(Position other) {
        // Check if two positions are adjacent on a hex grid (offset coordinates)
        if (this.y % 2 == 0) {
            // Even row
            return isOneOf(other, 
                new Position(this.x - 1, this.y), 
                new Position(this.x + 1, this.y), 
                new Position(this.x - 1, this.y - 1), 
                new Position(this.x, this.y - 1), 
                new Position(this.x - 1, this.y + 1), 
                new Position(this.x, this.y + 1)
            );
        } else {
            // Odd row
            return isOneOf(other, 
                new Position(this.x - 1, this.y), 
                new Position(this.x + 1, this.y), 
                new Position(this.x, this.y - 1), 
                new Position(this.x + 1, this.y - 1), 
                new Position(this.x, this.y + 1), 
                new Position(this.x + 1, this.y + 1)
            );
        }
    }
    
    public boolean isWithinRange(Position other, int range) {
        return hexDistanceTo(other) <= range;
    }

    public int hexDistanceTo(Position other) {
        // Convert offset coordinates to cube coordinates and calculate hex distance
        int ax = this.x - (this.y - (this.y & 1)) / 2;
        int az = this.y;
        int ay = -ax - az;

        int bx = other.x - (other.y - (other.y & 1)) / 2;
        int bz = other.y;
        int by = -bx - bz;

        int dx = Math.abs(ax - bx);
        int dy = Math.abs(ay - by);
        int dz = Math.abs(az - bz);
        return (dx + dy + dz) / 2;
    }

    private boolean isOneOf(Position target, Position... positions) {
        for (Position pos : positions) {
            if (pos.x == target.x && pos.y == target.y) {
                return true;
            }
        }
        return false;
    }
}