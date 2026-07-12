# Functions can use explicit RET, or fall back to an implicit
# "value of the last statement" return if RET is never hit.

FUN SUM(A, B) {
    RET A ADD B
}

FUN FACTORIAL(N) {
    IF (N <= 1) {
        RET 1
    }
    RET N MUL FACTORIAL(N SUB 1)
}

OUT("SUM(3, 4) =", SUM(3, 4))
OUT("FACTORIAL(5) =", FACTORIAL(5))

# implicit return still works too (no RET needed)
FUN FIB(N) {
    IF (N < 2) {
        N
    } ELS {
        FIB(N SUB 1) ADD FIB(N SUB 2)
    }
}

FOR I IN RANGE(10) {
    OUT("FIB(", I, ") =", FIB(I))
}

# ELS IF chains
FUN GRADE(SCORE) {
    IF (SCORE >= 90) {
        RET "A"
    } ELS IF (SCORE >= 80) {
        RET "B"
    } ELS IF (SCORE >= 70) {
        RET "C"
    } ELS {
        RET "F"
    }
}

FOR S IN RANGE(60, 100, 10) {
    OUT("score", S, "-> grade", GRADE(S))
}

# early RET inside a loop, inside a function
FUN FIRST_OVER(START, LIMIT, THRESHOLD) {
    FOR N IN RANGE(START, LIMIT) {
        IF (N > THRESHOLD) {
            RET N
        }
    }
    RET SUB 1
}
OUT("first value over 12, starting from 7:", FIRST_OVER(7, 20, 12))
