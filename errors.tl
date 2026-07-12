INT A = 10
INT B = 0

TRY {
    OUT("trying to divide...")
    INT C = A DIV B
    OUT("this won't print")
} EXC {
    OUT("caught error:", ERROR)
} FIN {
    OUT("cleanup always runs")
}

OUT("program continues after error")

FOR I IN RANGE(3) {
    TRY {
        IF (I == 1) {
            INT BAD = INT("not a number")
        }
        OUT("I =", I, "ok")
    } EXC {
        OUT("I =", I, "failed:", ERROR)
    }
}

# TRY with no EXC re-raises after FIN runs (FIN always runs first)
TRY {
    TRY {
        INT D = 5 DIV 0
    } FIN {
        OUT("inner cleanup ran")
    }
} EXC {
    OUT("outer caught:", ERROR)
}
