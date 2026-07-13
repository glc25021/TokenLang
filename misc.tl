IF (NOT (5 > 10)) {
    OUT("NOT works: 5 is not > 10")
}

STR S = STR(42)
OUT("casted:", S, "->", S ADD " is fun")

INT BIG = 7
IF (BIG > 100) {
    OUT("big")
} ELS IF (BIG > 5) {
    OUT("medium")
} ELS {
    OUT("small")
}

FUN GREET(WHO) {
    OUT("Hello, ", WHO, "!")
    RET TRU
}
OUT("GREET returned:", GREET("TokenLang"))
