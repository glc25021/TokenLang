CLA POINT {
    FUN INIT(X, Y) {
        SELF.X = X
        SELF.Y = Y
    }

    FUN MOVE(DX, DY) {
        SELF.X = SELF.X ADD DX
        SELF.Y = SELF.Y ADD DY
    }

    FUN DESCRIBE() {
        OUT("Point at (", SELF.X, ",", SELF.Y, ")")
    }

    FUN DISTANCE_SQUARED() {
        RET SELF.X MUL SELF.X ADD SELF.Y MUL SELF.Y
    }
}

P = POINT(3, 4)
P.DESCRIBE()
P.MOVE(1, 1)
P.DESCRIBE()
OUT("dist^2 =", P.DISTANCE_SQUARED())
