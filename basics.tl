# TokenLang basics -- assembly-style: EVERY token is ALL CAPS,
# including identifiers, not just keywords.
# Comparisons use symbols (==, !=, <, >, <=, >=) since Tokens.txt
# didn't define word-tokens for them.

INT X = 5
INT Y = 3
OUT("X ADD Y =", X ADD Y)
OUT("X SUB Y =", X SUB Y)
OUT("X MUL Y =", X MUL Y)
OUT("X DIV Y =", X DIV Y)

NUM ANGLE = 0.0
OUT("SIN(0) =", SIN(ANGLE))
OUT("COS(0) =", COS(ANGLE))
OUT("LOG(E) =", LOG(2.718281828))
OUT("RAD(180) =", RAD(180))

STR NAME = "World"
OUT("Hello,", NAME)

IF (X > Y) {
    OUT("X is bigger")
} ELS {
    OUT("Y is bigger or equal")
}

INT I = 0
WHI (I < 5) {
    IF (I == 3) {
        I = I ADD 1
        CON
    }
    OUT("I =", I)
    I = I ADD 1
}

FOR N IN RANGE(5) {
    IF (N == 3) {
        BRE
    }
    OUT("N =", N)
}
